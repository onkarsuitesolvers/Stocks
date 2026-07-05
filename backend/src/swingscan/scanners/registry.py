"""Scanner registration and discovery.

Scanners register a class via ``@register_scanner``. ``load_all_scanners``
imports every scanner module so the decorators run, then returns the registry.
Adding a scanner is a matter of dropping a module under ``scanners/<category>/``
and decorating the class — no engine edit.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import TypeVar

from swingscan.scanners.base import BaseScanner

_registry: dict[str, BaseScanner] = {}
_loaded = False

T = TypeVar("T", bound=BaseScanner)


def register_scanner(cls: type[T]) -> type[T]:
    """Class decorator that instantiates and registers a scanner by its id."""
    instance = cls()
    if not instance.id or instance.id == "base":
        raise ValueError(f"scanner {cls.__name__} must define a unique id")
    if instance.id in _registry:
        raise ValueError(f"duplicate scanner id: {instance.id}")
    _registry[instance.id] = instance
    return cls


def load_all_scanners() -> dict[str, BaseScanner]:
    """Import every scanner module (idempotent) and return the registry."""
    global _loaded
    if not _loaded:
        import swingscan.scanners as pkg

        for module in pkgutil.walk_packages(pkg.__path__, prefix=f"{pkg.__name__}."):
            if module.name.rsplit(".", 1)[-1] in {"base", "registry"}:
                continue
            importlib.import_module(module.name)
        _loaded = True
    return dict(_registry)


def get_scanner(scanner_id: str) -> BaseScanner:
    load_all_scanners()
    return _registry[scanner_id]


def list_scanners() -> list[BaseScanner]:
    return list(load_all_scanners().values())


def reset_registry_for_tests() -> None:
    """Clear the registry and force a reload on next access (tests only)."""
    global _loaded
    _registry.clear()
    _loaded = False


__all__ = [
    "get_scanner",
    "list_scanners",
    "load_all_scanners",
    "register_scanner",
    "reset_registry_for_tests",
]
