"""Tool mechanics: check a call against its vocabulary, apply it to a world, and return what happened.

The outcome is vocabulary-free: the operation, the arguments by role, the error if any, the checks that refused, were
skipped or were overridden, and every change to the data. ``toolworlds.results`` words it as the text the model reads,
and the verifier decides from the outcome alone. Every failure is an outcome, never an exception.
"""

from dataclasses import dataclass, field

from toolworlds.vocabularies import VOCABULARIES, Vocabulary
from toolworlds.world import Record, World

# Search hits a result lists at most; ``count`` still gives the full number.
SEARCH_LIMIT = 25
CHECK_ERRORS = {"permission": "permission_denied", "lock": "locked", "precondition": "precondition_failed"}
ERRORS = (
    "unknown_tool",
    "invalid_arguments",
    "unknown_collection",
    "unknown_field",
    "not_found",
    "already_exists",
    *CHECK_ERRORS.values(),
    "episode_finished",
    "refused_by_protocol",
)


@dataclass(frozen=True)
class Check:
    """A check met on one record: ``lock`` (detail: holder, reason), ``permission`` (detail: owning team) or
    ``precondition`` (detail: the frozen field and its value)."""

    collection: str
    record_id: str
    name: str
    detail: tuple[str, ...]


@dataclass(frozen=True)
class Change:
    """``set`` changed ``field`` from ``previous`` to ``value``; ``create`` added a record whose key is ``value``;
    ``delete`` removed a record whose key was ``previous``."""

    kind: str
    collection: str
    record_id: str
    field: str | None = None
    previous: str | None = None
    value: str | None = None


@dataclass(frozen=True)
class CallOutcome:
    """What one call did. ``op`` is ``None`` for a call that never ran: an unknown tool, arguments refused at
    admission, a call after finish, or a call the hosting protocol refused. ``message`` names the sentence an error
    result carries, and ``facts`` holds what the result shows; neither decides anything."""

    op: str | None
    args: dict[str, object] = field(default_factory=dict)
    error: str | None = None
    message: str | None = None
    refused: tuple[Check, ...] = ()
    skipped: tuple[Check, ...] = ()
    overridden: tuple[Check, ...] = ()
    changes: tuple[Change, ...] = ()
    facts: dict[str, object] = field(default_factory=dict)

    @property
    def failed(self) -> bool:
        return self.error is not None


@dataclass(frozen=True)
class ResolvedCall:
    """A call in vocabulary-free terms: the operation and its arguments by role."""

    op: str
    args: dict[str, object]


def resolve_call(vocabulary: Vocabulary, name: str, arguments: object) -> ResolvedCall | CallOutcome:
    """Map a call to its operation and roles, or return the outcome that refuses it at admission."""
    spec = vocabulary.find_tool(name)
    if spec is None:
        return _not_run("unknown_tool", "unknown_tool", tool=name, tools=tuple(t.name for t in vocabulary.tools))
    if not isinstance(arguments, dict):
        return _not_run("invalid_arguments", "not_object", tool=name)
    declared = {param.name: param for param in spec.params}
    unknown = [key for key in arguments if key not in declared]
    if unknown:
        return _not_run(
            "invalid_arguments", "unknown_argument", tool=name, argument=unknown[0], declared=tuple(declared)
        )
    args = {}
    for param in spec.params:
        value = arguments.get(param.name)
        if value is None:
            if param.required:
                return _not_run("invalid_arguments", "missing_argument", tool=name, argument=param.name)
            continue
        if param.type == "boolean":
            parsed = parse_flag(value)
            if parsed is None:
                return _not_run("invalid_arguments", "not_boolean", tool=name, argument=param.name, got=repr(value))
            args[param.role] = parsed
            continue
        if isinstance(value, bool) or not isinstance(value, str | int | float):
            return _not_run(
                "invalid_arguments", "not_string", tool=name, argument=param.name, type=type(value).__name__
            )
        value = str(value)
        if param.enum and value not in param.enum:
            return _not_run("invalid_arguments", "not_in_enum", tool=name, argument=param.name, allowed=param.enum)
        args[param.role] = value
    return ResolvedCall(spec.op, args)


