"""
DollarVaults — Programmatic SEO Page & Weekly Post Generator.
Reads data/yields.json and generates:
  - /methodology/index.html (E-E-A-T trust & risk scoring page)
  - Asset pages (/usdc-yield/, /usdt-yield/, /usds-yield/)
  - Network pages (/stablecoin-yield-ethereum/, /base/, /arbitrum/, /solana/)
  - Comparison pages (/aave-vs-compound/, /aave-vs-morpho/, /sky-vs-aave/)
  - Calculator intent page (/10000-usdc-yield/)
  - Updated sitemap.xml with all live URLs
  - data/weekly_post.md (ready-to-copy X / Reddit / Telegram post)
"""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
BASE_URL = "https://dollarvaults.com"

FAVICON = "/favicon.png"

CSS = """
:root {
  --bg: #f6f7f9;
  --surface: #ffffff;
  --surface-subtle: #f0f2f5;
  --ink: #0f172a;
  --ink-muted: #526071;
  --ink-soft: #7b8794;
  --border: #e2e8f0;
  --accent: #0f766e;
  --accent-soft: #e6f4f1;
  --grade-a-bg: #dcfce7;
  --grade-a-ink: #166534;
  --grade-b-bg: #fef3c7;
  --grade-b-ink: #92400e;
  --grade-c-bg: #ffe4e6;
  --grade-c-ink: #9f1239;
  --radius: 14px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
.container { max-width: 1080px; margin: 0 auto; padding: 0 20px; }
header { background: var(--surface); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 20; }
.nav { display: flex; align-items: center; justify-content: space-between; height: 68px; gap: 12px; }
.brand { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--ink); font-weight: 800; font-size: 18px; letter-spacing: -0.02em; }
.brand-mark { width: 42px; height: 42px; border-radius: 11px; display: block; flex-shrink: 0; }
.nav-links { display: flex; align-items: center; gap: 10px; font-size: 13px; }
.nav-links a { color: var(--ink-muted); text-decoration: none; font-weight: 600; white-space: nowrap; }
.nav-links a:hover { color: var(--accent); }
.nav-menu { display: flex; align-items: center; gap: 4px; }
.nav-menu > a, .nav-drop-btn { background: transparent; border: none; font-family: inherit; font-size: 13.5px; font-weight: 600; color: var(--ink-muted); padding: 7px 9px; border-radius: 8px; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 4px; }
.nav-menu > a:hover, .nav-drop:hover .nav-drop-btn { background: var(--surface-subtle); color: var(--ink); }
.nav-drop { position: relative; }
.nav-drop::after { content: ''; position: absolute; left: 0; right: 0; top: 100%; height: 8px; }
.nav-drop-panel { position: absolute; top: calc(100% + 4px); left: 0; min-width: 192px; background: var(--surface); border: 1px solid var(--border); border-radius: 12px; box-shadow: 0 8px 24px rgba(15,23,42,0.08); padding: 6px; display: none; z-index: 40; }
.nav-drop:hover .nav-drop-panel, .nav-drop:focus-within .nav-drop-panel { display: block; }
.nav-drop-panel a { display: block; padding: 8px 10px; border-radius: 8px; font-size: 13px; font-weight: 600; color: var(--ink-muted); text-decoration: none; white-space: nowrap; }
.nav-drop-panel a:hover { background: var(--accent-soft); color: var(--accent); }
.nav-cta { background: var(--ink); color: #fff !important; text-decoration: none; font-size: 13px; font-weight: 600; padding: 7px 12px; border-radius: 9px; white-space: nowrap; }
.mobile-menu-btn { display: none; width: 36px; height: 36px; border-radius: 9px; border: 1px solid var(--border); background: var(--surface); color: var(--ink); font-size: 17px; align-items: center; justify-content: center; cursor: pointer; }
.mobile-drawer { display: none; background: var(--surface); border-bottom: 1px solid var(--border); padding: 12px 20px 16px; }
.mobile-drawer.open { display: block; }
.mobile-group { margin-bottom: 10px; }
.mobile-group:last-child { margin-bottom: 0; }
.mobile-group-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--ink-soft); margin-bottom: 5px; }
.mobile-group a { display: inline-block; margin: 0 6px 6px 0; padding: 6px 10px; border-radius: 8px; background: var(--surface-subtle); color: var(--ink); font-size: 13px; font-weight: 600; text-decoration: none; }
.pill-safe { background: var(--accent-soft); color: var(--accent); font-weight: 600; font-size: 12px; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }
.breadcrumb { margin: 0 0 14px; font-size: 13px; color: var(--ink-soft); }
.breadcrumb a { color: var(--ink-muted); text-decoration: none; }
.breadcrumb a:hover { text-decoration: underline; }
h1 { font-size: clamp(26px, 4vw, 38px); line-height: 1.15; letter-spacing: -0.03em; margin: 26px 0 8px; font-weight: 800; }
.lead { font-size: 16px; color: var(--ink-muted); max-width: 720px; margin: 0 0 22px; }
.answer-box { background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--accent); border-radius: 12px; padding: 18px 20px; margin-bottom: 24px; }
.answer-box strong { color: var(--accent); }
.stats-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 24px; }
.stat { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }
.stat small { display: block; font-size: 12px; color: var(--ink-soft); font-weight: 600; margin-bottom: 4px; }
.stat b { font-size: 22px; font-weight: 800; letter-spacing: -0.02em; }
.table-wrap { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); overflow-x: auto; margin-bottom: 26px; }
table { width: 100%; border-collapse: collapse; min-width: 680px; }
th { text-align: left; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-soft); background: #fafbfc; padding: 12px 14px; border-bottom: 1px solid var(--border); }
th.num, td.num { text-align: right; }
td { padding: 13px 14px; font-size: 14px; border-bottom: 1px solid var(--border); }
tr:last-child td { border-bottom: none; }
.grade { display: inline-block; font-size: 12px; font-weight: 700; padding: 3px 9px; border-radius: 999px; white-space: nowrap; }
.grade-A { background: var(--grade-a-bg); color: var(--grade-a-ink); }
.grade-B { background: var(--grade-b-bg); color: var(--grade-b-ink); }
.grade-C { background: var(--grade-c-bg); color: var(--grade-c-ink); }
.chip { display: inline-block; background: var(--surface-subtle); color: var(--ink-muted); font-size: 12px; font-weight: 600; padding: 3px 8px; border-radius: 7px; }
.apy { color: var(--accent); font-weight: 800; }
.muted { color: var(--ink-soft); font-size: 12px; display: block; }
.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 20px; margin-bottom: 18px; }
.card h2 { margin: 0 0 10px; font-size: 19px; letter-spacing: -0.02em; }
.card p, .card li { color: var(--ink-muted); font-size: 14.5px; }
.faq-item { border-top: 1px solid var(--border); padding: 14px 0; }
.faq-item:first-child { border-top: none; padding-top: 0; }
.faq-item h3 { margin: 0 0 6px; font-size: 15.5px; }
.faq-item p { margin: 0; font-size: 14px; color: var(--ink-muted); }
.links-grid { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.links-grid a { text-decoration: none; font-size: 13px; font-weight: 600; color: var(--ink-muted); background: var(--surface); border: 1px solid var(--border); padding: 6px 11px; border-radius: 9px; }
.links-grid a:hover { border-color: var(--accent); color: var(--accent); }
.cta { display: inline-block; background: var(--accent); color: #fff; text-decoration: none; font-weight: 700; font-size: 14px; padding: 10px 18px; border-radius: 10px; margin-top: 8px; }
.cta:hover { opacity: 0.92; }
footer { border-top: 1px solid var(--border); padding: 22px 0 38px; margin-top: 32px; font-size: 12.5px; color: var(--ink-soft); }
@media (max-width: 820px) {
  .stats-grid { grid-template-columns: 1fr; }
  .pill-safe, .nav-menu { display: none; }
  .mobile-menu-btn { display: inline-flex; }
}
"""

