"""Context-aware progressive disclosure router to eliminate MCP tool bloat."""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set

from .registry import SkillToolRegistry


def _tokenize(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9_]{2,}", text.lower()))


@dataclass
class RouteDecision:
    """Selected skills and tools for a prompt plus token-budget telemetry."""

    query: str
    selected_skills: List[Dict[str, Any]] = field(default_factory=list)
    selected_tools: List[Dict[str, Any]] = field(default_factory=list)
    baseline_tokens: int = 0
    disclosed_tokens: int = 0
    saved_tokens: int = 0
    savings_percent: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "selected_skills": self.selected_skills,
            "selected_tools": self.selected_tools,
            "baseline_tokens": self.baseline_tokens,
            "disclosed_tokens": self.disclosed_tokens,
            "saved_tokens": self.saved_tokens,
            "savings_percent": self.savings_percent,
        }


class ProgressiveDisclosureRouter:
    """Stateless router that scores skills/tools and hydrates only top matches."""

    def __init__(self, registry: SkillToolRegistry) -> None:
        self.registry = registry

    @staticmethod
    def _score(query_tokens: Set[str], name: str, description: str, tags: List[str]) -> int:
        if not query_tokens:
            return 0
        name_tokens = _tokenize(name.replace("-", " "))
        desc_tokens = _tokenize(description)
        tag_tokens = _tokenize(" ".join(tags))
        return (
            len(query_tokens & name_tokens) * 3
            + len(query_tokens & tag_tokens) * 2
            + len(query_tokens & desc_tokens)
        )

    def route(
        self, query: str, top_k_skills: int = 2, top_k_tools: int = 3
    ) -> RouteDecision:
        """Select minimal relevant skills & tools and compute token savings."""
        q_tokens = _tokenize(query)

        scored_skills = []
        for skill in self.registry.skills.values():
            sc = self._score(q_tokens, skill.name, skill.description, skill.tags)
            if sc > 0:
                scored_skills.append((sc, skill))
        scored_skills.sort(key=lambda item: (-item[0], item[1].name))
        chosen_skills = [s for _, s in scored_skills[:top_k_skills]]

        scored_tools = []
        for tool in self.registry.tools.values():
            sc = self._score(q_tokens, tool.name, tool.description, tool.tags)
            if sc > 0:
                scored_tools.append((sc, tool))
        scored_tools.sort(key=lambda item: (-item[0], item[1].name))
        chosen_tools = [t for _, t in scored_tools[:top_k_tools]]

        baseline = self.registry.baseline_full_tokens()
        disclosed = self.registry.discovery_index_tokens()
        for s in chosen_skills:
            disclosed += s.index_summary()["full_tokens"]
        for t in chosen_tools:
            disclosed += t.index_summary()["full_tokens"] - t.index_summary()["index_tokens"]

        disclosed = min(disclosed, baseline) if baseline > 0 else 0
        saved = max(0, baseline - disclosed)
        pct = round((saved / baseline) * 100.0, 2) if baseline > 0 else 0.0

        return RouteDecision(
            query=query,
            selected_skills=[
                {"name": s.name, "description": s.description, "instructions": s.instructions}
                for s in chosen_skills
            ],
            selected_tools=[
                {
                    "name": t.name,
                    "description": t.description,
                    "inputSchema": t.input_schema,
                }
                for t in chosen_tools
            ],
            baseline_tokens=baseline,
            disclosed_tokens=disclosed,
            saved_tokens=saved,
            savings_percent=pct,
        )
