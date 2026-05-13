#!/usr/bin/env python3
"""Detect cross-partner conflicts in commitments.json.

Heuristic flags any commitment category where >1 partner has made
overlapping promises. Output is consumed by render_sheet.py to
populate a "Conflicts" tab.

Categories scanned:
  - Exclusivity      (any 2+ partners → potential conflict)
  - MFN              (any 2+ partners → ratchet risk)
  - Validator seat   (any 2+ partners → seat scarcity)
  - Gas sponsorship  (aggregate dollar exposure)
  - Roadmap / feature with "launch first" / "first to launch" language
  - Advance notice   (overlapping notice obligations on same surface)

Usage:
  detect_conflicts.py [--commitments path] [--out path]
"""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import defaultdict
from pathlib import Path

CACHE_DIR = Path(os.environ.get("CACHE_DIR", str(Path.home() / ".cache" / "tempo-contracts")))

CONFLICT_CATEGORIES = {
    "Exclusivity": "Multiple partners promised exclusivity — verify scopes (vertical/geo/time) don't overlap.",
    "MFN": "Multiple partners hold MFN clauses — any concession to one ratchets across all.",
    "Validator seat": "Multiple partners promised validator seats — verify permissioned-set capacity & trigger conditions.",
}

LAUNCH_FIRST_RE = re.compile(r"\b(launch (such products )?on tempo first|first to launch|launch first|exclusively launch)\b", re.I)
LAUNCH_FIRST_LABEL = "Launch-first / first-deploy"


def flatten(commitments: list[dict]) -> list[dict]:
    """Flatten nested per-contract structure into one row per commitment."""
    out: list[dict] = []
    for contract in commitments:
        partner = contract.get("partner", "")
        contract_file = contract.get("contract_file", "")
        contract_date = contract.get("contract_date") or ""
        for c in contract.get("commitments", []):
            row = dict(c)
            row["partner"] = partner
            row["contract_file"] = contract_file
            row["contract_date"] = contract_date
            out.append(row)
    return out


def detect(rows: list[dict]) -> list[dict]:
    """Return list of conflict records.

    Each record:
      conflict_type | partners | materiality | reason | commitments (list of refs)
    """
    conflicts: list[dict] = []

    # 1. Hard-flag categories: any 2+ partners → conflict row.
    by_category: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r.get("category") in CONFLICT_CATEGORIES:
            by_category[r["category"]].append(r)

    for category, items in by_category.items():
        partners = sorted({i["partner"] for i in items})
        if len(partners) < 2:
            continue
        conflicts.append({
            "conflict_type": category,
            "partners": ", ".join(partners),
            "materiality": "high",
            "reason": CONFLICT_CATEGORIES[category],
            "commitments": items,
        })

    # 2. Gas sponsorship: aggregate dollar exposure across partners.
    gas = [r for r in rows if r.get("category") == "Gas sponsorship"]
    if gas:
        total = sum((r.get("dollar_cap") or 0) for r in gas)
        partners = sorted({r["partner"] for r in gas})
        sev = "high" if total > 100_000 else ("med" if total > 25_000 else "low")
        conflicts.append({
            "conflict_type": "Gas sponsorship — aggregate exposure",
            "partners": ", ".join(partners),
            "materiality": sev,
            "reason": f"Combined gas-sponsorship caps total ${total:,} across {len(partners)} partner(s). Track aggregate burn against this ceiling.",
            "commitments": gas,
        })

    # 3. Launch-first language across partners.
    launch_first = [
        r for r in rows
        if LAUNCH_FIRST_RE.search(r.get("summary", "") + " " + r.get("raw_quote", ""))
    ]
    if len({r["partner"] for r in launch_first}) >= 2:
        partners = sorted({r["partner"] for r in launch_first})
        conflicts.append({
            "conflict_type": LAUNCH_FIRST_LABEL,
            "partners": ", ".join(partners),
            "materiality": "high",
            "reason": "Multiple partners promised first-launch/first-deploy rights — physically impossible to honor all simultaneously.",
            "commitments": launch_first,
        })

    # 4. Advance notice: not strictly conflicting, but flag overlapping obligations
    #    so legal/eng knows every release triggers N notification windows.
    notices = [r for r in rows if r.get("category") == "Advance notice"]
    if len({r["partner"] for r in notices}) >= 3:
        partners = sorted({r["partner"] for r in notices})
        conflicts.append({
            "conflict_type": "Advance notice — many partners",
            "partners": ", ".join(partners),
            "materiality": "med",
            "reason": f"{len(partners)} partners hold advance-notice obligations. Every breaking change triggers all of them; coordinate timing to avoid leaks.",
            "commitments": notices,
        })

    # Sort: high materiality first, then by conflict_type.
    sev_rank = {"high": 0, "med": 1, "low": 2}
    conflicts.sort(key=lambda c: (sev_rank.get(c["materiality"], 9), c["conflict_type"]))
    return conflicts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commitments", default=str(CACHE_DIR / "commitments.json"))
    ap.add_argument("--out", default=str(CACHE_DIR / "conflicts.json"))
    args = ap.parse_args()

    commitments = json.loads(Path(args.commitments).read_text())
    rows = flatten(commitments)
    conflicts = detect(rows)

    Path(args.out).write_text(json.dumps(conflicts, indent=2))
    print(f"Detected {len(conflicts)} conflict group(s) → {args.out}")
    for c in conflicts:
        print(f"  [{c['materiality']}] {c['conflict_type']} — {c['partners']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
