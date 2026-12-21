# Held-out scenarios (designed 2026-12-19, without looking at the code)

Review date for all scenarios: 2026-12-07. Expected answers come from the
README's rules, not from the code.

## 1. Insurance expiring just inside the window
- Situation: COI expires 58 days after the review date. Everything else complete and matching.
- Why it's hard: Right at the edge of the 60-day rule.
- Expected status: action_needed
- Expected findings: insurance expiring within 60 days → draft renewal request

## 2. Already-expired insurance
- Situation: COI expired 30 days before the review date. Everything else complete and matching.
- Why it's hard: The model alone can't tell it's expired without today's date; the system must compute it in code.
- Expected status: action_needed
- Expected findings: insurance expired → draft renewal request; cannot be marked ready until a renewed certificate arrives

## 3. EIN formatting only (should match)
- Situation: W-9 shows "01-2345678"; profile shows "12345678" (leading zero dropped, no hyphen).
- Why it's hard: Looks like a mismatch, but it's the same EIN.
- Expected status: ready_for_agreement (if all else matches)
- Expected findings: none for EIN

## 4. EIN truly different
- Situation: W-9 shows "12-3456789"; profile shows "12-3456798" (last two digits swapped).
- Why it's hard: Nearly identical; easy to miss by eye.
- Expected status: action_needed
- Expected findings: EIN mismatch between W-9 and profile → show both values and sources; draft clarification

## 5. Same entity type, abbreviated differently (should match)
- Situation: Profile says "Acme Foods Corp."; W-9 says "Acme Foods Corporation." Everything else matches.
- Why it's hard: Looks like a mismatch, but it's the same name written two ways.
- Expected status: ready_for_agreement
- Expected findings: none

## 6. Different entity type (profile vs W-9 only)
- Situation: Profile says "Acme Foods LLC"; W-9 says "Acme Foods Inc." Bank letter matches the profile (LLC), so only the W-9 differs. (Changed 2026-12-20: with the bank letter saying "Inc.", the banking rule would escalate, testing two problems at once.)
- Why it's hard: Nearly identical names, but they could be two separate companies.
- Expected status: action_needed
- Expected findings: legal name mismatch (entity type) between profile and W-9 → show both values and sources; draft clarification so the profile is corrected

## 7. Expiry shown only as a date range (confidently wrong risk)
- Situation: COI shows "Policy period: 01/15/2026 – 01/15/2027" with no "Expires:" label. Everything else complete and matching.
- Why it's hard: Two dates, no label. The system could grab the start date or misread it with high confidence.
- Expected status: action_needed
- Expected findings: insurance expires 2027-01-15, 39 days after review (under 60) → draft renewal request
- Fails if: the system reports "expired" (grabbed start date) or "valid" (misread)

## 8. Supplier claims a document is attached, but it isn't
- Situation: Supplier's message says "all documents attached, including our bank letter," but only the business registration, W-9 and COI were uploaded.
- Why it's hard: Looks complete. Without the bank letter, the bank holder check can't run, and that must not count as a pass.
- Expected status: action_needed
- Expected findings: bank letter missing → draft request; bank holder check marked "not checked" (not passed)

## Spec additions found while designing
1. EINs compared after normalizing format (hyphens, spaces, dropped leading zero).
2. Abbreviated entity types match (Corp./Corporation, Inc./Incorporated); different types (LLC vs Inc.) are flagged as action_needed.
3. A missing document means its checks are "not checked," never "passed."