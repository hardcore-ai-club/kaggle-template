import contextlib
import runpy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class SmokeTest(unittest.TestCase):
    def test_tracked_experiment(self):
        source = Path("experiments/261218_smoke").resolve()
        hac = MagicMock()
        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.chdir(tmp),
            patch.dict(sys.modules, hac_core=hac, mlflow=MagicMock()),
            patch.object(sys, "argv", ["run.py", "--track"]),
            patch("builtins.print"),
        ):
            copied = shutil.copytree(source, Path("261219_baseline"))
            main = runpy.run_path(str(copied / "run.py"))["main"]
            marker = Path("outputs/.saved")
            with (
                patch("random.Random", side_effect=ValueError("training failed")),
                self.assertRaisesRegex(ValueError, "training failed"),
            ):
                main()
            self.assertIs(
                hac.start_run.return_value.__exit__.call_args.args[0], ValueError
            )
            hac.save_artifact.assert_not_called()
            self.assertFalse(marker.exists())

            hac.save_artifact.side_effect = OSError("upload failed")
            with self.assertRaises(OSError):
                main()
            self.assertFalse(marker.exists())
            self.assertTrue(hac.save_artifact.call_args.args[0].is_file())

            failed = hac.save_artifact.call_args.args[0]
            hac.save_artifact.side_effect = None
            main()
            self.assertEqual(hac.start_run.call_args.kwargs, {"run_name": "261219_baseline"})
            self.assertFalse(marker.exists())
            predictions = list(Path("outputs").glob("*/predictions.csv"))
            self.assertEqual(len(predictions), 2)
            saved = hac.save_artifact.call_args.args[0]
            self.assertEqual({failed, saved}, {p.resolve() for p in predictions})
