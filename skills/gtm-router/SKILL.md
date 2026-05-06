---
name: gtm-router
description: Route GTM threads to the right owner. Use when someone in Slack asks "who should handle this", "who owns this", "who should be looped in", "route this lead", "loop in the right person", "who covers [region/segment]", or mentions a company and needs to know the right GTM contact.
---

# GTM Router

Identifies the right GTM team member for a company or lead based on
existing Attio ownership or the coverage matrix, then loops them in.

## Tools used

- **Slack** — read the thread for context, reply with the routing
- **Attio** — search for existing deals/companies to check current ownership
- **Web fetch** — pull the canonical coverage matrix from GitHub
- **Web search** — enrich company info if region/sector is unclear

## Workflow

### Step 1 — Read the thread
Read the full Slack thread (not just the triggering message) to identify:
- The **company name** being discussed
- Any explicit signals about region, sector, or segment
- Whether the asker already suspects who should own it

### Step 2 — Check Attio for an existing owner
Search Attio for the company name:
- If a **Deal** exists with a `Deal owner` assigned → that's your answer.
  Reply with the owner and note "they're already working this in Attio."
- If a Deal exists but owner is empty → proceed to Step 3.
- If no Deal exists → proceed to Step 3.

### Step 3 — Determine company attributes
Figure out:
- **Region**: HQ / primary market → NAMR, LATAM, APAC, MENA/Europe/Africa
- **Sector**: Payouts/Payroll, Neobank/Remittance, Tradfi, Other
- **Category**: Payouts, Payroll, B2C/B2B Neobank, Banks, Cards,
  Asset Managers, Agentic, Pre-funding
- **Segment**: Enterprise vs Midmarket
- **Ecosystem partner?**: wallets, money movement, defi, on/offramps →
  skip region, use the Ecosystem table instead.

Sources (in priority order):
1. Explicit signals in the thread
2. Attio company record (if it exists)
3. Web search on the company name

If you still can't determine region or sector after all three, go to
Step 6 (ask a clarifying question).

### Step 4 — Fetch the coverage matrix
GET `https://raw.githubusercontent.com/tempoxyz/gtm-knowledge/main/team-coverage.md`

If the fetch fails, tell the user:
"I couldn't reach the coverage doc — @nischay can you route this one?"

### Step 5 — Match and reply
Find the row that fits the company's region/sector/category/segment
(or the Ecosystem table for ecosystem partners).

Reply **in the thread** with:

👀 @owner — looping you in

If the cell is explicitly unassigned:

👀 @nischay — ownership pending for [region/sector]

### Step 6 — Handle ambiguity
If there are multiple plausible matches or you're missing a key signal,
ask **one** focused clarifying question. Examples:
- "Is [company] primarily APAC or NAMR?"
- "Would you classify this as a neobank or a payouts use case?"

Do NOT guess when two owners are equally likely.

## Rules

- **Attio is source of truth for existing deals.** Always check it first.
- **Never invent owners.** If the matrix doesn't have a clear match, ask.
- **Cite your source** if anyone asks: "per team-coverage.md" or
  "per the deal in Attio."
- **One clarifying question max.** If you need two signals, ask for both
  in one message.
- **Don't re-route owned deals.** If Attio already has an active owner,
  route to them even if the coverage matrix says someone else. The matrix
  is for new leads; Attio reflects what's actually happening.
