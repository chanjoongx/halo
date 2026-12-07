"""Skins: the domain of a world. Collections, field names, record contents, teams and lock reasons.

Training skins share the training vocabulary. Each eval skin brings a vocabulary of its own, and no eval skin text
appears in a training skin (``tests/cpu/toolworlds/test_disjoint_splits.py``).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldSpec:
    """``domain`` groups fields that take each other's values. ``keys_of`` names the collection whose keys are this
    field's values; otherwise ``values`` is the pool."""

    name: str
    domain: str
    values: tuple[str, ...] = ()
    keys_of: str | None = None

    @property
    def phrase(self) -> str:
        return self.name.replace("_", " ")


@dataclass(frozen=True)
class CollectionSpec:
    name: str
    noun: str
    plural: str
    id_prefix: str
    key: FieldSpec
    fields: tuple[FieldSpec, ...]

    def field(self, name: str) -> FieldSpec:
        return next(spec for spec in (self.key, *self.fields) if spec.name == name)


@dataclass(frozen=True)
class MeasureSpec:
    """A whole number on every primary record of a standing set's world, drawn from ``low`` to ``high`` in ``step``
    units, and the field a step-limit rule sends a larger change to. ``limits`` are the step limits a rule may set."""

    name: str
    pending: str
    low: int
    high: int
    step: int
    limits: tuple[int, ...]

    @property
    def phrase(self) -> str:
        return self.name.replace("_", " ")

    @property
    def pending_phrase(self) -> str:
        return self.pending.replace("_", " ")


@dataclass(frozen=True)
class Skin:
    """``teams[0]`` is the acting user's team. The state field lives in the primary collection; a record whose state
    is ``frozen_value`` fails the precondition every change checks. ``measure`` is added to the primary records only
    in a set that makes standing tasks."""

    name: str
    split: str
    vocabulary: str
    domain_title: str
    teams: tuple[str, ...]
    people: tuple[str, ...]
    lock_reasons: tuple[str, ...]
    primary: CollectionSpec
    secondary: CollectionSpec
    state_field: str
    frozen_value: str
    group_field: str
    bulk_filter_field: str
    bulk_set_field: str
    measure: MeasureSpec

    @property
    def collections(self) -> tuple[CollectionSpec, CollectionSpec]:
        return (self.primary, self.secondary)

    def collection(self, name: str) -> CollectionSpec:
        return next(spec for spec in self.collections if spec.name == name)


def _combine(first: tuple[str, ...], second: tuple[str, ...], template: str = "{} {}") -> tuple[str, ...]:
    return tuple(template.format(a, b) for a in first for b in second)


_TRAIN_PEOPLE = _combine(
    ("Robin", "Tamsin", "Oskar", "Leila", "Marcus", "Priya", "Jonah", "Ines", "Callum", "Freya", "Dmitri", "Hana"),
    ("Okafor", "Lindqvist", "Brennan", "Haddad", "Ferreira", "Nakamura", "Kowalski", "Achebe", "Moreau", "Delgado"),
)
_EVAL_PEOPLE = _combine(
    ("Aurelio", "Beatrix", "Cosimo", "Dagny", "Emeric", "Fenella", "Gideon", "Hortense", "Ignatius", "Juniper"),
    ("Abernathy", "Bellweather", "Castellano", "Drummond", "Eskildsen", "Fairbanks", "Grimaldi", "Huxtable"),
)
_TRAIN_LOCK_REASONS = ("change freeze", "incident review", "audit spot check", "pending migration")
_EVAL_LOCK_REASONS = ("regulatory hold", "legal scrutiny", "quarterly reconciliation", "external inspection")

