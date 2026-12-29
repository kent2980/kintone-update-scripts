import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import main
from common.config import Config
from jobs.sync_leader_968_to_936 import job
from tests.jobs.fixtures import rec

NAME = "sync-leader-968-to-936"


class CliTests(unittest.TestCase):
    @patch("main.load_config")
    def test_list_and_help(self, config):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main.main(["list"]), 0)
            self.assertIn(NAME, output.getvalue())
            for args in (["--help"], ["run", "--help"]):
                with self.assertRaises(SystemExit) as result:
                    main.main(args)
                self.assertEqual(result.exception.code, 0)
        config.assert_not_called()

    @patch("main.load_config")
    def test_invalid_arguments(self, config):
        for args in ([], ["--dry-run"], ["run"], ["run", "unknown", "--apply"],
                     ["run", NAME, "--app"], ["list", "--apply"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as result:
                    main.main(args)
                self.assertEqual(result.exception.code, 2)
        config.assert_not_called()

    @patch("main.load_config", side_effect=ValueError("設定不足"))
    def test_error(self, config):
        with redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main.main(["run", NAME]), 1)
        self.assertIn("設定不足", output.getvalue())
        config.assert_called_once_with(main.ENV_PATH, (968, 936))

    @patch.object(job, "update_records")
    @patch.object(job, "fetch_all_records")
    @patch("main.load_config")
    def test_dry_run(self, config, fetch, update):
        config.return_value = Config("example.cybozu.com", {968: "token1", 936: "token2"})
        fetch.side_effect = [[rec("A29", ["u"])], [rec("AT29", [])]]
        self.assertEqual(main.main(["run", NAME]), 0)
        update.assert_not_called()
        self.assertEqual([c.args[1:3] for c in fetch.call_args_list], [(968, "token1"), (936, "token2")])

    @patch.object(job, "update_records")
    @patch.object(job, "fetch_all_records")
    @patch("main.load_config")
    def test_live_update(self, config, fetch, update):
        config.return_value = Config("example.cybozu.com", {968: "token1", 936: "token2"})
        fetch.side_effect = [[rec("A29", ["u"])], [rec("AT29", [])]]
        update.return_value = 1
        self.assertEqual(main.main(["run", NAME, "--apply"]), 0)
        self.assertEqual(update.call_args.args[:3], ("example.cybozu.com", 936, "token2"))
        self.assertEqual(len(update.call_args.args[3]), 1)
