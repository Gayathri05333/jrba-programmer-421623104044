#!/usr/bin/env python3
"""Vaigai Parcel Service (VPS) command-line tool - Task 3.

Commands
--------
  python vps.py validate [--bookings FILE] [--roads FILE] [--out FILE]
  python vps.py route FROM TO [--roads FILE]
  python vps.py quote FROM TO --weight KG --service NAME [--roads FILE]
  python vps.py bill --month YYYY-MM [--customer NAME] [--bookings FILE]

Exit codes: 0 success, 1 bad input or missing file, 2 wrong command usage.
"""

import argparse
import csv
import difflib
import re
import sys
from collections import namedtuple
from datetime import date
from pathlib import Path

import algorithms
import billing
import models

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_ROADS = DATA_DIR / "roads.csv"
DEFAULT_BOOKINGS = DATA_DIR / "bookings.csv"

TOWN_ALIASES = {
    "trichy": "Tiruchirappalli",
    "tiruchi": "Tiruchirappalli",
    "trichirappalli": "Tiruchirappalli",
    "tanjore": "Thanjavur",
    "kumbakkonam": "Kumbakonam",
}
SERVICE_ALIASES = {
    "std": "standard", "regular": "standard",
    "exp": "express", "fast": "express",
    "eco": "economy", "budget": "economy",
}
BOOKING_COLUMNS = ["parcel_id", "booking_date", "customer", "customer_type",
                   "origin", "destination", "weight_kg", "service"]

Result = namedtuple("Result", "valid rejects fixes")


class VPSError(Exception):
    """A problem the user should be told about (not a crash)."""


# --------------------------------------------------------------------------
# Small cleaning helpers
# --------------------------------------------------------------------------
def clean_text(raw):
    """Trim and collapse repeated spaces: '  Anbu   Stores ' -> 'Anbu Stores'."""
    return " ".join((raw or "").split())


def normalise_service(raw):
    """Map a messy service name to 'standard'/'express'/'economy' or None."""
    key = clean_text(raw).casefold()
    if not key:
        return None
    key = SERVICE_ALIASES.get(key, key)
    if key in models.PARCEL_TYPES:
        return key
    close = difflib.get_close_matches(key, list(models.PARCEL_TYPES), n=1,
                                      cutoff=0.8)  # fixes typos like 'Expres'
    return close[0] if close else None


def normalise_town(raw, towns):
    """Return the official town name, or None if it is not a known town."""
    key = clean_text(raw).casefold()
    if not key:
        return None
    lookup = {town.casefold(): town for town in towns}
    if key in TOWN_ALIASES and TOWN_ALIASES[key].casefold() in lookup:
        return lookup[TOWN_ALIASES[key].casefold()]
    if key in lookup:
        return lookup[key]
    close = difflib.get_close_matches(key, list(lookup), n=1, cutoff=0.85)
    return lookup[close[0]] if close else None


def parse_weight(raw):
    """'12', '6.5', '22 kg' -> float. Raises ValueError with a clear reason."""
    text = clean_text(raw).casefold()
    if not text:
        raise ValueError("missing weight")
    if text.endswith("kg"):
        text = text[:-2].strip()
    try:
        weight = float(text)
    except ValueError:
        raise ValueError(f"weight is not a number: {raw.strip()!r}") from None
    if weight != weight or weight in (float("inf"), float("-inf")):
        raise ValueError("weight must be a finite number")
    if weight <= 0:
        raise ValueError(f"weight must be positive: {weight}")
    return weight


def parse_date(raw):
    try:
        return date.fromisoformat(clean_text(raw))
    except ValueError:
        raise ValueError(f"bad date (use YYYY-MM-DD): {raw.strip()!r}") from None


# --------------------------------------------------------------------------
# File handling
# --------------------------------------------------------------------------
def _open_csv(path, required):
    """Open a CSV (utf-8, tolerating an Excel BOM) and check its columns."""
    path = Path(path)
    if not path.is_file():
        raise VPSError(f"file not found: {path}")
    handle = open(path, newline="", encoding="utf-8-sig")
    reader = csv.DictReader(handle)
    header = [clean_text(name).casefold() for name in (reader.fieldnames or [])]
    missing = [col for col in required if col not in header]
    if missing:
        handle.close()
        raise VPSError(f"{path.name} is missing column(s): {', '.join(missing)}")
    reader.fieldnames = header
    return handle, reader


