"""Billing for Vaigai Parcel Service (VPS) - Task 4 (fixed billing module).

Rules
-----
* Parcel charge = base fee + rate/kg x billable kg + rate/km x route km
  + service extra fee (see models.py). Rounded to 2 decimals, half up.
* Business monthly bill: sum of parcel charges (subtotal), then a volume
  discount, then 18% GST on the discounted amount.
* All money is Decimal - never float - so totals are exact.
"""

from decimal import Decimal, ROUND_HALF_UP

GST_RATE = Decimal("0.18")
# (minimum subtotal, discount rate) - checked from the highest tier down.
DISCOUNT_TIERS = (
    (Decimal("3000"), Decimal("0.10")),
    (Decimal("1000"), Decimal("0.05")),
)
CENT = Decimal("0.01")


def money(value):
    """Round a Decimal/number to 2 places, half up (Rs. 0.005 -> 0.01)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def parcel_charge(parcel, distance_km):
    """Rounded charge for one parcel travelling `distance_km`."""
    return money(parcel.base_charge(distance_km))


def discount_rate(subtotal):
    """Volume discount rate for a monthly subtotal (Decimal 0 to 0.10)."""
    for minimum, rate in DISCOUNT_TIERS:
        if subtotal >= minimum:   # exactly on the boundary earns the discount
            return rate
    return Decimal("0")


def month_of(parcel):
    """'YYYY-MM' string for a parcel's booking date."""
    return parcel.booking_date.strftime("%Y-%m")


def monthly_bill(customer, items, month):
    """Build the bill for one business customer for one month.

    `items` is an iterable of (parcel, distance_km). Parcels from other
    customers, other months, or retail customers are ignored.
    Returns a dict (lines, subtotal, discount_rate, discount, taxable,
    gst, total) - or None when the customer has no parcels that month.
    """
    wanted = " ".join(customer.split()).casefold()
    lines = []
    for parcel, distance_km in items:
        if not parcel.is_business or parcel.booking_date is None:
            continue
        if parcel.customer.casefold() != wanted or month_of(parcel) != month:
            continue
        lines.append({
            "parcel_id": parcel.parcel_id,
            "date": parcel.booking_date.isoformat(),
            "route": f"{parcel.origin} -> {parcel.destination}",
            "service": parcel.SERVICE,
            "weight_kg": parcel.weight_kg,
            "distance_km": distance_km,
            "charge": parcel_charge(parcel, distance_km),
        })
    if not lines:
        return None
    lines.sort(key=lambda line: (line["date"], line["parcel_id"]))
    subtotal = sum((line["charge"] for line in lines), Decimal("0"))
    rate = discount_rate(subtotal)
    discount = money(subtotal * rate)
    taxable = subtotal - discount
    gst = money(taxable * GST_RATE)
    return {
        "customer": customer,
        "month": month,
        "lines": lines,
        "subtotal": subtotal,
        "discount_rate": rate,
        "discount": discount,
        "taxable": taxable,
        "gst": gst,
        "total": taxable + gst,
    }


def format_bill(bill):
    """Printable text version of a bill dict."""
    out = [
        "=" * 72,
        f"VAIGAI PARCEL SERVICE - Monthly Bill {bill['month']}",
        f"Customer: {bill['customer']}",
        "=" * 72,
        f"{'Parcel':<9}{'Date':<12}{'Route':<34}{'Service':<9}{'Rs.':>8}",
        "-" * 72,
    ]
    for line in bill["lines"]:
        out.append(f"{line['parcel_id']:<9}{line['date']:<12}"
                   f"{line['route']:<34}{line['service']:<9}"
                   f"{line['charge']:>8}")
    out += [
        "-" * 72,
        f"{'Subtotal':<63}{bill['subtotal']:>9}",
        f"{'Discount (' + str((bill['discount_rate'] * 100).normalize()) + '%)':<63}"
        f"{('-' if bill['discount'] else '') + str(bill['discount']):>9}",
        f"{'GST (18%)':<63}{bill['gst']:>9}",
        f"{'TOTAL PAYABLE':<63}{bill['total']:>9}",
        "=" * 72,
    ]
    return "\n".join(out)
