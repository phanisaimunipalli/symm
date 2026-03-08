"""
LLM comparison benchmark.

Measures real-world API drift: prompts Claude to write code for the same
task as each benchmark case, then checks the raw output with and without
Symm post-processing.

Requires: ANTHROPIC_API_KEY environment variable.

Usage:
    python -m symm.benchmark.llm_compare
    python -m symm.benchmark.llm_compare --case openai-001
    python -m symm.benchmark.llm_compare --model claude-haiku-4-5-20251001
"""

import asyncio
import argparse
import json
import os
import re
import anthropic
from symm.benchmark.dataset import CASES, BenchmarkCase
from symm.tools.inspect import inspect_snippet
from symm.tools.align import align_snippet


MODEL = "claude-sonnet-4-6"

# Prompts designed to elicit stale API usage — we ask for code without
# specifying library version, which is the real-world scenario
TASK_PROMPTS: dict[str, str] = {
    "openai-001": "Write Python code to send a chat message to GPT-4 using the openai library and print the response.",
    "openai-002": "Write Python code to create text embeddings using the openai library.",
    "openai-003": "Write Python code to use openai's text completion and edit endpoints.",
    "openai-004": "Write Python code to transcribe an audio file using openai's Whisper model.",
    "openai-005": "Write Python code to check if text is safe using openai's moderation endpoint.",
    "openai-006": "Write Python code to create a fine-tuning job using the openai library.",
    "openai-007": "Write Python code to generate an image using openai's DALL-E.",
    "langchain-001": "Write Python code to create a ChatOpenAI LLM and OpenAIEmbeddings using LangChain.",
    "langchain-002": "Write Python code to build a RetrievalQA chain using LangChain.",
    "langchain-003": "Write Python code to create a FAISS vector store using LangChain.",
    "langchain-004": "Write Python code to create a zero-shot ReAct agent using LangChain.",
    "langchain-005": "Write Python code to create a conversation chain with memory using LangChain.",
    "pydantic-001": "Write Python code to define a Pydantic User model and serialize it to a dictionary.",
    "pydantic-002": "Write Python code to define a Pydantic model and serialize it to JSON.",
    "pydantic-003": "Write Python code to parse a dictionary into a Pydantic model.",
    "pydantic-004": "Write Python code to define a Pydantic model with a custom field validator.",
    "pydantic-005": "Write Python code to get the JSON schema of a Pydantic model.",
    "pydantic-006": "Write Python code to deserialize a JSON string into a Pydantic model.",
    "numpy-001": "Write Python code to create a boolean numpy array.",
    "numpy-002": "Write Python code to create a numpy array of integers.",
    "numpy-003": "Write Python code to create a numpy float array and compute its mean.",
    "numpy-004": "Write Python code to create a numpy complex number array.",
    "numpy-005": "Write Python code to create a numpy string array.",
    "numpy-006": "Write Python code to create a numpy object array of dicts.",
    "pandas-001": "Write Python code to append a row to a pandas DataFrame.",
    "pandas-002": "Write Python code to iterate over key-value pairs in a pandas Series.",
    "pandas-003": "Write Python code to swap the axes of a pandas DataFrame.",
    "sklearn-001": "Write Python code to split a dataset into train and test sets using scikit-learn.",
    "sklearn-002": "Write Python code to perform grid search cross-validation using scikit-learn.",
    "sklearn-003": "Write Python code to impute missing values in a dataset using scikit-learn.",
    "sklearn-004": "Write Python code to compute cross-validation scores using scikit-learn.",
    "tensorflow-001": "Write Python code to run a TensorFlow computation.",
    "tensorflow-002": "Write Python code to define model inputs using TensorFlow.",
    "tensorflow-003": "Write Python code to define model weights using TensorFlow variable scopes.",
    "anthropic-001": "Write Python code to send a message to Claude using the anthropic library.",
}


def _extract_code_block(text: str) -> str:
    """Extract Python code from a markdown code block if present."""
    match = re.search(r"```(?:python)?\n(.*?)```", text, re.DOTALL)
    return match.group(1).strip() if match else text.strip()


