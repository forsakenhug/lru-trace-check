import argparse
from collections import OrderedDict
import json
from pathlib import Path
import sys


def audit(steps, capacity):
    if not isinstance(steps, list):
        raise ValueError("trace must be an array")
    keys = OrderedDict()
    findings = []
    reads = 0
    for index, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise ValueError(f"step {index}: expected an object")
        op = step.get("op")
        if op == "clear" and set(step) == {"op"}:
            keys.clear()
            continue
        key = step.get("key")
        if not isinstance(key, str):
            raise ValueError(f"step {index}: expected a string key")
        if op == "set" and set(step) == {"op", "key"}:
            if capacity:
                keys[key] = None
                keys.move_to_end(key)
                if len(keys) > capacity:
                    keys.popitem(last=False)
        elif op == "get" and set(step) == {"op", "key", "hit"} and type(step["hit"]) is bool:
            reads += 1
            expected = key in keys
            if expected:
                keys.move_to_end(key)
            if expected != step["hit"]:
                findings.append({"step": index, "expected_hit": expected, "observed_hit": step["hit"]})
        else:
            raise ValueError(f"step {index}: expected set, clear, or get with a Boolean hit")
    if not reads:
        raise ValueError("trace contains no observed reads")
    return {"capacity": capacity, "reads": reads, "mismatches": findings}


def unique_objects(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON key: {name}")
        result[name] = value
    return result


def main():
    cli = argparse.ArgumentParser(description="Compare a captured LRU hit/miss trace to a reference model.")
    cli.add_argument("trace")
    cli.add_argument("--capacity", type=int, required=True)
    args = cli.parse_args()
    if args.capacity < 0:
        cli.error("capacity must be a nonnegative integer")
    try:
        steps = json.loads(Path(args.trace).read_text(encoding="utf-8-sig"),
                           object_pairs_hook=unique_objects)
        result = audit(steps, args.capacity)
    except (OSError, ValueError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["mismatches"]))


if __name__ == "__main__":
    sys.exit(main())