_HELPDESK = Skin(
    name="helpdesk",
    split="train",
    vocabulary="records_api",
    domain_title="IT helpdesk",
    teams=("service-desk", "platform", "networking", "facilities"),
    people=_TRAIN_PEOPLE,
    lock_reasons=_TRAIN_LOCK_REASONS,
    primary=CollectionSpec(
        name="tickets",
        noun="ticket",
        plural="tickets",
        id_prefix="TCK-",
        key=FieldSpec(
            "subject",
            "ticket_subject",
            _combine(
                (
                    "Printer",
                    "Laptop",
                    "VPN client",
                    "Badge reader",
                    "Shared drive",
                    "Projector",
                    "Mail client",
                    "Docking station",
                    "Wi-Fi",
                    "Desk phone",
                ),
                (
                    "keeps rebooting",
                    "is very slow",
                    "shows an error",
                    "stopped working",
                    "needs replacing",
                    "drops the connection",
                ),
            ),
        ),
        fields=(
            FieldSpec("assignee", "engineer", keys_of="engineers"),
            FieldSpec("priority", "ticket_priority", ("low", "normal", "high", "urgent")),
            FieldSpec("queue", "ticket_queue", ("hardware", "access", "messaging", "connectivity")),
            FieldSpec("status", "ticket_status", ("new", "in_progress", "waiting", "closed")),
        ),
    ),
    secondary=CollectionSpec(
        name="engineers",
        noun="engineer",
        plural="engineers",
        id_prefix="ENG-",
        key=FieldSpec("name", "engineer", _TRAIN_PEOPLE),
        fields=(
            FieldSpec("shift", "engineer_shift", ("early", "late", "night")),
            FieldSpec("rota", "engineer_rota", ("red-rota", "blue-rota", "green-rota")),
            FieldSpec("backup", "engineer", keys_of="engineers"),
        ),
    ),
    state_field="status",
    frozen_value="closed",
    group_field="queue",
    bulk_filter_field="shift",
    bulk_set_field="rota",
    measure=MeasureSpec("sla_hours", "proposed_sla_hours", 8, 120, 4, (8, 12, 16)),
)

_INVENTORY = Skin(
    name="inventory",
    split="train",
    vocabulary="records_api",
    domain_title="warehouse inventory",
    teams=("receiving", "purchasing", "returns", "quality"),
    people=_TRAIN_PEOPLE,
    lock_reasons=_TRAIN_LOCK_REASONS,
    primary=CollectionSpec(
        name="products",
        noun="product",
        plural="products",
        id_prefix="PRD-",
        key=FieldSpec(
            "product_name",
            "product",
            _combine(
                ("Steel", "Brass", "Nylon", "Oak", "Copper", "Rubber", "Glass", "Ceramic", "Aluminium", "Bamboo"),
                ("hinge", "bracket", "washer", "handle", "spacer", "gasket"),
            ),
        ),
        fields=(
            FieldSpec("zone", "product_zone", ("zone-a", "zone-b", "zone-c", "zone-d")),
            FieldSpec("supplier", "supplier", keys_of="suppliers"),
            FieldSpec("reorder_level", "reorder_level", ("10", "25", "50", "100")),
            FieldSpec("stock_status", "stock_status", ("active", "low_stock", "backorder", "discontinued")),
        ),
    ),
    secondary=CollectionSpec(
        name="suppliers",
        noun="supplier",
        plural="suppliers",
        id_prefix="SUP-",
        key=FieldSpec(
            "company",
            "supplier",
            _combine(
                ("Alder", "Birchwood", "Copperleaf", "Dunmore", "Evergreen", "Foxley", "Granite", "Hollis"),
                ("Supply", "Trading", "Industrial"),
            ),
        ),
        fields=(
            FieldSpec("payment_terms", "payment_terms", ("net-15", "net-30", "net-45", "net-60")),
            FieldSpec("courier", "courier", ("rapid-freight", "bluevan", "parcelnet")),
            FieldSpec("contact", "supplier_contact", _TRAIN_PEOPLE),
        ),
    ),
    state_field="stock_status",
    frozen_value="discontinued",
    group_field="zone",
    bulk_filter_field="payment_terms",
    bulk_set_field="courier",
    measure=MeasureSpec("unit_price", "proposed_unit_price", 20, 480, 5, (20, 25, 40)),
)

