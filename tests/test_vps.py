"""Automated tests for Vaigai Parcel Service. Run with:  pytest -v"""

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

# Make the project root importable no matter where pytest is started from.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import algorithms  # noqa: E402
import billing  # noqa: E402
import models  # noqa: E402
import vps  # noqa: E402

ROADS = Path(__file__).resolve().parent.parent / "data" / "roads.csv"
BOOKINGS = Path(__file__).resolve().parent.parent / "data" / "bookings.csv"


@pytest.fixture
def graph():
    return vps.load_roads(ROADS)


def make(cls=models.StandardParcel, **overrides):
    fields = dict(parcel_id="P1", customer="Anbu Stores", origin="Karur",
                  destination="Namakkal", weight_kg=2,
                  booking_date=date(2026, 11, 1), customer_type="business")
    fields.update(overrides)
    return cls(**fields)


# ========================= Task 1: algorithms ==============================
class TestGraphAndRoutes:
    def test_build_graph_is_undirected(self):
        g = algorithms.build_graph([("A", "B", 5)])
        assert g["A"]["B"] == 5 and g["B"]["A"] == 5

    def test_build_graph_keeps_shorter_duplicate_road(self):
        g = algorithms.build_graph([("A", "B", 9), ("B", "A", 4)])
        assert g["A"]["B"] == 4

    def test_build_graph_rejects_negative_distance(self):
        with pytest.raises(ValueError):
            algorithms.build_graph([("A", "B", -1)])

    def test_direct_route(self, graph):
        assert algorithms.shortest_route(graph, "Tiruchirappalli", "Karur") == (
            80, ["Tiruchirappalli", "Karur"])

    def test_route_prefers_shorter_indirect_path(self, graph):
        # Direct via Perambalur is 90 km; via Lalgudi is only 75 km.
        km, path = algorithms.shortest_route(graph, "Tiruchirappalli", "Ariyalur")
        assert km == 75
        assert path == ["Tiruchirappalli", "Lalgudi", "Ariyalur"]

    def test_route_is_symmetric(self, graph):
        forward = algorithms.shortest_route(graph, "Dindigul", "Kumbakonam")[0]
        backward = algorithms.shortest_route(graph, "Kumbakonam", "Dindigul")[0]
        assert forward == backward

    def test_route_to_same_town_is_zero(self, graph):
        assert algorithms.shortest_route(graph, "Karur", "Karur") == (0, ["Karur"])

    def test_unknown_town_raises_keyerror(self, graph):
        with pytest.raises(KeyError):
            algorithms.shortest_route(graph, "Karur", "Chennai")
        with pytest.raises(KeyError):
            algorithms.shortest_route(graph, "Chennai", "Karur")

    def test_disconnected_towns_raise_noroute(self):
        g = algorithms.build_graph([("A", "B", 1), ("C", "D", 1)])
        with pytest.raises(algorithms.NoRouteError):
            algorithms.shortest_route(g, "A", "D")

    def test_every_town_reachable_from_hub(self, graph):
        dist, _ = algorithms.dijkstra(graph, "Tiruchirappalli")
        assert set(dist) == set(graph) and len(graph) == 12

    def test_zero_length_road_is_allowed(self):
        g = algorithms.build_graph([("A", "B", 0), ("B", "C", 3)])
        assert algorithms.shortest_route(g, "A", "C")[0] == 3


