"""Market-data provider adapters.

Every provider implements :class:`~swingscan.providers.base.OHLCVProvider` and is
registered in :mod:`swingscan.providers.registry`. Adding a provider means adding
one module and one ``register_provider`` call — no engine changes.
"""

from __future__ import annotations
