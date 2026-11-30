"""Stateless stdio JSON-RPC 2.0 MCP Gateway exposing progressive disclosure tools."""

import json
import sys
from typing import Any, Dict, List

from .registry import SkillToolRegistry
from .router import ProgressiveDisclosureRouter

GATEWAY_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "discover_catalog",
        "description": "Tahap 0 AAIF: mengembalikan indeks ringkas semua skill dan tool tanpa skema penuh.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "route_context",
        "description": "Tahap 1 AAIF: pilih hanya skill dan tool MCP relevan berdasarkan prompt dan hitung penghematan token.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k_skills": {"type": "integer", "default": 2},
                "top_k_tools": {"type": "integer", "default": 3},
            },
            "required": ["query"],
        },
    },
    {
        "name": "hydrate_skill",
        "description": "Tahap 2 AAIF: muat instruksi lengkap SKILL.md hanya saat skill diaktifkan.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
    {
        "name": "hydrate_tool_schema",
        "description": "Tahap 2 AAIF: muat JSON inputSchema lengkap untuk satu tool MCP.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
]


def handle_gateway_request(
    request: Dict[str, Any], registry: SkillToolRegistry
) -> Dict[str, Any]:
    """Process one stateless JSON-RPC 2.0 request against SkillToolRegistry."""
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "stateless-mcp-skills-gateway", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": GATEWAY_TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "discover_catalog":
                payload: Any = {
                    "skills": [s.index_summary() for s in registry.skills.values()],
                    "tools": [t.index_summary() for t in registry.tools.values()],
                    "baseline_tokens": registry.baseline_full_tokens(),
                    "index_tokens": registry.discovery_index_tokens(),
                }
            elif name == "route_context":
                router = ProgressiveDisclosureRouter(registry)
                decision = router.route(
                    query=str(args["query"]),
                    top_k_skills=int(args.get("top_k_skills", 2)),
                    top_k_tools=int(args.get("top_k_tools", 3)),
                )
                payload = decision.to_dict()
            elif name == "hydrate_skill":
                skill = registry.get_skill(str(args["name"]))
                if not skill:
                    raise ValueError(f"Skill not found: {args['name']}")
                payload = {
                    "name": skill.name,
                    "description": skill.description,
                    "instructions": skill.instructions,
                }
            elif name == "hydrate_tool_schema":
                tool = registry.get_tool(str(args["name"]))
                if not tool:
                    raise ValueError(f"Tool not found: {args['name']}")
                payload = {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.input_schema,
                }
            else:
                raise ValueError(f"Unknown gateway tool: {name}")

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(registry: SkillToolRegistry) -> None:
    """Run stateless stdio JSON-RPC loop."""
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        req = json.loads(stripped)
        if "id" not in req:
            continue
        resp = handle_gateway_request(req, registry)
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()
