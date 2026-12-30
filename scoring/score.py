#!/usr/bin/env python3
"""Score predictions for "Different Names, Same Biology" (80 automated points).

    python scoring/score.py --answers practice/practice_answer_key.jsonl --pred predictions.jsonl

Both options accept several files, e.g. to score Round 1 and the final together.
Needs Python 3.8+ and no other packages. Evidence, confidence and reason are not checked.

Points (20 each)
  Gene normalization   resolvable mentions with the correct NCBI Gene ID
  Same / Distinct / Unresolved
                       pairs in that category with the correct decision AND both IDs

Deductions (only the larger one applies per case)
  -2  SAME predicted for a pair that is not SAME, or with the wrong shared ID
  -1  DISTINCT predicted for an UNRESOLVED pair

Missing, duplicated or invalid rows earn zero for the case but can still be deducted.
If the answers contain no pairs of a category, it is shown as n/a and left out of the maximum.
"""
import argparse
import json
import re
import sys

DECISIONS = ("SAME", "DISTINCT", "UNRESOLVED")
POINTS = 20


def read_jsonl(paths):
    """Yield (location, row, error) for every non-blank line."""
    for path in paths:
        with open(path, "rb") as handle:
            for number, raw in enumerate(handle, 1):
                if not raw.strip():
                    continue
                where = f"{path}:{number}"
                try:
                    row = json.loads(raw.decode("utf-8-sig"))
                except (ValueError, RecursionError):
                    yield where, None, "not valid JSON"
                    continue
                if not isinstance(row, dict):
                    yield where, None, "not a JSON object"
                elif not isinstance(row.get("case_id"), str):
                    yield where, None, "case_id is missing or not a string"
                else:
                    yield where, row, None


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value) is not None


def row_error(row):
    """Return why a row is invalid, or None if it is valid."""
    for key in ("gene_id_a", "gene_id_b"):
        if key not in row:
            return f"{key} is missing"
        if row[key] is not None and not valid_id(row[key]):
            return f"{key} must be a decimal string or null"
    if row.get("decision") not in DECISIONS:
        return "decision must be SAME, DISTINCT or UNRESOLVED"
    a, b = row["gene_id_a"], row["gene_id_b"]
    implied = "UNRESOLVED" if a is None or b is None else "SAME" if a == b else "DISTINCT"
    if row["decision"] != implied:
        return f"decision is {row['decision']} but the IDs imply {implied}"
    return None


def deduction(row, truth):
    if row.get("decision") == "SAME":
        a, b = row.get("gene_id_a"), row.get("gene_id_b")
        wrong_shared_id = valid_id(a) and a == b and a != truth["gene_id_a"]
        if truth["decision"] != "SAME" or wrong_shared_id:
            return 2
    if row.get("decision") == "DISTINCT" and truth["decision"] == "UNRESOLVED":
        return 1
    return 0


def load_answers(paths):
    answers = {}
    for where, row, error in read_jsonl(paths):
        error = error or row_error(row)
        if not error and row["case_id"] in answers:
            error = "duplicate case_id"
        if error:
            sys.exit(f"Problem in the answers file, {where}: {error}")
        answers[row["case_id"]] = row
    if not answers:
        sys.exit("The answers file has no cases.")
    return answers


def score(answers, pred_paths):
    rows = {case_id: [] for case_id in answers}
    warnings = []
    for where, row, error in read_jsonl(pred_paths):
        if not error and row["case_id"] not in answers:
            error = f"unknown case_id {row['case_id']!r}"
        if error:
            warnings.append(f"{where}: {error}; row ignored")
        else:
            rows[row["case_id"]].append(row)

    names = ("Gene normalization", *DECISIONS)
    correct, total = dict.fromkeys(names, 0), dict.fromkeys(names, 0)
    lost = false_merges = 0
    cases = []
    for case_id, truth in answers.items():
        found = rows[case_id]
        if not found:
            problem = "missing"
        elif len(found) > 1:
            problem = "duplicated"
        else:
            problem = row_error(found[0])
        if problem:
            warnings.append(f"{case_id}: {problem}; case earns zero")
        row = None if problem else found[0]

        hits = []
        for key in ("gene_id_a", "gene_id_b"):
            hit = row is not None and row[key] == truth[key]
            hits.append(hit)
            if truth[key] is not None:
                total["Gene normalization"] += 1
                correct["Gene normalization"] += hit
        # A valid row with both IDs right necessarily has the right decision.
        pair_ok = all(hits)
        total[truth["decision"]] += 1
        correct[truth["decision"]] += pair_ok

        penalty = max((deduction(r, truth) for r in found), default=0)
        lost += penalty
        false_merges += penalty == 2
        cases.append((case_id, truth["decision"], pair_ok, penalty))

    earned = sum(POINTS * correct[n] / total[n] for n in names if total[n])
    return {
        "correct": correct,
        "total": total,
        "deductions": lost,
        "false_merges": false_merges,
        "score": max(0.0, earned - lost),
        "maximum": POINTS * sum(1 for n in names if total[n]),
        "cases": cases,
        "warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--answers", nargs="+", required=True, help="answer key(s), JSON Lines")
    parser.add_argument("--pred", nargs="+", required=True, help="prediction file(s), JSON Lines")
    args = parser.parse_args()
    try:
        result = score(load_answers(args.answers), args.pred)
    except OSError as error:
        sys.exit(f"Cannot read file: {error}")

    for warning in result["warnings"]:
        print(f"WARNING  {warning}", file=sys.stderr)
    for case_id, expected, ok, penalty in result["cases"]:
        note = f"  (-{penalty})" if penalty else ""
        print(f"{case_id:<16}{expected:<12}{'correct' if ok else 'wrong'}{note}")
    print()
    for name, right in result["correct"].items():
        count = result["total"][name]
        points = f"{POINTS * right / count:5.2f} / {POINTS}" if count else "n/a"
        print(f"{name:<20}{right:>3}/{count:<5}{points}")
    print(f"{'Deductions':<29}{-result['deductions']:5.2f}")
    print(f"{'False merges':<29}{result['false_merges']:>2}")
    print(f"{'SCORE':<29}{result['score']:5.2f} / {result['maximum']}")


if __name__ == "__main__":
    main()
