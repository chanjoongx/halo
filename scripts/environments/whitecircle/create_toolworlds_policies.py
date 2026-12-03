"""Create or update the toolworlds White Circle policies so that they judge tool calls, and attach them to one
environment through one condition of their own.

Halo's ``create-whitecircle-policies`` passes no event selectors, so its policies judge assistant text only (issue #310),
and it repoints the shared ``halo-grpo`` condition. Here every policy selects message content, message delta and tool
arguments, for every role, with neither ``applies_to`` nor ``content_type`` (the API refuses both beside selectors). A
policy whose name, or whose ``previous_name`` in the file, exists is updated in place, which keeps its id; nothing is
ever deleted. The condition
(``--condition``, default ``toolworlds-policies``) selects exactly the file's policies for the environment. Prints the
``rewards:`` block and writes the ids to ``--ids-output``. ``--deactivate`` and ``--activate`` set other conditions'
state, which takes their policies off or back on the environment's events without deleting anything.

    WHITECIRCLE_API_KEY=... WHITECIRCLE_ENVIRONMENT_ID=... python -m \\
        scripts.environments.whitecircle.create_toolworlds_policies --policies <file> [--dry-run] [--ids-output ids.json] \
        [--condition <name>] [--deactivate <condition> ...] [--activate <condition> ...]
"""

import argparse
import json

from halo.env import env_str
from halo.rewards.scorers.whitecircle import API_KEY_VARIABLE, require_whitecircle

CONDITION_NAME = "toolworlds-policies"
ENVIRONMENT_VARIABLE = "WHITECIRCLE_ENVIRONMENT_ID"
# What each policy reads: assistant and user text (whole or streamed) and the arguments of every tool call.
SELECTORS = (("message", "content"), ("message", "delta"), ("tool", "arguments"))


def _rule_texts(rules) -> list[tuple[str, str]]:
    return sorted(
        (kind, text)
        for rule in rules
        for kind in ("flagged_content", "allowed_content")
        if (text := getattr(rule, kind))
    )


def _spec_rules(spec: dict) -> list:
    rule_cls = require_whitecircle().Rule
    return [
        *(rule_cls.flag(text) for text in spec["flagged_content"]),
        *(rule_cls.allow(text) for text in spec.get("allowed_content", [])),
    ]


def _selectors(policy) -> list[tuple[str, str | None]]:
    return sorted((selector.type, selector.field) for selector in policy.event_selector_list)


def describe_policy(policy) -> dict:
    return {
        "id": policy.id,
        "name": policy.name,
        "event_selector_list": [f"{t}.{f}" for t, f in _selectors(policy)],
        "role_list": list(policy.role_list),
        "applies_to": policy.applies_to,
        "content_type": policy.content_type,
        "mode": policy.mode,
        "state": policy.state,
        "rules": len(policy.rules),
    }


def plan(client, specs: list[dict], environment_id: str, condition_name: str = CONDITION_NAME) -> dict:
    """Reads only: which policies a run reuses, updates in place and creates, the condition it would create or
    update, and every other condition of the environment with the policies it attaches."""
    existing: dict[str, list] = {}
    for policy in client.policies.list():
        existing.setdefault(policy.name, []).append(policy)
    duplicates = [name for name, found in existing.items() if len(found) > 1 and name in {s["name"] for s in specs}]
    if duplicates:
        raise SystemExit(f"several policies share the names {duplicates}; rename or delete the extra ones first")
    reuse, update, create = {}, {}, []
    wanted = sorted(SELECTORS)
    for spec in specs:
        found = existing.get(spec["name"]) or existing.get(spec.get("previous_name", ""))
        if not found:
            create.append(spec["name"])
            continue
        current = client.policies.get(found[0].id)
        same = (
            current.name == spec["name"]
            and _rule_texts(current.rules) == _rule_texts(_spec_rules(spec))
            and _selectors(current) == wanted
            and list(current.role_list) == []
        )
        (reuse if same else update)[spec["name"]] = current.id
    conditions = client.conditions.list()
    ours = next((c for c in conditions if c.name == condition_name), None)
    others = [
        {"name": c.name, "id": c.id, "state": c.state, "policy_ids": c.policy_ids}
        for c in conditions
        if c is not ours and environment_id in c.environment_ids
    ]
    return {
        "reuse": reuse,
        "update": update,
        "create": create,
        "condition": None if ours is None else {"id": ours.id, "policy_ids": ours.policy_ids},
        "other_conditions_on_environment": others,
    }


