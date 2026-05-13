# Extraction Prompt

Use this prompt verbatim (or near-verbatim) when extracting commitments from one contract.

---

You are extracting partner-commitment data from an executed Tempo partner contract.

**Input:** The full text of one contract PDF (with `[page N]` markers).

**Your job:** Find every promise, obligation, restriction, or commitment made by **either party** in the contract. Capture commitments going **both directions**:
- **Tempo → Partner**: things Tempo agreed to do for the counterparty
- **Partner → Tempo**: things the counterparty agreed to do for Tempo
- **Mutual**: identical/parallel commitments both parties make (e.g., "each party shall...")

**Direction tagging (REQUIRED for every row):**
- `tempo_to_partner` — Tempo is the obligor (e.g., "Tempo shall provide...", "Tempo will deliver...")
- `partner_to_tempo` — the counterparty is the obligor (e.g., "Klarna shall integrate...", "Partner agrees to...")
- `mutual` — both parties make the same/parallel commitment (e.g., "Each party shall maintain confidentiality...")

**Taxonomy:** Categorize each commitment as exactly one of:
- Exclusivity
- Gas sponsorship
- Validator seat
- Advance notice
- MFN
- Marketing
- SLA / uptime
- Pricing / fee
- Roadmap / feature
- Data / reporting
- Termination
- Other (use only if nothing else fits; explain in `notes`)

**Materiality:**
- `high` — Exclusivity, MFN, Validator seat, dollar cap > $50,000, hard delivery dates with penalties, default-network designation
- `med` — SLA / uptime credits, time-bound marketing, advance-notice obligations, dollar cap $5,000–$50,000, integration commitments, data-feed obligations
- `low` — Reporting / data-sharing boilerplate, standard termination notice, dollar cap < $5,000

When a commitment matches multiple materiality rules, take the highest.

**For every commitment, emit:**
- `direction` (`tempo_to_partner` | `partner_to_tempo` | `mutual`)
- `category` (string from taxonomy above)
- `materiality` (`high` | `med` | `low`)
- `summary` (1 sentence, plain English, framed from the obligor — "Tempo will..." or "Klarna will..." or "Each party will...")
- `raw_quote` (verbatim contract text, trimmed to the relevant sentence(s))
- `page_ref` (page number from `[page N]` markers, e.g. "3" or "3-4")
- `expiry_date` (ISO date if specified, else null)
- `dollar_cap` (USD number if specified, else null)
- `notes` (free text, required only for `Other`)

**Top-level fields:**
- `partner` (counterparty name as it appears on the contract)
- `contract_file` (source PDF filename — passed to you separately)
- `contract_date` (effective date in ISO format, else null)
- `commitments` (array of commitment objects above)

**Rules:**
1. Quote verbatim. Do not paraphrase the `raw_quote` field.
2. Cite the page number for every commitment.
3. If a clause has multiple distinct commitments (e.g. exclusivity AND pricing), emit one row per commitment.
4. Skip pure recitals, definitions, and boilerplate (governing law, jurisdiction, notices addresses, signature blocks) UNLESS they impose a real obligation.
5. If the contract is silent on a category, do not invent rows for it.
6. **Look for partner-side obligations** under headings like "Partner Obligations", "Customer responsibilities", "Investor agrees", "[PartnerName] shall", "[PartnerName] will" — these are easy to miss.
7. Output **only** valid JSON conforming to `extraction-schema.json`. No prose before or after.

**Few-shot example (two commitment rows, opposite directions):**

```json
[
  {
    "direction": "tempo_to_partner",
    "category": "Gas sponsorship",
    "materiality": "high",
    "summary": "Tempo will sponsor user-transaction gas for Partner up to $250k per quarter.",
    "raw_quote": "Tempo shall sponsor gas fees for User Transactions originating from Partner's wallet, capped at $250,000 per calendar quarter.",
    "page_ref": "5",
    "expiry_date": null,
    "dollar_cap": 250000,
    "notes": null
  },
  {
    "direction": "partner_to_tempo",
    "category": "Other",
    "materiality": "high",
    "summary": "Mesh will display Tempo in a preferred UI position in dropdown menus for end users.",
    "raw_quote": "Display the Tempo network in a preferred position in dropdown menus or comparable UI elements for Mesh end users",
    "page_ref": "4",
    "expiry_date": null,
    "dollar_cap": null,
    "notes": "Default-network / preferred-display obligation."
  }
]
```
