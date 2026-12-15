<<<<<<< HEAD
# Vaigai Parcel Service (VPS)

Small Python tool for a courier company based in Tiruchirappalli. It cleans
the daily bookings CSV, prices every parcel, finds the shortest van route
between towns and prints monthly bills for business customers.

* Python 3.10+, **standard library only** (plus `pytest` for tests)
* Register number: 421623104044

## Setup
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate        Mac/Linux:  source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the tool
```bash
python vps.py validate                        # check/clean data/bookings.csv
python vps.py validate --out data/clean.csv   # also save the accepted rows
python vps.py route Trichy Ariyalur           # shortest route
python vps.py quote Trichy Karur --weight 3.2 --service express
python vps.py bill --month 2026-11            # all business customers
python vps.py bill --month 2026-11 --customer "Anbu Stores"
python bench.py                               # speed comparison (Task 1)
```
Exit codes: `0` success, `1` bad input / missing file, `2` wrong usage.

### Sample output
```
$ python vps.py route Trichy Ariyalur
Shortest route: Tiruchirappalli -> Lalgudi -> Ariyalur
Distance      : 75 km
```

## Run the tests
```bash
pytest -v
```
GitHub Actions runs the same tests on Python 3.10, 3.11 and 3.12 for every push.

## Project layout
| File | Task | Purpose |
|------|------|---------|
| `algorithms.py` | 1 | Dijkstra, duplicates, searching, sorting, top-k |
| `COMPLEXITY.md` | 1 | Big-O analysis and benchmark results |
| `bench.py` | 1 | Timing experiments |
| `models.py` | 2 | `Parcel` base class + Standard/Express/Economy |
| `vps.py` | 3 | CSV reading/cleaning and command-line interface |
| `billing.py` | 4 | Charges, volume discount, GST, monthly bill |
| `BUGS.md` | 4 | Bug log for the old billing code |
| `tests/test_vps.py` | 4 | pytest suite |
| `.github/workflows/tests.yml` | 4 | Continuous integration |
| `data/roads.csv`, `data/bookings.csv` | 3 | Sample data (12 towns, messy bookings) |

## Pricing rules
| Service | Base fee | per kg | per km | Extra | Max kg |
|---------|---------:|-------:|-------:|------:|-------:|
| Standard | 30 | 10 | 0.50 | - | 50 |
| Express | 60 | 18 | 0.90 | 25 priority fee | 50 |
| Economy | 20 | 7 | 0.30 | - | 25 |

Weight is rounded **up** to whole kg (minimum 1 kg). Monthly business bill:
subtotal, then 5% discount from Rs. 1000 or 10% from Rs. 3000, then 18% GST.

## How messy bookings are handled
Extra spaces trimmed; town aliases (Trichy, Tanjore); service typos fixed
(`Expres` -> Express); weights like `22 kg` accepted. Rows are **rejected**
(with a reason) for: missing/duplicate parcel number, missing/negative/non-numeric
weight, bad date, unknown town or service, same origin and destination, or
weight above the service limit.

## Assumptions
The towns, distances, prices and discount tiers above are the values used in this
repository. Change the constants in `models.py` / `billing.py` and the data
files if your requirements differ; the tests will tell you what to update.
=======
# jrba-programmer-421623104044
>>>>>>> 1cff5bf8a02e2ef1e437798f16e196a956e8afb4