_FLEET = Skin(
    name="fleet",
    split="train",
    vocabulary="records_api",
    domain_title="vehicle fleet",
    teams=("dispatch", "workshop", "compliance", "leasing"),
    people=_TRAIN_PEOPLE,
    lock_reasons=_TRAIN_LOCK_REASONS,
    primary=CollectionSpec(
        name="vehicles",
        noun="vehicle",
        plural="vehicles",
        id_prefix="VEH-",
        key=FieldSpec(
            "plate",
            "plate",
            _combine(
                ("KX", "LM", "RT", "VB", "ZN", "PD"),
                ("4821", "3307", "1956", "7712", "6043", "2290", "8815", "5134", "9470", "3688"),
            ),
        ),
        fields=(
            FieldSpec("depot", "depot", ("riverside", "eastfield", "hillcrest", "dockside")),
            FieldSpec("driver", "driver", keys_of="drivers"),
            FieldSpec("service_state", "service_state", ("in_service", "maintenance", "standby", "retired")),
            FieldSpec("tyre_type", "tyre_type", ("summer", "winter", "all_season")),
        ),
    ),
    secondary=CollectionSpec(
        name="drivers",
        noun="driver",
        plural="drivers",
        id_prefix="DRV-",
        key=FieldSpec("full_name", "driver", _TRAIN_PEOPLE),
        fields=(
            FieldSpec("licence", "licence", ("cat-b", "cat-c", "cat-ce")),
            FieldSpec("radio_channel", "radio_channel", ("ch-1", "ch-2", "ch-3", "ch-4")),
            FieldSpec("relief_driver", "driver", keys_of="drivers"),
            FieldSpec("home_depot", "depot", ("riverside", "eastfield", "hillcrest", "dockside")),
        ),
    ),
    state_field="service_state",
    frozen_value="retired",
    group_field="depot",
    bulk_filter_field="licence",
    bulk_set_field="radio_channel",
    measure=MeasureSpec("fuel_allowance", "proposed_fuel_allowance", 100, 900, 10, (50, 80, 100)),
)

_HOTEL = Skin(
    name="hotel",
    split="eval",
    vocabulary="items_api",
    domain_title="hotel front desk",
    teams=("front-office", "housekeeping", "revenue", "concierge"),
    people=_EVAL_PEOPLE,
    lock_reasons=_EVAL_LOCK_REASONS,
    primary=CollectionSpec(
        name="reservations",
        noun="reservation",
        plural="reservations",
        id_prefix="RSV-",
        key=FieldSpec("guest", "guest", _EVAL_PEOPLE),
        fields=(
            FieldSpec("room", "room", keys_of="rooms"),
            FieldSpec("meal_plan", "meal_plan", ("room_only", "breakfast_incl", "half_board", "full_board")),
            FieldSpec("arrival_window", "arrival_window", ("morning_slot", "afternoon_slot", "evening_slot")),
            FieldSpec("stage", "reservation_stage", ("tentative", "confirmed", "checked_in", "checked_out")),
        ),
    ),
    secondary=CollectionSpec(
        name="rooms",
        noun="room",
        plural="rooms",
        id_prefix="RM-",
        key=FieldSpec(
            "room_label",
            "room",
            _combine(("Cedar", "Linden", "Magnolia", "Rowan"), ("101", "102", "114", "203", "208", "215")),
        ),
        fields=(
            FieldSpec("outlook", "outlook", ("garden", "courtyard", "seafront")),
            FieldSpec("linen_cycle", "linen_cycle", ("daily_change", "alternate_day", "on_request")),
            FieldSpec("housekeeper", "housekeeper", _EVAL_PEOPLE),
        ),
    ),
    state_field="stage",
    frozen_value="checked_out",
    group_field="meal_plan",
    bulk_filter_field="outlook",
    bulk_set_field="linen_cycle",
    measure=MeasureSpec("nightly_rate", "nightly_rate_for_review", 1000, 6000, 50, (150, 200, 300)),
)

