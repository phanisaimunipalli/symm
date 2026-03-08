# 🦋 Symm

**Post-generation API drift detection and correction for LLM-generated Python code.**

LLMs have a training cutoff. When asked to write code using `openai`, `langchain`, `pydantic`, or `tensorflow`, they frequently suggest APIs that no longer exist — because the library shipped a breaking version after the model was trained.

Symm is an MCP server that catches and corrects these stale API calls automatically, at the tool layer, before they reach your codebase.

---

## Benchmark Results

Evaluated on 35 ground-truth cases across 8 libraries:

| Metric | Score |
|---|---|
| Detection rate (perfect P+R) | **35/35 (100%)** |
| Avg precision | **1.000** |
| Avg recall | **1.000** |
| Auto-correction rate | **74.3%** |

Libraries covered: `openai`, `langchain`, `pydantic`, `numpy`, `pandas`, `sklearn`, `tensorflow`, `anthropic`

---

## How It Works

```
LLM generates code
        │
        ▼
  inspect_snippet(library, snippet)
        │
   ┌────┴────┐
   │  Cache  │  SQLite — verified API signatures + timestamps
   └────┬────┘
        │
   Doc Resolver
        ├── Seed layer (manually verified, 50+ entries)
        └── PyPI + GitHub release parser (live)
        │
        ▼
  align_snippet(snippet, issues)
        │
        ▼
  Corrected snippet + change log
```

---

## MCP Tools

| Tool | Description |
|---|---|
| `inspect_snippet(library, snippet)` | Detect deprecated/removed API calls with replacements |
| `align_snippet(snippet, issues)` | Apply fixes, rewrite import statements, correct call sites |
| `cache_status()` | Show indexed libraries and cache freshness |

---

## Installation

```bash
pip install symm
```

Or from source:

```bash
git clone https://github.com/phanisaimunipalli/symm
cd symm
pip install -e ".[benchmark]"
```

---

## Usage

### As an MCP server (Claude Code / any MCP client)

Add to your MCP config:

```json
{
  "mcpServers": {
    "symm": {
      "command": "python3",
      "args": ["-m", "symm.server"]
    }
  }
}
```

### From Python

```python
import asyncio
from symm.tools.inspect import inspect_snippet
from symm.tools.align import align_snippet

snippet = """
import openai
openai.api_key = "sk-..."
response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}]
)
"""

result = asyncio.run(inspect_snippet("openai", snippet))
# {'issues': [{'call': 'openai.ChatCompletion.create', 'status': 'removed',
#              'replacement': 'openai.chat.completions.create', ...}]}

fix = align_snippet(snippet, result["issues"])
# {'corrected': '...fixed snippet...', 'changes': [...]}
```

### Run the benchmark

```bash
python -m symm.benchmark.run
```

### Run LLM comparison (requires ANTHROPIC_API_KEY)

```bash
export ANTHROPIC_API_KEY=sk-ant-...
python -m symm.benchmark.llm_compare
```

---

## Supported Libraries

| Library | Breaking change | Since |
|---|---|---|
| `openai` | Full API rewrite (ChatCompletion → chat.completions) | 1.0.0 |
| `langchain` | Package split (langchain → langchain_openai, langchain_community) | 0.1.0 |
| `pydantic` | Instance methods renamed (.dict → .model_dump) | 2.0.0 |
| `numpy` | Python type aliases removed (np.bool → np.bool_) | 1.24.0 |
| `pandas` | DataFrame.append removed, iteritems removed | 2.0.0 |
| `sklearn` | Namespace reorganization (cross_validation → model_selection) | 0.20.0 |
| `tensorflow` | Session/placeholder removed, eager execution default | 2.0.0 |
| `anthropic` | Text completions deprecated, use messages API | 0.20.0 |

---

## Architecture

```
symm/
├── server.py           FastMCP entry point
├── tools/
│   ├── inspect.py      AST extraction + import resolution + cache lookup
│   ├── align.py        Import rewriting + call site correction
│   └── cache.py        cache_status tool
├── resolvers/
│   ├── seed.py         50+ manually verified deprecation entries
│   └── pypi.py         Live PyPI + GitHub release note parser
├── db/cache.py         SQLite schema (api_signatures, library_meta)
└── benchmark/
    ├── dataset.py      35 ground-truth test cases
    ├── run.py          Precision/recall harness
    └── llm_compare.py  Raw LLM vs Symm comparison
```

---

## Detection Approach

Symm uses a three-layer detection strategy:

1. **AST extraction with import resolution** — resolves `from X import Y` and `import X as alias` to fully-qualified names before matching
2. **Attribute access extraction** — catches bare attribute reads like `dtype=np.bool` (not just function calls)
3. **Instance method heuristics** — detects deprecated instance method calls (`.dict()`, `.json()`) when the receiver type can't be inferred statically

---

## Contributing

Add new deprecation entries to `symm/resolvers/seed.py` and matching test cases to `symm/benchmark/dataset.py`. Run `python -m symm.benchmark.run` to verify.

---

## License

MIT
