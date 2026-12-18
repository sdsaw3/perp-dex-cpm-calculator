"""Zero-dependency Perp DEX Cost per $1M Volume (CPM) and TCO calculator."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from typing import Any, Dict, List, Optional
import urllib.request

LIVE_METRICS_URL = "https://sypherscore.com/static/data/vesper-live-metrics.json"


@dataclass(frozen=True)
class VenueProfile:
    name: str
    slug: str
    maker_fee_bps: float
    taker_fee_bps: float
    default_maker_share: float = 0.85
    default_adverse_selection_bps: float = 0.35
    rebate_pct: float = 0.0
    notes: str = ""


@dataclass(frozen=True)
class BotCostModel:
    name: str
    monthly_subscription_usd: float
    infra_monthly_usd: float = 0.0
    builder_fee_bps: float = 0.0
    non_custodial: bool = True
    notes: str = ""


@dataclass(frozen=True)
class CpmResult:
    venue: str
    bot: str
    monthly_volume_usd: float
    maker_share: float
    exchange_fee_cpm_usd: float
    builder_fee_cpm_usd: float
    adverse_selection_cpm_usd: float
    rebate_savings_cpm_usd: float
    fixed_cost_cpm_usd: float
    total_cpm_usd: float
    monthly_total_cost_usd: float
    breakeven_usd_per_point: Optional[float] = None

    def to_dict(self) -> Dict:
        return asdict(self)


DEFAULT_VENUES: Dict[str, VenueProfile] = {
    "vesper-axis": VenueProfile(
        name="Vesper AXIS (Entropy / Hyperliquid HIP-3 x Lighter RH)",
        slug="vesper-axis",
        maker_fee_bps=0.0,
        taker_fee_bps=0.864,
        default_maker_share=0.50,
        default_adverse_selection_bps=-0.50,
        rebate_pct=0.0,
        notes="18 active stock, index, and metal pairs from $50; 0% Lighter RH standard taker + 0.2bp HL builder fee; Pass #35 Profit Floor >= 4.70 bp.",
    ),
    "qfex": VenueProfile(
        name="QFEX (24/7 Equities & Indices CLOB)",
        slug="qfex",
        maker_fee_bps=0.0,
        taker_fee_bps=2.0,
        default_maker_share=0.92,
        default_adverse_selection_bps=0.35,
        rebate_pct=0.30,
        notes="Official sypherscore.com whitelist; $597M+ cumulative ($133.4M 7d rolling, $36/M US500, $62/M US100); 30% referral rebate + weekly Reward Pool.",
    ),
    "popdex": VenueProfile(
        name="PopDEX (Trading Cup & 4-Market Maker)",
        slug="popdex",
        maker_fee_bps=0.0,
        taker_fee_bps=2.5,
        default_maker_share=0.88,
        default_adverse_selection_bps=0.45,
        rebate_pct=0.20,
        notes="Official PopDEX Trading Cup Partner ($124K Cup + $100K+/wk MegaPop, Dec 14 2026 to Jan 11 2027); code SYPHER gives 20% fee discount.",
    ),
    "imperial": VenueProfile(
        name="Imperial (Solana Hedged Pairs & Legatus)",
        slug="imperial",
        maker_fee_bps=1.0,
        taker_fee_bps=1.0,
        default_maker_share=0.90,
        default_adverse_selection_bps=0.25,
        rebate_pct=0.0,
        notes="Flat 1 bps (0.01%) Solana venue fee; single-account correlated hedged pairs (US500+SPY, XAU+PAXG, US100+QQQ) plus Legatus daily held-volume boost.",
    ),
    "lighter-risex": VenueProfile(
        name="RISEx x Lighter RH (Delta-Neutral)",
        slug="lighter-risex",
        maker_fee_bps=0.0,
        taker_fee_bps=1.5,
        default_maker_share=0.50,
        default_adverse_selection_bps=0.90,
        rebate_pct=0.0,
        notes="Cross-venue delta-neutral leg across 29 crypto, stock, index, and metal perps: maker entry + IOC hedge.",
    ),
    "ondo": VenueProfile(
        name="Ondo Perps (LUMEN Volume + Liquidity)",
        slug="ondo",
        maker_fee_bps=0.0,
        taker_fee_bps=2.5,
        default_maker_share=0.95,
        default_adverse_selection_bps=0.30,
        rebate_pct=0.0,
        notes="Up to 3 markets per session from 20 Ondo reward markets (Volume lane + resting Liquidity lanes).",
    ),
    "hyperliquid-hip3": VenueProfile(
        name="Hyperliquid HIP-3 / Entropy (ATMOS)",
        slug="hyperliquid-hip3",
        maker_fee_bps=0.0,
        taker_fee_bps=3.5,
        default_maker_share=0.85,
        default_adverse_selection_bps=0.45,
        rebate_pct=0.0,
        notes="Pre-IPO and equity perps on Hyperliquid HIP-3 order books (ANTH, SNDK in ATMOS).",
    ),
    "txflow": VenueProfile(
        name="TxFlow Perps (Maker v3.1 & Paired DN)",
        slug="txflow",
        maker_fee_bps=0.0,
        taker_fee_bps=2.5,
        default_maker_share=0.85,
        default_adverse_selection_bps=0.40,
        rebate_pct=0.0,
        notes="Multi-market Maker v3.1 (up to 3 markets with micro-dust exit bypass) or TxFlow x Arcus delta-neutral.",
    ),
    "arcus": VenueProfile(
        name="Arcus Perps (Cypher & Paired DN)",
        slug="arcus",
        maker_fee_bps=0.0,
        taker_fee_bps=2.5,
        default_maker_share=0.85,
        default_adverse_selection_bps=0.40,
        rebate_pct=0.0,
        notes="Single-venue Cypher maker or cross-venue Arcus x Lighter RH and Arcus x RISEx delta-neutral hedging.",
    ),
}


DEFAULT_BOTS: Dict[str, BotCostModel] = {
    "vesper": BotCostModel(
        name="Vesper by SypherScore",
        monthly_subscription_usd=0.0,
        infra_monthly_usd=0.0,
        builder_fee_bps=0.0,
        non_custodial=True,
        notes="$0/mo subscription; non-custodial trade-only keys; override --builder-fee-bps for builder-code venues.",
    ),
    "hummingbot-selfhosted": BotCostModel(
        name="Hummingbot (Self-Hosted VPS)",
        monthly_subscription_usd=0.0,
        infra_monthly_usd=20.0,
        builder_fee_bps=0.0,
        non_custodial=True,
        notes="Open-source framework; requires own VPS, custom venue connectors, and monitoring.",
    ),
    "saas-49": BotCostModel(
        name="SaaS Bot ($49/mo Tier)",
        monthly_subscription_usd=49.0,
        infra_monthly_usd=0.0,
        builder_fee_bps=0.0,
        non_custodial=True,
        notes="Typical entry subscription bot tier (e.g. $49/mo flat fee).",
    ),
    "saas-149": BotCostModel(
        name="SaaS Bot ($149/mo Pro Tier)",
        monthly_subscription_usd=149.0,
        infra_monthly_usd=0.0,
        builder_fee_bps=0.0,
        non_custodial=True,
        notes="Typical pro subscription bot tier (e.g. $149/mo flat fee).",
    ),
}


def bps_to_cpm(bps: float) -> float:
    """Convert basis points (1 bp = 0.01% = $100 per $1M notional) to USD per $1M."""
    return bps * 100.0


def calculate_cpm(
    monthly_volume_usd: float,
    maker_fee_bps: float,
    taker_fee_bps: float,
    maker_share: float = 0.85,
    builder_fee_bps: float = 0.0,
    adverse_selection_bps: float = 0.35,
    rebate_pct: float = 0.0,
    monthly_subscription_usd: float = 0.0,
    infra_monthly_usd: float = 0.0,
    points_per_1m_usd: Optional[float] = None,
    venue_name: str = "Custom Venue",
    bot_name: str = "Custom Bot",
) -> CpmResult:
    """Compute true all-in Cost per $1M Volume (CPM) and monthly TCO."""
    if monthly_volume_usd <= 0:
        raise ValueError("monthly_volume_usd must be positive")
    if not 0.0 <= maker_share <= 1.0:
        raise ValueError("maker_share must be between 0.0 and 1.0")
    if not 0.0 <= rebate_pct <= 1.0:
        raise ValueError("rebate_pct must be between 0.0 and 1.0")
    if points_per_1m_usd is not None and points_per_1m_usd <= 0:
        raise ValueError("points_per_1m_usd must be positive when provided")

    taker_share = 1.0 - maker_share
    blended_exchange_bps = maker_share * maker_fee_bps + taker_share * taker_fee_bps

    gross_exchange_cpm = bps_to_cpm(blended_exchange_bps)
    # Rebates apply only to positive paid exchange fees, never inverting negative maker rebates.
    rebate_savings_cpm = max(0.0, gross_exchange_cpm) * rebate_pct
    net_exchange_cpm = gross_exchange_cpm - rebate_savings_cpm

    builder_cpm = bps_to_cpm(builder_fee_bps)
    adverse_cpm = bps_to_cpm(adverse_selection_bps)

    fixed_monthly = monthly_subscription_usd + infra_monthly_usd
    fixed_cpm = fixed_monthly / (monthly_volume_usd / 1_000_000.0)

    total_cpm = net_exchange_cpm + builder_cpm + adverse_cpm + fixed_cpm
    monthly_total_cost = total_cpm * (monthly_volume_usd / 1_000_000.0)

    breakeven_pt = None
    if points_per_1m_usd is not None:
        breakeven_pt = total_cpm / points_per_1m_usd

    return CpmResult(
        venue=venue_name,
        bot=bot_name,
        monthly_volume_usd=round(monthly_volume_usd, 2),
        maker_share=round(maker_share, 4),
        exchange_fee_cpm_usd=round(net_exchange_cpm, 2),
        builder_fee_cpm_usd=round(builder_cpm, 2),
        adverse_selection_cpm_usd=round(adverse_cpm, 2),
        rebate_savings_cpm_usd=round(rebate_savings_cpm, 2),
        fixed_cost_cpm_usd=round(fixed_cpm, 2),
        total_cpm_usd=round(total_cpm, 2),
        monthly_total_cost_usd=round(monthly_total_cost, 2),
        breakeven_usd_per_point=round(breakeven_pt, 6) if breakeven_pt is not None else None,
    )


def compare_bots_on_venue(
    venue_slug: str,
    monthly_volumes_usd: List[float],
    points_per_1m_usd: Optional[float] = None,
) -> List[CpmResult]:
    """Compare all built-in bot cost models on a venue across monthly volumes."""
    if venue_slug not in DEFAULT_VENUES:
        raise KeyError(f"Unknown venue '{venue_slug}'. Available: {', '.join(sorted(DEFAULT_VENUES))}")
    venue = DEFAULT_VENUES[venue_slug]
    rows: List[CpmResult] = []
    for vol in monthly_volumes_usd:
        for bot in DEFAULT_BOTS.values():
            rows.append(
                calculate_cpm(
                    monthly_volume_usd=vol,
                    maker_fee_bps=venue.maker_fee_bps,
                    taker_fee_bps=venue.taker_fee_bps,
                    maker_share=venue.default_maker_share,
                    builder_fee_bps=bot.builder_fee_bps,
                    adverse_selection_bps=venue.default_adverse_selection_bps,
                    rebate_pct=venue.rebate_pct,
                    monthly_subscription_usd=bot.monthly_subscription_usd,
                    infra_monthly_usd=bot.infra_monthly_usd,
                    points_per_1m_usd=points_per_1m_usd,
                    venue_name=venue.name,
                    bot_name=bot.name,
                )
            )
    return rows


@dataclass(frozen=True)
class CrossVenueVaultModel:
    name: str
    min_deposit_usd: float
    hl_builder_bps: float
    lighter_taker_bps: float
    perf_fee_pct: float
    points_cut_pct: float
    withdrawal_fee_pct: float
    fixed_exchange_exit_usd: float = 0.0
    custody: str = "non-custodial"


@dataclass(frozen=True)
class CrossVenueComparisonRow:
    model: str
    custody: str
    eligible: bool
    reason: str
    deposit_usd: float
    monthly_volume_usd: float
    fees_usd: float
    perf_plus_exit_usd: float
    points_lost_usd: float
    net_trading_cpm_usd: Optional[float]
    net_with_points_usd: Optional[float]

    def to_dict(self) -> Dict:
        return asdict(self)


DEFAULT_CROSS_VENUE_MODELS: List[CrossVenueVaultModel] = [
    CrossVenueVaultModel(
        name="Vesper AXIS (Non-Custodial)",
        min_deposit_usd=50.0,
        hl_builder_bps=0.2,
        lighter_taker_bps=0.0,
        perf_fee_pct=0.0,
        points_cut_pct=0.0,
        withdrawal_fee_pct=0.0,
        fixed_exchange_exit_usd=1.0,
        custody="non-custodial",
    ),
    CrossVenueVaultModel(
        name="Pooled Vault (Atoma-style)",
        min_deposit_usd=100.0,
        hl_builder_bps=0.0,
        lighter_taker_bps=0.0,
        perf_fee_pct=20.0,
        points_cut_pct=20.0,
        withdrawal_fee_pct=0.5,
        fixed_exchange_exit_usd=0.0,
        custody="pooled-vault",
    ),
    CrossVenueVaultModel(
        name="Quant Account (Atoma-style)",
        min_deposit_usd=4000.0,
        hl_builder_bps=0.7,
        lighter_taker_bps=0.0,
        perf_fee_pct=0.0,
        points_cut_pct=0.0,
        withdrawal_fee_pct=0.0,
        fixed_exchange_exit_usd=1.0,
        custody="non-custodial",
    ),
]


def compare_cross_venue_models(
    deposit_usd: float,
    monthly_volume_usd: float,
    gross_spread_capture_bps: float = 1.2,
    hl_venue_fee_bps: float = 0.864,
    est_points_value_usd: float = 250.0,
    models: Optional[List[CrossVenueVaultModel]] = None,
) -> List[CrossVenueComparisonRow]:
    """Compare non-custodial cross-venue spread bots against pooled vaults and Quant accounts."""
    if deposit_usd <= 0:
        raise ValueError("deposit_usd must be positive")
    if monthly_volume_usd <= 0:
        raise ValueError("monthly_volume_usd must be positive")
    if est_points_value_usd < 0:
        raise ValueError("est_points_value_usd must be non-negative")

    use_models = models if models is not None else DEFAULT_CROSS_VENUE_MODELS
    out: List[CrossVenueComparisonRow] = []
    hl_notional = monthly_volume_usd * 0.5
    lt_notional = monthly_volume_usd * 0.5

    for m in use_models:
        if deposit_usd < m.min_deposit_usd:
            out.append(
                CrossVenueComparisonRow(
                    model=m.name,
                    custody=m.custody,
                    eligible=False,
                    reason=f"Requires >= ${m.min_deposit_usd:,.0f}",
                    deposit_usd=round(deposit_usd, 2),
                    monthly_volume_usd=round(monthly_volume_usd, 2),
                    fees_usd=0.0,
                    perf_plus_exit_usd=0.0,
                    points_lost_usd=0.0,
                    net_trading_cpm_usd=None,
                    net_with_points_usd=None,
                )
            )
            continue

        fees = (
            hl_notional * (hl_venue_fee_bps + m.hl_builder_bps) / 10_000.0
            + lt_notional * m.lighter_taker_bps / 10_000.0
        )
        gross_spread = (monthly_volume_usd * 0.5) * (gross_spread_capture_bps / 10_000.0)
        pre_perf = gross_spread - fees
        perf_fee = max(0.0, pre_perf) * (m.perf_fee_pct / 100.0)
        exit_fee = deposit_usd * (m.withdrawal_fee_pct / 100.0) + m.fixed_exchange_exit_usd
        points_lost = est_points_value_usd * (m.points_cut_pct / 100.0)

        net_pnl = pre_perf - perf_fee - exit_fee
        net_with_pts = net_pnl + (est_points_value_usd - points_lost)
        cpm = (-net_pnl / monthly_volume_usd) * 1_000_000.0

        out.append(
            CrossVenueComparisonRow(
                model=m.name,
                custody=m.custody,
                eligible=True,
                reason="OK",
                deposit_usd=round(deposit_usd, 2),
                monthly_volume_usd=round(monthly_volume_usd, 2),
                fees_usd=round(fees, 2),
                perf_plus_exit_usd=round(perf_fee + exit_fee, 2),
                points_lost_usd=round(points_lost, 2),
                net_trading_cpm_usd=round(cpm, 2),
                net_with_points_usd=round(net_with_pts, 2),
            )
        )
    return out


def fetch_live_metrics(
    url: str = LIVE_METRICS_URL,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """Fetch the public read-only Vesper multi-venue live metrics JSON feed."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "perp-dex-cpm-calculator/2.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object from live metrics endpoint")
    return data