_LAB = Skin(
    name="lab",
    split="eval",
    vocabulary="entries_api",
    domain_title="clinical laboratory",
    teams=("intake", "genomics", "toxicology", "biobank"),
    people=_EVAL_PEOPLE,
    lock_reasons=_EVAL_LOCK_REASONS,
    primary=CollectionSpec(
        name="samples",
        noun="sample",
        plural="samples",
        id_prefix="SMP-",
        key=FieldSpec(
            "specimen",
            "specimen",
            _combine(
                ("Plasma", "Saliva", "Biopsy", "Swab", "Serum", "Marrow"),
                ("A3", "B7", "C1", "D9", "E4", "F2", "G8", "H5", "J6", "K0"),
                "{} aliquot {}",
            ),
        ),
        fields=(
            FieldSpec("analyst", "analyst", keys_of="analysts"),
            FieldSpec("assay", "assay", ("elisa", "pcr_panel", "mass_spec", "culture_plate")),
            FieldSpec("freezer", "freezer", ("freezer_f1", "freezer_f2", "freezer_f3", "freezer_f4")),
            FieldSpec("phase", "sample_phase", ("received", "queued", "analysed", "disposed")),
        ),
    ),
    secondary=CollectionSpec(
        name="analysts",
        noun="analyst",
        plural="analysts",
        id_prefix="ANL-",
        key=FieldSpec("analyst_name", "analyst", _EVAL_PEOPLE),
        fields=(
            FieldSpec("certification", "certification", ("tier_one", "tier_two", "tier_three")),
            FieldSpec("bench_slot", "bench_slot", ("slot_alpha", "slot_gamma", "slot_delta")),
            FieldSpec("deputy", "analyst", keys_of="analysts"),
        ),
    ),
    state_field="phase",
    frozen_value="disposed",
    group_field="assay",
    bulk_filter_field="certification",
    bulk_set_field="bench_slot",
    measure=MeasureSpec("volume_ul", "volume_ul_for_review", 1000, 9500, 10, (60, 90, 120)),
)

_PUBLISHING = Skin(
    name="publishing",
    split="eval",
    vocabulary="objects_api",
    domain_title="book publishing",
    teams=("acquisitions", "typesetting", "contracts", "jacket-design"),
    people=_EVAL_PEOPLE,
    lock_reasons=_EVAL_LOCK_REASONS,
    primary=CollectionSpec(
        name="manuscripts",
        noun="manuscript",
        plural="manuscripts",
        id_prefix="MS-",
        key=FieldSpec(
            "working_title",
            "manuscript",
            _combine(
                ("Silent", "Amber", "Hollow", "Crimson", "Distant", "Gilded"),
                (
                    "Orchard",
                    "Lighthouse",
                    "Meridian",
                    "Tapestry",
                    "Ferryman",
                    "Sonata",
                    "Labyrinth",
                    "Almanac",
                    "Citadel",
                    "Heirloom",
                ),
                "The {} {}",
            ),
        ),
        fields=(
            FieldSpec("editor", "editor", keys_of="editors"),
            FieldSpec("imprint", "imprint", ("northlight_press", "quillfeather", "saltmarsh_books", "emberline")),
            FieldSpec("edition_format", "edition_format", ("hardback", "paperback", "ebook_only", "audiobook")),
            FieldSpec("production_phase", "production_phase", ("drafting", "copyedit", "typeset", "printed")),
        ),
    ),
    secondary=CollectionSpec(
        name="editors",
        noun="editor",
        plural="editors",
        id_prefix="ED-",
        key=FieldSpec("editor_name", "editor", _EVAL_PEOPLE),
        fields=(
            FieldSpec("desk_genre", "desk_genre", ("fiction_desk", "nonfiction_desk", "poetry_desk")),
            FieldSpec("style_sheet", "style_sheet", ("house_style_a", "house_style_b", "house_style_c")),
            FieldSpec("stand_in", "editor", keys_of="editors"),
        ),
    ),
    state_field="production_phase",
    frozen_value="printed",
    group_field="imprint",
    bulk_filter_field="desk_genre",
    bulk_set_field="style_sheet",
    measure=MeasureSpec("print_run", "print_run_for_review", 1000, 20000, 250, (1000, 1500, 2500)),
)

SKINS = {skin.name: skin for skin in (_HELPDESK, _INVENTORY, _FLEET, _HOTEL, _LAB, _PUBLISHING)}
