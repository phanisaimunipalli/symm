from abc import ABC, abstractmethod
from symm.db.cache import APISignature


class BaseResolver(ABC):
    """Resolves live API signature data for a given library."""

    @abstractmethod
    async def resolve(self, library: str) -> tuple[str, list[APISignature]]:
        """
        Returns (latest_version, list[APISignature]).
        Implementations should parse changelogs/release notes for
        deprecated/removed API calls.
        """
        ...

    @abstractmethod
    def supports(self, library: str) -> bool:
        """Returns True if this resolver can handle the given library."""
        ...