class TestDuplicatesSearchSort:
    def test_find_duplicates(self):
        assert algorithms.find_duplicates(["a", "b", "a", "c", "b", "a"]) == ["a", "b"]

    def test_find_duplicates_none_and_empty(self):
        assert algorithms.find_duplicates(["a", "b"]) == []
        assert algorithms.find_duplicates([]) == []

    def test_naive_and_fast_duplicates_agree(self):
        data = ["x", "y", "x", "z", "y", "y"]
        assert (sorted(algorithms.find_duplicates(data))
                == sorted(algorithms.find_duplicates_naive(data)))

    @pytest.mark.parametrize("target,expected", [(1, 0), (7, 3), (13, 6), (4, -1), (0, -1), (99, -1)])
    def test_binary_search(self, target, expected):
        assert algorithms.binary_search([1, 3, 5, 7, 9, 11, 13], target) == expected

    def test_binary_search_empty(self):
        assert algorithms.binary_search([], 1) == -1

    def test_linear_search(self):
        assert algorithms.linear_search([5, 3, 9], 9) == 2
        assert algorithms.linear_search([5, 3, 9], 4) == -1

    def test_merge_sort_matches_builtin(self):
        data = [5, 2, 9, 1, 5, 6, 0, -3]
        assert algorithms.merge_sort(data) == sorted(data)

    def test_merge_sort_does_not_change_input(self):
        data = [3, 1, 2]
        algorithms.merge_sort(data)
        assert data == [3, 1, 2]

    def test_merge_sort_is_stable(self):
        pairs = [("b", 1), ("a", 1), ("c", 0), ("d", 1)]
        result = algorithms.merge_sort(pairs, key=lambda p: p[1])
        assert result == [("c", 0), ("b", 1), ("a", 1), ("d", 1)]

    def test_merge_sort_empty_and_single(self):
        assert algorithms.merge_sort([]) == []
        assert algorithms.merge_sort([4]) == [4]

    def test_bubble_sort(self):
        assert algorithms.bubble_sort([4, 3, 2, 1]) == [1, 2, 3, 4]
        assert algorithms.bubble_sort([]) == []

    def test_top_k(self):
        assert algorithms.top_k([4, 9, 1, 7], 2) == [9, 7]
        assert algorithms.top_k([4, 9], 0) == []
        assert algorithms.top_k([4, 9], 5) == [9, 4]

    def test_group_by(self):
        groups = algorithms.group_by(["ant", "bee", "ape"], key=lambda w: w[0])
        assert groups == {"a": ["ant", "ape"], "b": ["bee"]}


# ========================= Task 2: parcel classes ==========================
class TestParcelClasses:
    def test_parcel_is_abstract(self):
        with pytest.raises(TypeError):
            models.Parcel("P", "C", "A", "B", 1)

    def test_subclasses_inherit_from_parcel(self):
        for cls in (models.StandardParcel, models.ExpressParcel, models.EconomyParcel):
            assert issubclass(cls, models.Parcel)

    def test_id_is_uppercased_and_customer_spaces_collapsed(self):
        p = make(parcel_id=" vps7 ", customer="  Anbu   Stores ")
        assert p.parcel_id == "VPS7" and p.customer == "Anbu Stores"

    @pytest.mark.parametrize("weight", [0, -1, "abc", None, float("nan"), float("inf")])
    def test_bad_weights_rejected(self, weight):
        with pytest.raises(models.InvalidParcelError):
            make(weight_kg=weight)

    def test_weight_setter_validates(self):
        p = make()
        with pytest.raises(models.InvalidParcelError):
            p.weight_kg = -5
        assert p.weight_kg == 2  # unchanged after the failed update

    def test_economy_weight_limit_is_25(self):
        make(models.EconomyParcel, weight_kg=25)
        with pytest.raises(models.InvalidParcelError):
            make(models.EconomyParcel, weight_kg=25.1)

    def test_standard_weight_limit_is_50(self):
        make(models.StandardParcel, weight_kg=50)
        with pytest.raises(models.InvalidParcelError):
            make(models.StandardParcel, weight_kg=50.5)

    def test_same_origin_and_destination_rejected(self):
        with pytest.raises(models.InvalidParcelError):
            make(origin="Karur", destination="Karur")

    def test_missing_fields_rejected(self):
        for field in ("parcel_id", "customer", "origin", "destination"):
            with pytest.raises(models.InvalidParcelError):
                make(**{field: "  " if field in ("parcel_id", "customer") else ""})

    def test_bad_customer_type_rejected(self):
        with pytest.raises(models.InvalidParcelError):
            make(customer_type="vip")

    @pytest.mark.parametrize("weight,billable", [(0.1, 1), (1, 1), (1.01, 2), (2.5, 3), (10, 10)])
    def test_billable_kg_rounds_up_with_minimum_one(self, weight, billable):
        assert make(weight_kg=weight).billable_kg == billable

    def test_equality_and_hash_use_parcel_id(self):
        a, b = make(parcel_id="P1"), make(models.ExpressParcel, parcel_id="p1")
        assert a == b and hash(a) == hash(b) and len({a, b}) == 1
        assert a != make(parcel_id="P2")
        assert (a == "P1") is False

    def test_sorting_parcels_by_id(self):
        parcels = [make(parcel_id="P3"), make(parcel_id="P1"), make(parcel_id="P2")]
        assert [p.parcel_id for p in sorted(parcels)] == ["P1", "P2", "P3"]

    def test_polymorphic_delivery_promise(self):
        promises = {make(cls).delivery_promise()
                    for cls in (models.StandardParcel, models.ExpressParcel, models.EconomyParcel)}
        assert len(promises) == 3

    def test_str_and_repr(self):
        p = make()
        assert "P1" in str(p) and "Standard" in str(p)
        assert repr(p).startswith("StandardParcel(")

    def test_factory_builds_right_class(self):
        p = models.create_parcel(" EXPRESS ", parcel_id="P", customer="C",
                                 origin="A", destination="B", weight_kg=1)
        assert isinstance(p, models.ExpressParcel)

    def test_factory_unknown_service(self):
        with pytest.raises(models.InvalidParcelError):
            models.create_parcel("overnight", parcel_id="P", customer="C",
                                 origin="A", destination="B", weight_kg=1)


