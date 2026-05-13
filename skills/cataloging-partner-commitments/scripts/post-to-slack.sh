#!/usr/bin/env bash
# Post a markdown report to Slack.
# Short reports (<3500 chars) go inline; longer ones are uploaded as a file
# with a one-line summary comment.
#
# Usage:
#   post-to-slack.sh <#channel> <report.md>
set -euo pipefail

CHANNEL="${1:?usage: post-to-slack.sh <#channel> <report.md>}"
REPORT="${2:?usage: post-to-slack.sh <#channel> <report.md>}"

if [ ! -f "$REPORT" ]; then
  echo "report not found: $REPORT" >&2
  exit 1
fi

LEN=$(wc -c < "$REPORT" | tr -d ' ')
HEADER=$(head -2 "$REPORT")

if [ "$LEN" -lt 3500 ]; then
  echo "Posting inline ($LEN chars) to $CHANNEL"
  slack send "$CHANNEL" "$(cat "$REPORT")"
else
  echo "Uploading as file ($LEN chars) to $CHANNEL"
  slack upload "$CHANNEL" "$REPORT" -c "$HEADER"
fi
