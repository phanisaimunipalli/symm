import re
import httpx
from symm.db.cache import APISignature
from symm.resolvers.base import BaseResolver

_DEPRECATION_PATTERN = re.compile(
    r"(?:deprecated?|removed?|breaking)[^\n]{0,200}?`([a-zA-Z0-9_.]+)`",
    re.IGNORECASE,
)
_REPLACEMENT_PATTERN = re.compile(
    r"use\s+`([a-zA-Z0-9_.]+)`|replaced?\s+(?:by|with)\s+`([a-zA-Z0-9_.]+)`",
    re.IGNORECASE,
)


class PyPIResolver(BaseResolver):
    """
    Resolves deprecation data via the PyPI JSON API.
    Fetches release notes from the project description and parses for
    deprecation/removal markers.
    """

    def supports(self, library: str) -> bool:
        return True  # fallback resolver, tries everything

    async def resolve(self, library: str) -> tuple[str, list[APISignature]]:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"https://pypi.org/pypi/{library}/json")
            resp.raise_for_status()
            data = resp.json()

        latest_version: str = data["info"]["version"]
        description: str = data["info"].get("description") or ""
        project_urls: dict = data["info"].get("project_urls") or {}

        sigs = self._parse_description(library, description)

        # If changelog is on GitHub, try to fetch release notes too
        github_url = (
            project_urls.get("Source")
            or project_urls.get("Homepage")
            or project_urls.get("Repository")
            or ""
        )
        if "github.com" in github_url:
            sigs += await self._fetch_github_releases(library, github_url)

        return latest_version, sigs

    def _parse_description(self, library: str, text: str) -> list[APISignature]:
        sigs = []
        for match in _DEPRECATION_PATTERN.finditer(text):
            call = match.group(1)
            context = text[match.start(): match.start() + 300]
            replacement_match = _REPLACEMENT_PATTERN.search(context)
            replacement = None
            if replacement_match:
                replacement = replacement_match.group(1) or replacement_match.group(2)
            keyword = match.group(0).lower()
            status = "removed" if "remov" in keyword else "deprecated"
            sigs.append(APISignature(
                library=library,
                call=call,
                status=status,
                replacement=replacement,
                since_version=None,
                source_url=f"https://pypi.org/pypi/{library}/json",
            ))
        return sigs

    async def _fetch_github_releases(self, library: str, github_url: str) -> list[APISignature]:
        # Convert github.com URL to API URL
        parts = github_url.rstrip("/").split("github.com/")
        if len(parts) < 2:
            return []
        repo_path = parts[1].rstrip("/")
        api_url = f"https://api.github.com/repos/{repo_path}/releases?per_page=10"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(api_url, headers={"Accept": "application/vnd.github+json"})
                if resp.status_code != 200:
                    return []
                releases = resp.json()
        except Exception:
            return []

        sigs = []
        for release in releases:
            body = release.get("body") or ""
            version = release.get("tag_name", "").lstrip("v")
            for match in _DEPRECATION_PATTERN.finditer(body):
                call = match.group(1)
                context = body[match.start(): match.start() + 300]
                replacement_match = _REPLACEMENT_PATTERN.search(context)
                replacement = None
                if replacement_match:
                    replacement = replacement_match.group(1) or replacement_match.group(2)
                keyword = match.group(0).lower()
                status = "removed" if "remov" in keyword else "deprecated"
                sigs.append(APISignature(
                    library=library,
                    call=call,
                    status=status,
                    replacement=replacement,
                    since_version=version or None,
                    source_url=release.get("html_url"),
                ))
        return sigs
