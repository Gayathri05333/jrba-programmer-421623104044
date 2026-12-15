"""Parcel classes for Vaigai Parcel Service (VPS) - Task 2.

OOP ideas used:
  * Abstraction    - Parcel is an abstract base class.
  * Inheritance    - StandardParcel, ExpressParcel, EconomyParcel extend it.
  * Encapsulation  - weight is validated through a property.
  * Polymorphism   - each subclass supplies its own fees and promise.
Money uses Decimal so that rounding is exact (no float errors).
"""

import math
from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal


class InvalidParcelError(ValueError):
    """Raised when parcel data is not acceptable."""


class Parcel(ABC):
    """Common behaviour for every parcel. Cannot be created directly."""

    SERVICE = "Base"
    BASE_FEE = Decimal("0")        # Rs. per parcel
    RATE_PER_KG = Decimal("0")     # Rs. per billable kg
    RATE_PER_KM = Decimal("0")     # Rs. per route km
    MAX_WEIGHT_KG = 50
    CUSTOMER_TYPES = ("business", "retail")

    def __init__(self, parcel_id, customer, origin, destination, weight_kg,
                 booking_date=None, customer_type="retail"):
        parcel_id = str(parcel_id).strip().upper()
        customer = " ".join(str(customer).split())
        if not parcel_id:
            raise InvalidParcelError("parcel_id is required")
        if not customer:
            raise InvalidParcelError("customer is required")
        if not origin or not destination:
            raise InvalidParcelError("origin and destination are required")
        if origin == destination:
            raise InvalidParcelError("origin and destination must differ")
        customer_type = str(customer_type).strip().lower()
        if customer_type not in self.CUSTOMER_TYPES:
            raise InvalidParcelError(f"unknown customer type: {customer_type!r}")
        if booking_date is not None and not isinstance(booking_date, date):
            raise InvalidParcelError("booking_date must be a datetime.date")

        self.parcel_id = parcel_id
        self.customer = customer
        self.customer_type = customer_type
        self.origin = origin
        self.destination = destination
        self.booking_date = booking_date
        self._weight_kg = None
        self.weight_kg = weight_kg  # goes through the validating setter

    # ---- encapsulated weight ------------------------------------------------
    @property
    def weight_kg(self):
        return self._weight_kg

    @weight_kg.setter
    def weight_kg(self, value):
        try:
            weight = float(value)
        except (TypeError, ValueError):
            raise InvalidParcelError(f"weight is not a number: {value!r}") from None
        if math.isnan(weight) or math.isinf(weight):
            raise InvalidParcelError("weight must be a finite number")
        if weight <= 0:
            raise InvalidParcelError(f"weight must be positive, got {weight}")
        if weight > self.MAX_WEIGHT_KG:
            raise InvalidParcelError(
                f"{self.SERVICE} parcels are limited to {self.MAX_WEIGHT_KG} kg, "
                f"got {weight}")
        self._weight_kg = weight

    @property
    def billable_kg(self):
        """Weight rounded UP to a whole kg, minimum 1 kg."""
        return max(1, math.ceil(self._weight_kg))

    @property
    def is_business(self):
        return self.customer_type == "business"

    # ---- pricing and behaviour ---------------------------------------------
    @abstractmethod
    def extra_fee(self):
        """Service-specific flat fee (Decimal)."""

    @abstractmethod
    def delivery_promise(self):
        """Text describing the delivery time promise."""

    def base_charge(self, distance_km):
        """Charge before GST/discount, NOT yet rounded (Decimal)."""
        if distance_km < 0:
            raise ValueError("distance cannot be negative")
        return (self.BASE_FEE
                + self.RATE_PER_KG * self.billable_kg
                + self.RATE_PER_KM * Decimal(str(distance_km))
                + self.extra_fee())

    # ---- dunder methods -----------------------------------------------------
    def __repr__(self):
        return (f"{type(self).__name__}({self.parcel_id!r}, {self.customer!r}, "
                f"{self.origin!r}->{self.destination!r}, {self._weight_kg}kg)")

    def __str__(self):
        return (f"{self.parcel_id} [{self.SERVICE}] {self.origin} -> "
                f"{self.destination}, {self._weight_kg} kg")

    def __eq__(self, other):
        if not isinstance(other, Parcel):
            return NotImplemented
        return self.parcel_id == other.parcel_id

    def __hash__(self):
        return hash(self.parcel_id)

    def __lt__(self, other):
        if not isinstance(other, Parcel):
            return NotImplemented
        return self.parcel_id < other.parcel_id


class StandardParcel(Parcel):
    SERVICE = "Standard"
    BASE_FEE = Decimal("30")
    RATE_PER_KG = Decimal("10")
    RATE_PER_KM = Decimal("0.50")

    def extra_fee(self):
        return Decimal("0")

    def delivery_promise(self):
        return "2-3 working days"


class ExpressParcel(Parcel):
    SERVICE = "Express"
    BASE_FEE = Decimal("60")
    RATE_PER_KG = Decimal("18")
    RATE_PER_KM = Decimal("0.90")
    PRIORITY_FEE = Decimal("25")

    def extra_fee(self):
        return self.PRIORITY_FEE

    def delivery_promise(self):
        return "next working day"


class EconomyParcel(Parcel):
    SERVICE = "Economy"
    BASE_FEE = Decimal("20")
    RATE_PER_KG = Decimal("7")
    RATE_PER_KM = Decimal("0.30")
    MAX_WEIGHT_KG = 25  # economy vans carry lighter loads only

    def extra_fee(self):
        return Decimal("0")

    def delivery_promise(self):
        return "4-5 working days"


PARCEL_TYPES = {
    "standard": StandardParcel,
    "express": ExpressParcel,
    "economy": EconomyParcel,
}


def create_parcel(service, **fields):
    """Factory: build the right Parcel subclass from a service name."""
    key = str(service).strip().lower()
    try:
        parcel_class = PARCEL_TYPES[key]
    except KeyError:
        raise InvalidParcelError(f"unknown service: {service!r}") from None
    return parcel_class(**fields)
