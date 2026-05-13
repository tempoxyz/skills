---
name: cataloging-partner-commitments
description: Scans partner contract PDFs in Google Drive, extracts and categorizes commitments Tempo has made (exclusivity, MFN, gas sponsorship, validator seats, SLA, etc.), and posts a structured summary to Slack. Use when asked to scan partner contracts, catalog commitments, audit partner agreements, or check what Tempo has promised partners.
---

# Cataloging Partner Commitments

Walks a Google Drive folder of executed partner contracts, extracts every commitment Tempo has made, classifies against a fixed taxonomy, posts a per-partner + by-category summary to Slack.

## Prerequisites

- `gsuite` CLI authenticated (`gsuite auth`) — for Drive access
- `slack` CLI with `SLACK_BOT_TOKEN` set — for posting
- Python 3 with `pypdf` and `reportlab` (`pip install --user pypdf reportlab`)

## Default Sources

Three folders under the parent (`18pIhIDkOdrZU5zOUmoRYvFkuLsPsEjN0`) are scanned by default:

- **Design Partners** — `13hH9SIaC51-NzXw1ZqiixQEUwC9wMVZT`
- **Infrastructure Partners** — `14xmyauZ9e2sNARUovrgC1SM8KIrIXDYn`
- **Autodownloads (to be filed)** — `1tK0dP11TF0FE91xJPHXH61mMoSs7dm2G` *(mixed bag — heavy filtering applied)*

Contracts in Design / Infrastructure Partners are typically named `YYYY-MM-DD - Partner - DocType.pdf`. Autodownloads is unstructured (signed copies, NDAs, vendor agreements, drafts, real-estate, audits — all dumped together).

## Scoping rules

We only catalog **final/signed contracts between Tempo and another business partner**. The sync step applies a filename-level filter (`EXCLUDE_REGEX` in `scripts/sync-contracts.sh`) to keep noise out of the dataset. Excluded files are still tracked in `manifest.json` (with `"excluded": true` and a reason) so decisions are auditable.

### ✅ Include

- Launch Partner Agreement / Ecosystem Launch Partner Agreement
- Design Partner Agreement / Design Partnership Agreement
- Partnership Agreement
- Memorandum of Understanding (MOU) — when signed
- Master Service Agreement (MSA) — when the counterparty is a partner (not a vendor)
- Grant Agreement (e.g., infrastructure-partner grants)
- Letter of Intent (LOI) — only the **final** version
- Liquidity Agreement / Market-Making MSA (e.g., Flowdesk, Galaxy)
- Amendments to any of the above

### ❌ Exclude (filtered automatically by `EXCLUDE_REGEX`)

- **NDAs / MNDAs / Mutual Non-Disclosure Agreements** — never partner commitments
- **Vendor / SaaS subscriptions** — Rippling, generic "Order Form", DocuSign, Icertis, etc.
- **Internal/legal services** — Engagement Letters, KD Legal, FS Vector, Graphite Consulting, Sigma Prime consultancy
- **Security audits** — "Audit Schedule", "Pre-Audit FAQ", Zellic
- **Real estate / facilities** — 524 Broadway, Event Space License Agreement, PM Agreement, Johnston Marklee (architecture), Canopy
- **Drafts / mid-negotiation** — anything with `DRAFT` or `Tempo Comments` in the filename

### Tuning the filter

When new partner naming patterns appear (or false positives slip through), edit `EXCLUDE_REGEX` at the top of `scripts/sync-contracts.sh`. Re-running `sync-contracts.sh` will retroactively flag matching files in the manifest without re-downloading them.

For one-off overrides, you can sync a specific folder with the filter disabled:

```bash
EXCLUDE_REGEX="" scripts/sync-contracts.sh <FOLDER_ID>
```

## Workflow

### 1. Sync contracts from Drive

```bash
scripts/sync-contracts.sh
```

Downloads PDFs from both folders (recursively) into `~/.cache/tempo-contracts/`. Idempotent: skips files whose Drive `modified_time` matches the local cache manifest.

### 2. Extract text

```bash
scripts/pdf_to_text.py ~/.cache/tempo-contracts/<file>.pdf
```