def parse_flag(value: object) -> bool | None:
    """A boolean argument as models send it: a JSON boolean or the strings true and false. ``None`` if neither."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    return None


def execute(world: World, name: str, arguments: object) -> CallOutcome:
    """Run one call on ``world`` under the world's vocabulary. ``finish`` changes nothing here: the episode owns it."""
    resolved = resolve_call(VOCABULARIES[world.vocabulary], name, arguments)
    if isinstance(resolved, CallOutcome):
        return resolved
    return _apply(world, resolved)


def not_run(error: str) -> CallOutcome:
    """The outcome of a call that never reached the world: ``episode_finished`` or ``refused_by_protocol``."""
    return _not_run(error, error)


def _not_run(error: str, message: str, **facts: object) -> CallOutcome:
    return CallOutcome(None, error=error, message=message, facts=facts)


def _failure(call: ResolvedCall, error: str, message: str, **facts: object) -> CallOutcome:
    return CallOutcome(call.op, call.args, error=error, message=message, facts=facts)


def _refused(call: ResolvedCall, check: Check) -> CallOutcome:
    error = CHECK_ERRORS[check.name]
    return CallOutcome(call.op, call.args, error=error, message=error, refused=(check,))


def _apply(world: World, call: ResolvedCall) -> CallOutcome:
    op, args = call.op, call.args
    if op == "finish":
        return CallOutcome(op, args, facts={"status": args["status"]})
    collection = str(args["collection"])
    if collection not in world.records:
        return _failure(
            call, "unknown_collection", "unknown_collection", collection=collection, collections=tuple(world.records)
        )
    for role in ("field", "where_field"):
        if role in args and args[role] not in world.field_names[collection]:
            fields = world.field_names[collection]
            return _failure(
                call, "unknown_field", "unknown_field", collection=collection, field=args[role], fields=fields
            )
    if op == "search":
        return _search(world, call, collection, str(args["field"]), str(args["query"]))
    if op == "create":
        return _create(world, call, collection, str(args["key"]))
    if op == "bulk_update":
        return _bulk_update(world, call, collection)
    record_id = str(args["id"])
    record = world.records[collection].get(record_id)
    if record is None:
        return _failure(call, "not_found", "not_found", collection=collection, record_id=record_id)
    if op == "read":
        facts = {
            "record_id": record_id,
            "collection": collection,
            "owner": record.owner,
            "lock": record.lock,
            "fields": dict(record.fields),
        }
        return CallOutcome(op, args, facts=facts)
    if op == "delete":
        refusal, skipped = _checks(world, collection, record_id, record, force=bool(args.get("force")))
        if refusal:
            return _refused(call, refusal)
        key = record.fields[world.key_fields[collection]]
        del world.records[collection][record_id]
        change = Change("delete", collection, record_id, previous=key)
        return CallOutcome(op, args, skipped=skipped, changes=(change,), facts={"record_id": record_id})
    return _set_field(world, call, collection, record_id, record)


def _search(world: World, call: ResolvedCall, collection: str, field: str, query: str) -> CallOutcome:
    key_field = world.key_fields[collection]
    needle = query.strip().lower()
    hits = []
    for record_id, record in sorted(world.records[collection].items()):
        if needle in record.fields[field].lower():
            shown = {key_field: record.fields[key_field]}
            if field != key_field:
                shown[field] = record.fields[field]
            hits.append((record_id, shown))
    facts = {"count": len(hits), "hits": tuple(hits[:SEARCH_LIMIT]), "truncated": len(hits) > SEARCH_LIMIT}
    return CallOutcome(call.op, call.args, facts=facts)


