import datetime
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "lab" / "tools"))

import freeze_run  # noqa: E402
import labrun  # noqa: E402


def utc_ms(year, month, day):
    value = datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc)
    return int(value.timestamp() * 1000)


class LabRunConfigTests(unittest.TestCase):
    def test_supported_display_labels_map_to_plugin_tokens(self):
        cases = [
            ("D1", "d1"),
            ("Daily", "d1"),
            ("H4", "h4"),
            ("Hour4", "h4"),
            ("H1", "h1"),
            ("Hour", "h1"),
            ("M30", "m30"),
            ("Minute30", "m30"),
            ("M15", "m15"),
            ("Minute15", "m15"),
            ("M5", "m5"),
            ("Minute5", "m5"),
        ]
        for display_name, token in cases:
            with self.subTest(display_name=display_name):
                self.assertEqual(labrun.normalize_timeframe(display_name), token)

    def test_display_timeframe_is_written_as_runner_token(self):
        config = labrun.build_run_config(
            run_id="20261212T090000Z-ETHVolTrendH4",
            robot="ETHVolTrendH4",
            symbol="ETHUSD",
            timeframe="Hour4",
            start="2022-01-01",
            end="2024-12-31",
            balance=10000.0,
            spread=8.0,
            commission=30.0,
        )

        self.assertEqual(
            config,
            "id=20261212T090000Z-ETHVolTrendH4\n"
            "robot=ETHVolTrendH4\n"
            "symbol=ETHUSD\n"
            "timeframe=h4\n"
            "start=2022-01-01\n"
            "end=2024-12-31\n"
            "balance=10000.0\n"
            "spread=8.0\n"
            "commission=30.0\n",
        )

    def test_unmapped_timeframe_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported timeframe"):
            labrun.build_run_config(
                run_id="new-run",
                robot="ETHVolTrendH4",
                symbol="ETHUSD",
                timeframe="H2",
                start="2022-01-01",
                end="2024-12-31",
                balance=10000.0,
                spread=8.0,
                commission=30.0,
            )

    def test_already_consumed_run_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = root / "state.txt"
            state.write_text("20261212T090000Z-ETHVolTrendH4\n", encoding="utf-8")
            runs = root / "runs"
            runs.mkdir()

            with self.assertRaisesRegex(ValueError, "already consumed"):
                labrun.validate_run_id(
                    "20261212T090000Z-ETHVolTrendH4",
                    state_path=str(state),
                    runs_dir=str(runs),
                )


class FrozenSummaryTests(unittest.TestCase):
    def test_yearly_gross_includes_costs_and_empty_calendar_years(self):
        history = [
            {
                "closeTime": utc_ms(2022, 6, 30),
                "net": 100.0,
                "commissions": -2.0,
                "swaps": -3.0,
            },
            {
                "closeTime": utc_ms(2023, 6, 30),
                "net": 40.0,
                "commissions": -1.0,
                "swaps": 0.0,
            },
        ]

        yearly = freeze_run.yearly_pnl(history, 2022, 2024)

        self.assertEqual(yearly["2022"]["gross_before_costs"], 105.0)
        self.assertEqual(yearly["2023"]["gross_before_costs"], 41.0)
        self.assertEqual(yearly["2024"]["gross_before_costs"], 0.0)

    def test_summary_carries_first_position_margin_and_volume(self):
        result = freeze_run.execution_summary({
            "symbol_leverage": 3,
            "position_count": 2,
            "positions": [
                {
                    "side": "Buy",
                    "volume_units": 0.02,
                    "volume_lots": 0.02,
                    "margin_used_account_currency": 7.25,
                },
                {"volume_units": 0.03, "margin_used_account_currency": 8.0},
            ],
        })

        self.assertEqual(result["symbol_leverage"], 3)
        self.assertEqual(result["position_count"], 2)
        self.assertEqual(result["first_trade"]["volume_units"], 0.02)
        self.assertEqual(result["first_trade"]["volume_lots"], 0.02)
        self.assertEqual(result["first_trade"]["margin_used_account_currency"], 7.25)

    def test_year_cluster_bootstrap_reports_two_sided_975_lower_bound(self):
        lower_bound = freeze_run.year_cluster_bootstrap_lower(
            [-100.0, 0.0, 100.0], replicates=10000, seed=20261212
        )

        self.assertEqual(lower_bound, -300.0)


if __name__ == "__main__":
    unittest.main()
