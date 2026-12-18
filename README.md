# Perp DEX CPM & TCO Calculator

A zero-dependency Python 3 CLI and library for measuring the **true all-in Cost per $1M Volume (CPM)** of perpetual DEX market-making bots, delta-neutral strategies, and points-farming setups.

Most bot comparison articles only look at monthly SaaS prices (`$0/mo` vs `$49/mo` vs `$149/mo`). In practice, your real cost per `$1M` of executed volume combines five components:

```
Total CPM ($/1M) = Net Exchange Fees + Builder Fee + Adverse Selection / Spread + Fixed Subscription & VPS Drag
```

## Why This Exists

- At `$500K/mo` volume, a `$149/mo` flat subscription adds **`$298 per $1M`** before a single fill occurs.
- At high maker ratios (`85-95%`) on low-fee CLOB venues (QFEX, PopDEX, Imperial, Ondo Perps, Hyperliquid HIP-3, Lighter/RISEx), execution discipline and subscription drag dominate total cost.
- For points/airdrop campaigns, knowing your exact **break-even `$/point`** stops you from overpaying for volume.

## Quick Start (Zero Dependencies)

Requires Python 3.9+. No third-party packages required.

```bash
git clone https://github.com/sdsaw3/perp-dex-cpm-calculator.git
cd perp-dex-cpm-calculator

# List built-in Perp DEX presets
python3 -m perp_dex_cpm.cli --list-venues

# Fetch daily auto-updated verified volumes ($753M+ combined) and 7d QFEX CPM
python3 -m perp_dex_cpm.cli --live-metrics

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
| `vesper-axis` | Vesper AXIS (Hyperliquid HIP-3 / Entropy x Lighter RH) | `0.00 / 0.864 bps` (0% Lighter RH Standard) | 18 active pairs from $50, Pass #35 Profit Floor >= 4.70 bp |
| `qfex` | QFEX (24/7 Equities & Indices CLOB) | `0.00 / 2.00 bps` (30% rebate option) | $597M+ cumulative ($133.4M 7d, $36/M US500, $62/M US100) |
| `popdex` | PopDEX (Trading Cup & 4-Market Maker) | `0.00 / 2.50 bps` (20% `SYPHER` rebate) | Official Trading Cup Partner ($124K Cup + $100K+/wk MegaPop) |
| `imperial` | Imperial (Solana Perps) | `1.00 / 1.00 bps` flat | Correlated hedged pairs (US500+SPY, XAU+PAXG) + Legatus boost |
| `lighter-risex` | RISEx x Lighter RH (Delta-Neutral) | `0.00 / 1.50 bps` | 29 markets, maker entry + IOC hedge |
| `ondo` | Ondo Perps (LUMEN Volume + Liquidity) | `0.00 / 2.50 bps` | Up to 3 of 20 Ondo reward markets per session |
| `hyperliquid-hip3` | Hyperliquid HIP-3 / Entropy (ATMOS) | `0.00 / 3.50 bps` | ANTH, SNDK and equity perps on HIP-3 |
| `txflow` | TxFlow Perps (Maker v3.1 & Paired DN) | `0.00 / 2.50 bps` | Up to 3 markets with micro-dust exit bypass |
| `arcus` | Arcus Perps (Cypher & Paired DN) | `0.00 / 2.50 bps` | Single-venue Cypher or paired delta-neutral |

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

## Live Funding, MCP Server & Execution Benchmarks

- Interactive multi-venue CPM calculator & bot TCO comparison: [Cheapest Perp DEX Trading Bots & CPM Guide](https://sypherscore.com/cheapest-perp-dex-trading-bot)
- Live QFEX $170.19M execution benchmark & interactive calculator: [QFEX Cost Benchmark](https://sypherscore.com/qfex-cost-benchmark)
- Daily auto-updated unified public metrics JSON: [vesper-live-metrics.json](https://sypherscore.com/static/data/vesper-live-metrics.json)
- Official zero-dependency MCP server (`com.sypherscore/vesper`): [MCP Hub](https://sypherscore.com/mcp) · [GitHub MCP Repo](https://github.com/sdsaw3/vesper-sypherscore-mcp)
- Public protocol volume on DefiLlama: [Vesper by SypherScore on DefiLlama](https://defillama.com/protocol/vesper-by-sypherscore)
- Vesper AXIS interactive guide (18 HL HIP-3 x Lighter RH pairs from $50): [Vesper AXIS Guide](https://sypherscore.com/vesper/guide/axis) · [Vesper AXIS vs Atoma](https://sypherscore.com/atoma-alternative)
- PopDEX Trading Cup Official Partner guide ($124K Cup + $100K+/wk MegaPop): [PopDEX Cup Guide](https://sypherscore.com/vesper/guide/popdex-cup)
- Non-custodial automated market-making & delta-neutral bots: [Vesper by SypherScore](https://sypherscore.com/vesper)
- Live 29-exchange funding rate screener & backtester: [SypherScore](https://sypherscore.com)

## License

MIT
