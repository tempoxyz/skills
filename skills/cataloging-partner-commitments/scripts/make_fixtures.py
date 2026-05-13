#!/usr/bin/env python3
"""Generate fake partner-contract PDFs for testing the extractor.

Writes 4 PDFs into reference/fixtures/, each covering one or more
commitment categories with verbatim phrasings the extractor should pick up.

Usage:
  make_fixtures.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

FIXTURES = Path(__file__).resolve().parent.parent / "reference" / "fixtures"


def build_pdf(filename: str, title: str, sections: list[tuple[str, str]]):
    out = FIXTURES / filename
    doc = SimpleDocTemplate(str(out), pagesize=LETTER, title=title)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 18)]
    for heading, body in sections:
        story.append(Paragraph(heading, styles["Heading2"]))
        story.append(Paragraph(body, styles["BodyText"]))
        story.append(Spacer(1, 12))
        if heading.endswith("[NEWPAGE]"):
            story.append(PageBreak())
    doc.build(story)
    print(f"  ✓ {out.name}")


def main():
    FIXTURES.mkdir(parents=True, exist_ok=True)

    # --- Fixture 1: Acme — multi-category, "messy" contract ---
    build_pdf(
        "2025-08-01 - Acme - Design Partner Agreement.pdf",
        "Design Partner Agreement: Tempo and Acme Corp",
        [
            ("1. Effective Date", "This Agreement is effective as of August 1, 2025 (the &quot;Effective Date&quot;)."),
            ("2. Exclusivity",
             "Tempo shall not enter into a similar agreement with any other top-5 buy-now-pay-later provider in North America for a period of 12 months from the Effective Date."),
            ("3. Gas Sponsorship",
             "Tempo shall sponsor gas fees for User Transactions originating from Acme&apos;s wallet, capped at $250,000 per calendar quarter."),
            ("4. MFN [NEWPAGE]",
             "Acme&apos;s transaction fee shall at all times be no greater than the lowest transaction fee offered to any other partner in the same vertical."),
            ("5. Marketing",
             "The parties shall issue a joint press release announcing the partnership within 14 days of the Effective Date."),
            ("6. Termination",
             "Either party may terminate this Agreement upon 90 days&apos; written notice to the other party."),
        ],
    )

    # --- Fixture 2: Globex — validator seat + advance notice ---
    build_pdf(
        "2025-09-15 - Globex - Infrastructure Partner Agreement.pdf",
        "Infrastructure Partner Agreement: Tempo and Globex Inc",
        [
            ("1. Effective Date", "This Agreement is effective as of September 15, 2025."),
            ("2. Validator Seat",
             "If Tempo grants a validator seat to any other top-tier digital asset exchange, Globex shall receive a validator seat on equivalent terms within 30 days."),
            ("3. Advance Notice",
             "Tempo shall provide Globex with no less than 60 days&apos; written notice of any breaking change to the consensus layer that would impact Globex&apos;s integration."),
            ("4. SLA",
             "Tempo shall maintain 99.95% monthly uptime; failure to meet this threshold entitles Globex to a service credit equal to 5% of the monthly fee per 0.1% of missed uptime."),
            ("5. Reporting",
             "Tempo shall provide Globex with monthly transaction volume reports broken down by counterparty type."),
        ],
    )

    # --- Fixture 3: Initech — pricing + roadmap ---
    build_pdf(
        "2025-10-10 - Initech - Launch Partner Agreement.pdf",
        "Launch Partner Agreement: Tempo and Initech LLC",
        [
            ("1. Effective Date", "This Agreement is effective as of October 10, 2025."),
            ("2. Pricing",
             "Initech shall receive a 25% discount on standard transaction fees for the first 24 months following the Effective Date."),
            ("3. Roadmap Commitment",
             "Tempo shall deliver native USDC bridging functionality by June 30, 2026, failing which Initech may terminate this Agreement without penalty."),
            ("4. Co-Marketing",
             "Tempo shall feature Initech in at least two (2) conference keynote announcements during calendar year 2026."),
        ],
    )

    # --- Fixture 4: Hooli — one-pager, low-materiality only ---
    build_pdf(
        "2025-11-05 - Hooli - Letter of Intent.pdf",
        "Letter of Intent: Tempo and Hooli",
        [
            ("1. Purpose", "This non-binding Letter of Intent outlines the parties&apos; intent to enter into a Design Partner Agreement."),
            ("2. Reporting",
             "Tempo shall provide Hooli with weekly status updates on integration progress."),
            ("3. Termination",
             "Either party may terminate this LOI at any time upon written notice."),
        ],
    )


if __name__ == "__main__":
    main()