def load_roads(path=DEFAULT_ROADS):
    """Read roads.csv and return the town graph."""
    handle, reader = _open_csv(path, ["town_a", "town_b", "distance_km"])
    edges = []
    with handle:
        for line_no, row in enumerate(reader, start=2):
            a, b = clean_text(row["town_a"]), clean_text(row["town_b"])
            if not (a or b or clean_text(row["distance_km"])):
                continue
            try:
                km = float(row["distance_km"])
                if km.is_integer():
                    km = int(km)
                edges.append((a, b, km))
            except (TypeError, ValueError):
                raise VPSError(f"{Path(path).name} line {line_no}: "
                               f"bad distance {row['distance_km']!r}") from None
    try:
        return algorithms.build_graph(edges)
    except ValueError as err:
        raise VPSError(f"{Path(path).name}: {err}") from None


def read_bookings(path, towns):
    """Read and clean bookings. Returns Result(valid, rejects, fixes).

    valid   - list of Parcel objects
    rejects - list of (line_number, parcel_id, reason)
    fixes   - list of human-readable auto-corrections that were applied
    """
    handle, reader = _open_csv(path, BOOKING_COLUMNS)
    valid, rejects, fixes = [], [], []
    seen_ids = set()
    with handle:
        for line_no, row in enumerate(reader, start=2):
            if not any(clean_text(v) for v in row.values() if v is not None):
                continue  # completely blank line
            pid = clean_text(row["parcel_id"]).upper()

            def reject(reason):
                rejects.append((line_no, pid or "(none)", reason))

            if not pid:
                reject("missing parcel_id")
                continue
            if pid in seen_ids:
                reject("duplicate parcel_id (first booking kept)")
                continue
            try:
                booking_date = parse_date(row["booking_date"])
                weight = parse_weight(row["weight_kg"])
            except ValueError as err:
                reject(str(err))
                continue

            origin = normalise_town(row["origin"], towns)
            destination = normalise_town(row["destination"], towns)
            if origin is None:
                reject(f"unknown origin town: {clean_text(row['origin'])!r}")
                continue
            if destination is None:
                reject(f"unknown destination town: {clean_text(row['destination'])!r}")
                continue
            service = normalise_service(row["service"])
            if service is None:
                reject(f"unknown service: {clean_text(row['service'])!r}")
                continue

            for label, raw, fixed in (
                    ("origin", row["origin"], origin),
                    ("destination", row["destination"], destination)):
                if clean_text(raw) != fixed:
                    fixes.append(f"line {line_no} {pid}: {label} "
                                 f"{clean_text(raw)!r} -> {fixed!r}")
            if clean_text(row["service"]).casefold() != service:
                fixes.append(f"line {line_no} {pid}: service "
                             f"{clean_text(row['service'])!r} -> {service!r}")

            try:
                parcel = models.create_parcel(
                    service,
                    parcel_id=pid,
                    customer=row["customer"],
                    customer_type=row["customer_type"],
                    origin=origin,
                    destination=destination,
                    weight_kg=weight,
                    booking_date=booking_date,
                )
            except models.InvalidParcelError as err:
                reject(str(err))
                continue
            seen_ids.add(pid)
            valid.append(parcel)
    return Result(valid, rejects, fixes)


def write_clean_csv(parcels, path):
    """Save accepted parcels to a tidy CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(BOOKING_COLUMNS)
        for p in parcels:
            writer.writerow([p.parcel_id, p.booking_date.isoformat(),
                             p.customer, p.customer_type.title(), p.origin,
                             p.destination, p.weight_kg, p.SERVICE])


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
def distance_for(graph, parcel, cache):
    """Shortest km for a parcel's route, remembering answers in `cache`."""
    key = (parcel.origin, parcel.destination)
    if key not in cache:
        cache[key] = algorithms.shortest_route(graph, *key)[0]
    return cache[key]


def cmd_validate(args):
    graph = load_roads(args.roads)
    result = read_bookings(args.bookings, graph)
    total = len(result.valid) + len(result.rejects)
    print(f"Bookings checked : {total}")
    print(f"Accepted         : {len(result.valid)}")
    print(f"Rejected         : {len(result.rejects)}")
    if result.fixes:
        print("\nAuto-corrections:")
        for fix in result.fixes:
            print(f"  {fix}")
    if result.rejects:
        print("\nRejected rows:")
        for line_no, pid, reason in result.rejects:
            print(f"  line {line_no:<3} {pid:<9} {reason}")
    if args.out:
        write_clean_csv(result.valid, args.out)
        print(f"\nClean file written to {args.out}")
    return 0


