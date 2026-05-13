#!/usr/bin/env python3
"""Render the aggregated commitments JSON into a Slack-ready markdown report.

Usage:
  render_report.py <commitments.json> [--out <report.md>]

The input JSON is a list of {partner, contract_file, contract_date, commitments[]} objects
(one per contract). Output: a single markdown document with two sections:
  1. By partner (per-contract bullets, grouped by category, sorted by materiality)
  2. By category (cross-partner index)
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SEV_EMOJI = {"high": "🔴", "med": "🟡", "low": "🟢"}
SEV_RANK = {"high": 0, "med": 1, "low": 2}
CATEGORY_ORDER = [
    "Exclusivity",
    "MFN",
    "Validator seat",
    "Gas sponsorship",
    "Pricing / fee",
    "Roadmap / feature",
    "SLA / uptime",
    "Advance notice",
    "Marketing",
    "Data / reporting",
    "Termination",
    "Other",
]


def fmt_commitment(c: dict, include_partner: bool = False, partner: str | None = None) -> str:
    sev = SEV_EMOJI.get(c.get("materiality", "low"), "⚪")
    parts = [f"{sev} *{c['category']}*"]
    if include_partner and partner:
        parts.append(f"_({partner})_")
    parts.append("— " + c.get("summary", "").strip())
    line = " ".join(parts)
    extras = []
    if c.get("dollar_cap"):
        extras.append(f"cap ${c['dollar_cap']:,.0f}")
    if c.get("expiry_date"):
        extras.append(f"expires {c['expiry_date']}")
    if c.get("page_ref"):
        extras.append(f"p.{c['page_ref']}")
    if extras:
        line += "  _" + " · ".join(extras) + "_"
    return line


def render(contracts: list[dict]) -> str:
    out = []
    total_commitments = sum(len(c.get("commitments", [])) for c in contracts)
    today = datetime.now().strftime("%Y-%m-%d")

    out.append(f"*Partner Commitments Report* — {today}")
    out.append(f"_{len(contracts)} contracts scanned, {total_commitments} commitments extracted_")
    out.append("")

    # ─── By partner ───
    out.append("─" * 40)
    out.append("*BY PARTNER*")
    out.append("")
    contracts_sorted = sorted(contracts, key=lambda c: (c.get("partner") or "").lower())
    for contract in contracts_sorted:
        partner = contract.get("partner", "Unknown")
        fname = contract.get("contract_file", "")
        date = contract.get("contract_date") or "?"
        commits = contract.get("commitments", [])
        out.append(f"*{partner}*  _{date}_  · `{fname}`")
        if not commits:
            out.append("  _(no commitments extracted)_")
        else:
            commits_sorted = sorted(
                commits,
                key=lambda c: (SEV_RANK.get(c.get("materiality", "low"), 99), c.get("category", "")),
            )
            for c in commits_sorted:
                out.append("  • " + fmt_commitment(c))
        out.append("")

    # ─── By category ───
    out.append("─" * 40)
    out.append("*BY CATEGORY*")
    out.append("")
    by_cat: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for contract in contracts:
        partner = contract.get("partner", "Unknown")
        for c in contract.get("commitments", []):
            by_cat[c.get("category", "Other")].append((partner, c))

    for cat in CATEGORY_ORDER:
        if cat not in by_cat:
            continue
        rows = sorted(by_cat[cat], key=lambda x: (SEV_RANK.get(x[1].get("materiality", "low"), 99), x[0]))
        out.append(f"*{cat}*  ({len(rows)})")
        for partner, c in rows:
            out.append("  • " + fmt_commitment(c, include_partner=True, partner=partner))
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("commitments_json")
    ap.add_argument("--out", default=None, help="Output path (default: alongside input as report.md)")
    args = ap.parse_args()

    src = Path(args.commitments_json)
    contracts = json.loads(src.read_text())
    if isinstance(contracts, dict):
        contracts = [contracts]

    report = render(contracts)
    out = Path(args.out) if args.out else src.with_name("report.md")
    out.write_text(report)
    print(f"Wrote {out}  ({len(report.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