# ========================= Task 4: billing =================================
class TestBilling:
    def test_standard_charge_by_hand(self):
        # 30 + 10*3 (2.5kg -> 3kg) + 0.50*56 = 88.00
        assert billing.parcel_charge(make(weight_kg=2.5), 56) == Decimal("88.00")

    def test_express_charge_by_hand(self):
        # 60 + 18*12 + 0.90*80 + 25 = 373.00
        p = make(models.ExpressParcel, weight_kg=12)
        assert billing.parcel_charge(p, 80) == Decimal("373.00")

    def test_economy_charge_by_hand(self):
        # 20 + 7*10 (9.9kg -> 10kg) + 0.30*38 = 101.40
        p = make(models.EconomyParcel, weight_kg=9.9)
        assert billing.parcel_charge(p, 38) == Decimal("101.40")

    def test_minimum_one_kg_billed(self):
        assert billing.parcel_charge(make(weight_kg=0.2), 0) == Decimal("40.00")

    def test_charge_is_decimal_not_float(self):
        assert isinstance(billing.parcel_charge(make(), 10), Decimal)

    def test_negative_distance_rejected(self):
        with pytest.raises(ValueError):
            billing.parcel_charge(make(), -1)

    @pytest.mark.parametrize("value,expected", [
        ("0.005", "0.01"), ("0.004", "0.00"), ("2.675", "2.68"), ("1.125", "1.13")])
    def test_money_rounds_half_up(self, value, expected):
        assert billing.money(value) == Decimal(expected)

    @pytest.mark.parametrize("subtotal,rate", [
        ("0", "0"), ("999.99", "0"), ("1000", "0.05"), ("2999.99", "0.05"),
        ("3000", "0.10"), ("10000", "0.10")])
    def test_discount_tier_boundaries(self, subtotal, rate):
        assert billing.discount_rate(Decimal(subtotal)) == Decimal(rate)

    def test_monthly_bill_totals(self):
        items = [(make(parcel_id="A", weight_kg=2.5), 56),
                 (make(models.ExpressParcel, parcel_id="B", weight_kg=12), 80)]
        bill = billing.monthly_bill("Anbu Stores", items, "2026-11")
        assert bill["subtotal"] == Decimal("461.00")
        assert bill["discount"] == Decimal("0.00")
        assert bill["gst"] == Decimal("82.98")          # 461 x 18%
        assert bill["total"] == Decimal("543.98")

    def test_monthly_bill_applies_discount_before_gst(self):
        big = make(models.ExpressParcel, weight_kg=50)  # 60+900+0.9*1000+25 = 1885
        bill = billing.monthly_bill("Anbu Stores", [(big, 1000)], "2026-11")
        assert bill["subtotal"] == Decimal("1885.00")
        assert bill["discount"] == Decimal("94.25")     # 5%
        assert bill["gst"] == Decimal("322.34")         # 18% of 1790.75 = 322.335 -> half up
        assert bill["total"] == Decimal("2113.09")

    def test_monthly_bill_filters_month_customer_and_type(self):
        items = [
            (make(parcel_id="A"), 10),
            (make(parcel_id="B", booking_date=date(2026, 12, 1)), 10),
            (make(parcel_id="C", customer="Other Co"), 10),
            (make(parcel_id="D", customer_type="retail"), 10),
        ]
        bill = billing.monthly_bill("anbu  stores", items, "2026-11")
        assert [line["parcel_id"] for line in bill["lines"]] == ["A"]

    def test_monthly_bill_none_when_no_parcels(self):
        assert billing.monthly_bill("Nobody", [(make(), 10)], "2026-11") is None
        assert billing.monthly_bill("Anbu Stores", [(make(), 10)], "2026-10") is None

    def test_total_equals_sum_of_rounded_lines_plus_gst(self):
        items = [(make(parcel_id=f"P{i}", weight_kg=1.1), 33) for i in range(7)]
        bill = billing.monthly_bill("Anbu Stores", items, "2026-11")
        assert bill["subtotal"] == sum(line["charge"] for line in bill["lines"])
        assert bill["total"] == bill["taxable"] + bill["gst"]

    def test_format_bill_contains_key_figures(self):
        bill = billing.monthly_bill("Anbu Stores", [(make(), 10)], "2026-11")
        text = billing.format_bill(bill)
        assert "Anbu Stores" in text and "TOTAL PAYABLE" in text
        assert str(bill["total"]) in text


