"""Provider bootstrap.

Registers the enabled providers into the registry at application startup based
on settings. The synthetic provider is always available (offline demos, tests);
network providers register when enabled/configured.
"""

from __future__ import annotations

from swingscan.config import Settings
from swingscan.providers.registry import register_provider
from swingscan.providers.synthetic import SyntheticProvider
from swingscan.providers.yahoo import YahooProvider


def bootstrap_providers(settings: Settings) -> None:
    """Register providers according to settings. Idempotent."""
    # Always-on offline provider.
    register_provider(SyntheticProvider())

    if settings.providers.yahoo_enabled:
        register_provider(YahooProvider())


__all__ = ["bootstrap_providers"]