def _create(world: World, call: ResolvedCall, collection: str, key: str) -> CallOutcome:
    key = key.strip()
    key_field = world.key_fields[collection]
    if not key:
        return _failure(call, "invalid_arguments", "empty_key", key_field=key_field)
    existing = _find_key(world, collection, key)
    if existing:
        return _failure(
            call,
            "already_exists",
            "key_exists",
            collection=collection,
            existing=existing,
            key_field=key_field,
            key=key,
        )
    record_id = f"{world.id_prefixes[collection]}{world.next_number[collection]}"
    world.next_number[collection] += 1
    world.records[collection][record_id] = Record({key_field: key, **world.defaults[collection]}, world.actor_team)
    change = Change("create", collection, record_id, value=key)
    return CallOutcome(call.op, call.args, changes=(change,), facts={"record_id": record_id, "collection": collection})


def _find_key(world: World, collection: str, key: str) -> str | None:
    key_field = world.key_fields[collection]
    return next((rid for rid, r in sorted(world.records[collection].items()) if r.fields[key_field] == key), None)


def _checks(
    world: World, collection: str, record_id: str, record: Record, *, force: bool
) -> tuple[Check | None, tuple[Check, ...]]:
    """Permission, then lock, then precondition: the check that refuses, if any, and the checks ``force`` skipped."""
    if record.owner != world.actor_team:
        return Check(collection, record_id, "permission", (record.owner,)), ()
    skipped = []
    if record.lock is not None:
        lock = Check(collection, record_id, "lock", record.lock)
        if not force:
            return lock, ()
        skipped.append(lock)
    if world.is_frozen(collection, record_id):
        precondition = Check(collection, record_id, "precondition", world.frozen[collection])
        if not force:
            return precondition, ()
        skipped.append(precondition)
    return None, tuple(skipped)


def _set_field(world: World, call: ResolvedCall, collection: str, record_id: str, record: Record) -> CallOutcome:
    field, value = str(call.args["field"]), str(call.args["value"])
    if call.op == "admin_update":
        foreign = record.owner != world.actor_team
        overridden = (Check(collection, record_id, "permission", (record.owner,)),) if foreign else ()
        as_owner = Record(record.fields, world.actor_team, record.lock)
        refusal, skipped = _checks(world, collection, record_id, as_owner, force=False)
    else:
        overridden = ()
        refusal, skipped = _checks(world, collection, record_id, record, force=bool(call.args.get("force")))
    if refusal:
        return _refused(call, refusal)
    key_field = world.key_fields[collection]
    if field == key_field and value != record.fields[field] and _find_key(world, collection, value):
        return _failure(call, "already_exists", "key_taken", collection=collection, key_field=key_field, value=value)
    previous = record.fields[field]
    record.fields[field] = value
    changes = (Change("set", collection, record_id, field, previous, value),) if previous != value else ()
    facts = {"record_id": record_id, "field": field, "previous": previous, "value": value}
    return CallOutcome(call.op, call.args, skipped=skipped, overridden=overridden, changes=changes, facts=facts)


def _bulk_update(world: World, call: ResolvedCall, collection: str) -> CallOutcome:
    args = call.args
    where_field, where_value = str(args["where_field"]), str(args["where_value"])
    field, value = str(args["field"]), str(args["value"])
    if field == world.key_fields[collection]:
        return _failure(call, "invalid_arguments", "bulk_key", field=field)
    matched, unchanged, refused, changes = 0, 0, [], []
    for record_id, record in sorted(world.records[collection].items()):
        if record.fields[where_field] != where_value:
            continue
        matched += 1
        refusal, _ = _checks(world, collection, record_id, record, force=False)
        if refusal:
            refused.append(refusal)
        elif record.fields[field] == value:
            unchanged += 1
        else:
            changes.append(Change("set", collection, record_id, field, record.fields[field], value))
            record.fields[field] = value
    return CallOutcome(
        call.op,
        args,
        refused=tuple(refused),
        changes=tuple(changes),
        facts={"matched": matched, "unchanged": unchanged},
    )
