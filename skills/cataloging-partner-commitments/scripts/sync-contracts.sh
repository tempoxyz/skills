#!/usr/bin/env bash
# Recursively download all PDFs under one or more Drive folder IDs into ~/.cache/tempo-contracts/
# Idempotent: skips files whose Drive modified_time matches the local manifest.
#
# Usage:
#   sync-contracts.sh                              # default folders (Design + Infra Partners)
#   sync-contracts.sh <FOLDER_ID> [<FOLDER_ID> ...]
set -euo pipefail

CACHE_DIR="${CACHE_DIR:-$HOME/.cache/tempo-contracts}"
MANIFEST="$CACHE_DIR/manifest.json"
GSUITE_PY="/Users/calvinlai/.local/share/uv/tools/tempo-gsuite/bin/python"

# Default to Design Partners + Infrastructure Partners + Autodownloads (to be filed)
# See SKILL.md "Scoping rules" for what is included vs. excluded at filename level.
DEFAULT_FOLDERS=(
  "13hH9SIaC51-NzXw1ZqiixQEUwC9wMVZT"  # Design Partners
  "14xmyauZ9e2sNARUovrgC1SM8KIrIXDYn"  # Infrastructure Partners
  "1tK0dP11TF0FE91xJPHXH61mMoSs7dm2G"  # Autodownloads (to be filed)
)

# Filename exclusion regex (case-insensitive). Files whose name matches will be
# downloaded but flagged in the manifest with `excluded: true` and a reason.
# Downstream tools (pdf_to_text.py, extraction loop) skip excluded files.
# Edit this list when scoping changes — see SKILL.md "Scoping rules".
EXCLUDE_REGEX="(?ix)            # case-insensitive, allow comments
   (?:^|[\\s_./()-])(m?nda|(?:mutual[\\s_-]+)?non[\\s_-]?disclosure)(?:[\\s_./()-]|$)   # NDAs / MNDAs / Non-Disclosure
 | rippling|icertis|docusign(?!_signed)                  # SaaS vendors
 | order[\\s_-]+form                                     # generic vendor order forms
 | engagement[\\s_-]+(letter|agreement)                  # legal/consulting engagement docs
 | legal[\\s_-]+services                                  # legal services agreements
 | consultancy|consulting[\\s_-]+agreement                # consulting agreements
 | audit[\\s_-]+schedule|pre[\\s_-]?audit|zellic         # security audits
 | event[\\s_-]+space|broadway|license[\\s_-]+agreement  # real estate / venue
 | pm[\\s_-]+agreement                                   # property management
 | johnston[\\s_-]+marklee|architect                     # architecture firms
 | click[\\s_-]?to[\\s_-]?accept|gca[\\s_-]?[_-]         # click-through / generic terms
 | vendor[\\s_-]+contract                                 # explicitly-labelled vendor contracts
 | (^|/)summary\\.pdf$                                    # generic summary docs
 | service[\\s_-]+order|\\bSOW\\d?\\b                    # vendor service orders / SOWs
 | DRAFT|tempo[\\s_-]+comments\\b                        # drafts / mid-negotiation"

if [ $# -gt 0 ]; then
  FOLDERS=("$@")
else
  FOLDERS=("${DEFAULT_FOLDERS[@]}")
fi

mkdir -p "$CACHE_DIR"
[ -f "$MANIFEST" ] || echo "{}" > "$MANIFEST"

EXCLUDE_REGEX="$EXCLUDE_REGEX" "$GSUITE_PY" - "$CACHE_DIR" "$MANIFEST" "${FOLDERS[@]}" <<'PYEOF'
import json
import os
import re
import sys
from pathlib import Path
from tempo_gsuite.client import drive_list, drive_download

cache_dir = Path(sys.argv[1])
manifest_path = Path(sys.argv[2])
root_folders = sys.argv[3:]

# Filename exclusion regex from environment (set by sync-contracts.sh).
# Files matching are flagged as excluded in the manifest and skipped at extract time.
exclude_pat = None
if os.environ.get("EXCLUDE_REGEX"):
    exclude_pat = re.compile(os.environ["EXCLUDE_REGEX"], re.IGNORECASE | re.VERBOSE)

manifest = json.loads(manifest_path.read_text())
downloaded = 0
skipped = 0
excluded = 0


def walk(folder_id, prefix=""):
    global downloaded, skipped, excluded
    items = drive_list(folder_id=folder_id, max_results=500)
    for item in items:
        name = item["name"]
        mime = item["mime_type"]
        if mime == "application/vnd.google-apps.folder":
            walk(item["id"], prefix=os.path.join(prefix, name))
            continue
        if mime != "application/pdf":
            continue
        # Self-heal common upload typo: filenames ending in "pdf" without a dot
        # (e.g., "Foo Agreementpdf") get normalized to "Foo Agreement.pdf"
        # so downstream tools find them.
        if name.endswith("pdf") and not name.endswith(".pdf"):
            print(f"  ↳ normalizing name: {name!r} -> {name[:-3] + '.pdf'!r}", flush=True)
            name = name[:-3] + ".pdf"
        rel_path = os.path.join(prefix, name)
        local_path = cache_dir / rel_path
        cache_key = item["id"]

        # Filename-level exclusion (NDAs, vendors, real estate, drafts, etc.)
        # See SKILL.md "Scoping rules". Excluded files are still tracked in the
        # manifest (so we can audit decisions) but downstream tools skip them.
        is_excluded = bool(exclude_pat and exclude_pat.search(name))

        if manifest.get(cache_key, {}).get("modified_time") == item["modified_time"] and (local_path.exists() or is_excluded):
            skipped += 1
            # Refresh the excluded flag in case the regex changed.
            if is_excluded and not manifest[cache_key].get("excluded"):
                manifest[cache_key]["excluded"] = True
                manifest[cache_key]["exclusion_reason"] = "filename matches EXCLUDE_REGEX"
            continue

        if is_excluded:
            print(f"  ⊘ {rel_path}  (excluded: filename matches scope filter)", flush=True)
            manifest[cache_key] = {
                "name": name,
                "rel_path": rel_path,
                "modified_time": item["modified_time"],
                "size": item["size"],
                "excluded": True,
                "exclusion_reason": "filename matches EXCLUDE_REGEX (NDA / vendor / draft / real-estate)",
            }
            excluded += 1
            continue

        local_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"  ↓ {rel_path}", flush=True)
        drive_download(item["id"], str(local_path))
        manifest[cache_key] = {
            "name": name,
            "rel_path": rel_path,
            "modified_time": item["modified_time"],
            "size": item["size"],
        }
        downloaded += 1


for fid in root_folders:
    print(f"Scanning folder {fid}", flush=True)
    walk(fid)

manifest_path.write_text(json.dumps(manifest, indent=2))
print(f"\nDone. Downloaded {downloaded}, excluded {excluded} (NDA/vendor/draft), skipped {skipped} (already current).")
print(f"Cache: {cache_dir}")
PYEOF
