"""Scanner fleet.

Every scanner is an independently-testable unit that reads a ScanContext and
returns zero or more Signals. Scanners self-register via the ``@register_scanner``
decorator on import; :func:`~swingscan.scanners.registry.load_all_scanners`
imports the whole fleet so a dropped-in module is picked up with no engine edit.
"""

from __future__ import annotations
