"""
align_snippet — applies issue fixes returned by inspect_snippet to
produce a corrected code snippet.

Handles three import styles:
  1. Direct:  import openai        -> openai.ChatCompletion.create -> openai.chat.completions.create
  2. Alias:   import tensorflow as tf -> tf.Session -> tf.compat.v1.Session
  3. From:    from langchain.chat_models import ChatOpenAI -> rewrite import line
"""

import ast
import re


def _build_reverse_map(snippet: str) -> dict[str, str]:
    """Build full_qualified_name -> local_name mapping from import statements."""
    try:
        tree = ast.parse(snippet)
    except SyntaxError:
        return {}
    reverse: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                local = alias.asname or alias.name
                full = f"{node.module}.{alias.name}"
                reverse[full] = local
        elif isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name
                reverse[alias.name] = local
    return reverse


def _localize(full_name: str, reverse_map: dict[str, str]) -> str:
    """
    Convert a fully-qualified name to how it literally appears in the snippet.
    e.g. 'tensorflow.Session' -> 'tf.Session' (when import tensorflow as tf)
    e.g. 'langchain.chat_models.ChatOpenAI' -> 'ChatOpenAI' (when from langchain.chat_models import ChatOpenAI)
    """
    if full_name in reverse_map:
        return reverse_map[full_name]
    for full_prefix, local in reverse_map.items():
        if full_name.startswith(full_prefix + "."):
            return local + full_name[len(full_prefix):]
    return full_name


def _is_from_import(full_name: str, reverse_map: dict[str, str]) -> bool:
    """Returns True if this name came from a 'from X import Y' statement."""
    return full_name in reverse_map


def _rewrite_from_import_line(snippet: str, old_module: str, old_symbol: str, new_module: str, new_symbol: str) -> str:
    """
    Rewrite a `from X.Y import Z` line.
    If the module changes, splits into separate imports.
    If only the symbol changes, rewrites in place.
    """
    pattern = re.compile(
        rf"(from\s+{re.escape(old_module)}\s+import\s+)([^\n]+)"
    )

    def replacer(m: re.Match) -> str:
        prefix = m.group(1)
        names_str = m.group(2)
        names = [n.strip() for n in names_str.split(",")]

        if old_module == new_module:
            new_names = [new_symbol if n == old_symbol else n for n in names]
            return f"{prefix}{', '.join(new_names)}"
        else:
            remaining = [n for n in names if n != old_symbol]
            result_lines = []
            if remaining:
                result_lines.append(f"from {old_module} import {', '.join(remaining)}")
            result_lines.append(f"from {new_module} import {new_symbol}")
            return "\n".join(result_lines)

    return pattern.sub(replacer, snippet)


def align_snippet(snippet: str, issues: list[dict]) -> dict:
    """
    MCP tool: apply deprecation fixes to a Python code snippet.

    Args:
        snippet: Original Python code snippet.
        issues:  List of issue dicts from inspect_snippet output.

    Returns:
        {
          "original": str,
          "corrected": str,
          "changes": [{"from": str, "to": str}],
          "manual_review": [str]
        }
    """
    corrected = snippet
    changes = []
    manual_review = []

    reverse_map = _build_reverse_map(snippet)

    actionable = [i for i in issues if i.get("replacement")]
    no_replacement = [i for i in issues if not i.get("replacement")]

    for issue in no_replacement:
        manual_review.append(issue["call"])

    # Longest first to avoid partial replacements
    actionable.sort(key=lambda i: len(i["call"]), reverse=True)

    for issue in actionable:
        old_full = issue["call"]
        new_full = issue["replacement"]
        old_local = _localize(old_full, reverse_map)
        new_local = _localize(new_full, reverse_map)
        applied = False

        if _is_from_import(old_full, reverse_map):
            old_parts = old_full.rsplit(".", 1)
            new_parts = new_full.rsplit(".", 1)
            if len(old_parts) == 2 and len(new_parts) == 2:
                new_corrected = _rewrite_from_import_line(
                    corrected, old_parts[0], old_parts[1], new_parts[0], new_parts[1]
                )
                # If symbol also changed, replace at call sites too
                if old_local != new_local:
                    call_pattern = rf"(?<![a-zA-Z0-9_.]){re.escape(old_local)}(?![a-zA-Z0-9_])"
                    new_corrected = re.sub(call_pattern, new_local, new_corrected)
                if new_corrected != corrected:
                    corrected = new_corrected
                    changes.append({"from": old_full, "to": new_full})
                    applied = True

        if not applied:
            # Instance method pattern (replacement starts with '.'): e.g. .dict -> .model_dump
            if new_full.startswith(".") and old_full.startswith("."):
                method_old = old_full.lstrip(".")
                method_new = new_full.lstrip(".")
                call_pattern = rf"(?<=[a-zA-Z0-9_])\b{re.escape(method_old)}\b(?=\s*\()"
                new_corrected, n = re.subn(call_pattern, method_new, corrected)
                if n > 0:
                    corrected = new_corrected
                    changes.append({"from": method_old, "to": method_new})
            else:
                # Direct or aliased import — replace literal occurrence
                call_pattern = rf"(?<![a-zA-Z0-9_.]){re.escape(old_local)}(?![a-zA-Z0-9_])"
                new_corrected, n = re.subn(call_pattern, new_local, corrected)
                if n > 0:
                    corrected = new_corrected
                    changes.append({"from": old_local, "to": new_local})

    return {
        "original": snippet,
        "corrected": corrected,
        "changes": changes,
        "manual_review": manual_review,
    }
