import json
import unittest
from io import StringIO
from unittest.mock import patch

from perp_dex_cpm import (
    DEFAULT_VENUES,
    bps_to_cpm,
    calculate_cpm,
    compare_bots_on_venue,
    compare_cross_venue_models,
)
from perp_dex_cpm.cli import main


class TestPerpDexCpm(unittest.TestCase):
    def test_bps_to_cpm(self):
        self.assertEqual(bps_to_cpm(1.0), 100.0)
        self.assertEqual(bps_to_cpm(0.5), 50.0)

    def test_calculate_cpm_with_rebate_and_points(self):
        # 90% maker at 0bp, 10% taker at 2bp => 0.2bp gross = $20/M; 30% rebate => $14/M net
        # + 0.5bp builder ($50/M) + 0.35bp adverse ($35/M) + $0 fixed = $99/M
        res = calculate_cpm(
            monthly_volume_usd=2_000_000,
            maker_fee_bps=0.0,
            taker_fee_bps=2.0,
            maker_share=0.90,
            builder_fee_bps=0.5,
            adverse_selection_bps=0.35,
            rebate_pct=0.30,
            monthly_subscription_usd=0.0,
            points_per_1m_usd=1000.0,
        )
        self.assertAlmostEqual(res.rebate_savings_cpm_usd, 6.0)
        self.assertAlmostEqual(res.exchange_fee_cpm_usd, 14.0)
        self.assertAlmostEqual(res.builder_fee_cpm_usd, 50.0)
        self.assertAlmostEqual(res.adverse_selection_cpm_usd, 35.0)
        self.assertAlmostEqual(res.total_cpm_usd, 99.0)
        self.assertAlmostEqual(res.monthly_total_cost_usd, 198.0)
        self.assertAlmostEqual(res.breakeven_usd_per_point, 0.099)

    def test_subscription_drag_at_low_volume(self):
        # $149/mo on $500k monthly volume adds $298/M fixed cost
        res = calculate_cpm(
            monthly_volume_usd=500_000,
            maker_fee_bps=0.0,
            taker_fee_bps=2.0,
            maker_share=0.90,
            adverse_selection_bps=0.35,
            monthly_subscription_usd=149.0,
        )
        self.assertAlmostEqual(res.fixed_cost_cpm_usd, 298.0)
        self.assertAlmostEqual(res.total_cpm_usd, 353.0)

    def test_negative_maker_fee_does_not_get_rebate_clamped(self):
        res = calculate_cpm(
            monthly_volume_usd=1_000_000,
            maker_fee_bps=-0.2,
            taker_fee_bps=2.0,
            maker_share=0.95,
            adverse_selection_bps=0.3,
            rebate_pct=0.30,
        )
        self.assertEqual(res.rebate_savings_cpm_usd, 0.0)
        self.assertAlmostEqual(res.exchange_fee_cpm_usd, -9.0)

    def test_compare_bots_and_cli_json(self):
        rows = compare_bots_on_venue("qfex", [500_000, 5_000_000])
        self.assertEqual(len(rows), 8)
        self.assertIn("popdex", DEFAULT_VENUES)
        self.assertIn("imperial", DEFAULT_VENUES)

        buf = StringIO()
        with patch("sys.stdout", buf):
            rc = main(["--venue", "qfex", "--compare-bots", "--volume", "1000000", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed), 4)
        self.assertEqual(parsed[0]["bot"], "Vesper by SypherScore")

    def test_compare_cross_venue_axis_vs_vaults(self):
        self.assertIn("vesper-axis", DEFAULT_VENUES)
        rows = compare_cross_venue_models(deposit_usd=1000.0, monthly_volume_usd=2_000_000.0)
        self.assertEqual(len(rows), 3)
        axis, vault, quant = rows
        self.assertTrue(axis.eligible)
        self.assertTrue(vault.eligible)
        self.assertFalse(quant.eligible)  # $4,000 minimum not met
        self.assertEqual(axis.points_lost_usd, 0.0)
        self.assertAlmostEqual(vault.points_lost_usd, 50.0)
        self.assertGreater(axis.net_with_points_usd, vault.net_with_points_usd)

        buf = StringIO()
        with patch("sys.stdout", buf):
            rc = main(["--compare-cross-venue", "--deposit", "5000", "--volume", "5000000", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed), 3)
        self.assertTrue(all(item["eligible"] for item in parsed))
        # At $5,000 deposit, Vesper AXIS (0.2bp) beats Quant (0.7bp) on fees
        self.assertLess(parsed[0]["fees_usd"], parsed[2]["fees_usd"])

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            calculate_cpm(0, 0, 2)
        with self.assertRaises(ValueError):
            calculate_cpm(1_000_000, 0, 2, maker_share=1.5)

    def test_live_metrics_cli_mocked(self):
        sample = {
            "updated_utc": "2026-12-18T15:54:22Z",
            "verified_daily_feeds_summary": {
                "combined_volume_usd": 753155446.22,
                "venues": {
                    "qfex": {"days_tracked": 78, "total_volume_usd": 597570000.0, "last_7d_volume_usd": 133386649.0}
                },
            },
            "venues": [{"id": "qfex", "rolling_7d_cpm_usd_per_1m": {"US500": 36, "US100": 62}}],
        }
        buf = StringIO()
        with patch("perp_dex_cpm.cli.fetch_live_metrics", return_value=sample), patch("sys.stdout", buf):
            rc = main(["--live-metrics"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("753,155,446.22", out)
        self.assertIn("US500=$36/M", out)


if __name__ == "__main__":
    unittest.main()
