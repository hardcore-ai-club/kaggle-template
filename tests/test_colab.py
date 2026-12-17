import io
import json
import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import colab, colab_run

SCRIPT = "experiments/261218_smoke/run.py"
ARGS = ["--label", "spaces and $shell; characters", "--hac"]
CREDENTIALS = {
    "env": {"CF_ACCESS_CLIENT_SECRET": "dummy-secret"},
    "rclone": "[dummy]\ntype = drive\ntoken = dummy-token\n",
}
METADATA = {"experiment": "test", "commit": "abc123"}


class ColabTest(unittest.TestCase):
    @unittest.skipUnless(hasattr(signal, "pthread_sigmask"), "Colab CLI requires POSIX")
    def test_interrupt_waits_for_registration(self):
        registered = False
        with self.assertRaises(KeyboardInterrupt), colab.defer_interrupts():
            signal.raise_signal(signal.SIGINT)
            registered = True
        self.assertTrue(registered)

    @unittest.skipUnless(hasattr(signal, "pthread_sigmask"), "Colab CLI requires POSIX")
    def test_launcher(self):
        self.check_launch()
        self.check_launch(use_hac=True, data=True)
        self.check_launch(data=True)
        self.check_launch(archive_fails=True)

    def check_launch(self, use_hac=False, archive_fails=False, data=False):
        calls = []

        def run(argv, *, check=False, input=None):
            if argv[0] == "colab":
                calls.append((argv, input))
                if "tar" in argv and archive_fails:
                    self.assertTrue(check)
                    raise subprocess.CalledProcessError(8, argv)
                if "python3" in argv:
                    return subprocess.CompletedProcess(argv, 17)
                if "stop" in argv and use_hac:
                    return subprocess.CompletedProcess(argv, 1)
            return subprocess.CompletedProcess(argv, 0)

        options = ["--hac"] if use_hac else []
        if data:
            options += ["--data", "raw"]
        log = io.StringIO()
        with (
            patch.object(sys, "argv", ["colab.py", *options, SCRIPT, *ARGS]),
            patch.object(colab, "experiment_name", return_value="test"),
            patch.object(colab, "credentials", return_value=CREDENTIALS.copy()) as credentials,
            patch.object(
                subprocess,
                "check_output",
                side_effect=["abc123\n", b"archive", 'raw="demo"'],
            ) as git,
            patch.object(colab, "short_token", return_value="dummy-kaggle") as token,
            patch.object(subprocess, "run", side_effect=run),
            patch.object(sys, "stdout", log),
            patch.object(sys, "stderr", log),
        ):
            if archive_fails:
                with self.assertRaises(subprocess.CalledProcessError):
                    colab.main()
            else:
                self.assertEqual(colab.main(), 17)

        self.assertIn(":(exclude)references", git.call_args_list[1].args[0])
        self.assertEqual(token.called, data)
        self.assertEqual(credentials.called, use_hac)
        self.assertEqual("colab sessions" in log.getvalue(), use_hac)
        commands = [argv[3] for argv, _ in calls]
        self.assertEqual(
            commands,
            ["new", "ssh", "stop"] if archive_fails else ["new", "ssh", "ssh", "stop"],
        )
        session = calls[0][0][5]
        for argv, _ in calls:
            self.assertEqual(argv[4:6], ["-s", session])
            for secret in ("dummy-secret", "dummy-token", "dummy-kaggle"):
                self.assertNotIn(secret, " ".join(argv) + log.getvalue())
        self.assertEqual(calls[1][1], b"archive")
        if not archive_fails:
            argv, stdin = calls[2]
            self.assertEqual(
                argv[argv.index("--") + 1 :],
                ["python3", "project/scripts/colab_run.py", SCRIPT, *ARGS],
            )
            expected = METADATA | (CREDENTIALS if use_hac else {})
            if data:
                expected.update(data="raw", kaggle_token="dummy-kaggle")
            self.assertEqual(json.loads(stdin), expected)

    def test_bad_data_stops_before_vm(self):
        with (
            patch.object(sys, "argv", ["colab.py", "--data", "features", SCRIPT]),
            patch.object(
                subprocess, "check_output", side_effect=["abc123", b"archive", 'raw="demo"']
            ),
            patch.object(subprocess, "run") as run,
            patch.object(sys, "stderr", io.StringIO()),
            self.assertRaises(SystemExit),
        ):
            colab.main()
        self.assertEqual([c.args[0][0] for c in run.call_args_list], ["git"])

    def test_bootstrap(self):
        downloaded = []

        def run(argv, *, check, env=None):
            if "scripts/download_data.py" in argv:
                self.assertEqual(env["KAGGLE_API_TOKEN"], "dummy-kaggle")
                self.assertNotIn("dummy-kaggle", str(argv))
                self.assertNotIn("dummy-secret", env.values())
                self.assertTrue(check)
                downloaded.append(argv[-1])
            elif env is not None:
                self.assertEqual(downloaded, ["raw"])
                self.assertNotIn("KAGGLE_API_TOKEN", env)
                self.assertEqual(argv, [".venv/bin/python", "-u", "--", SCRIPT, *ARGS])
                self.assertEqual(env["HAC_EXPERIMENT"], "test")
                self.assertEqual(env["HAC_COMMIT"], "abc123")
                self.assertEqual(env["CF_ACCESS_CLIENT_SECRET"], "dummy-secret")
                self.assertEqual(Path(env["RCLONE_CONFIG"]).read_text(), CREDENTIALS["rclone"])
            return subprocess.CompletedProcess(argv, 23)

        with (
            patch.object(sys, "argv", ["colab_run.py", SCRIPT, *ARGS]),
            patch.object(
                sys,
                "stdin",
                io.StringIO(
                    json.dumps(
                        METADATA | CREDENTIALS | {"data": "raw", "kaggle_token": "dummy-kaggle"}
                    )
                ),
            ),
            patch.object(os, "chdir"),
            patch.object(colab_run, "install_rclone") as install,
            patch.object(subprocess, "run", side_effect=run),
        ):
            self.assertEqual(colab_run.main(), 23)
            self.assertFalse(install.call_args.args[0].exists())
