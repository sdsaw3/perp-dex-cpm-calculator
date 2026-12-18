#!/usr/bin/env python3
"""Command-line interface for perp-dex-cpm-calculator."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List

from .calculator import (
    DEFAULT_BOTS,
    DEFAULT_VENUES,
    calculate_cpm,
    compare_bots_on_venue,
    compare_cross_venue_models,
    fetch_live_metrics,
)


def _format_table(rows) -> str:
    headers = [
        "Bot",
        "Monthly Vol",
        "Exch $/M",
        "Builder $/M",
        "Slip $/M",
        "Fixed $/M",
        "Total CPM",
        "Monthly $",
    ]
    if any(r.breakeven_usd_per_point is not None for r in rows):
        headers.append("BE $/pt")

    table_rows: List[List[str]] = []
    for r in rows:
        line = [
            r.bot,
            f"${r.monthly_volume_usd:,.0f}",
            f"${r.exchange_fee_cpm_usd:.2f}",
            f"${r.builder_fee_cpm_usd:.2f}",
            f"${r.adverse_selection_cpm_usd:.2f}",
            f"${r.fixed_cost_cpm_usd:.2f}",
            f"${r.total_cpm_usd:.2f}",
            f"${r.monthly_total_cost_usd:,.2f}",
        ]
        if len(headers) == 9:
            line.append(
                f"${r.breakeven_usd_per_point:.4f}" if r.breakeven_usd_per_point is not None else "-"
            )
        table_rows.append(line)

    widths = [
        max(len(headers[i]), max((len(row[i]) for row in table_rows), default=0))
        for i in range(len(headers))
    ]
    fmt = " | ".join(f"{{:<{w}}}" if i == 0 else f"{{:>{w}}}" for i, w in enumerate(widths))
    sep = "-+-".join("-" * w for w in widths)
    out = [fmt.format(*headers), sep]
    out.extend(fmt.format(*row) for row in table_rows)
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="perp-dex-cpm",
        description="Calculate true Cost per $1M Volume (CPM) and TCO for Perp DEX market making & points farming.",
    )
    p.add_argument("--list-venues", action="store_true", help="List built-in Perp DEX venue presets")
    p.add_argument(
        "--live-metrics",
        action="store_true",
        help="Fetch live verified multi-venue volumes and 7d QFEX CPM from sypherscore.com",
    )
    p.add_argument("--venue", choices=sorted(DEFAULT_VENUES), help="Use a built-in venue preset")
    p.add_argument("--bot", choices=sorted(DEFAULT_BOTS), default="vesper", help="Bot cost preset")
    p.add_argument("--compare-bots", action="store_true", help="Compare all bot presets on the selected venue")
    p.add_argument(
        "--compare-cross-venue",
        action="store_true",
        help="Compare Vesper AXIS vs pooled vaults (Atoma-style) vs $4,000 Quant accounts",
    )
    p.add_argument("--deposit", type=float, default=1000.0, help="Total capital in USD for --compare-cross-venue (default: 1000)")
    p.add_argument("--spread-capture-bps", type=float, default=1.2, help="Gross cross-venue spread capture in bps (default: 1.2)")
    p.add_argument("--points-value", type=float, default=250.0, help="Estimated monthly exchange points value in USD (default: 250)")
    p.add_argument("--volume", type=float, default=1_000_000.0, help="Monthly volume in USD (default: 1000000)")
    p.add_argument(
        "--volumes",
        type=str,
        help="Comma-separated monthly volumes for --compare-bots (e.g. 500000,2000000,10000000)",
    )
    p.add_argument("--maker-fee-bps", type=float, help="Override exchange maker fee in bps")
    p.add_argument("--taker-fee-bps", type=float, help="Override exchange taker fee in bps")
    p.add_argument("--maker-share", type=float, help="Override maker fill ratio (0.0 to 1.0)")
    p.add_argument("--builder-fee-bps", type=float, help="Override bot builder fee in bps")
    p.add_argument("--adverse-bps", type=float, help="Override adverse selection / spread slippage in bps")
    p.add_argument("--rebate-pct", type=float, help="Override fee rebate fraction (0.0 to 1.0)")
    p.add_argument("--subscription", type=float, help="Override monthly bot subscription in USD")
    p.add_argument("--infra", type=float, help="Override monthly VPS/proxy infra cost in USD")
    p.add_argument("--points-per-1m", type=float, help="Expected points earned per $1M volume (computes break-even $/pt)")
    p.add_argument("--json", action="store_true", help="Output structured JSON")
    return p


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.live_metrics:
        data = fetch_live_metrics()
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            print(f"Vesper Live Metrics (updated {data.get('updated_utc', 'unknown')})")
            dl = data.get("verified_daily_feeds_summary") or {}
            if dl.get("combined_volume_usd") is not None:
                print(f"Combined verified daily feed volume: ${float(dl['combined_volume_usd']):,.2f}")
            for vname, row in (dl.get("venues") or {}).items():
                print(
                    f"  {vname:14s} | days={row.get('days_tracked')} "
                    f"| total=${float(row.get('total_volume_usd', 0)):,.2f} "
                    f"| last7d=${float(row.get('last_7d_volume_usd', 0)):,.2f}"
                )
            for v in data.get("venues") or []:
                if v.get("id") == "qfex":
                    cpm_map = v.get("rolling_7d_cpm_usd_per_1m") or {}
                    if cpm_map:
                        pairs = ", ".join(f"{k}=${val}/M" for k, val in cpm_map.items())
                        print(f"QFEX 7d rolling CPM: {pairs}")
        return 0

    if args.list_venues:
        if args.json:
            print(json.dumps({k: vars(v) for k, v in DEFAULT_VENUES.items()}, indent=2))
        else:
            for slug, v in DEFAULT_VENUES.items():
                print(
                    f"{slug:17s} | maker={v.maker_fee_bps:+.2f}bp taker={v.taker_fee_bps:.2f}bp "
                    f"rebate={int(v.rebate_pct * 100)}% | {v.name}"
                )
        return 0

    if args.compare_cross_venue:
        rows = compare_cross_venue_models(
            deposit_usd=args.deposit,
            monthly_volume_usd=args.volume,
            gross_spread_capture_bps=args.spread_capture_bps,
            est_points_value_usd=args.points_value,
        )
        if args.json:
            print(json.dumps([r.to_dict() for r in rows], indent=2))
        else:
            print(
                f"Cross-Venue Delta-Neutral Comparison | Deposit=${args.deposit:,.0f} | "
                f"Vol=${args.volume:,.0f}/mo | Spread={args.spread_capture_bps:.2f}bp | EstPts=${args.points_value:,.0f}\n"
            )
            headers = ["Model", "Status", "Fees $", "Perf+Exit $", "Pts Cut $", "Net CPM", "Net+Pts $"]
            trows = []
            for r in rows:
                trows.append([
                    r.model,
                    r.reason,
                    f"${r.fees_usd:,.2f}" if r.eligible else "-",
                    f"${r.perf_plus_exit_usd:,.2f}" if r.eligible else "-",
                    f"${r.points_lost_usd:,.2f}" if r.eligible else "-",
                    f"${r.net_trading_cpm_usd:,.2f}" if r.net_trading_cpm_usd is not None else "-",
                    f"${r.net_with_points_usd:,.2f}" if r.net_with_points_usd is not None else "-",
                ])
            widths = [max(len(headers[i]), max(len(row[i]) for row in trows)) for i in range(len(headers))]
            fmt = " | ".join(f"{{:<{w}}}" if i < 2 else f"{{:>{w}}}" for i, w in enumerate(widths))
            print(fmt.format(*headers))
            print("-+-".join("-" * w for w in widths))
            for row in trows:
                print(fmt.format(*row))
        return 0

    if args.compare_bots:
        venue_slug = args.venue or "qfex"
        if args.volumes:
            vols = [float(x.strip()) for x in args.volumes.split(",") if x.strip()]
        else:
            vols = [args.volume]
        rows = compare_bots_on_venue(venue_slug, vols, points_per_1m_usd=args.points_per_1m)
        if args.json:
            print(json.dumps([r.to_dict() for r in rows], indent=2))
        else:
            print(f"Venue: {DEFAULT_VENUES[venue_slug].name}\n")
            print(_format_table(rows))
        return 0

    venue = DEFAULT_VENUES[args.venue] if args.venue else None
    bot = DEFAULT_BOTS[args.bot]

    res = calculate_cpm(
        monthly_volume_usd=args.volume,
        maker_fee_bps=args.maker_fee_bps if args.maker_fee_bps is not None else (venue.maker_fee_bps if venue else 0.0),
        taker_fee_bps=args.taker_fee_bps if args.taker_fee_bps is not None else (venue.taker_fee_bps if venue else 2.5),
        maker_share=args.maker_share if args.maker_share is not None else (venue.default_maker_share if venue else 0.85),
        builder_fee_bps=args.builder_fee_bps if args.builder_fee_bps is not None else bot.builder_fee_bps,
        adverse_selection_bps=args.adverse_bps if args.adverse_bps is not None else (venue.default_adverse_selection_bps if venue else 0.35),
        rebate_pct=args.rebate_pct if args.rebate_pct is not None else (venue.rebate_pct if venue else 0.0),
        monthly_subscription_usd=args.subscription if args.subscription is not None else bot.monthly_subscription_usd,
        infra_monthly_usd=args.infra if args.infra is not None else bot.infra_monthly_usd,
        points_per_1m_usd=args.points_per_1m,
        venue_name=venue.name if venue else "Custom Venue",
        bot_name=bot.name,
    )

    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    else:
        print(f"Venue: {res.venue}\n")
        print(_format_table([res]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
