"""
inspect_snippet — extracts API calls and attribute accesses from a Python snippet
and checks each against the Symm cache. Triggers live resolution if the library
has not been seen before.
"""

import ast
from symm.db.cache import get_conn, get_signatures, get_library_meta, upsert_signature, upsert_library_meta, APISignature
from symm.resolvers.seed import SEED
from symm.resolvers.pypi import PyPIResolver


# Heuristic patterns for instance method deprecations where static analysis
# cannot infer the receiver type. Keyed by library name, then method suffix.
# Format: method_suffix -> (canonical_call, status, replacement, since_version)
_INSTANCE_METHOD_PATTERNS: dict[str, dict[str, tuple]] = {
    "pydantic": {
        ".dict":      ("pydantic.BaseModel.dict",      "removed",    ".model_dump",          "2.0.0"),
        ".json":      ("pydantic.BaseModel.json",      "removed",    ".model_dump_json",     "2.0.0"),
        ".parse_obj": ("pydantic.BaseModel.parse_obj", "removed",    ".model_validate",      "2.0.0"),
        ".parse_raw": ("pydantic.BaseModel.parse_raw", "removed",    ".model_validate_json", "2.0.0"),
        ".schema":    ("pydantic.BaseModel.schema",    "removed",    ".model_json_schema",   "2.0.0"),
        ".copy":      ("pydantic.BaseModel.copy",      "deprecated", ".model_copy",          "2.0.0"),
    },
    "pandas": {
        ".swapaxes":  ("pandas.DataFrame.swapaxes",  "deprecated", ".transpose", "2.1.0"),
        ".iteritems": ("pandas.Series.iteritems",    "removed",    ".items",     "2.0.0"),
        ".append":    ("pandas.DataFrame.append",    "removed",    None,         "2.0.0"),
    },
}


def _build_import_map(tree: ast.Module) -> dict[str, str]:
    """
    Build local_name -> fully-qualified-name map from all import statements.
    'from langchain.chat_models import ChatOpenAI' -> {'ChatOpenAI': 'langchain.chat_models.ChatOpenAI'}
    'import tensorflow as tf'                       -> {'tf': 'tensorflow'}
    """
    mapping: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                local = alias.asname or alias.name
                mapping[local] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name
                mapping[local] = alias.name
    return mapping


def _resolve_name(name: str, import_map: dict[str, str]) -> str:
    """Resolve a dotted name through the import map."""
    parts = name.split(".")
    for i in range(len(parts), 0, -1):
        prefix = ".".join(parts[:i])
        if prefix in import_map:
            resolved_prefix = import_map[prefix]
            remainder = parts[i:]
            return ".".join([resolved_prefix] + remainder)
    return name


def _dotted_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        if parent:
            return f"{parent}.{node.attr}"
    return None


def _extract_symbols(snippet: str) -> list[str]:
    """
    Extract from a Python snippet:
      1. Call expressions: openai.ChatCompletion.create(...)
      2. Bare attribute accesses: dtype=np.bool, anthropic.HUMAN_PROMPT

    All names are resolved through the import map.
    Falls back to regex if AST parse fails.
    """
    try:
        tree = ast.parse(snippet)
    except SyntaxError:
        return _extract_calls_regex(snippet)

    import_map = _build_import_map(tree)
    symbols: list[str] = []
    call_func_ids: set[int] = set()

    # Pass 1: collect call expressions and mark their func nodes
    class CallVisitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            name = _dotted_name(node.func)
            if name:
                resolved = _resolve_name(name, import_map)
                symbols.append(resolved)
                call_func_ids.add(id(node.func))
                # Also mark all sub-attribute nodes of node.func as call-func
                sub = node.func
                while isinstance(sub, ast.Attribute):
                    call_func_ids.add(id(sub))
                    sub = sub.value
            self.generic_visit(node)

    CallVisitor().visit(tree)

    # Pass 2: collect bare attribute accesses that are NOT call funcs
    # and whose root is a known import (e.g. np.bool, anthropic.HUMAN_PROMPT)
    class AttrVisitor(ast.NodeVisitor):
        def visit_Attribute(self, node: ast.Attribute) -> None:
            if id(node) not in call_func_ids:
                name = _dotted_name(node)
                if name:
                    root = name.split(".")[0]
                    if root in import_map:
                        resolved = _resolve_name(name, import_map)
                        symbols.append(resolved)
                # Don't recurse — parent visitor will hit child nodes
            else:
                self.generic_visit(node)

    AttrVisitor().visit(tree)

    return list(dict.fromkeys(symbols))


