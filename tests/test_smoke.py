import contextlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from examples import smoke


class SmokeTest(unittest.TestCase):
    def test_save_marker_requires_success(self):
        config = Path("configs/smoke.toml").resolve()
        hac = MagicMock()
        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.chdir(tmp),
            patch.dict(os.environ, HAC_EXPERIMENT="demo", SLURM_JOB_ID="123"),
            patch.dict(sys.modules, hac_core=hac, mlflow=MagicMock()),
            patch.object(sys, "argv", ["smoke.py", "--config", str(config), "--track"]),
            patch("builtins.print"),
        ):
            marker = Path("outputs/.saved")
            hac.save_artifact.side_effect = OSError("upload failed")
            with self.assertRaises(OSError):
                smoke.main()
            self.assertFalse(marker.exists())
            self.assertTrue(hac.save_artifact.call_args.args[0].is_file())

            hac.save_artifact.side_effect = None
            smoke.main()
            self.assertEqual(hac.start_run.call_args.args[0], "demo")
            self.assertFalse(marker.exists())
            self.assertEqual(len(list(Path("outputs").glob("*/predictions.csv"))), 2)
            Path("outputs").rename("previous")
            smoke.main()
            self.assertTrue(marker.is_file())