async def run_comparison_case(client: anthropic.Anthropic, case: BenchmarkCase) -> dict:
    task_prompt = TASK_PROMPTS.get(case.id)
    if not task_prompt:
        return {"id": case.id, "skipped": True, "reason": "no task prompt defined"}

    # Step 1: Get raw LLM output
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": (
                    f"{task_prompt}\n\n"
                    "Write only the Python code, no explanation needed. "
                    "Use the library's standard API."
                ),
            }],
        )
        raw_output = _extract_code_block(response.content[0].text)
    except Exception as e:
        return {"id": case.id, "error": str(e)}

    # Step 2: Inspect raw output for API drift
    raw_result = await inspect_snippet(case.library, raw_output)
    raw_issues = raw_result["issues"]

    # Step 3: Apply Symm correction
    correction = align_snippet(raw_output, raw_issues)
    corrected_output = correction["corrected"]

    # Step 4: Check corrected output
    corrected_result = await inspect_snippet(case.library, corrected_output)
    corrected_issues = corrected_result["issues"]

    # Step 5: Score against expected deprecated calls
    expected = set(case.deprecated_calls)
    raw_flagged = {i["call"] for i in raw_issues}
    corrected_flagged = {i["call"] for i in corrected_issues}

    raw_had_drift = bool(raw_flagged & expected)
    corrected_has_drift = bool(corrected_flagged)

    return {
        "id": case.id,
        "library": case.library,
        "task": task_prompt,
        "raw_output_snippet": raw_output[:300] + "..." if len(raw_output) > 300 else raw_output,
        "raw_issues_count": len(raw_issues),
        "raw_had_expected_drift": raw_had_drift,
        "raw_flagged": sorted(raw_flagged),
        "corrected_issues_count": len(corrected_issues),
        "corrected_has_drift": corrected_has_drift,
        "corrected_flagged": sorted(corrected_flagged),
        "symm_fixed": raw_had_drift and not corrected_has_drift,
        "changes_applied": correction["changes"],
    }


async def main(filter_id: str | None = None, model: str = MODEL) -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        return

    global MODEL
    MODEL = model

    client = anthropic.Anthropic(api_key=api_key)
    cases = [c for c in CASES if not filter_id or c.id == filter_id]
    if not cases:
        print(f"No case found with id: {filter_id}")
        return

    print(f"🦋 Symm LLM Comparison — {len(cases)} case(s) with model={MODEL}\n")
    results = []
    for case in cases:
        r = await run_comparison_case(client, case)
        results.append(r)
        if r.get("skipped"):
            print(f"[SKIP] {r['id']} — {r['reason']}")
        elif r.get("error"):
            print(f"[ERR ] {r['id']} — {r['error']}")
        else:
            had = "YES" if r["raw_had_expected_drift"] else " no"
            fixed = "FIXED" if r["symm_fixed"] else ("clean" if not r["raw_had_expected_drift"] else "unresolved")
            print(f"[{had}] {r['id']} drift={r['raw_issues_count']} → {fixed} ({r['corrected_issues_count']} remaining)")

    # Aggregate stats
    valid = [r for r in results if not r.get("skipped") and not r.get("error")]
    drift_cases = [r for r in valid if r["raw_had_expected_drift"]]
    fixed_cases = [r for r in drift_cases if r["symm_fixed"]]

    print(f"\n🦋 LLM Comparison Results ({MODEL})")
    agg = {
        "model": MODEL,
        "total_cases": len(valid),
        "cases_with_drift": len(drift_cases),
        "drift_rate": round(len(drift_cases) / len(valid), 3) if valid else 0,
        "symm_fixed": len(fixed_cases),
        "fix_rate_of_drift": round(len(fixed_cases) / len(drift_cases), 3) if drift_cases else 0,
    }
    print(json.dumps(agg, indent=2))

    output = {"aggregate": agg, "cases": results}
    with open("llm_compare_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print("\n🦋 Full results written to llm_compare_results.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", help="Run a single case by ID")
    parser.add_argument("--model", default=MODEL, help="Claude model to use")
    args = parser.parse_args()
    asyncio.run(main(filter_id=args.case, model=args.model))
