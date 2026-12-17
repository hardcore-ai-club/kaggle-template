import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux Slurm shell scripts")
class LabSlurmTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "home"
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.runs = self.home / ".local/share/hac-lab/runs/42"
        self.cancelled = root / "cancelled"
        origin = root / "origin"
        origin.mkdir()
        self.git(origin, "init", "-q")
        commit = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "commit"]
        self.git(origin, *commit, "--allow-empty", "-qm", "parent")
        (origin / "smoke.py").write_text("pass\n")
        self.git(origin, "add", ".")
        self.git(origin, *commit, "-qm", "experiment")
        self.sha = self.git(origin, "rev-parse", "HEAD").strip()
        self.source = root / "source"
        self.git(root, "init", "-q", str(self.source))
        self.git(self.source, "fetch", "-q", "--depth=1", origin.as_uri(), self.sha)
        self.git(self.source, "checkout", "-q", "--detach", "FETCH_HEAD")
        self.assertEqual(
            self.git(self.source, "rev-parse", "--is-shallow-repository").strip(),
            "true",
        )
        self.mock(
            "sbatch",
            """
            [[ "$1" == --parsable && "$2" == --job-name=hac-42-* &&
                "$3" == --qos=background && "$4" == --gres=gpu:1 &&
                "$5" == --cpus-per-task=12 && "$6" == --mem=32G &&
                "$7" == --export=NIL ]] || exit 9
            echo "${2#--job-name=}" > "$HOME/name"
            cd "${8#--chdir=}"
            printf '%q ' bash "${@:10}" > ../batch
            echo "${MOCK_ID};mock-cluster"
            """,
        )
        self.mock("squeue", 'cat "$HOME/active"')
        self.mock("sacct", 'cat "$HOME/history"')
        self.mock("scancel", 'echo "$@" > "$CANCELLED"')
        (self.home / "history").touch()
        (self.home / "active").touch()
        self.mock(
            "uv",
            """
            [[ "$HAC_EXPERIMENT" == demo && "$HAC_USER" == actor &&
                -L data/raw && -L data/external && -L data/processed && -L data/features &&
                "$UV_CACHE_DIR" == "$HOME/.cache/hac-lab/uv" &&
                "$HF_HOME" == "$HOME/.cache/hac-lab/huggingface" ]] || exit 8
            python3 -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "$@"
            case "$MOCK_MODE" in
                failed) exit 7 ;;
                empty) mkdir outputs ;;
                pending) mkdir outputs; touch outputs/model ;;
                saved) mkdir outputs; touch outputs/model outputs/.saved ;;
                symlink) mkdir outputs; touch outputs/model; ln -s model outputs/.saved ;;
            esac
        """,
        )

    def git(self, cwd, *args):
        return subprocess.check_output(
            ["git", *args], cwd=cwd, text=True, stderr=subprocess.PIPE
        )

    def mock(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/bash\nset -eu\n" + body + "\n")
        path.chmod(0o700)

    def invoke(self, *command, arguments=None, mode=""):
        return subprocess.run(
            command,
            check=False,
            cwd=self.source,
            capture_output=True,
            text=True,
            timeout=10,
            env=dict(
                os.environ,
                HOME=str(self.home),
                PATH=f"{self.bin}:{os.environ['PATH']}",
                COMMIT_SHA=self.sha,
                GITHUB_REPOSITORY="hardcore-ai-club/demo",
                GITHUB_REPOSITORY_ID="42",
                HAC_USER="actor",
                PYTHON_SCRIPT="smoke.py",
                ARGS_JSON=json.dumps(arguments or []),
                MOCK_MODE=mode,
                MOCK_ID=getattr(self, "job_id", "123"),
                GITHUB_STEP_SUMMARY=str(self.home / "summary"),
                CANCELLED=str(self.cancelled),
            ),
        )

    def manage(self, action, job=""):
        return self.invoke(sys.executable, SCRIPTS / "lab-job.py", action, job)

    def submit(self, args=None):
        result = self.invoke("bash", SCRIPTS / "lab-submit.sh", arguments=args)
        self.assertEqual(result.returncode, 0, result)
        self.assertIn("Submitted Slurm job", result.stdout)
        name = (self.home / "name").read_text().strip()
        return name, self.runs / ("run." + name.split("-")[-1])

    def test_queue_keeps_each_checkout(self):
        first, a = self.submit()
        (self.home / "history").write_text(f"123|{first}|RUNNING|0:0|01:00\n")
        self.job_id = "124"
        second, b = self.submit()
        self.assertNotEqual(a, b)
        (self.home / "active").write_text(
            f"123|{first}|RUNNING|01:00|node\n124|{second}|PENDING|0:00|QOSMaxGRESPerUser\n"
        )
        listing = self.manage("list")
        self.assertIn("RUNNING", listing.stdout)
        self.assertIn("PENDING", listing.stdout)
        for run in (a, b):
            self.assertEqual(
                self.git(run / "repo", "rev-parse", "HEAD").strip(), self.sha
            )
        self.assertEqual(self.manage("cancel", "124").returncode, 0)
        self.assertIn(f"--name {second} 124", self.cancelled.read_text())

    def test_interrupted_submission(self):
        name, folder = self.submit()
        marker = folder / "job_id"
        marker.write_text("")
        active = self.home / "active"
        row = f"123|{name}|PENDING|0:00|Priority\n"
        active.write_text(row + f"456|{name}|RUNNING|0:05|node\n")
        self.assertNotEqual(self.manage("cancel", "123").returncode, 0)
        self.assertEqual(marker.read_text(), "")
        active.write_text(row)
        self.assertIn("PENDING", self.manage("list").stdout)
        self.assertEqual(marker.read_text().strip(), "123")
        self.assertEqual(self.manage("cancel", "123").returncode, 0)

    def test_async_and_controls(self):
        bad = self.invoke("bash", SCRIPTS / "lab-submit.sh", arguments={"bad": 1})
        self.assertNotEqual(bad.returncode, 0)
        self.assertFalse((self.home / "name").exists())
        name, folder = self.submit()
        self.assertFalse((folder / "slurm.log").exists())
        active = self.home / "active"
        active.write_text(
            f"123|{name}|PENDING|0:00|Priority\n456|hac-43-abcdefgh|RUNNING|1:00|node\n789|{name}|PENDING|0:00|Priority\n"
        )
        listing = self.manage("list")
        self.assertIn("PENDING", listing.stdout)
        self.assertNotIn("456", listing.stdout)
        for job in ("", "456", "789", "123,456", "-1"):
            for action in ("status", "logs", "cancel"):
                self.assertNotEqual(self.manage(action, job).returncode, 0)
        self.assertFalse(self.cancelled.exists())
        self.assertNotEqual(self.manage("logs", "123").returncode, 0)
        (folder / "slurm.log").write_text("::error::test\n")
        self.assertIn("[slurm] ::error::test", self.manage("logs", "123").stdout)
        self.assertEqual(self.manage("cancel", "123").returncode, 0)
        self.assertIn(f"--name {name} 123", self.cancelled.read_text())
        active.write_text("")
        (self.home / "history").write_text(f"123|{name}|CANCELLED|0:15|00:01\n")
        self.assertIn("CANCELLED", self.manage("status", "123").stdout)
        self.assertNotEqual(self.manage("cancel", "123").returncode, 0)

    def test_batch_and_deferred_cleanup(self):
        args = ["--track", "a b", "", "line\nbreak", "$(exit 2)"]
        for mode in ("absent", "empty", "saved", "symlink", "pending", "failed"):
            with self.subTest(mode=mode):
                name, folder = self.submit(args)
                result = self.invoke(
                    "bash",
                    "-c",
                    'cd "$1/repo"; source ../batch',
                    "_",
                    folder,
                    mode=mode,
                )
                self.assertEqual(
                    result.returncode, 7 if mode == "failed" else 0, result
                )
                self.assertIn(
                    json.dumps(["run", "--locked", "python", "--", "smoke.py", *args]),
                    result.stdout,
                )
                log = folder / "slurm.log"
                log.write_text(result.stdout)
                for state in ("RUNNING|0:0", "FAILED|1:0", "COMPLETED|0:0"):
                    if mode == "failed" and state.startswith("COMPLETED"):
                        break
                    (self.home / "history").write_text(f"123|{name}|{state}|00:01\n")
                    self.assertEqual(self.manage("list").returncode, 0)
                    clean = state == "COMPLETED|0:0" and mode in (
                        "absent",
                        "empty",
                        "saved",
                    )
                    self.assertEqual((folder / "repo").exists(), not clean)
                    self.assertTrue(log.exists())
                os.utime(folder, (1, 1))
                self.assertEqual(self.manage("list").returncode, 0)
                self.assertEqual(
                    folder.exists(), mode in ("failed", "symlink", "pending")
                )
                if folder.exists():
                    folder.rename(self.home / mode)
        self.assertTrue((self.runs.parent.parent / "data/demo/raw").is_dir())
