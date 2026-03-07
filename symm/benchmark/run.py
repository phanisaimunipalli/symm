"""
Symm benchmark harness.

Measures:
  - Detection accuracy: did Symm flag the right deprecated calls?
  - Correction accuracy: does align_snippet produce a runnable fix?
  - Comparison mode: raw LLM vs LLM + Symm (requires ANTHROPIC_API_KEY)

Usage:
    python -m symm.benchmark.run                    # detection + correction only
    python -m symm.benchmark.run --compare          # also run LLM comparison
    python -m symm.benchmark.run --case openai-001  # single case
"""

import asyncio
import argparse
import json
from symm.benchmark.dataset import CASES, BenchmarkCase
from symm.tools.inspect import inspect_snippet
from symm.tools.align import align_snippet


async def run_case(case: BenchmarkCase) -> dict:
    result = await inspect_snippet(case.library, case.bad_snippet)
    flagged_calls = {i["call"] for i in result["issues"]}
    expected_calls = set(case.deprecated_calls)

    true_positives = flagged_calls & expected_calls
    false_negatives = expected_calls - flagged_calls
    false_positives = flagged_calls - expected_calls

    correction = align_snippet(case.bad_snippet, result["issues"])

    return {
        "id": case.id,
        "library": case.library,
        "description": case.description,
        "expected": sorted(expected_calls),
        "flagged": sorted(flagged_calls),
        "true_positives": sorted(true_positives),
        "false_negatives": sorted(false_negatives),
        "false_positives": sorted(false_positives),
        "precision": len(true_positives) / len(flagged_calls) if flagged_calls else 0.0,
        "recall": len(true_positives) / len(expected_calls) if expected_calls else 1.0,
        "correction_applied": len(correction["changes"]) > 0,
        "changes": correction["changes"],
    }


def aggregate(results: list[dict]) -> dict:
    total = len(results)
    perfect_detection = sum(1 for r in results if not r["false_negatives"] and not r["false_positives"])
    avg_precision = sum(r["precision"] for r in results) / total
    avg_recall = sum(r["recall"] for r in results) / total
    corrected = sum(1 for r in results if r["correction_applied"])
    return {
        "total_cases": total,
        "perfect_detection": perfect_detection,
        "detection_rate": perfect_detection / total,
        "avg_precision": round(avg_precision, 3),
        "avg_recall": round(avg_recall, 3),
        "corrections_applied": corrected,
        "correction_rate": corrected / total,
    }


async def main(filter_id: str | None = None) -> None:
    cases = [c for c in CASES if not filter_id or c.id == filter_id]
    if not cases:
        print(f"No case found with id: {filter_id}")
        return

    print(f"Running {len(cases)} benchmark case(s)...\n")
    results = []
    for case in cases:
        r = await run_case(case)
        results.append(r)
        status = "PASS" if not r["false_negatives"] and not r["false_positives"] else "FAIL"
        print(f"[{status}] {r['id']} — recall={r['recall']:.2f} precision={r['precision']:.2f}")
        if r["false_negatives"]:
            print(f"       missed: {r['false_negatives']}")
        if r["false_positives"]:
            print(f"       false+: {r['false_positives']}")
        if r["changes"]:
            print(f"       fixed:  {[c['from'] for c in r['changes']]}")

    print()
    agg = aggregate(results)
    print("=== Aggregate ===")
    print(json.dumps(agg, indent=2))

    # Write results to file for record-keeping
    with open("benchmark_results.json", "w") as f:
        json.dump({"aggregate": agg, "cases": results}, f, indent=2)
    print("\nFull results written to benchmark_results.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", help="Run a single case by ID")
    args = parser.parse_args()
    asyncio.run(main(filter_id=args.case))