# ========================= Task 3: cleaning and CLI ========================
class TestCleaningHelpers:
    @pytest.mark.parametrize("raw,expected", [
        ("Standard", "standard"), ("  EXPRESS ", "express"), ("Expres", "express"),
        ("Std", "standard"), ("eco", "economy"), ("Overnight", None), ("", None), (None, None)])
    def test_normalise_service(self, raw, expected):
        assert vps.normalise_service(raw) == expected

    @pytest.mark.parametrize("raw,expected", [
        ("Trichy", "Tiruchirappalli"), ("  karur ", "Karur"), ("Tanjore", "Thanjavur"),
        ("Kumbakkonam", "Kumbakonam"), ("Chennai", None), ("", None)])
    def test_normalise_town(self, graph, raw, expected):
        assert vps.normalise_town(raw, graph) == expected

    @pytest.mark.parametrize("raw,expected", [("12", 12.0), (" 6.5 ", 6.5), ("22 kg", 22.0), ("3KG", 3.0)])
    def test_parse_weight_ok(self, raw, expected):
        assert vps.parse_weight(raw) == expected

    @pytest.mark.parametrize("raw", ["", "   ", "abc", "-3", "0", "nan", "inf"])
    def test_parse_weight_bad(self, raw):
        with pytest.raises(ValueError):
            vps.parse_weight(raw)

    def test_parse_date(self):
        assert vps.parse_date(" 2026-11-02 ") == date(2026, 11, 2)
        with pytest.raises(ValueError):
            vps.parse_date("2026-13-01")


class TestReadBookings:
    def test_sample_file_counts(self, graph):
        result = vps.read_bookings(BOOKINGS, graph)
        assert len(result.valid) == 15
        assert len(result.rejects) == 9

    def test_rejection_reasons_cover_every_kind_of_mess(self, graph):
        reasons = " | ".join(r[2] for r in vps.read_bookings(BOOKINGS, graph).rejects)
        for expected in ("missing weight", "duplicate", "unknown service",
                         "unknown destination town", "must be positive",
                         "missing parcel_id", "must differ", "bad date", "not a number"):
            assert expected in reasons

    def test_no_repeated_parcel_ids_after_cleaning(self, graph):
        ids = [p.parcel_id for p in vps.read_bookings(BOOKINGS, graph).valid]
        assert algorithms.find_duplicates(ids) == []

    def test_lowercase_id_and_spaced_names_are_fixed(self, graph):
        by_id = {p.parcel_id: p for p in vps.read_bookings(BOOKINGS, graph).valid}
        assert "VPS1019" in by_id
        assert by_id["VPS1003"].customer == "Anbu Stores"
        assert by_id["VPS1003"].origin == "Tiruchirappalli"

    def test_first_duplicate_wins(self, graph):
        valid = vps.read_bookings(BOOKINGS, graph).valid
        assert sum(1 for p in valid if p.parcel_id == "VPS1002") == 1

    def test_missing_file(self, graph, tmp_path):
        with pytest.raises(vps.VPSError):
            vps.read_bookings(tmp_path / "nope.csv", graph)

    def test_missing_column(self, graph, tmp_path):
        bad = tmp_path / "bad.csv"
        bad.write_text("parcel_id,customer\nP1,X\n")
        with pytest.raises(vps.VPSError):
            vps.read_bookings(bad, graph)

    def test_header_only_file_gives_empty_result(self, graph, tmp_path):
        f = tmp_path / "empty.csv"
        f.write_text(",".join(vps.BOOKING_COLUMNS) + "\n")
        result = vps.read_bookings(f, graph)
        assert result.valid == [] and result.rejects == []

    def test_excel_bom_file_is_readable(self, graph, tmp_path):
        f = tmp_path / "bom.csv"
        f.write_bytes(("\ufeff" + ",".join(vps.BOOKING_COLUMNS) + "\n"
                       "P1,2026-11-01,Anbu,Business,Karur,Namakkal,2,Standard\n"
                       ).encode("utf-8"))
        assert len(vps.read_bookings(f, graph).valid) == 1

    def test_clean_csv_round_trip(self, graph, tmp_path):
        valid = vps.read_bookings(BOOKINGS, graph).valid
        out = tmp_path / "clean.csv"
        vps.write_clean_csv(valid, out)
        again = vps.read_bookings(out, graph)
        assert again.rejects == [] and len(again.valid) == len(valid)


