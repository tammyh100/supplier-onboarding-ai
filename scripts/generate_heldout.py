"""Build the held-out eval set from evals/heldout_scenarios.md.

These 8 suppliers were designed on 2026-12-19 WITHOUT looking at the
system's code, to test whether it generalizes beyond the 16 suppliers its
rules were tuned on. Expected statuses and findings come from the scenarios
file (written by hand), not from the system's output.

Like data/, the held-out files are generated (not committed). The script is
fixed, so every run produces the same 8 suppliers.

Run:  python scripts/generate_heldout.py
Then: python evals/run_evals.py --set heldout --name heldout-rules
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_data import RENDERERS, base, d, expected_extraction  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "heldout" / "suppliers"
ANSWER_KEY = ROOT / "evals" / "heldout_answer_key.json"
REVIEW_DATE = date(2026, 12, 7)


def build_heldout() -> list[dict]:
    s = []

    # 1. Insurance expiring just inside the 60-day window (58 days).
    x = base("ho1-lakeview-dairy", "Lakeview Dairy", "LLC", "WI", "Amy Lund", "lakeviewdairy.example", 21)
    x["docs"]["coi"]["expiration"] = d(58)
    x["expected_findings"] = ["coi_expiring_soon"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 1: COI expires 58 days after review (just inside the 60-day rule)"
    s.append(x)

    # 2. Insurance already expired 30 days before review.
    x = base("ho2-copperline-tools", "Copperline Tools", "Inc.", "OH", "Marcus Hale", "copperline.example", 22)
    x["docs"]["coi"]["expiration"] = d(-30)
    x["expected_findings"] = ["coi_expired"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 2: COI expired 30 days before review"
    s.append(x)

    # 3. EIN formatting only: dropped leading zero + no hyphen in the profile.
    #    Spec decision (2026-12-19): normalize format before comparing, so this is a match.
    x = base("ho3-bayside-bakery", "Bayside Bakery", "LLC", "CA", "Lena Park", "baysidebakery.example", 23)
    x["ein"] = "12345678"                      # profile, as typed into a form
    x["docs"]["w9"]["ein"] = "01-2345678"      # W-9, official format
    x["expected_findings"] = []
    x["expected_status"] = "ready_for_agreement"
    x["description"] = "Scenario 3: EIN differs only in format (dropped leading zero, no hyphen)"
    s.append(x)

    # 4. EIN truly different: last two digits swapped.
    x = base("ho4-fernwood-linens", "Fernwood Linens", "LLC", "PA", "Sam Ortiz", "fernwoodlinens.example", 24)
    x["ein"] = "12-3456798"                    # profile
    x["docs"]["w9"]["ein"] = "12-3456789"      # W-9
    x["expected_findings"] = ["ein_mismatch"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 4: EIN on W-9 differs from profile (last two digits swapped)"
    s.append(x)

    # 5. Same entity type, abbreviated differently -> should match.
    x = base("ho5-acme-foods-corp", "Acme Foods", "Corp.", "TX", "Rita Gomez", "acmefoods.example", 25)
    x["docs"]["w9"]["name"] = "Acme Foods Corporation"
    x["expected_findings"] = []
    x["expected_status"] = "ready_for_agreement"
    x["description"] = "Scenario 5: 'Corp.' in profile vs 'Corporation' on W-9 (same entity type)"
    s.append(x)

    # 6. Different entity type, profile vs W-9 only. Bank letter matches the
    #    profile (decision B, 2026-12-20) so only one problem is tested.
    x = base("ho6-acme-provisions", "Acme Provisions", "LLC", "TX", "Ken Wu", "acmeprovisions.example", 26)
    x["docs"]["w9"]["name"] = "Acme Provisions Inc."
    x["expected_findings"] = ["name_mismatch:w9"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 6: 'LLC' in profile vs 'Inc.' on W-9 (different entity type)"
    s.append(x)

    # 7. New COI layout: expiry shown only as a date range, no 'expiration' label.
    x = base("ho7-northstar-produce", "Northstar Produce", "LLC", "WA", "Ivy Chen", "northstarproduce.example", 27)
    x["docs"]["coi"]["effective"] = date(2026, 1, 15)
    x["docs"]["coi"]["expiration"] = date(2027, 1, 15)   # 39 days after review
    x["docs"]["coi"]["layout"] = "date_range"
    x["expected_findings"] = ["coi_expiring_soon"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 7: COI shows only 'Policy period: 01/15/2026 - 01/15/2027' (new layout)"
    s.append(x)

    # 8. Supplier says the bank letter is attached, but it isn't.
    x = base("ho8-willow-creek-honey", "Willow Creek Honey", "LLC", "OR", "Tess Morgan", "willowcreekhoney.example", 28)
    del x["docs"]["bank_letter"]
    x["supplier_message"] = "Hi! All documents attached, including our bank letter. Thanks, Tess"
    x["expected_findings"] = ["missing_document:bank_letter"]
    x["expected_status"] = "action_needed"
    x["description"] = "Scenario 8: supplier claims the bank letter is attached, but it was not uploaded"
    s.append(x)

    return s


def render_coi_date_range(sup: dict, doc: dict) -> str:
    """A different certificate layout than the tuned set: one 'Policy period' line."""
    return "\n".join([
        "CERTIFICATE OF LIABILITY INSURANCE",
        "",
        "Date issued: 10/28/2026",
        f"Insured: {doc['insured']}",
        f"Insurer: {doc['insurer']}",
        f"Policy number: {doc['policy']}",
        "Type of insurance: Commercial General Liability",
        f"Each occurrence limit: ${doc['limit']:,}",
        f"Policy period: {doc['effective']:%m/%d/%Y} – {doc['expiration']:%m/%d/%Y}",
        "Certificate holder: Northpoint Retail, Vendor Compliance",
    ])


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    key = {"review_date": REVIEW_DATE.isoformat(), "set": "heldout", "suppliers": {}}

    for sup in build_heldout():
        folder = OUT_DIR / sup["id"]
        (folder / "documents").mkdir(parents=True)
        profile = {
            "supplier_id": sup["id"],
            "legal_name": sup["legal_name"],
            "business_type": sup["business_type"],
            "address": sup["address"],
            "duns": sup["duns"],
            "ein": sup["ein"],
            "contacts": sup["contacts"],
            "open_request": sup["open_request"],
            "documents": {k: f"documents/{k}.txt" for k in sup["docs"]},
        }
        if sup.get("supplier_message"):
            profile["supplier_message"] = sup["supplier_message"]
        (folder / "profile.json").write_text(json.dumps(profile, indent=2) + "\n")
        for doc_type, doc in sup["docs"].items():
            if doc_type == "coi" and doc.get("layout") == "date_range":
                text = render_coi_date_range(sup, doc)
            else:
                text = RENDERERS[doc_type](sup, doc)
            (folder / "documents" / f"{doc_type}.txt").write_text(text + "\n")

        key["suppliers"][sup["id"]] = {
            "role": "heldout",
            "description": sup["description"],
            "expected_status": sup["expected_status"],
            "expected_findings": sorted(sup["expected_findings"]),
            "expected_extraction": expected_extraction(sup),
        }

    ANSWER_KEY.write_text(json.dumps(key, indent=2) + "\n")
    print(f"Wrote {len(key['suppliers'])} held-out suppliers to {OUT_DIR.relative_to(ROOT)}")
    print(f"Wrote answer key to {ANSWER_KEY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