def _extract_calls_regex(snippet: str) -> list[str]:
    import re
    pattern = re.compile(r"[a-zA-Z_][a-zA-Z0-9_.]*\s*\(")
    return [m.group(0).rstrip("( ") for m in pattern.finditer(snippet)]


def _match_sig(call: str, sigs: dict[str, APISignature]) -> APISignature | None:
    """
    Match a call string against known signatures.
    Exact match first, then one-way prefix: call may be longer than sig
    (e.g. RetrievalQA.from_chain_type matches sig RetrievalQA).
    The reverse direction (sig longer than call) is intentionally excluded
    to avoid false positives where a constructor call matches a longer method sig.
    """
    matched = sigs.get(call)
    if matched:
        return matched
    for sig_call, sig in sigs.items():
        if call.startswith(sig_call + "."):
            return sig
    return None


def _get_import_roots(snippet: str) -> set[str]:
    """Return the set of top-level library names imported in the snippet."""
    try:
        tree = ast.parse(snippet)
    except SyntaxError:
        return set()
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
        elif isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
    return roots


def _seed_library(library: str) -> None:
    conn = get_conn()
    meta = get_library_meta(conn, library)
    if meta:
        conn.close()
        return
    entries = [(lib, call, status, replacement, since, url)
               for (lib, call, status, replacement, since, url) in SEED
               if lib == library]
    if entries:
        for lib, call, status, replacement, since, url in entries:
            upsert_signature(conn, APISignature(
                library=lib, call=call, status=status,
                replacement=replacement, since_version=since, source_url=url,
            ))
        upsert_library_meta(conn, library, "seeded")
    conn.close()


async def _resolve_live(library: str) -> None:
    resolver = PyPIResolver()
    try:
        latest_version, sigs = await resolver.resolve(library)
    except Exception:
        latest_version, sigs = "unknown", []
    conn = get_conn()
    for sig in sigs:
        upsert_signature(conn, sig)
    upsert_library_meta(conn, library, latest_version)
    conn.close()


async def inspect_snippet(library: str, snippet: str) -> dict:
    """
    MCP tool: inspect a Python code snippet for deprecated/removed API calls.

    Args:
        library: The primary library to check (e.g. "openai", "langchain").
        snippet: A Python code snippet (string) to analyze.

    Returns:
        {
          "calls_found": [...],
          "issues": [{"call": ..., "status": ..., "replacement": ..., "since_version": ..., "source_url": ...}],
          "clean": bool
        }
    """
    _seed_library(library)
    conn = get_conn()
    meta = get_library_meta(conn, library)
    conn.close()

    if not meta or meta["latest_version"] == "seeded":
        await _resolve_live(library)

    symbols = _extract_symbols(snippet)

    conn = get_conn()
    sigs = {s.call: s for s in get_signatures(conn, library)}
    conn.close()

    seen_calls: set[str] = set()
    issues: list[dict] = []

    # Primary matching: exact + prefix scan
    for sym in symbols:
        matched = _match_sig(sym, sigs)
        if matched and matched.status in ("deprecated", "removed") and matched.call not in seen_calls:
            seen_calls.add(matched.call)
            issues.append({
                "call": matched.call,
                "status": matched.status,
                "replacement": matched.replacement,
                "since_version": matched.since_version,
                "source_url": matched.source_url,
            })

    # Secondary: instance method heuristics for libraries where receiver type
    # can't be inferred statically (pydantic, pandas)
    if library in _INSTANCE_METHOD_PATTERNS:
        patterns = _INSTANCE_METHOD_PATTERNS[library]
        import_roots = _get_import_roots(snippet)
        if library in import_roots or any(r.startswith(library) for r in import_roots):
            for sym in symbols:
                # sym may be like 'user.dict' or 'df.swapaxes'
                parts = sym.rsplit(".", 1)
                if len(parts) == 2:
                    suffix = "." + parts[1]
                    if suffix in patterns:
                        canonical, status, replacement, since = patterns[suffix]
                        if canonical not in seen_calls:
                            seen_calls.add(canonical)
                            issues.append({
                                "call": canonical,
                                "status": status,
                                "replacement": replacement,
                                "since_version": since,
                                "source_url": None,
                            })

    return {
        "calls_found": symbols,
        "issues": issues,
        "clean": len(issues) == 0,
    }
