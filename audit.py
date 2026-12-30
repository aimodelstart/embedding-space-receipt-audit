"""Offline audit of declared dense retrieval receipts; never authenticates them."""
import argparse
import json
import re
import sys
from pathlib import Path

LIMIT = 32_768
SHA = re.compile(r"[0-9a-f]{64}")
SPACE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
RECIPE = ("bundle_sha256", "recipe_sha256", "normalized")
COMMON = ("space_id", "metric", "width")
METRIC = {"cosine", "dot", "l2"}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("not JSON")


def load(path):
    with Path(path).open("rb") as source:
        data = source.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("receipt too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)


def valid_field(key, value):
    if value is None:
        return True
    if key == "space_id":
        return type(value) is str and SPACE.fullmatch(value) is not None
    if key == "metric":
        return type(value) is str and value in METRIC
    if key == "width":
        return type(value) is int and 1 <= value <= 65_536
    if key == "normalized":
        return type(value) is bool
    if key in ("bundle_sha256", "recipe_sha256"):
        return type(value) is str and SHA.fullmatch(value) is not None
    return False


def errors(obj, kind):
    expected = set(COMMON) | ({"document", "expected_query"} if kind == "index" else {"query"})
    if type(obj) is not dict or set(obj) != expected | {"schema"}:
        return [kind]
    invalid = []
    if type(obj["schema"]) is not int or obj["schema"] != 1:
        invalid.append(f"{kind}.schema")
    for key in COMMON:
        if not valid_field(key, obj[key]):
            invalid.append(f"{kind}.{key}")
    for name in ("document", "expected_query") if kind == "index" else ("query",):
        recipe = obj[name]
        if type(recipe) is not dict or set(recipe) != set(RECIPE):
            invalid.append(f"{kind}.{name}")
            continue
        for field in RECIPE:
            if not valid_field(field, recipe[field]):
                invalid.append(f"{kind}.{name}.{field}")
    return invalid


def audit(index, query):
    invalid = errors(index, "index") + errors(query, "query")
    result = {"status": "INVALID", "invalid": invalid, "mismatch": [], "unknown": []}
    if invalid:
        return result
    mismatch, unknown = [], []
    for field in COMMON:
        compare(index[field], query[field], field, mismatch, unknown)
    for field in RECIPE:
        compare(index["expected_query"][field], query["query"][field],
                f"query.{field}", mismatch, unknown)
        if index["document"][field] is None:
            unknown.append(f"index.document.{field}")
    result.update(mismatch=mismatch, unknown=unknown)
    result["status"] = ("MISMATCH" if mismatch else "UNVERIFIED" if unknown
                        else "RECORDED_MATCH")
    return result


def compare(expected, observed, label, mismatch, unknown):
    if expected is None or observed is None:
        unknown.append(label)
    elif expected != observed:
        mismatch.append(label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index_receipt")
    parser.add_argument("query_receipt")
    args = parser.parse_args(argv)
    try:
        report = audit(load(args.index_receipt), load(args.query_receipt))
    except (OSError, UnicodeError, ValueError, RecursionError):
        report = {"status": "INVALID", "invalid": ["receipt_read_or_json"],
                  "mismatch": [], "unknown": []}
    print(json.dumps(report, sort_keys=True))
    return {"RECORDED_MATCH": 0, "MISMATCH": 1, "UNVERIFIED": 2, "INVALID": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
