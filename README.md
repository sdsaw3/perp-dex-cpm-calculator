# Perp DEX CPM & TCO Calculator

A zero-dependency Python 3 CLI and library for measuring the **true all-in Cost per $1M Volume (CPM)** of perpetual DEX market-making bots, delta-neutral strategies, and points-farming setups.

Most bot comparison articles only look at monthly SaaS prices (`$0/mo` vs `$49/mo` vs `$149/mo`). In practice, your real cost per `$1M` of executed volume combines five components:

```
Total CPM ($/1M) = Net Exchange Fees + Builder Fee + Adverse Selection / Spread + Fixed Subscription & VPS Drag
```

## Why This Exists

- At `$500K/mo` volume, a `$149/mo` flat subscription adds **`$298 per $1M`** before a single fill occurs.
- At high maker ratios (`85–95%`) on 0-bps maker CLOB venues (QFEX, PopDEX, Imperial, Ondo Perps, Hyperliquid HIP-3, Lighter/RISEx), execution discipline and subscription drag dominate total cost.
- For points/airdrop campaigns, knowing your exact **break-even `$/point`** stops you from overpaying for volume.

## Quick Start (Zero Dependencies)

Requires Python 3.9+. No third-party packages required.

```bash
git clone https://github.com/sdsaw3/perp-dex-cpm-calculator.git
cd perp-dex-cpm-calculator

# List built-in Perp DEX presets
python3 -m perp_dex_cpm.cli --list-venues

# Compare bot cost models on QFEX across $500k, $2M, and $10M monthly volume
python3 -m perp_dex_cpm.cli --venue qfex --compare-bots --volumes 500000,2000000,10000000

# Compare cross-venue delta-neutral: Vesper AXIS ($50 min, 0% perf/exit) vs Pooled Vaults vs $4,000 Quant Accounts
python3 -m perp_dex_cpm.cli --compare-cross-venue --deposit 1000 --volume 2000000

# Calculate custom CPM and points break-even
python3 -m perp_dex_cpm.cli \
  --venue popdex \
  --bot vesper \
  --volume 3000000 \
  --maker-share 0.90 \
  --points-per-1m 1000
```

## Built-In Venue Presets

| Slug | Venue | Default Maker / Taker | Notes |
| --- | --- | --- | --- |
| `vesper-axis` | Vesper AXIS (Hyperliquid HIP-3 / Entropy x Lighter RH) | `0.00 / 0.864 bps` (0% Lighter RH Standard) | Cross-venue spread capture from $50, target ~$0/M |
| `qfex` | QFEX (24/7 Equities & Indices CLOB) | `0.00 / 2.00 bps` (30% rebate option) | US500, US100, XAU, SNDK, NVDA |
| `popdex` | PopDEX (On-Chain Perps) | `0.00 / 2.50 bps` | 4-market parallel maker execution |
| `imperial` | Imperial (Solana Perps) | `0.00 / 3.00 bps` | Solana stock & commodity perps |
| `lighter-risex` | RISEx x Lighter RH (Delta-Neutral) | `0.00 / 1.50 bps` | Cross-venue maker entry + IOC hedge |
| `ondo` | Ondo Perps (Lumen Liquidity) | `0.00 / 2.50 bps` | Resting liquidity reward pools |
| `hyperliquid-hip3` | Hyperliquid HIP-3 / Entropy | `0.00 / 3.50 bps` | Pre-IPO & equity perps |
| `txflow` | TxFlow Perps | `0.00 / 2.50 bps` | Maker & delta-neutral execution |
| `arcus` | Arcus Perps | `0.00 / 2.50 bps` | Perp DEX quoting & hedging |

All fees, maker ratios, adverse selection estimates, rebates, and infrastructure costs can be overridden via CLI flags or Python API (`calculate_cpm()`).

## Example Output (`--venue qfex --compare-bots --volumes 500000`)

```text
Bot                          | Monthly Vol | Exch $/M | Builder $/M | Slip $/M | Fixed $/M | Total CPM | Monthly $
-----------------------------+-------------+----------+-------------+----------+-----------+-----------+----------
Vesper by SypherScore        |    $500,000 |   $11.20 |       $0.00 |   $35.00 |     $0.00 |    $46.20 |    $23.10
Hummingbot (Self-Hosted VPS) |    $500,000 |   $11.20 |       $0.00 |   $35.00 |    $40.00 |    $86.20 |    $43.10
SaaS Bot ($49/mo Tier)       |    $500,000 |   $11.20 |       $0.00 |   $35.00 |    $98.00 |   $144.20 |    $72.10
SaaS Bot ($149/mo Pro Tier)  |    $500,000 |   $11.20 |       $0.00 |   $35.00 |   $298.00 |   $344.20 |   $172.10
```

## Python Library Usage

```python
from perp_dex_cpm import calculate_cpm

res = calculate_cpm(
    monthly_volume_usd=2_000_000,
    maker_fee_bps=0.0,
    taker_fee_bps=2.0,
    maker_share=0.92,
    builder_fee_bps=0.5,
    adverse_selection_bps=0.35,
    rebate_pct=0.30,
    points_per_1m_usd=1000.0,
)
print(res.to_dict())
```

## Tests

```bash
python3 -W error -m unittest discover -s tests -v
```

## Live Funding & Execution Benchmarks

- Vesper AXIS interactive guide (44s film & deposit dial): [Vesper AXIS Guide](https://sypherscore.com/vesper/guide/axis) · [Vesper AXIS vs Atoma](https://sypherscore.com/atoma-alternative)
- Engineering walkthrough on Dev.to: [Engineering Zero-Cost Cross-Venue Delta-Neutral Trading (Hyperliquid x Lighter)](https://dev.to/vesper_mm/engineering-zero-cost-cross-venue-delta-neutral-trading-hyperliquid-x-lighter-vesper-axis-vs-5gb1)
- Full methodology & live Perp DEX bot TCO comparison: [Cheapest Perp DEX Trading Bots & CPM Guide](https://sypherscore.com/cheapest-perp-dex-trading-bot)
- Non-custodial automated market-making & delta-neutral bots: [Vesper by SypherScore](https://sypherscore.com/vesper)
- Live cross-venue funding rate screener & backtester: [SypherScore](https://sypherscore.com)

## License

MIT