Produces `<file>.txt` with `[page N]` markers preserved for citations. Run on all PDFs in the cache (or trust `run.sh` to do it).

### 3. Extract commitments

For each `.txt` (or PDF directly when small), follow `reference/extraction-prompt.md`:
- Read the contract
- Identify every commitment Tempo has made
- Classify against the 12-category taxonomy in `reference/taxonomy.md`
- Output JSON conforming to `reference/extraction-schema.json`

Aggregate all results into `~/.cache/tempo-contracts/commitments.json`.

### 4. Detect cross-partner conflicts

```bash
scripts/detect_conflicts.py
```

Reads `commitments.json`, flags overlapping promises across partners, writes
`~/.cache/tempo-contracts/conflicts.json`. Surfaces:
- **Exclusivity** held by 2+ partners (verify scopes don't overlap)
- **MFN** held by 2+ partners (any concession ratchets across all)
- **Validator seat** promised to 2+ partners (capacity / trigger conditions)
- **Gas sponsorship** aggregate dollar exposure across partners
- **Launch-first / first-deploy** promises to 2+ partners (impossible to honor all)
- **Advance notice** held by 3+ partners (every release triggers all of them)

### 5. Render report

`scripts/render_report.py ~/.cache/tempo-contracts/commitments.json` produces a Slack-ready markdown report with two sections:
- **By partner** — per-contract bullets grouped by category
- **By category** — flipped index for cross-partner scanning

Materiality emojis: 🔴 high, 🟡 med, 🟢 low.

### 5b. Render Google Sheet (with Conflicts tab)

```bash
scripts/render_sheet.py
```

Creates a new Google Sheet with two tabs:
- **Commitments** — one row per commitment, filterable by partner/category/materiality
- **Conflicts** — cross-partner conflict groups (from `conflicts.json`),
  expanded to one row per underlying commitment so it can be filtered both ways

### 6. Post to Slack

```bash
scripts/post-to-slack.sh "#calvinonly" ~/.cache/tempo-contracts/report.md
```

Long reports are uploaded as a snippet, short ones posted inline.

### One-shot orchestrator

```bash
scripts/run.sh                       # sync + convert PDFs → text (extraction is done by agent)
scripts/run.sh --dry-run             # detect conflicts + render markdown; no Slack post
scripts/run.sh --post --channel "#gtm"   # detect conflicts, render, post markdown to Slack
scripts/run.sh --sheet               # detect conflicts + create Google Sheet (Commitments + Conflicts tabs)
scripts/run.sh --sheet --sheet-title "Partner Commitments — Q2 2026"
scripts/run.sh --folder <DRIVE_ID>   # scan a different Drive folder
```

## Materiality Rubric

| Materiality | Categories / Triggers |
|----------|----------------------|
| 🔴 high  | Exclusivity, MFN, Validator seat, dollar cap > $50k, hard delivery dates |
| 🟡 med   | SLA / uptime credits, time-bound marketing, advance-notice obligations, dollar cap $5k–$50k |
| 🟢 low   | Reporting / data-sharing boilerplate, standard termination, dollar cap < $5k |

## Re-running

The cache (`~/.cache/tempo-contracts/`) tracks Drive `modified_time` per file. To force a full re-extract:

```bash
rm -rf ~/.cache/tempo-contracts/
scripts/run.sh
```

## Output Schema

See `reference/extraction-schema.json`. Each commitment row:

- `partner` — counterparty name (e.g. "Klarna")
- `contract_file` — source PDF filename
- `category` — one of the 12 taxonomy categories
- `materiality` — `high` | `med` | `low`
- `summary` — one-sentence plain-English description
- `raw_quote` — verbatim contract text
- `page_ref` — page number(s) in source PDF
- `expiry_date` — ISO date if specified, else null
- `dollar_cap` — numeric USD cap if specified, else null
- `notes` — free text for anything that doesn't fit

## Testing

Fixture-based tests live in `reference/fixtures/`:

```bash
scripts/make_fixtures.py             # regenerate fixture PDFs (one-time)
scripts/test_extract.sh              # run extractor against fixtures, diff vs expected.json
```
