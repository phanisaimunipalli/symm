"""
cache_status — returns state of the local Symm cache.
"""

from symm.db.cache import get_conn, get_all_library_meta, get_signatures, DB_PATH


def cache_status() -> dict:
    """
    MCP tool: report what libraries are cached and when they were last checked.

    Returns:
        {
          "db_path": str,
          "libraries": [{"library": str, "latest_version": str, "last_checked": str, "signature_count": int}]
        }
    """
    conn = get_conn()
    meta_rows = get_all_library_meta(conn)
    result = []
    for row in meta_rows:
        sigs = get_signatures(conn, row["library"])
        result.append({
            "library": row["library"],
            "latest_version": row["latest_version"],
            "last_checked": row["last_checked"],
            "signature_count": len(sigs),
        })
    conn.close()
    return {
        "db_path": str(DB_PATH),
        "libraries": result,
    }
