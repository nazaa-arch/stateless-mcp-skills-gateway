"""CLI entry point for stateless-mcp-skills-gateway."""

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .mcp_server import serve_stdio
from .registry import SkillToolRegistry
from .router import ProgressiveDisclosureRouter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-gateway",
        description="Stateless MCP & Agent Skills Gateway (AAIF Progressive Disclosure).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    route_cmd = sub.add_parser("route", help="Simulasikan progressive disclosure untuk sebuah prompt")
    route_cmd.add_argument("--query", required=True)
    route_cmd.add_argument("--skills-dir", type=Path, default=None)
    route_cmd.add_argument("--tools-json", type=Path, default=None)
    route_cmd.add_argument("--out", type=Path, default=None)

    serve_cmd = sub.add_parser("serve", help="Jalankan gateway MCP stateless di stdio")
    serve_cmd.add_argument("--skills-dir", type=Path, default=None)
    serve_cmd.add_argument("--tools-json", type=Path, default=None)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    registry = SkillToolRegistry()
    if args.skills_dir:
        registry.load_skills_dir(args.skills_dir)
    if args.tools_json:
        registry.load_tools_json(args.tools_json)

    if args.command == "route":
        decision = ProgressiveDisclosureRouter(registry).route(args.query).to_dict()
        rendered = json.dumps(decision, indent=2, ensure_ascii=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        return 0

    if args.command == "serve":
        serve_stdio(registry)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
