"""
DollarVaults — Automated Stablecoin Yield & Risk collector (for GitHub Actions / Linux / macOS / Python).
Fetches public data from DefiLlama, filters to curated DeFi protocols,
scores risk A / B / C, and saves data/yields.json, data/yields.js, and data/history.json.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_PROJECTS = {
    "aave-v3": {"name": "Aave v3", "tier": "A", "url": "https://app.aave.com/", "desc": "Largest battle-tested decentralized lending protocol."},
    "aave-v4": {"name": "Aave v4", "tier": "B", "url": "https://app.aave.com/", "desc": "Newest Aave architecture; verify individual hub/spoke risk."},
    "compound-v3": {"name": "Compound v3", "tier": "A", "url": "https://app.compound.finance/", "desc": "Single-collateral lending markets with long security track record."},
    "sparklend": {"name": "SparkLend", "tier": "A", "url": "https://app.spark.fi/", "desc": "Sky (MakerDAO) ecosystem lending protocol."},
    "spark-savings": {"name": "Spark Savings", "tier": "A", "url": "https://app.spark.fi/", "desc": "Sky ecosystem savings vaults for USDS/USDC."},
    "sky-lending": {"name": "Sky Savings", "tier": "A", "url": "https://app.sky.money/", "desc": "Official Sky (MakerDAO) USDS/DAI savings rate."},
    "fluid-lending": {"name": "Fluid", "tier": "B", "url": "https://fluid.io/", "desc": "Capital-efficient lending protocol by Instadapp."},
    "kamino-lend": {"name": "Kamino", "tier": "B", "url": "https://app.kamino.finance/", "desc": "Leading Solana lending protocol with curated vaults."},
    "morpho-blue": {"name": "Morpho", "tier": "B", "url": "https://app.morpho.org/", "desc": "Isolated lending markets; risk depends on chosen vault curator."},
    "euler-v2": {"name": "Euler v2", "tier": "B", "url": "https://app.euler.finance/", "desc": "Modular lending vaults with customizable risk parameters."},
    "yearn-finance": {"name": "Yearn", "tier": "B", "url": "https://yearn.fi/", "desc": "Automated yield aggregator vaults across DeFi strategies."},
    "pendle-v2": {"name": "Pendle", "tier": "B", "url": "https://app.pendle.finance/", "desc": "Fixed-yield and yield-tokenization markets; check maturity date."},
    "maple": {"name": "Maple", "tier": "C", "url": "https://app.maple.finance/", "desc": "Institutional credit lending pools; carries borrower credit risk."},
    "ethena-usde": {"name": "Ethena", "tier": "C", "url": "https://app.ethena.fi/", "desc": "Synthetic dollar backed by delta-neutral hedging; funding-rate risk."},
}

ALLOWED_CHAINS = {"Ethereum", "Base", "Arbitrum", "Optimism", "Polygon", "Solana"}
ALLOWED_SYMBOLS = {"USDC", "USDT", "USDS", "DAI", "SUSDS", "SDAI", "USDC.E", "USDE", "SUSDE", "SYRUPUSDC", "SYRUPUSDT"}


def assess_risk(pool: dict, meta: dict) -> tuple[str, int, list[str]]:
    score = 100
    reasons: list[str] = []

    if meta["tier"] == "A":
        reasons.append("Established blue-chip protocol")
    elif meta["tier"] == "B":
        score -= 18
        reasons.append("Curated vault / newer architecture — verify specific market risk")
    else:
        score -= 32
        reasons.append("Higher structural risk (credit pool or synthetic/funding-rate strategy)")

    tvl = float(pool.get("tvlUsd") or 0)
    if tvl >= 100_000_000:
        reasons.append("Very deep liquidity (TVL >= $100M)")
    elif tvl >= 20_000_000:
        score -= 5
        reasons.append("Solid liquidity (TVL $20M–$100M)")
    else:
        score -= 16
        reasons.append("Moderate liquidity (TVL < $20M)")

    apy_total = float(pool.get("apy") or 0)
    apy_reward = float(pool.get("apyReward") or 0)
    if apy_total > 0 and (apy_reward / apy_total) > 0.5:
        score -= 22
        reasons.append("More than 50% of APY relies on temporary token rewards")
    elif apy_total > 0 and (apy_reward / apy_total) > 0.2:
        score -= 10
        reasons.append("Part of APY comes from bonus token incentives")
    else:
        reasons.append("Mostly organic yield from real borrowing/savings fees")

    if apy_total > 20:
        score -= 20
        reasons.append("Abnormally high APY (>20%) — may be short-lived or higher risk")
    elif apy_total > 10:
        score -= 8
        reasons.append("Elevated APY (10–20%) — monitor rate sustainability")

    if pool.get("ilRisk") == "yes":
        score -= 20
        reasons.append("Carries impermanent loss risk")

    score = max(0, min(100, score))
    grade = "A" if score >= 80 else ("B" if score >= 60 else "C")
    return grade, score, reasons


def main() -> None:
    req = urllib.request.Request(
        "https://yields.llama.fi/pools",
        headers={"User-Agent": "DollarVaults/0.2"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    pools = payload.get("data", [])
    filtered = []

    for p in pools:
        proj_key = (p.get("project") or "").lower()
        if proj_key not in ALLOWED_PROJECTS:
            continue
        if p.get("chain") not in ALLOWED_CHAINS:
            continue
        if not p.get("stablecoin"):
            continue

        raw_symbol = (p.get("symbol") or "").upper()
        if "-" in raw_symbol or "/" in raw_symbol:
            continue
        if raw_symbol not in ALLOWED_SYMBOLS:
            continue

        tvl = float(p.get("tvlUsd") or 0)
        apy = float(p.get("apy") or 0)
        if tvl < 5_000_000 or apy <= 0.5 or apy > 100:
            continue

        meta = ALLOWED_PROJECTS[proj_key]
        grade, score, reasons = assess_risk(p, meta)
        norm_symbol = raw_symbol
        if raw_symbol in ("USDC.E", "SYRUPUSDC"):
            norm_symbol = "USDC"
        elif raw_symbol == "SYRUPUSDT":
            norm_symbol = "USDT"

        filtered.append(
            {
                "id": p.get("pool"),
                "protocol": meta["name"],
                "protocolKey": proj_key,
                "protocolUrl": meta["url"],
                "protocolDesc": meta["desc"],
                "chain": p.get("chain"),
                "symbol": norm_symbol,
                "rawSymbol": raw_symbol,
                "poolMeta": p.get("poolMeta") or "",
                "apy": round(apy, 2),
                "apyBase": round(float(p["apyBase"]), 2) if p.get("apyBase") is not None else round(apy, 2),
                "apyReward": round(float(p["apyReward"]), 2) if p.get("apyReward") is not None else 0.0,
                "apyMean30d": round(float(p["apyMean30d"]), 2) if p.get("apyMean30d") is not None else None,
                "apyPct7d": round(float(p["apyPct7D"]), 2) if p.get("apyPct7D") is not None else None,
                "tvlUsd": round(tvl),
                "riskGrade": grade,
                "riskScore": score,
                "riskReasons": reasons,
            }
        )

    top_a = sorted([x for x in filtered if x["riskGrade"] == "A"], key=lambda x: -x["apy"])[:25]
    top_b = sorted([x for x in filtered if x["riskGrade"] == "B"], key=lambda x: -x["apy"])[:25]
    top_c = sorted([x for x in filtered if x["riskGrade"] == "C"], key=lambda x: -x["apy"])[:15]
    curated = top_a + top_b + top_c

    now = datetime.now(timezone.utc)
    output = {
        "updatedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "DefiLlama Yields API (public snapshot)",
        "poolCount": len(curated),
        "pools": curated,
    }

    text = json.dumps(output, indent=2)
    (DATA_DIR / "yields.json").write_text(text, encoding="utf-8")
    (DATA_DIR / "yields.js").write_text(f"window.YIELD_DATA = {text};\n", encoding="utf-8")

    history_path = DATA_DIR / "history.json"
    history = {}
    if history_path.exists():
        try:
            history = json.loads(history_path.read_text(encoding="utf-8"))
        except Exception:
            history = {}

    day_key = now.strftime("%Y-%m-%d")
    history[day_key] = {item["id"]: {"apy": item["apy"], "tvl": item["tvlUsd"]} for item in curated}
    history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    print(f"Saved {len(curated)} curated pools (A: {len(top_a)}, B: {len(top_b)}, C: {len(top_c)}).")

    try:
        import generate_pages
        generate_pages.main()
    except Exception as exc:
        print(f"Warning: failed to generate SEO pages: {exc}")


if __name__ == "__main__":
    main()
