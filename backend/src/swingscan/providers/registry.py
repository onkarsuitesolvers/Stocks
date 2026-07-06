"""Provider registry and resolution.

Providers register by id; callers resolve by id or fall back to the configured
default. The registry is process-global and populated at import of the provider
modules (or explicitly in tests).
"""

from __future__ import annotations

from swingscan.providers.base import OHLCVProvider

_providers: dict[str, OHLCVProvider] = {}


def register_provider(provider: OHLCVProvider) -> None:
    """Register (or replace) a provider by its id."""
    _providers[provider.id] = provider


def get_provider(provider_id: str) -> OHLCVProvider:
    """Return the provider with ``provider_id`` or raise ``KeyError``."""
    return _providers[provider_id]


def has_provider(provider_id: str) -> bool:
    return provider_id in _providers


def list_providers() -> list[str]:
    return sorted(_providers)


def clear_registry() -> None:
    _providers.clear()


__all__ = [
    "clear_registry",
    "get_provider",
    "has_provider",
    "list_providers",
    "register_provider",
]
