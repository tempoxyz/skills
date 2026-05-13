#!/Users/calvinlai/.local/share/uv/tools/tempo-gsuite/bin/python
"""Create a Google Sheet from commitments.json with a Conflicts tab.

Tabs:
  1. "Commitments" — one row per commitment (default tab).
     Columns: partner | contract_date | contract_file | category | materiality |
              summary | raw_quote | page_ref | expiry_date | dollar_cap |
              notes | drive_link

  2. "Conflicts" — cross-partner conflict groups detected by detect_conflicts.py.
     Columns: materiality | conflict_type | partners | reason |
              partner | contract_file | category | summary | page_ref |
              dollar_cap | drive_link
     (Each conflict group expands to one row per underlying commitment so the
     sheet can be filtered/grouped by either dimension.)

The drive_link is recovered from ~/.cache/tempo-contracts/manifest.json
(written by sync-contracts.sh).

Usage:
  render_sheet.py [--title "Partner Commitments"]
                  [--commitments path] [--conflicts path] [--manifest path]

Requires: gsuite authenticated (uses tempo-gsuite Python client directly).
Prints the new sheet URL to stdout.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

from tempo_gsuite.client import get_sheets_service, sheets_create

CACHE_DIR = Path(os.environ.get("CACHE_DIR", str(Path.home() / ".cache" / "tempo-contracts")))

COMMIT_HEADER = [
    "partner",
    "contract_date",
    "contract_file",
    "category",
    "materiality",
    "summary",
    "raw_quote",
    "page_ref",
    "expiry_date",
    "dollar_cap",
    "notes",
    "drive_link",
]

CONFLICT_HEADER = [
    "materiality",
    "conflict_type",
    "partners",
    "reason",
    "partner",
    "contract_file",
    "category",
    "summary",
    "page_ref",
    "dollar_cap",
    "drive_link",
]


def load_manifest(manifest_path: Path) -> dict:
    """Map rel_path -> drive web_view_link."""
    if not manifest_path.exists():
        return {}
    raw = json.loads(manifest_path.read_text())
    out: dict[str, str] = {}
    for file_id, meta in raw.items():
        rel_path = meta.get("rel_path") or meta.get("name")
        out[rel_path] = f"https://drive.google.com/file/d/{file_id}/view"
    return out


def build_commitment_rows(commitments: list[dict], drive_links: dict) -> list[list[str]]:
    rows: list[list[str]] = [COMMIT_HEADER]
    for contract in commitments:
        partner = contract.get("partner", "")
        contract_file = contract.get("contract_file", "")
        contract_date = contract.get("contract_date") or ""
        link = drive_links.get(contract_file, "")
        for c in contract.get("commitments", []):
            rows.append([
                partner,
                contract_date,
                contract_file,
                c.get("category", ""),
                c.get("materiality", ""),
                c.get("summary", ""),
                c.get("raw_quote", ""),
                c.get("page_ref") or "",
                c.get("expiry_date") or "",
                str(c.get("dollar_cap")) if c.get("dollar_cap") is not None else "",
                c.get("notes") or "",
                link,
            ])
    return rows


def build_conflict_rows(conflicts: list[dict], drive_links: dict) -> list[list[str]]:
    rows: list[list[str]] = [CONFLICT_HEADER]
    if not conflicts:
        rows.append(["—", "No conflicts detected", "", "", "", "", "", "", "", "", ""])
        return rows
    for group in conflicts:
        materiality = group.get("materiality", "")
        ctype = group.get("conflict_type", "")
        partners_str = group.get("partners", "")
        reason = group.get("reason", "")
        for c in group.get("commitments", []):
            link = drive_links.get(c.get("contract_file", ""), "")
            rows.append([
                materiality,
                ctype,
                partners_str,
                reason,
                c.get("partner", ""),
                c.get("contract_file", ""),
                c.get("category", ""),
                c.get("summary", ""),
                c.get("page_ref") or "",
                str(c.get("dollar_cap")) if c.get("dollar_cap") is not None else "",
                link,
            ])
    return rows


def add_conflicts_tab(spreadsheet_id: str, conflict_rows: list[list[str]]) -> None:
    """Append a 'Conflicts' sheet (tab) and write rows to it."""
    service = get_sheets_service()
    # 1. Add new sheet.
    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={
            "requests": [
                {"addSheet": {"properties": {"title": "Conflicts"}}}
            ]
        },
    ).execute()
    # 2. Write rows.
    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range="Conflicts!A1",
        valueInputOption="RAW",
        body={"values": conflict_rows},
    ).execute()


def rename_default_tab(spreadsheet_id: str, new_title: str = "Commitments") -> None:
    """Rename Sheet1 → Commitments for clarity."""
    service = get_sheets_service()
    meta = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    sheet_id = meta["sheets"][0]["properties"]["sheetId"]
    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={
            "requests": [{
                "updateSheetProperties": {
                    "properties": {"sheetId": sheet_id, "title": new_title},
                    "fields": "title",
                }
            }]
        },
    ).execute()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default=None, help="Sheet title (default auto-dated)")
    ap.add_argument("--commitments", default=str(CACHE_DIR / "commitments.json"))
    ap.add_argument("--conflicts", default=str(CACHE_DIR / "conflicts.json"))
    ap.add_argument("--manifest", default=str(CACHE_DIR / "manifest.json"))
    args = ap.parse_args()

    commitments = json.loads(Path(args.commitments).read_text())
    drive_links = load_manifest(Path(args.manifest))
    commit_rows = build_commitment_rows(commitments, drive_links)

    conflicts_path = Path(args.conflicts)
    conflicts = json.loads(conflicts_path.read_text()) if conflicts_path.exists() else []
    conflict_rows = build_conflict_rows(conflicts, drive_links)

    title = args.title or f"Partner Commitments — {datetime.now().strftime('%Y-%m-%d')}"
    print(f"Creating sheet: {title!r}  ({len(commit_rows)-1} commitments, {len(conflicts)} conflict groups)")

    result = sheets_create(title=title, content=commit_rows)
    spreadsheet_id = result.get("spreadsheet_id", "")

    rename_default_tab(spreadsheet_id, "Commitments")
    add_conflicts_tab(spreadsheet_id, conflict_rows)

    print(f"Sheet ID: {spreadsheet_id}")
    print(f"URL:      {result.get('url')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