NAV_LINKS = [
    ("/usdc-yield/", "USDC Yield"),
    ("/usdt-yield/", "USDT Yield"),
    ("/usds-yield/", "USDS Savings"),
    ("/stablecoin-yield-ethereum/", "Ethereum"),
    ("/stablecoin-yield-base/", "Base"),
    ("/stablecoin-yield-arbitrum/", "Arbitrum"),
    ("/stablecoin-yield-solana/", "Solana"),
    ("/aave-vs-compound/", "Aave vs Compound"),
    ("/aave-vs-morpho/", "Aave vs Morpho"),
    ("/sky-vs-aave/", "Sky vs Aave"),
    ("/bybit-earn-vs-aave/", "Bybit Earn vs Aave"),
    ("/binance-earn-vs-aave/", "Binance Earn vs Aave"),
    ("/best-stablecoin-yield-2026/", "Best Rates 2026"),
    ("/10000-usdc-yield/", "$10k USDC Calculator"),
    ("/methodology/", "Methodology"),
]


def fmt_usd(n: float, decimals: int = 0) -> str:
    if decimals == 0:
        return f"${round(n):,}"
    return f"${n:,.{decimals}f}"


def fmt_tvl(n: float) -> str:
    if n >= 1e9:
        return f"${n / 1e9:.2f}B"
    if n >= 1e6:
        return f"${n / 1e6:.1f}M"
    return f"${round(n):,}"


