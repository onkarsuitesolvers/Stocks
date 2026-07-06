"""AI recommendation engine.

Tier-1 (:mod:`composer`) renders a deterministic natural-language rationale from
the structured signal — always available, zero cost. Tier-2 (LLM enrichment,
later) paraphrases the Tier-1 draft without inventing numbers.
"""

from __future__ import annotations

from swingscan.engine.recommender.composer import compose_narrative

__all__ = ["compose_narrative"]
