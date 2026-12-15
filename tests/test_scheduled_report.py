import shlex
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import scheduled_report


class ScheduledReportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "settings.toml"
        self.enterContext(patch.object(scheduled_report, "SETTINGS", self.path))
        self.execute = self.enterContext(patch.object(scheduled_report.os, "execv"))
        self.enterContext(patch("builtins.print"))

    def configure(self, enabled="true", foreign="true"):
        self.path.write_text(
            f"enabled = {enabled}\n[reports]\ninstitutional_flows = true\n"
            f"foreign_rankings = {foreign}\nmargin_balances = true\n",
            encoding="utf-8",
        )

    def run_schedule(self):
        crontab = Path(__file__).resolve().parents[1] / "deploy/cron/crontab"
        for line in crontab.read_text().splitlines():
            command = shlex.split(line)[5:]
            self.assertEqual(command[:3], ["python", "-m", "scripts.scheduled_report"])
            with patch("sys.argv", command[2:]):
                scheduled_report.main()
        return [call.args[1][2:] for call in self.execute.call_args_list]

    def test_global_off_skips_every_report(self):
        self.configure(enabled="false")
        self.assertEqual(self.run_schedule(), [])

    def test_only_disabled_report_is_skipped(self):
        self.configure(foreign="false")
        self.assertEqual(self.run_schedule(), [
            ["scripts.tw_institutional_flows"],
            ["scripts.tw_margin_balances", "--attempts", "9", "--retry-interval", "900"],
        ])

    def test_all_enabled(self):
        self.configure()
        self.assertEqual([args[0] for args in self.run_schedule()], [
            "scripts.tw_institutional_flows", "scripts.tw_foreign_rankings", "scripts.tw_margin_balances",
        ])

    def test_missing_or_invalid_settings_never_launch_jobs(self):
        for value in (None, '"false"', "0", "invalid"):
            if value is not None:
                self.configure(foreign=value)
            with self.subTest(value=value), self.assertRaises(SystemExit):
                self.run_schedule()
        self.execute.assert_not_called()
