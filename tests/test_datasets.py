import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import kagglehub

from competition.datasets import CONFIG, select_data, short_token
from scripts import download_data


class DataTest(unittest.TestCase):
    def test_short_token(self):
        with patch.object(subprocess, "run") as issue:
            issue.return_value = subprocess.CompletedProcess([], 0, "temporary-token\n")
            self.assertEqual(short_token(), "temporary-token")
            self.assertEqual(
                issue.call_args.args[0],
                ["kaggle", "auth", "print-access-token", "--expiration", "6h"],
            )
            self.assertTrue(issue.call_args.kwargs["capture_output"])
            issue.return_value = subprocess.CompletedProcess([], 1, "private-error")
            with self.assertRaises(SystemExit) as fail:
                short_token()
            self.assertNotIn("private-error", str(fail.exception))

    def test_config(self):
        for config in (
            '"../out"="a/b/versions/1"',
            '"features/a"="a/b"',
            'raw = "../abc"',
            "",
        ):
            with self.assertRaises(ValueError):
                select_data(config, "all")
        with self.assertRaises(ValueError):
            select_data('raw="demo"', "raw,features")

    def test_download(self):
        def fake(source, *, output_dir):
            path = Path(output_dir)
            path.mkdir()
            (path / "input").write_text(source)
            if source == "demo":
                raise OSError("interrupted")

        with (
            tempfile.TemporaryDirectory() as tmp,
            chdir(tmp),
            patch.dict(os.environ, KAGGLE_API_TOKEN="dummy"),
            patch.object(sys, "argv", ["download_data.py", "--only", "features"]),
            patch.object(kagglehub, "dataset_download", side_effect=fake) as dataset,
            patch.object(kagglehub, "competition_download", side_effect=fake),
        ):
            Path(CONFIG).parent.mkdir()
            Path(CONFIG).write_text('raw="demo"\n"features/a"="team/a/versions/2"')
            download_data.main()
            download_data.main()
            dataset.assert_called_once()
            self.assertEqual(Path("data/features/a/input").read_text(), "team/a/versions/2")
            Path(CONFIG).write_text('raw="demo"\n"features/a"="team/a/versions/3"')
            with self.assertRaises(SystemExit):
                download_data.main()
            sys.argv[-1] = "raw"
            with self.assertRaises(OSError):
                download_data.main()
            self.assertFalse(Path("data/raw").exists())
