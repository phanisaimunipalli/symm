from fastmcp import FastMCP
from symm.tools.inspect import inspect_snippet
from symm.tools.align import align_snippet
from symm.tools.cache import cache_status

mcp = FastMCP(
    name="🦋 symm",
    instructions=(
        "🦋 Symm detects and corrects API drift in LLM-generated Python code. "
        "Use inspect_snippet to find deprecated/removed calls, then align_snippet "
        "to apply fixes. Use cache_status to see which libraries are indexed."
    ),
)

mcp.tool()(inspect_snippet)
mcp.tool()(align_snippet)
mcp.tool()(cache_status)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