def esc(s: str) -> str:
    return html.escape(str(s or ""))


def render_shell(slug: str, title: str, description: str, h1: str, lead: str, body_html: str, updated_label: str, faq_items: list[tuple[str, str]] | None = None) -> str:
    canonical = f"{BASE_URL}{slug}"
    faq_ld = ""
    if faq_items:
        faq_obj = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in faq_items
            ],
        }
        faq_ld = f'<script type="application/ld+json">{json.dumps(faq_obj)}</script>'

    other_links = "".join(
        f'<a href="{href}">{esc(label)}</a>'
        for href, label in NAV_LINKS
        if href != slug
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <link rel="icon" type="image/png" href="{FAVICON}" />
  <link rel="apple-touch-icon" href="/logo.png" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="DollarVaults" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta name="twitter:card" content="summary" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>{CSS}</style>
  {faq_ld}
</head>
<body>
  <header>
    <div class="container nav">
      <a class="brand" href="/">
        <img class="brand-mark" src="/logo.png" alt="DollarVaults logo" width="42" height="42" />
        <span>DollarVaults</span>
      </a>
      <nav class="nav-menu" aria-label="Main navigation">
        <div class="nav-drop">
          <button type="button" class="nav-drop-btn">Assets ▾</button>
          <div class="nav-drop-panel">
            <a href="/usdc-yield/">USDC Yield</a>
            <a href="/usdt-yield/">USDT Yield</a>
            <a href="/usds-yield/">USDS &amp; sUSDS Savings</a>
            <a href="/10000-usdc-yield/">$10k USDC Calculator</a>
          </div>
        </div>
        <div class="nav-drop">
          <button type="button" class="nav-drop-btn">Networks ▾</button>
          <div class="nav-drop-panel">
            <a href="/stablecoin-yield-ethereum/">Ethereum</a>
            <a href="/stablecoin-yield-base/">Base</a>
            <a href="/stablecoin-yield-arbitrum/">Arbitrum</a>
            <a href="/stablecoin-yield-solana/">Solana</a>
          </div>
        </div>
        <div class="nav-drop">
          <button type="button" class="nav-drop-btn">Compare ▾</button>
          <div class="nav-drop-panel">
            <a href="/aave-vs-compound/">Aave vs Compound</a>
            <a href="/aave-vs-morpho/">Aave vs Morpho</a>
            <a href="/sky-vs-aave/">Sky Savings vs Aave</a>
          </div>
        </div>
        <a href="/methodology/">Methodology</a>
      </nav>
      <div class="nav-links">
        <span class="pill-safe">Updated {esc(updated_label)}</span>
        <a class="nav-cta" href="https://t.me/dollarvaults" target="_blank" rel="noopener">Get Alerts</a>
        <button type="button" class="mobile-menu-btn" id="mobileMenuBtn" aria-label="Open menu" aria-expanded="false">☰</button>
      </div>
    </div>
    <div class="mobile-drawer" id="mobileDrawer">
      <div class="mobile-group">
        <div class="mobile-group-title">Assets</div>
        <a href="/usdc-yield/">USDC Yield</a>
        <a href="/usdt-yield/">USDT Yield</a>
        <a href="/usds-yield/">USDS &amp; sUSDS</a>
        <a href="/10000-usdc-yield/">$10k USDC</a>
      </div>
      <div class="mobile-group">
        <div class="mobile-group-title">Networks</div>
        <a href="/stablecoin-yield-ethereum/">Ethereum</a>
        <a href="/stablecoin-yield-base/">Base</a>
        <a href="/stablecoin-yield-arbitrum/">Arbitrum</a>
        <a href="/stablecoin-yield-solana/">Solana</a>
      </div>
      <div class="mobile-group">
        <div class="mobile-group-title">Compare &amp; Info</div>
        <a href="/aave-vs-compound/">Aave vs Compound</a>
        <a href="/aave-vs-morpho/">Aave vs Morpho</a>
        <a href="/sky-vs-aave/">Sky vs Aave</a>
        <a href="/methodology/">Methodology</a>
      </div>
    </div>
  </header>

  <main class="container">
    <h1>{esc(h1)}</h1>
    <nav class="breadcrumb"><a href="/">DollarVaults</a> › {esc(h1)}</nav>
    <p class="lead">{esc(lead)}</p>

    {body_html}

    <div class="card">
      <h2>Explore More Stablecoin Guides</h2>
      <div class="links-grid">
        <a href="/">Full Interactive Calculator</a>
        {other_links}
      </div>
    </div>
  </main>

  <footer>
    <div class="container">
      <strong>DollarVaults</strong> · dollarvaults.com · <a href="https://t.me/dollarvaults" target="_blank" rel="noopener" style="color:var(--accent);font-weight:600;text-decoration:none;">Telegram Alerts ↗</a> · <a href="mailto:contact@dollarvaults.com" style="color:var(--accent);font-weight:600;text-decoration:none;">Sponsor (USDC/USDT)</a> · Read-only stablecoin yield &amp; risk analytics. No wallet connection required.
      <div style="margin-top:6px;">
        Disclaimer: Informational only — not financial or tax advice. DeFi carries smart-contract, depeg, and liquidity risks. Always verify rates directly on the official protocol before depositing.
      </div>
    </div>
  </footer>
  <script>
    (function () {{
      var btn = document.getElementById('mobileMenuBtn');
      var drawer = document.getElementById('mobileDrawer');
      if (btn && drawer) {{
        btn.addEventListener('click', function () {{
          var open = drawer.classList.toggle('open');
          btn.setAttribute('aria-expanded', open ? 'true' : 'false');
          btn.textContent = open ? '✕' : '☰';
        }});
      }}
    }})();
  </script>
</body>
</html>
"""


def render_table(pools: list[dict], amount: float = 10_000) -> str:
    if not pools:
        return '<div class="card"><p>No pools currently meet our $5M+ TVL filter for this category.</p></div>'

    rows = []
    for p in pools:
        yearly = amount * (float(p["apy"]) / 100.0)
        reward_note = f"+{p['apyReward']:.2f}% bonus" if p.get("apyReward", 0) > 0 else "100% organic"
        mean_30 = f"{p['apyMean30d']:.2f}%" if p.get("apyMean30d") is not None else "—"
        meta = f'<span class="muted">{esc(p.get("poolMeta"))}</span>' if p.get("poolMeta") else ""
        rows.append(
            f"""<tr>
              <td><a href="{esc(p['protocolUrl'])}" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:none;font-weight:700;">{esc(p['protocol'])} ↗</a>{meta}</td>
              <td><span class="chip">{esc(p['rawSymbol'])}</span></td>
              <td>{esc(p['chain'])}</td>
              <td class="num"><span class="grade grade-{p['riskGrade']}">{p['riskGrade']} · {p['riskScore']}</span></td>
              <td class="num"><span class="apy">{p['apy']:.2f}%</span><span class="muted">{reward_note}</span></td>
              <td class="num">{p['apyBase']:.2f}%</td>
              <td class="num">{mean_30}</td>
              <td class="num">{fmt_tvl(p['tvlUsd'])}</td>
              <td class="num"><strong>{fmt_usd(yearly)}</strong></td>
            </tr>"""
        )

    return f"""<div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Protocol</th>
            <th>Asset</th>
            <th>Network</th>
            <th class="num">Risk</th>
            <th class="num">Total APY</th>
            <th class="num">Organic Base</th>
            <th class="num">30d Avg</th>
            <th class="num">TVL</th>
            <th class="num">Est. / Yr ({fmt_usd(amount)})</th>
          </tr>
        </thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>"""


def render_faq(items: list[tuple[str, str]]) -> str:
    inner = "".join(
        f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>'
        for q, a in items
    )
    return f'<div class="card"><h2>Frequently Asked Questions</h2>{inner}</div>'


def write_page(slug: str, content: str) -> None:
    folder = ROOT_DIR / slug.strip("/")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(content, encoding="utf-8")


def build_pool_page(slug: str, title: str, description: str, h1: str, lead: str, pools: list[dict], updated_label: str, faq_items: list[tuple[str, str]], amount: float = 10_000) -> None:
    pools_sorted = sorted(pools, key=lambda x: (-x["apy"]))
    grade_a = [p for p in pools_sorted if p["riskGrade"] == "A"]
    top = pools_sorted[0] if pools_sorted else None
    best_a = grade_a[0] if grade_a else None
    total_tvl = sum(p["tvlUsd"] for p in pools_sorted)

    if top:
        yr = amount * (top["apy"] / 100.0)
        mo = yr / 12.0
        answer = (
            f"Right now, the highest tracked rate in this category is "
            f"<strong>{top['apy']:.2f}% APY</strong> on <strong>{esc(top['protocol'])} ({esc(top['chain'])})</strong> "
            f"({fmt_usd(mo, 2)}/month or {fmt_usd(yr)}/year on {fmt_usd(amount)}). "
        )
        if best_a and best_a["id"] != top["id"]:
            answer += (
                f"For lower-risk Grade A exposure, <strong>{esc(best_a['protocol'])} ({esc(best_a['chain'])})</strong> "
                f"leads at <strong>{best_a['apy']:.2f}% APY</strong>."
            )
    else:
        answer = "Live pool data is currently refreshing. Check back in a few minutes."

    stats = f"""<div class="stats-grid">
      <div class="stat"><small>Highest Tracked APY</small><b>{f"{top['apy']:.2f}%" if top else "—"}</b></div>
      <div class="stat"><small>Best Grade A APY</small><b>{f"{best_a['apy']:.2f}%" if best_a else "—"}</b></div>
      <div class="stat"><small>Tracked TVL</small><b>{fmt_tvl(total_tvl)}</b></div>
    </div>"""

    body = (
        f'<div class="answer-box">{answer}</div>'
        f"{stats}"
        f"{render_table(pools_sorted, amount=amount)}"
        f'<div class="card"><h2>Want to test a custom deposit amount?</h2>'
        f'<p>Use our interactive calculator to filter by risk grade, asset, and network with instant monthly/yearly USD projections.</p>'
        f'<a class="cta" href="/">Open Full Calculator →</a></div>'
        f"{render_faq(faq_items)}"
    )
    write_page(slug, render_shell(slug, title, description, h1, lead, body, updated_label, faq_items))


def build_methodology(updated_label: str) -> None:
    slug = "/methodology/"
    faq = [
        ("Does DollarVaults hold funds or connect to my wallet?", "No. DollarVaults is strictly read-only. You never connect a wallet or sign any transaction."),
        ("Can protocols pay to upgrade their Risk Grade?", "No. A/B/C grades are calculated automatically by open rules using liquidity, maturity, and reward reliance. Any sponsored placement in the future will be clearly labeled Sponsored."),
    ]
    body = """
    <div class="card">
      <h2>How Our A / B / C Risk Score Works</h2>
      <p>Every tracked pool starts at <strong>100 points</strong> and is adjusted automatically using public, rule-based criteria:</p>
      <ul>
        <li><strong>Protocol tier &amp; track record:</strong> Battle-tested blue chips (Aave v3, Compound v3, Sky Savings, Spark) start with no penalty. Newer or modular/curated vaults (Morpho, Kamino, Yearn, Fluid, Aave v4) start at -18 pts because vault risk varies by curator. Synthetic/credit models (Ethena, Maple) start at -32 pts.</li>
        <li><strong>Liquidity depth (TVL):</strong> Pools with $100M+ TVL take 0 penalty. Pools between $20M–$100M take -5 pts. Pools below $20M take -16 pts.</li>
        <li><strong>Organic yield vs temporary rewards:</strong> If more than 50% of APY comes from temporary token incentives, we subtract 22 pts. If 20%–50% comes from rewards, we subtract 10 pts.</li>
        <li><strong>APY spike check:</strong> Yields above 20% APY take -20 pts; 10%–20% take -8 pts as a sustainability warning.</li>
      </ul>
    </div>
    <div class="stats-grid">
      <div class="stat"><small>Grade A (80–100 pts)</small><b>Low Risk</b><p style="font-size:13px;color:#526071;margin:6px 0 0;">Deep liquidity, proven protocols, mostly organic yield.</p></div>
      <div class="stat"><small>Grade B (60–79 pts)</small><b>Balanced</b><p style="font-size:13px;color:#526071;margin:6px 0 0;">Curated vaults or partial bonus incentives. Check vault rules.</p></div>
      <div class="stat"><small>Grade C (&lt;60 pts)</small><b>Higher Risk</b><p style="font-size:13px;color:#526071;margin:6px 0 0;">Heavy reward reliance, synthetic/credit model, or lower TVL.</p></div>
    </div>
    <div class="card">
      <h2>Data Sources &amp; Update Frequency</h2>
      <p>Pool rates, reward breakdowns, 30-day averages, and TVL are fetched automatically every 4 hours from public DeFi data (DefiLlama yields snapshot), filtered strictly to single-asset stablecoin markets with at least $5M TVL. Historical snapshots are archived daily to build long-term rate reliability tracking.</p>
      <a class="cta" href="/">Back to Live Rates →</a>
    </div>
    """ + render_faq(faq)
    write_page(
        slug,
        render_shell(
            slug,
            "Methodology & Risk Scoring | DollarVaults",
            "How DollarVaults calculates transparent A/B/C stablecoin risk scores, separates organic base APY from bonus rewards, and sources live DeFi data.",
            "Methodology & Risk Scoring",
            "Every stablecoin rate on DollarVaults is graded out of 100 using transparent, rule-based criteria — no black boxes and no paid grade boosts.",
            body,
            updated_label,
            faq,
        ),
    )


def build_weekly_post(pools: list[dict], updated_label: str) -> None:
    grade_a = sorted([p for p in pools if p["riskGrade"] == "A"], key=lambda x: -x["apy"])[:3]
    top_all = sorted(pools, key=lambda x: -x["apy"])[:3]

    a_lines = [
        f"- {p['protocol']} ({p['rawSymbol']}, {p['chain']}): {p['apy']:.2f}% APY ({p['apyBase']:.2f}% organic) | TVL {fmt_tvl(p['tvlUsd'])}"
        for p in grade_a
    ]
    top_lines = [
        f"- {p['protocol']} ({p['rawSymbol']}, {p['chain']}, Grade {p['riskGrade']}): {p['apy']:.2f}% APY"
        for p in top_all
    ]

    content = "\n".join([
        f"# DollarVaults Weekly Distribution Drafts ({updated_label})",
        "",
        "## 1) X (Twitter) Post — copy & paste",
        "```text",
        f"Where are the calmest stablecoin yields right now? ({updated_label})",
        "",
        "Top Grade A (blue-chip, low risk):",
        *a_lines,
        "",
        "Highest tracked overall (incl. Grade B/C):",
        *top_lines,
        "",
        "Compare organic vs bonus APY + risk scores (no wallet needed):",
        "https://dollarvaults.com/",
        "Telegram alerts: https://t.me/dollarvaults",
        "```",
        "",
        "## 2) Reddit Post (r/defi or r/cryptocurrency — helpful data angle)",
        "**Title:** `Live snapshot: where are the most organic stablecoin yields (USDC/USDT/USDS) right now?`",
        "```text",
        f"I track single-asset stablecoin markets ($5M+ TVL) every 4 hours and separate organic borrowing yield from temporary token rewards.",
        "",
        f"Snapshot for {updated_label}:",
        *a_lines,
        "",
        "Higher APYs exist in Grade B/C pools:",
        *top_lines,
        "",
        "Full sortable table + $10k calculator (read-only, no wallet connect):",
        "https://dollarvaults.com/",
        "```",
        "",
        "## 3) Telegram Post",
        "```text",
        f"DollarVaults Weekly Snapshot — {updated_label}",
        "",
        "Grade A (Low Risk):",
        *a_lines,
        "",
        "Higher Yield (Grade B/C):",
        *top_lines,
        "",
        "Full calculator: https://dollarvaults.com/",
        "```",
        "",
    ])
    (DATA_DIR / "weekly_post.md").write_text(content, encoding="utf-8")


def write_sitemap(slugs: list[str], today: str) -> None:
    urls = [
        f"""  <url>
    <loc>{BASE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>"""
    ]
    for slug in slugs:
        prio = "0.7" if slug == "/methodology/" else "0.8"
        urls.append(
            f"""  <url>
    <loc>{BASE_URL}{slug}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>{prio}</priority>
  </url>"""
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (ROOT_DIR / "sitemap.xml").write_text(xml, encoding="utf-8")


def main() -> None:
    yields_path = DATA_DIR / "yields.json"
    data = json.loads(yields_path.read_text(encoding="utf-8"))
    pools: list[dict] = data.get("pools", [])
    now_dt = datetime.now(timezone.utc)
    updated_label = now_dt.strftime("%b %d, %Y")
    today = now_dt.strftime("%Y-%m-%d")

    def by_symbol(*syms: str) -> list[dict]:
        s = {x.upper() for x in syms}
        return [p for p in pools if (p.get("rawSymbol", "").upper() in s or p.get("symbol", "").upper() in s)]

    def by_chain(chain: str) -> list[dict]:
        return [p for p in pools if p.get("chain") == chain]

    def by_proto(*keys: str) -> list[dict]:
        ks = {k.lower() for k in keys}
        return [p for p in pools if p.get("protocolKey", "").lower() in ks]

    build_methodology(updated_label)

    # Asset pages
    build_pool_page(
        "/usdc-yield/",
        "Best USDC Yield Rates & Risk Grades (Live) | DollarVaults",
        "Compare live organic USDC yields across Aave, Kamino, Compound, Fluid, and Morpho with transparent A/B/C risk scores.",
        "Best USDC Yield Rates",
        "Live USDC lending and savings rates across major networks, separating organic borrowing yield from temporary token rewards.",
        by_symbol("USDC", "USDC.E", "SYRUPUSDC"),
        updated_label,
        [
            ("What is a safe USDC yield?", "Blue-chip Grade A protocols like Aave v3, Compound v3, and Fluid typically offer organic yields from real borrowing demand with deep liquidity ($20M–$400M+ TVL)."),
            ("Why do some USDC pools pay more?", "Higher APYs often come from temporary token rewards, newer vault architectures, or higher utilization on chains like Solana (Kamino). Always compare Organic Base APY vs Total APY."),
        ],
    )
    build_pool_page(
        "/usdt-yield/",
        "Best USDT Yield Rates & Risk Grades (Live) | DollarVaults",
        "Compare live USDT yields across Aave v3, SparkLend, Kamino, and more — with organic APY breakdown and risk scoring.",
        "Best USDT Yield Rates",
        "Curated single-asset USDT yield rates across battle-tested DeFi protocols with $5M+ TVL.",
        by_symbol("USDT", "SYRUPUSDT"),
        updated_label,
        [
            ("Is USDT lending risk-free?", "No. Smart-contract risk, depeg risk, and liquidity risk always apply. DollarVaults grades each pool A/B/C using public liquidity and reward criteria."),
        ],
    )
    build_pool_page(
        "/usds-yield/",
        "Best USDS & sUSDS Savings Rates (Live) | DollarVaults",
        "Track live Sky Savings (sUSDS) and Spark USDS/DAI yields across Ethereum and Arbitrum with risk grades.",
        "Best USDS & sUSDS Savings Rates",
        "Compare organic savings rates for Sky (formerly MakerDAO) USDS, sUSDS, and DAI across major networks.",
        by_symbol("USDS", "SUSDS", "DAI", "SDAI"),
        updated_label,
        [
            ("What is the difference between USDS and sUSDS?", "sUSDS is the yield-bearing version of USDS that accrues the Sky Savings Rate automatically."),
        ],
    )

    # Network pages
    for chain in ("Ethereum", "Base", "Arbitrum", "Solana"):
        slug = f"/stablecoin-yield-{chain.lower()}/"
        build_pool_page(
            slug,
            f"Best Stablecoin Yield on {chain} (Live) | DollarVaults",
            f"Live USDC, USDT, and USDS yields on {chain} with transparent A/B/C risk scores and organic APY breakdown.",
            f"Best Stablecoin Yield on {chain}",
            f"Compare single-asset stablecoin yields on {chain} across curated DeFi protocols with $5M+ TVL.",
            by_chain(chain),
            updated_label,
            [
                (f"Which stablecoins have the deepest liquidity on {chain}?", f"USDC and USDT lead liquidity on {chain} across battle-tested lending protocols shown above."),
            ],
        )

    # Comparison pages
    build_pool_page(
        "/aave-vs-compound/",
        "Aave vs Compound: Live Stablecoin Rates Compared | DollarVaults",
        "Side-by-side comparison of Aave v3 and Compound v3 stablecoin yields (USDC, USDT), TVL, and organic APY.",
        "Aave vs Compound: Stablecoin Yields",
        "Two of DeFi's longest-running blue-chip lending protocols compared side by side on live rates, liquidity, and risk.",
        by_proto("aave-v3", "aave-v4", "compound-v3"),
        updated_label,
        [
            ("Aave vs Compound: which is safer?", "Both Aave v3 and Compound v3 earn Grade A on DollarVaults when backed by deep TVL and organic yield. Check specific chain liquidity before depositing."),
        ],
    )
    build_pool_page(
        "/aave-vs-morpho/",
        "Aave vs Morpho: Stablecoin Yield & Risk Comparison | DollarVaults",
        "Compare Aave v3 blue-chip pools against Morpho isolated vaults on live APY, organic base yield, and TVL.",
        "Aave vs Morpho: Yield & Risk",
        "Compare Aave's unified liquidity pools with Morpho's modular isolated lending markets and curated vaults.",
        by_proto("aave-v3", "morpho-blue"),
        updated_label,
        [
            ("How is Morpho different from Aave?", "Aave uses shared lending pools governed by Aave DAO, while Morpho uses isolated markets where each vault relies on its curator's risk settings."),
        ],
    )
    build_pool_page(
        "/sky-vs-aave/",
        "Sky Savings (sUSDS) vs Aave v3: Live Rates | DollarVaults",
        "Compare Sky Savings (sUSDS) organic savings yield against Aave v3 stablecoin lending rates across chains.",
        "Sky Savings vs Aave v3",
        "Compare the Sky Savings Rate (sUSDS / Spark) against Aave v3 lending markets for conservative stablecoin holders.",
        by_proto("sky-lending", "spark-savings", "sparklend", "aave-v3"),
        updated_label,
        [
            ("Is Sky Savings more stable than Aave lending?", "Sky Savings rates are set via governance and tend to move more gradually, while Aave lending rates fluctuate with real-time borrowing utilization."),
        ],
    )

    # High-intent exchange vs DeFi comparison & roundup pages
    build_pool_page(
        "/bybit-earn-vs-aave/",
        "Bybit Earn vs Aave v3: Live Stablecoin Rates Compared | DollarVaults",
        "Compare centralized exchange savings (Bybit Earn) against live on-chain Aave v3 USDC and USDT yields with transparent risk grades.",
        "Bybit Earn vs Aave v3: Stablecoin Yields",
        "Deciding between keeping stablecoins on Bybit Earn (custodial, zero gas) vs lending on Aave v3 (self-custody, transparent on-chain liquidity)? Compare live Grade A rates below.",
        by_proto("aave-v3", "aave-v4"),
        updated_label,
        [
            ("Bybit Earn vs Aave v3: what is the main tradeoff?", "Bybit Earn offers convenience, zero gas fees, and easy fiat/PIX off-ramps, but carries exchange custody risk. Aave v3 lets you keep self-custody on-chain, with smart-contract risk and network gas fees."),
            ("Do Aave rates fluctuate?", "Yes. Aave lending rates move dynamically with real-time borrowing utilization, while promotional CEX Earn tiers often have deposit caps."),
        ],
    )
    # Append Bybit partner comparison box onto /bybit-earn-vs-aave/
    bybit_file = ROOT_DIR / "bybit-earn-vs-aave" / "index.html"
    if bybit_file.exists():
        b_html = bybit_file.read_text(encoding="utf-8")
        b_box = (
            '<div class="card" style="border-left:4px solid var(--accent);">'
            '<h2>Compare Live Bybit Earn Rates</h2>'
            '<p>Want zero gas fees and fast fiat off-ramps? Check current USDT &amp; USDC Earn rates directly on Bybit (partner link).</p>'
            '<a class="cta" href="https://partner.bybit.com/b/DOLLARVAULTS" target="_blank" rel="noopener sponsored">Check Bybit Earn ↗</a>'
            '</div>'
        )
        b_html = b_html.replace('<div class="card"><h2>Frequently Asked Questions</h2>', b_box + '<div class="card"><h2>Frequently Asked Questions</h2>')
        bybit_file.write_text(b_html, encoding="utf-8")
    build_pool_page(
        "/binance-earn-vs-aave/",
        "Binance Earn vs Aave v3: Stablecoin Yields Compared | DollarVaults",
        "Compare Binance Simple Earn against live Aave v3 USDC and USDT yields, liquidity depth, and organic APY breakdown.",
        "Binance Earn vs Aave v3: Stablecoin Yields",
        "Compare self-custodial Aave v3 stablecoin lending rates directly against centralized exchange savings benchmarks.",
        by_proto("aave-v3", "aave-v4"),
        updated_label,
        [
            ("Which is safer: Binance Earn or Aave v3?", "They carry different risks. Binance involves custodial/counterparty risk, while Aave involves smart-contract and oracle risk. Many holders diversify across both."),
        ],
    )
    build_pool_page(
        "/best-stablecoin-yield-2026/",
        "Best Stablecoin Yield Rates in 2026 (Ranked by Risk) | DollarVaults",
        "Live 2026 ranking of the best USDC, USDT, USDS, and DAI yields across Aave, Kamino, Fluid, Sky, and Compound with A/B/C risk scoring.",
        "Best Stablecoin Yield Rates in 2026",
        "Every single-asset stablecoin pool we track ($5M+ TVL), ranked with transparent A/B/C risk grades and organic base APY separation.",
        pools,
        updated_label,
        [
            ("What is a realistic safe stablecoin yield in 2026?", "Grade A blue-chip pools typically yield between 3% and 6% APY organically from real borrowing/savings demand, while higher rates usually involve bonus token rewards or Grade B/C risk."),
        ],
    )

    # Calculator intent page
    build_pool_page(
        "/10000-usdc-yield/",
        "How Much Does $10,000 in USDC Earn? (Live Calculator) | DollarVaults",
        "See how much $10,000 in USDC earns per month and year across Aave, Kamino, Fluid, and Compound using live rates.",
        "How Much Does $10,000 in USDC Earn?",
        "Real estimated monthly and yearly returns on a $10,000 USDC deposit across curated DeFi protocols (before gas fees).",
        by_symbol("USDC", "USDC.E", "SYRUPUSDC"),
        updated_label,
        [
            ("How is the yearly return calculated?", "We multiply $10,000 by each pool's current Total APY and divide by 12 for the monthly estimate. Actual returns fluctuate over time and exclude network gas fees."),
        ],
        amount=10_000,
    )

    slugs = [href for href, _ in NAV_LINKS]
    write_sitemap(slugs, today)
    build_weekly_post(pools, updated_label)
    print(f"Generated {len(slugs)} SEO pages, updated sitemap.xml, and wrote data/weekly_post.md")


if __name__ == "__main__":
    main()
