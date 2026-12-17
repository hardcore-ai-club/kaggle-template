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
        self.runs = self.home / ".local/share/hac-lab/runs"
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
            self.git(self.source, "rev-parse", "--is-shallow-repository").strip(), "true"
        )
        self.mock(
            "sbatch",
            """
            [[ "$1" == --parsable && "$3" == --gres=gpu:1 &&
                "$4" == --cpus-per-task=12 && "$5" == --mem=32G && "$6" == --export=NIL ]] || exit 9
            cd "${7#--chdir=}"
            log="${8#--output=}"
            shift 8
            bash "$@" > "$log" 2>&1 || echo 'FAILED|1:0' > ../state
            printf '123;mock-cluster\\n'
        """,
        )
        self.mock(
            "squeue",
            """
            if [[ "$MOCK_MODE" == cancelled && ! -e "$CANCELLED" ]]; then
                kill -TERM "$SUBMIT_PID"
            fi
            if [[ "$MOCK_MODE" == monitor-error ]]; then exit 1; fi
            if [[ "$MOCK_MODE" == stuck && -e "$CANCELLED" ]]; then echo RUNNING; fi
        """,
        )
        self.mock(
            "sacct",
            """
            cd "$HOME/.local/share/hac-lab/runs"/run.*
            status='COMPLETED|0:0'
            if [[ "$MOCK_MODE" == stuck ]]; then status="RESIZING|0:0"; fi
            if [[ -f state ]]; then status=$(cat state); fi
            printf '123|%s\\n' "$status"
        """,
        )
        self.mock("sleep", "exit 0")
        self.mock(
            "scancel",
            """
            printf "%s\\n" "$@" >> "$CANCELLED"
            [[ "$MOCK_MODE" != stuck ]]
        """,
        )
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
        return subprocess.check_output(["git", *args], cwd=cwd, text=True, stderr=subprocess.PIPE)

    def mock(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/bash\nset -eu\n" + body + "\n")
        path.chmod(0o700)

    def submit(self, mode, arguments):
        env = dict(
            os.environ,
            HOME=str(self.home),
            PATH=f"{self.bin}:{os.environ['PATH']}",
            COMMIT_SHA=self.sha,
            GITHUB_REPOSITORY="hardcore-ai-club/demo",
            HAC_USER="actor",
            PYTHON_SCRIPT="smoke.py",
            ARGS_JSON=json.dumps(arguments),
            MOCK_MODE=mode,
            CANCELLED=str(self.cancelled),
        )
        return subprocess.run(
            ["bash", "-c", 'export SUBMIT_PID=$$; exec bash "$0"', str(SCRIPTS / "lab-submit.sh")],
            cwd=self.source,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_cleanup_and_status(self):
        arguments = ["--track", "a b", "", "line\nbreak", "$(exit 2)"]
        cleaned = ("absent", "empty", "saved")
        retained = ("pending", "symlink")
        errors = ("failed", "invalid", "monitor-error", "cancelled", "stuck")
        for mode in (*cleaned, *retained, *errors):
            with self.subTest(mode=mode):
                result = self.submit(mode, arguments if mode != "invalid" else {"bad": "argument"})
                self.assertEqual(result.returncode == 0, mode not in errors, result)
                if result.returncode == 0:
                    self.assertIn(
                        json.dumps(["run", "--locked", "python", "--", "smoke.py", *arguments]),
                        result.stdout,
                    )
                runs = list(self.runs.iterdir())
                self.assertEqual(bool(runs), mode not in cleaned and mode != "invalid")
                if mode in ("monitor-error", "cancelled", "stuck"):
                    attempts = 1 if mode == "cancelled" else 2
                    self.assertEqual(self.cancelled.read_text().splitlines(), ["123"] * attempts)
                    self.assertEqual(
                        "cancellation request failed" in result.stdout, mode == "stuck"
                    )
                    self.assertEqual("Could not confirm" in result.stdout, mode != "cancelled")
                    self.cancelled.unlink()
                if mode == "cancelled":
                    self.assertEqual(result.returncode, 143)
                self.assertFalse(self.cancelled.exists())
                for run in runs:
                    self.assertTrue((run / "repo").is_dir())
                    self.assertTrue((run / "slurm.log").is_file())
                    self.assertIn(str(run), result.stdout)
                    run.rename(run.parent.parent / mode)
        self.assertTrue((self.runs.parent / "data/demo/raw").is_dir())


if __name__ == "__main__":
    unittest.main()
