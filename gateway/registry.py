"""Registry for Agent Skills (SKILL.md) and MCP tool schemas."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


def estimate_tokens(text: str) -> int:
    """Estimate token count conservatively (~4 characters per token)."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


@dataclass
class SkillDefinition:
    """Represents a discoverable Agent Skill with lazy full-body hydration."""

    name: str
    description: str
    tags: List[str] = field(default_factory=list)
    instructions: str = ""
    source_path: str = ""

    def index_summary(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "tags": self.tags,
            "index_tokens": estimate_tokens(f"{self.name} {self.description}"),
            "full_tokens": estimate_tokens(self.instructions),
        }


@dataclass
class ToolDefinition:
    """Represents an MCP tool whose full JSON schema is loaded on demand."""

    name: str
    description: str
    input_schema: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    def index_summary(self) -> Dict[str, Any]:
        schema_text = json.dumps(self.input_schema, ensure_ascii=False)
        return {
            "name": self.name,
            "description": self.description,
            "tags": self.tags,
            "index_tokens": estimate_tokens(f"{self.name} {self.description}"),
            "full_tokens": estimate_tokens(f"{self.name} {self.description} {schema_text}"),
        }


def parse_skill_markdown(path: Path) -> SkillDefinition:
    """Parse YAML frontmatter + markdown body from a SKILL.md file."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, flags=re.DOTALL)
    name = path.parent.name
    description = ""
    tags: List[str] = []
    body = raw

    if fm_match:
        header, body = fm_match.group(1), fm_match.group(2)
        for line in header.splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip().strip("\"'")
            elif line.startswith("description:"):
                description = line.split(":", 1)[1].strip().strip("\"'")
            elif line.startswith("tags:"):
                raw_tags = line.split(":", 1)[1].strip().strip("[]")
                tags = [t.strip().strip("\"'") for t in raw_tags.split(",") if t.strip()]

    return SkillDefinition(
        name=name,
        description=description,
        tags=tags,
        instructions=body.strip(),
        source_path=str(path),
    )


class SkillToolRegistry:
    """In-memory stateless registry holding skills and MCP tool definitions."""

    def __init__(self) -> None:
        self.skills: Dict[str, SkillDefinition] = {}
        self.tools: Dict[str, ToolDefinition] = {}

    def register_skill(self, skill: SkillDefinition) -> None:
        self.skills[skill.name] = skill

    def register_tool(self, tool: ToolDefinition) -> None:
        self.tools[tool.name] = tool

    def load_skills_dir(self, root: Path) -> int:
        count = 0
        for skill_md in Path(root).rglob("SKILL.md"):
            skill = parse_skill_markdown(skill_md)
            self.register_skill(skill)
            count += 1
        return count

    def load_tools_json(self, path: Path) -> int:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        items = data.get("tools", data) if isinstance(data, dict) else data
        count = 0
        for item in items:
            self.register_tool(
                ToolDefinition(
                    name=str(item["name"]),
                    description=str(item.get("description", "")),
                    input_schema=dict(item.get("inputSchema") or item.get("input_schema") or {}),
                    tags=[str(t) for t in item.get("tags", [])],
                )
            )
            count += 1
        return count

    def baseline_full_tokens(self) -> int:
        """Total tokens if all skills and full MCP schemas were stuffed into prompt upfront."""
        total = 0
        for s in self.skills.values():
            total += s.index_summary()["full_tokens"] + s.index_summary()["index_tokens"]
        for t in self.tools.values():
            total += t.index_summary()["full_tokens"]
        return total

    def discovery_index_tokens(self) -> int:
        """Total tokens for Stage-0 compact index only."""
        total = 0
        for s in self.skills.values():
            total += s.index_summary()["index_tokens"]
        for t in self.tools.values():
            total += t.index_summary()["index_tokens"]
        return total

    def get_skill(self, name: str) -> Optional[SkillDefinition]:
        return self.skills.get(name)

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        return self.tools.get(name)
