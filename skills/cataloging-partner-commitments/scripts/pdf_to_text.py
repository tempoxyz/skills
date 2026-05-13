#!/usr/bin/env python3
"""Convert one or more PDFs to plain text with [page N] markers.

Usage:
  pdf_to_text.py <file.pdf> [<file.pdf> ...]
  pdf_to_text.py --all   # convert every PDF under ~/.cache/tempo-contracts/
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from pypdf import PdfReader

CACHE_DIR = Path(os.environ.get("CACHE_DIR", str(Path.home() / ".cache" / "tempo-contracts")))
MANIFEST = CACHE_DIR / "manifest.json"


def excluded_paths() -> set[str]:
    """Return rel_paths of files marked excluded in the manifest (NDAs, vendors, etc.)."""
    if not MANIFEST.exists():
        return set()
    try:
        data = json.loads(MANIFEST.read_text())
    except Exception:
        return set()
    return {meta["rel_path"] for meta in data.values() if meta.get("excluded")}


def convert(pdf_path: Path) -> Path:
    txt_path = pdf_path.with_suffix(".txt")
    reader = PdfReader(str(pdf_path))
    chunks = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        chunks.append(f"[page {i}]\n{text.strip()}\n")
    txt_path.write_text("\n".join(chunks))
    return txt_path


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2

    if sys.argv[1] == "--all":
        excluded = excluded_paths()
        pdfs = []
        for p in sorted(CACHE_DIR.rglob("*.pdf")):
            rel = str(p.relative_to(CACHE_DIR))
            if rel in excluded:
                print(f"  ⊘ skipping excluded: {rel}", flush=True)
                continue
            pdfs.append(p)
    else:
        pdfs = [Path(p) for p in sys.argv[1:]]

    if not pdfs:
        print("No PDFs found.", file=sys.stderr)
        return 1

    for pdf in pdfs:
        try:
            out = convert(pdf)
            print(f"  ✓ {pdf.name} → {out.name}")
        except Exception as e:
            print(f"  ✗ {pdf.name}: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
