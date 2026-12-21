# Eval changelog

Each version was scored with `python evals/run_evals.py --name vN` against the
16-supplier answer key (`evals/answer_key.json`), using the free rule-based
extractor. Scores for each version are in `evals/results/history.json`.

| Version | Change | False-ready | Problems caught | Flag precision | Extraction | Email quality |
| --- | --- | --- | --- | --- | --- | --- |
| v1 | First working version | 0% | 84.2% | 72.7% | 98.2% | 70.0% |
| v2 | Read US and long-form dates | 0% | 100% | 90.5% | 100% | 50.0% |
| v3 | Compare legal names ignoring case and punctuation | 0% | 100% | 100% | 100% | 45.5% |
| v4 | Rewrite email lines to use full document names and structured values | 0% | 100% | 100% | 100% | 100% |

## v1: first working version

Error analysis sorted the failures into three types:

1. **Dates in other formats (4 suppliers, 7 errors).** The date reader only
   understood `2027-06-10`. Certificates with `01/15/2027` or `June 10, 2027`
   were unreadable, so their expiry fields went to a human. That caused 4 false
   alarms and hid 3 real expiry problems.
2. **Legal names with different formatting (1 supplier, 2 errors).** "Cedar Ridge
   Home Goods, LLC" and "CEDAR RIDGE HOME GOODS LLC" were flagged as different
   names from "Cedar Ridge Home Goods LLC".
3. **Emails not naming the document (3 emails).** Some lines said "W-9" or
   "certificate" instead of the document's full name.

**Why false-ready stayed at 0% anyway:** the unreadable dates went to a
human instead of being guessed. The guardrail kept bad suppliers from slipping
through, but it cost the reviewer extra work. The fixes below remove that work
without weakening the guardrail.

## v2: read US and long-form dates

Fixed the most common failure type first. Recall went to 100% and the date
false alarms disappeared. The blurry Atlas Outdoor certificate still correctly
goes to a human, because its digits are garbled.

Email quality dropped from 70% to 50%. The emails didn't get worse: the agent
now catches 3 more expiry problems, so it drafts 3 more emails, and those
expiry lines had the naming problem from type 3.

## v3: compare legal names ignoring case and punctuation

Names are now compared after removing case, punctuation and extra spaces, but
the entity type is kept. "Sunrise Foods Inc." still does not match "Sunrise
Foods LLC", because those are different legal entities. Flag precision went to
100%.

(Email quality moved from 50% to 45.5% only because the Cedar Ridge
name-mismatch email no longer exists, which changed the denominator.)

## v4: rewrite email lines

Every request line now uses the document's full name, exactly as the supplier
sees it in the portal, and is built from structured values (dates, amounts)
instead of reworded text. Email quality went to 100%.

## Held-out set (2026-12-20)

8 new suppliers, designed on 2026-12-19 without looking at the code
(`evals/heldout_scenarios.md`), built by `scripts/generate_heldout.py` and
scored once:

`python evals/run_evals.py --set heldout --name heldout-rules`
`python evals/run_evals.py --set heldout --extractor ai --name heldout-haiku`

| Extractor | False-ready | Problems caught | Flag precision | Status accuracy | Extraction |
| --- | --- | --- | --- | --- | --- |
| Rules | 0% | 83.3% | 71.4% | 87.5% | 99.1% |
| Claude Haiku 5.5 | 0% | 100% | 85.7% | 87.5% | 100% |

For comparison, both scored 100% on the 16 tuned suppliers. The drop is the
gap between "fits the data it was tuned on" and "works on new documents."

**False-ready held at 0% with both extractors.** No problem supplier was
marked ready. When the system was unsure, it sent the case to a person.

Error analysis:

1. **New certificate layout (scenario 7, rules only).** The certificate showed
   only "Policy period: 01/15/2026 – 01/15/2027", with no "expiration" label.
   The rules found no expiry date and gave it 0% confidence, so it went to a
   human check instead of being guessed. Safe, but it missed that the
   certificate expires in 39 days. Haiku read the date range correctly and
   flagged it as expiring soon.
2. **EIN formatting (scenario 3, both extractors).** The profile had
   "12345678" and the W-9 had "01-2345678": the same EIN with a dropped
   leading zero and no hyphen. Both extractors read the values correctly, but
   the check compares them as-is and flagged a mismatch. This is a missing
   business rule, not an extraction problem, so a better model can't fix it.

**What this means for the model recommendation:** scenario 7 is exactly the
case the "rules first, Haiku as fallback" design is for. Rules returned 0%
confidence, which would trigger the Haiku fallback, and Haiku got it right.
The EIN issue needs a fix in the checks: normalize EINs (remove hyphens and
spaces, restore a dropped leading zero) before comparing. That's the next
version.

## Limits of these numbers

- **The rules were tuned on the same 16 suppliers they are scored on.** 100% here
  shows the fixes worked, not that the system will score 100% on new documents.
  See the held-out results above.
  The next step is a held-out set: new suppliers written without looking at the
  code, scored once.
- The email checklist is automatic and checks facts and format, not tone. A human
  read of the drafts is still worth doing.
- The AI extractors were scored on 2026-12-07 (`scripts/compare_models.py`):
  Claude Haiku 5.5 and Sonnet 5.5 also scored 100% on every metric, so this
  set is too clean to tell the options apart. See the README's Model choice
  section and `evals/results/model_comparison.md`.