class TestRoadsFile:
    def test_bad_distance(self, tmp_path):
        f = tmp_path / "roads.csv"
        f.write_text("town_a,town_b,distance_km\nA,B,far\n")
        with pytest.raises(vps.VPSError):
            vps.load_roads(f)

    def test_missing_roads_file(self, tmp_path):
        with pytest.raises(vps.VPSError):
            vps.load_roads(tmp_path / "x.csv")


class TestCommandLine:
    def test_route_command(self, capsys):
        assert vps.main(["route", "trichy", "ariyalur"]) == 0
        out = capsys.readouterr().out
        assert "Lalgudi" in out and "75 km" in out

    def test_route_unknown_town_exit_1(self, capsys):
        assert vps.main(["route", "Trichy", "Chennai"]) == 1
        assert "unknown town" in capsys.readouterr().err

    def test_quote_command(self, capsys):
        assert vps.main(["quote", "Trichy", "Karur", "--weight", "3.2",
                         "--service", "expres"]) == 0
        assert "Rs. 229.00" in capsys.readouterr().out

    def test_quote_rejects_overweight_economy(self, capsys):
        assert vps.main(["quote", "Trichy", "Karur", "--weight", "30",
                         "--service", "economy"]) == 1
        assert "limited to 25 kg" in capsys.readouterr().err

    def test_quote_bad_service(self, capsys):
        assert vps.main(["quote", "Trichy", "Karur", "--weight", "1",
                         "--service", "teleport"]) == 1

    def test_validate_command(self, capsys, tmp_path):
        out_file = tmp_path / "clean.csv"
        assert vps.main(["validate", "--out", str(out_file)]) == 0
        out = capsys.readouterr().out
        assert "Accepted         : 15" in out and "Rejected         : 9" in out
        assert out_file.exists()

    def test_bill_command_all_customers(self, capsys):
        assert vps.main(["bill", "--month", "2026-11"]) == 0
        out = capsys.readouterr().out
        for name in ("Anbu Stores", "Kannan Hardware", "Meena Textiles"):
            assert name in out
        assert "Ravi Mobiles" not in out            # retail customers are not billed
        assert "VPS1021" not in out                 # December booking
        assert "Customers billed: 3" in out

    def test_bill_command_one_customer(self, capsys):
        assert vps.main(["bill", "--month", "2026-11", "--customer", "anbu stores"]) == 0
        out = capsys.readouterr().out
        assert "Anbu Stores" in out and "Meena" not in out

    def test_bill_total_for_anbu_is_correct(self, capsys):
        vps.main(["bill", "--month", "2026-11", "--customer", "Anbu Stores"])
        out = capsys.readouterr().out
        assert "1203.00" in out and "1348.56" in out

    def test_bill_bad_month_format(self, capsys):
        assert vps.main(["bill", "--month", "2026-13"]) == 1
        assert vps.main(["bill", "--month", "Nov"]) == 1

    def test_bill_unknown_customer(self, capsys):
        assert vps.main(["bill", "--month", "2026-11", "--customer", "Nobody"]) == 1

    def test_bill_month_without_bookings(self, capsys):
        assert vps.main(["bill", "--month", "2025-01"]) == 0
        assert "No business bookings" in capsys.readouterr().out

    def test_missing_bookings_file_exit_1(self, capsys, tmp_path):
        assert vps.main(["validate", "--bookings", str(tmp_path / "x.csv")]) == 1
        assert "file not found" in capsys.readouterr().err

    def test_no_command_is_usage_error(self):
        with pytest.raises(SystemExit) as info:
            vps.main([])
        assert info.value.code == 2