def cmd_route(args):
    graph = load_roads(args.roads)
    origin = normalise_town(args.origin, graph)
    destination = normalise_town(args.destination, graph)
    for raw, town in ((args.origin, origin), (args.destination, destination)):
        if town is None:
            raise VPSError(f"unknown town: {raw!r}. Known towns: "
                           f"{', '.join(sorted(graph))}")
    try:
        km, path = algorithms.shortest_route(graph, origin, destination)
    except algorithms.NoRouteError as err:
        raise VPSError(str(err)) from None
    print(f"Shortest route: {' -> '.join(path)}")
    print(f"Distance      : {km} km")
    return 0


def cmd_quote(args):
    graph = load_roads(args.roads)
    origin = normalise_town(args.origin, graph)
    destination = normalise_town(args.destination, graph)
    service = normalise_service(args.service)
    if origin is None or destination is None:
        raise VPSError("unknown origin or destination town")
    if service is None:
        raise VPSError(f"unknown service: {args.service!r} "
                       f"(use standard, express or economy)")
    try:
        parcel = models.create_parcel(
            service, parcel_id="QUOTE", customer="Quote", origin=origin,
            destination=destination, weight_kg=args.weight)
        km, path = algorithms.shortest_route(graph, origin, destination)
    except (models.InvalidParcelError, algorithms.NoRouteError) as err:
        raise VPSError(str(err)) from None
    charge = billing.parcel_charge(parcel, km)
    print(f"Route   : {' -> '.join(path)} ({km} km)")
    print(f"Service : {parcel.SERVICE} ({parcel.delivery_promise()})")
    print(f"Weight  : {parcel.weight_kg} kg (billed as {parcel.billable_kg} kg)")
    print(f"Charge  : Rs. {charge}")
    return 0


def cmd_bill(args):
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month):
        raise VPSError("month must look like YYYY-MM, for example 2026-11")
    graph = load_roads(args.roads)
    result = read_bookings(args.bookings, graph)
    cache = {}
    items = [(p, distance_for(graph, p, cache)) for p in result.valid]

    names = {}  # one display name per customer, grouped ignoring case
    for parcel, _ in items:
        if parcel.is_business and billing.month_of(parcel) == args.month:
            names.setdefault(parcel.customer.casefold(), parcel.customer)
    if args.customer:
        wanted = clean_text(args.customer).casefold()
        if wanted not in names:
            raise VPSError(f"no business bookings for {args.customer!r} "
                           f"in {args.month}")
        names = {wanted: names[wanted]}
    if not names:
        print(f"No business bookings found for {args.month}.")
        return 0

    grand_total = 0
    for name in sorted(names.values(), key=str.casefold):
        bill = billing.monthly_bill(name, items, args.month)
        print(billing.format_bill(bill))
        print()
        grand_total += bill["total"]
    if len(names) > 1:
        print(f"Customers billed: {len(names)}   "
              f"Grand total: Rs. {billing.money(grand_total)}")
    if result.rejects:
        print(f"Note: {len(result.rejects)} booking row(s) were rejected and "
              f"are NOT billed. Run 'python vps.py validate' to see why.")
    return 0


# --------------------------------------------------------------------------
# Command-line wiring
# --------------------------------------------------------------------------
def build_parser():
    parser = argparse.ArgumentParser(
        prog="vps.py", description="Vaigai Parcel Service tool")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_roads(p):
        p.add_argument("--roads", default=DEFAULT_ROADS,
                       help="roads CSV (default: data/roads.csv)")

    def add_bookings(p):
        p.add_argument("--bookings", default=DEFAULT_BOOKINGS,
                       help="bookings CSV (default: data/bookings.csv)")

    p = sub.add_parser("validate", help="check and clean the bookings file")
    add_roads(p)
    add_bookings(p)
    p.add_argument("--out", help="write the accepted rows to this CSV")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("route", help="shortest van route between two towns")
    p.add_argument("origin")
    p.add_argument("destination")
    add_roads(p)
    p.set_defaults(func=cmd_route)

    p = sub.add_parser("quote", help="price one parcel")
    p.add_argument("origin")
    p.add_argument("destination")
    p.add_argument("--weight", type=float, required=True, help="weight in kg")
    p.add_argument("--service", required=True,
                   help="standard, express or economy")
    add_roads(p)
    p.set_defaults(func=cmd_quote)

    p = sub.add_parser("bill", help="monthly bill for business customers")
    p.add_argument("--month", required=True, help="YYYY-MM")
    p.add_argument("--customer", help="bill only this customer")
    add_roads(p)
    add_bookings(p)
    p.set_defaults(func=cmd_bill)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except VPSError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
