# BUGS.md - Billing bug report (Task 4)

> **Student: read this first.** The original buggy billing code from the
> assessment PDF was **not available** when this file was prepared, so the
> table below is **NOT filled with the real bugs**. The `billing.py` in this
> repo is a clean implementation. Before submission you must:
> 1. Open the original buggy billing code from your PDF.
> 2. For every bug you find, fill one row of the table (location, what was
>    wrong, how you found it, how you fixed it, which test proves the fix).
> 3. Delete this note.

## Bug log (fill from the original code)

| # | File / line (original) | What was wrong | Example of wrong result | Fix | Test that proves it |
|---|------------------------|----------------|-------------------------|-----|---------------------|
| 1 |                        |                |                         |     |                     |
| 2 |                        |                |                         |     |                     |
| 3 |                        |                |                         |     |                     |

## Classes of billing bug this version is protected against

These are common billing mistakes. Each has a test in `tests/test_vps.py`
so they cannot come back silently:

| Risk | How `billing.py` handles it | Test |
|------|-----------------------------|------|
| Float rounding errors (0.1 + 0.2) | All money is `Decimal` | `test_charge_is_decimal_not_float` |
| Python's banker's rounding (2.675 -> 2.67) | `ROUND_HALF_UP` | `test_money_rounds_half_up` |
| Off-by-one at discount boundaries | `>=` on the tier minimum | `test_discount_tier_boundaries` |
| Weight 0.2 kg billed as 0 | Minimum 1 billable kg | `test_minimum_one_kg_billed` |
| Partial kg not rounded up | `math.ceil` | `test_billable_kg_rounds_up_with_minimum_one` |
| GST charged before discount | Discount first, then GST | `test_monthly_bill_applies_discount_before_gst` |
| Other customers / months / retail mixed in | Filtered by name, month, type | `test_monthly_bill_filters_month_customer_and_type` |
| Customer name differs by case/spaces | Compared with `casefold` | same test |
| Negative distance or weight | Rejected with an error | `test_negative_distance_rejected`, `test_bad_weights_rejected` |
| Totals not matching their lines | total = taxable + GST, subtotal = sum of lines | `test_total_equals_sum_of_rounded_lines_plus_gst` |

## How to debug (method to describe in your report / video)
1. Reproduce: run `python vps.py bill --month 2026-11` and compare with a hand calculation.
2. Isolate: call one function, e.g. `billing.parcel_charge(parcel, km)`, in a test.
3. Write a failing test first, fix the code, see the test pass.
4. Run the whole suite (`pytest -v`) to check nothing else broke.
