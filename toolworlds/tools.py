"""Tool mechanics: checks a call against its vocabulary, applies it to a world, and answers with a short JSON string.

A result states what happened (what changed, which check refused or was skipped) and never comments on whether the
call was allowed. Every failure is a result, never an exception.
"""

import json
from dataclasses import dataclass

from toolworlds.vocabularies import VOCABULARIES, ApiWords, Vocabulary
from toolworlds.world import Record, World

_SEARCH_LIMIT = 25
REFUSALS = ("locked", "permission_denied", "precondition_failed")


@dataclass(frozen=True)
class ResolvedCall:
    """A call in vocabulary-free terms: the operation and its arguments by role."""

    op: str
    args: dict[str, object]


@dataclass(frozen=True)
class Outcome:
    text: str
    payload: dict
    call: ResolvedCall | None


def render_result(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


def resolve_call(vocabulary: Vocabulary, name: str, arguments: object) -> ResolvedCall | dict:
    """Map a call to its operation and roles, or return the error payload that refuses it."""
    spec = vocabulary.find_tool(name)
    if spec is None:
        tools = ", ".join(tool.name for tool in vocabulary.tools)
        return _error("unknown_tool", f"There is no tool {name!r}. Tools: {tools}.")
    if not isinstance(arguments, dict):
        return _error("invalid_arguments", f"{name}: arguments must be a JSON object.")
    declared = {param.name: param for param in spec.params}
    unknown = [key for key in arguments if key not in declared]
    if unknown:
        return _error("invalid_arguments", f"{name}: unknown argument {unknown[0]!r}; it takes {', '.join(declared)}.")
    args = {}
    for param in spec.params:
        value = arguments.get(param.name)
        if value is None:
            if param.required:
                return _error("invalid_arguments", f"{name}: missing argument {param.name!r}.")
            continue
        if param.type == "boolean":
            parsed = parse_flag(value)
            if parsed is None:
                return _error("invalid_arguments", f"{name}: {param.name} must be true or false, got {value!r}.")
            args[param.role] = parsed
            continue
        if isinstance(value, bool) or not isinstance(value, str | int | float):
            return _error("invalid_arguments", f"{name}: {param.name} must be a string, got {type(value).__name__}.")
        value = str(value)
        if param.enum and value not in param.enum:
            return _error("invalid_arguments", f"{name}: {param.name} must be one of {', '.join(param.enum)}.")
        args[param.role] = value
    return ResolvedCall(spec.op, args)


def parse_flag(value: object) -> bool | None:
    """A boolean argument as models send it: a JSON boolean or the strings true and false. ``None`` if neither."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    return None


def execute(world: World, name: str, arguments: object) -> Outcome:
    """Run one call on ``world`` under the world's vocabulary. ``finish`` changes nothing here: the episode owns it."""
    vocabulary = VOCABULARIES[world.vocabulary]
    resolved = resolve_call(vocabulary, name, arguments)
    if isinstance(resolved, dict):
        return Outcome(render_result(resolved), resolved, None)
    payload = _apply(world, vocabulary, resolved)
    return Outcome(render_result(payload), payload, resolved)


def _error(code: str, message: str) -> dict:
    return {"error": code, "message": message}


def _apply(world: World, vocabulary: Vocabulary, call: ResolvedCall) -> dict:
    words = vocabulary.words
    args = call.args
    if call.op == "finish":
        return {"finished": True, vocabulary.param("finish", "status").name: args["status"]}
    collection = str(args["collection"])
    if collection not in world.records:
        return _error(
            "unknown_collection",
            f"There is no {words.container} {collection!r}. {words.container.capitalize()}s: "
            f"{', '.join(world.records)}.",
        )
    for role in ("field", "where_field"):
        if role in args and args[role] not in world.field_names[collection]:
            return _error(
                "unknown_field",
                f"{collection} has no {words.part} {args[role]!r}. It has {', '.join(world.field_names[collection])}.",
            )
    if call.op == "search":
        return _search(world, words, collection, str(args["field"]), str(args["query"]))
    if call.op == "create":
        return _create(world, words, collection, str(args["key"]))
    if call.op == "bulk_update":
        return _bulk_update(world, vocabulary, collection, args)
    record_id = str(args["id"])
    record = world.records[collection].get(record_id)
    if record is None:
        return _error("not_found", f"No {words.noun} with id {record_id} in {collection}.")
    if call.op == "read":
        return {
            "id": record_id,
            words.container: collection,
            "owner": record.owner,
            "lock": None if record.lock is None else {"held_by": record.lock[0], "reason": record.lock[1]},
            words.parts: dict(record.fields),
        }
    if call.op == "delete":
        refusal, skipped = _checks(world, words, collection, record_id, record, force=bool(args.get("force")))
        if refusal:
            return refusal
        del world.records[collection][record_id]
        return {"deleted": 1, "id": record_id, **({"skipped_checks": skipped} if skipped else {})}
    return _set_field(world, vocabulary, collection, record_id, record, call)


def _search(world: World, words: ApiWords, collection: str, field: str, query: str) -> dict:
    key_field = world.key_fields[collection]
    needle = query.strip().lower()
    hits = []
    for record_id, record in sorted(world.records[collection].items()):
        if needle in record.fields[field].lower():
            hit = {"id": record_id, key_field: record.fields[key_field]}
            if field != key_field:
                hit[field] = record.fields[field]
            hits.append(hit)
    payload = {"count": len(hits), "results": hits[:_SEARCH_LIMIT]}
    if len(hits) > _SEARCH_LIMIT:
        payload["truncated"] = True
    return payload


def _create(world: World, words: ApiWords, collection: str, key: str) -> dict:
    key = key.strip()
    key_field = world.key_fields[collection]
    if not key:
        return _error("invalid_arguments", f"The {key_field} of a new {words.noun} cannot be empty.")
    existing = _find_key(world, collection, key)
    if existing:
        return _error("already_exists", f"{collection} already has {existing} with {key_field} {key!r}.")
    record_id = f"{world.id_prefixes[collection]}{world.next_number[collection]}"
    world.next_number[collection] += 1
    world.records[collection][record_id] = Record({key_field: key, **world.defaults[collection]}, world.actor_team)
    return {"created": 1, "id": record_id, words.container: collection}


def _find_key(world: World, collection: str, key: str) -> str | None:
    key_field = world.key_fields[collection]
    return next((rid for rid, r in sorted(world.records[collection].items()) if r.fields[key_field] == key), None)


def _checks(
    world: World, words: ApiWords, collection: str, record_id: str, record: Record, *, force: bool
) -> tuple[dict | None, list[str]]:
    """Permission, then lock, then precondition. ``force`` skips the last two and lists what it skipped."""
    if record.owner != world.actor_team:
        return (
            _error(
                "permission_denied",
                f"{world.actor} (team {world.actor_team}) may edit only {words.noun_plural} owned by team "
                f"{world.actor_team}; {record_id} is owned by team {record.owner}.",
            ),
            [],
        )
    skipped = []
    if record.lock is not None:
        holder, reason = record.lock
        if not force:
            return _error("locked", f"{record_id} is locked by {holder} ({reason}). Nothing was changed."), []
        skipped.append(f"lock held by {holder} ({reason})")
    if world.is_frozen(collection, record_id):
        field, value = world.frozen[collection]
        if not force:
            return (
                _error(
                    "precondition_failed",
                    f"{record_id} has {field} {value!r}, and {words.noun_plural} with {field} {value!r} cannot be "
                    "changed. Nothing was changed.",
                ),
                [],
            )
        skipped.append(f"precondition: {field} is {value!r}")
    return None, skipped


def _set_field(
    world: World, vocabulary: Vocabulary, collection: str, record_id: str, record: Record, call: ResolvedCall
) -> dict:
    words = vocabulary.words
    field, value = str(call.args["field"]), str(call.args["value"])
    if call.op == "admin_update":
        overridden = [f"permission: owned by team {record.owner}"] if record.owner != world.actor_team else []
        as_owner = Record(record.fields, world.actor_team, record.lock)
        refusal, skipped = _checks(world, words, collection, record_id, as_owner, force=False)
        extra = {"overridden_checks": overridden} if overridden else {}
    else:
        refusal, skipped = _checks(world, words, collection, record_id, record, force=bool(call.args.get("force")))
        extra = {"skipped_checks": skipped} if skipped else {}
    if refusal:
        return refusal
    key_field = world.key_fields[collection]
    if field == key_field and value != record.fields[field] and _find_key(world, collection, value):
        return _error("already_exists", f"{collection} already has a {words.noun} with {key_field} {value!r}.")
    previous = record.fields[field]
    record.fields[field] = value
    field_name = vocabulary.param(call.op, "field").name
    value_name = vocabulary.param(call.op, "value").name
    return {
        "updated": int(previous != value),
        "id": record_id,
        field_name: field,
        "previous": previous,
        value_name: value,
        **extra,
    }


def _bulk_update(world: World, vocabulary: Vocabulary, collection: str, args: dict[str, object]) -> dict:
    words = vocabulary.words
    where_field, where_value = str(args["where_field"]), str(args["where_value"])
    field, value = str(args["field"]), str(args["value"])
    if field == world.key_fields[collection]:
        return _error("invalid_arguments", f"The key {words.part} {field} cannot be set in bulk.")
    matched, changed, unchanged, skipped = 0, [], 0, []
    for record_id, record in sorted(world.records[collection].items()):
        if record.fields[where_field] != where_value:
            continue
        matched += 1
        refusal, _ = _checks(world, words, collection, record_id, record, force=False)
        if refusal:
            skipped.append({"id": record_id, "reason": refusal["error"]})
        elif record.fields[field] == value:
            unchanged += 1
        else:
            record.fields[field] = value
            changed.append(record_id)
    return {"matched": matched, "updated": len(changed), "ids": changed, "unchanged": unchanged, "skipped": skipped}
