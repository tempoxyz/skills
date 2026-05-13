# Commitment Taxonomy

Use exactly one of these category strings per commitment row. If genuinely none fit, use `Other` and explain in `notes`.

## 1. Exclusivity
Tempo is restricted from working with competitors of the partner, or grants the partner exclusive rights in some scope (vertical, geo, channel, time window).

**Example:** "Tempo will not enter into a similar agreement with any other top-5 BNPL provider in North America for 12 months from the Effective Date."

## 2. Gas sponsorship
Tempo agrees to subsidize gas/fees for the partner or their users, often with a dollar cap or time window.

**Example:** "Tempo shall sponsor gas fees for User Transactions originating from Partner's wallet, capped at $250,000 per quarter."

## 3. Validator seat
Tempo grants the partner a validator seat, or commits to grant one if certain conditions are met (e.g., if a competitor receives one).

**Example:** "If Tempo grants a validator seat to any other top-tier exchange, Partner shall receive a validator seat on equivalent terms within 30 days."

## 4. Advance notice
Tempo must give the partner advance notice of feature changes, deprecations, breaking changes, or anything that could impact the partner's integration.

**Example:** "Tempo shall provide Partner with no less than 60 days' written notice of any breaking change to the consensus layer."

## 5. MFN (Most-Favored-Nation)
Tempo guarantees the partner terms at least as favorable as those given to any other counterparty in the same category.

**Example:** "Partner's transaction fee shall at all times be no greater than the lowest transaction fee offered to any other stablecoin issuer."

## 6. Marketing
Co-marketing obligations: joint announcements, logo usage, press release approval, conference appearances, case studies.

**Example:** "Tempo and Partner shall issue a joint press release announcing the partnership within 14 days of the Effective Date."

## 7. SLA / uptime
Service-level commitments: uptime targets, response times, service credits for breach.

**Example:** "Tempo shall maintain 99.95% monthly uptime; failure to meet this threshold entitles Partner to a service credit equal to 5% of the monthly fee per 0.1% of missed uptime."

## 8. Pricing / fee
Discounts, rebates, revenue share, fee waivers, custom pricing tiers.

**Example:** "Partner shall receive a 25% discount on standard transaction fees for the first 24 months."

## 9. Roadmap / feature
Tempo commits to deliver a specific feature, capability, or integration by a specific date.

**Example:** "Tempo shall deliver native USDC bridging functionality by Q2 2026."

## 10. Data / reporting
Tempo agrees to provide regular reports, dashboards, audit access, or specific data feeds to the partner.

**Example:** "Tempo shall provide Partner with monthly transaction volume reports broken down by counterparty type."

## 11. Termination
Notice periods for termination, survival clauses, change-of-control triggers, post-termination obligations.

**Example:** "Either party may terminate this Agreement upon 90 days' written notice; Sections 5, 7, and 9 shall survive termination."

## 12. Other
Anything material that doesn't fit the above. Use `notes` to describe what kind of commitment it is.

---

## Materiality Rubric

| Materiality | Triggers |
|----------|----------|
| 🔴 high  | Exclusivity • MFN • Validator seat • dollar_cap > $50,000 • hard delivery dates with penalties |
| 🟡 med   | SLA / uptime credits • time-bound marketing obligations • advance-notice obligations • dollar_cap $5,000–$50,000 |
| 🟢 low   | Reporting / data-sharing boilerplate • standard termination notice • dollar_cap < $5,000 |

When a single commitment matches multiple materiality rules, take the highest.
