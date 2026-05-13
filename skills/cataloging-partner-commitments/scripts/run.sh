#!/usr/bin/env bash
# End-to-end orchestrator: sync → pdf-to-text → (manual extract step) → render → post.
#
# NOTE: the extract step (PDF text → commitments JSON) is performed by the
# agent itself using reference/extraction-prompt.md against each .txt file.
# This script handles everything around that step.
#
# Usage:
#   run.sh                                  # default: sync + convert; print next-step hint
#   run.sh --render                         # render report from existing commitments.json
#   run.sh --post --channel "#calvinonly"   # render + post
#   run.sh --dry-run                        # render only, no post
#   run.sh --folder <DRIVE_ID>              # override default folders for sync
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="${CACHE_DIR:-$HOME/.cache/tempo-contracts}"
CHANNEL="#calvinonly"
DO_SYNC=1
DO_RENDER=0
DO_POST=0
DO_SHEET=0
DRY_RUN=0
FOLDER_OVERRIDE=""
SHEET_TITLE=""

while [ $# -gt 0 ]; do
  case "$1" in
    --render) DO_RENDER=1; DO_SYNC=0; shift ;;
    --post)   DO_POST=1; DO_RENDER=1; DO_SYNC=0; shift ;;
    --dry-run) DRY_RUN=1; DO_RENDER=1; DO_SYNC=0; shift ;;
    --sheet)  DO_SHEET=1; DO_SYNC=0; shift ;;
    --sheet-title) SHEET_TITLE="$2"; shift 2 ;;
    --channel) CHANNEL="$2"; shift 2 ;;
    --folder)  FOLDER_OVERRIDE="$2"; shift 2 ;;
    --sync-only) DO_SYNC=1; DO_RENDER=0; DO_POST=0; shift ;;
    -h|--help)
      sed -n '2,15p' "$0"
      exit 0
      ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

# ─── Sync + convert ───
if [ "$DO_SYNC" = "1" ]; then
  echo "▶ Syncing contracts from Drive..."
  if [ -n "$FOLDER_OVERRIDE" ]; then
    bash "$SKILL_DIR/scripts/sync-contracts.sh" "$FOLDER_OVERRIDE"
  else
    bash "$SKILL_DIR/scripts/sync-contracts.sh"
  fi
  echo
  echo "▶ Converting PDFs to text..."
  python3 "$SKILL_DIR/scripts/pdf_to_text.py" --all
  echo
  echo "──────────────────────────────────────────────────────────────"
  echo "Next: have the agent extract commitments from each .txt file"
  echo "in $CACHE_DIR using $SKILL_DIR/reference/extraction-prompt.md."
  echo "Aggregate results into: $CACHE_DIR/commitments.json"
  echo "Then re-run with: $0 --post --channel \"$CHANNEL\""
  echo "(or --dry-run to skip Slack)"
  echo "──────────────────────────────────────────────────────────────"
fi

# ─── Render ───
REPORT="$CACHE_DIR/report.md"
if [ "$DO_RENDER" = "1" ]; then
  COMMITS="$CACHE_DIR/commitments.json"
  if [ ! -f "$COMMITS" ]; then
    echo "Missing $COMMITS — extract commitments first." >&2
    exit 1
  fi
  echo "▶ Detecting cross-partner conflicts..."
  python3 "$SKILL_DIR/scripts/detect_conflicts.py" --commitments "$COMMITS" --out "$CACHE_DIR/conflicts.json"
  echo "▶ Rendering report..."
  python3 "$SKILL_DIR/scripts/render_report.py" "$COMMITS" --out "$REPORT"
fi

# ─── Sheet (Google Sheets with Commitments + Conflicts tabs) ───
if [ "$DO_SHEET" = "1" ]; then
  COMMITS="$CACHE_DIR/commitments.json"
  if [ ! -f "$COMMITS" ]; then
    echo "Missing $COMMITS — extract commitments first." >&2
    exit 1
  fi
  echo "▶ Detecting cross-partner conflicts..."
  python3 "$SKILL_DIR/scripts/detect_conflicts.py" --commitments "$COMMITS" --out "$CACHE_DIR/conflicts.json"
  echo "▶ Creating Google Sheet..."
  if [ -n "$SHEET_TITLE" ]; then
    "$SKILL_DIR/scripts/render_sheet.py" --commitments "$COMMITS" --conflicts "$CACHE_DIR/conflicts.json" --title "$SHEET_TITLE"
  else
    "$SKILL_DIR/scripts/render_sheet.py" --commitments "$COMMITS" --conflicts "$CACHE_DIR/conflicts.json"
  fi
fi

# ─── Post ───
if [ "$DO_POST" = "1" ] && [ "$DRY_RUN" = "0" ]; then
  echo "▶ Posting to $CHANNEL..."
  bash "$SKILL_DIR/scripts/post-to-slack.sh" "$CHANNEL" "$REPORT"
elif [ "$DRY_RUN" = "1" ]; then
  echo
  echo "Dry run complete. Report at: $REPORT"
fi