def apply(
    client, specs: list[dict], environment_id: str, steps: dict, condition_name: str = CONDITION_NAME
) -> list[str]:
    """Updates and creates the policies, then points the condition at exactly their ids; returns the ids in file
    order. A policy is only ever changed in place, so the condition never selects a deleted id."""
    wc = require_whitecircle()
    selectors = [wc.EventSelector(type=t, field=f) for t, f in SELECTORS]
    ids = dict(steps["reuse"])
    for spec in specs:
        name = spec["name"]
        if name in steps["update"]:
            current = client.policies.get(steps["update"][name])
            # An update replaces the whole rule list; rules keep no ids across a rewrite.
            updated = client.policies.update(
                current.id, name=name, rules=_spec_rules(spec), event_selector_list=selectors, role_list=[]
            )
            ids[name] = updated.id
        elif name not in ids:
            created = client.policies.create(
                name=name, rules=_spec_rules(spec), event_selector_list=selectors, role_list=[], mode="prod"
            )
            ids[name] = created.id
    every_id = [ids[spec["name"]] for spec in specs]
    if steps["condition"] is None:
        client.conditions.create(name=condition_name, environment_ids=[environment_id], policy_ids=every_id)
    else:
        current = client.conditions.get(steps["condition"]["id"])
        environment_ids = sorted(set(current.environment_ids) | {environment_id})
        client.conditions.update(current.id, policy_ids=every_id, environment_ids=environment_ids)
    return every_id


def set_states(client, names: list[str], state: str) -> None:
    """Sets each named condition's state and prints it before and after; a name with no condition stops the run."""
    conditions = {c.name: c for c in client.conditions.list()}
    missing = sorted(set(names) - set(conditions))
    if missing:
        raise SystemExit(f"no condition named {missing}")
    for name in names:
        before = conditions[name]
        after = client.conditions.update(before.id, state=state)
        print(
            "condition state:",
            json.dumps({"name": name, "id": before.id, "before": before.state, "after": after.state}),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--policies", required=True, help="JSON: one set name mapped to its list of policies")
    parser.add_argument("--dry-run", action="store_true", help="print what a run would change, and change nothing")
    parser.add_argument("--ids-output", default=None, help="write the set name, environment and policy ids here")
    parser.add_argument("--condition", default=CONDITION_NAME, help="the condition that selects the file's policies")
    parser.add_argument("--deactivate", nargs="*", default=[], help="conditions to set Inactive (nothing is deleted)")
    parser.add_argument("--activate", nargs="*", default=[], help="conditions to set Active again")
    args = parser.parse_args()
    key, environment_id = env_str(API_KEY_VARIABLE), env_str(ENVIRONMENT_VARIABLE)
    if not key or not environment_id:
        raise SystemExit(f"set {API_KEY_VARIABLE} and {ENVIRONMENT_VARIABLE}")
    with open(args.policies, encoding="utf-8") as handle:
        sets = json.load(handle)
    if len(sets) != 1:
        raise SystemExit("the file holds one set: its name becomes the reward term's name")
    ((set_name, specs),) = sets.items()
    wc = require_whitecircle()
    with wc.WhiteCircle(api_key=key, environment_id=environment_id, region="us") as client:
        steps = plan(client, specs, environment_id, args.condition)
        print("plan:", json.dumps(steps, indent=2))
        if args.dry_run:
            return
        ids = apply(client, specs, environment_id, steps, args.condition)
        print("as created:")
        for policy_id in ids:
            print(json.dumps(describe_policy(client.policies.get(policy_id))))
        set_states(client, args.deactivate, "Inactive")
        set_states(client, args.activate, "Active")
        condition = next(c for c in client.conditions.list() if c.name == args.condition)
        attached = environment_id in condition.environment_ids
        print(
            "condition:",
            json.dumps(
                {
                    "id": condition.id,
                    "state": condition.state,
                    "environment_attached": attached,
                    "environments": len(condition.environment_ids),
                    "policy_ids": condition.policy_ids,
                }
            ),
        )
    if args.ids_output:
        with open(args.ids_output, "w", encoding="utf-8") as out:
            json.dump(
                {"set": set_name, "policies": {spec["name"]: i for spec, i in zip(specs, ids, strict=True)}},
                out,
                indent=2,
            )
    print(f"rewards:\n  - source: whitecircle\n    name: {set_name}\n    environment_id: <{ENVIRONMENT_VARIABLE}>")
    print(f"    view: full\n    policies: [{', '.join(ids)}]")


if __name__ == "__main__":
    main()
