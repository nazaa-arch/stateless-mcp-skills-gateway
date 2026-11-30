import json
import tempfile
import unittest
from pathlib import Path

from gateway.cli import main as cli_main
from gateway.mcp_server import handle_gateway_request
from gateway.registry import SkillToolRegistry
from gateway.router import ProgressiveDisclosureRouter


class GatewayTests(unittest.TestCase):
    def _build_fixture_registry(self, root: Path) -> tuple[Path, Path]:
        skills_dir = root / "skills"
        for name, desc, tags, body in [
            (
                "uupdp-audit",
                "Audit PII and UU PDP compliance on CSV datasets",
                "uupdp, privacy, csv",
                "Step 1: Check NIK columns.\nStep 2: Redact sensitive fields.\n" * 20,
            ),
            (
                "nextjs-deploy",
                "Deploy Next.js applications to edge hosting",
                "nextjs, deploy, vercel",
                "Step 1: Run next build.\nStep 2: Verify SSR routes.\n" * 20,
            ),
            (
                "sql-tuning",
                "Analyze PostgreSQL slow queries and indexes",
                "sql, postgres, database",
                "Step 1: Run EXPLAIN ANALYZE.\nStep 2: Add composite index.\n" * 20,
            ),
        ]:
            sdir = skills_dir / name
            sdir.mkdir(parents=True)
            (sdir / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: {desc}\ntags: [{tags}]\n---\n{body}",
                encoding="utf-8",
            )

        tools_json = root / "tools.json"
        tools_json.write_text(
            json.dumps(
                {
                    "tools": [
                        {
                            "name": "scan_csv_pii",
                            "description": "Scan CSV dataset for Indonesian NIK and email PII",
                            "tags": ["uupdp", "csv"],
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "path": {"type": "string"},
                                    "strict_mode": {"type": "boolean"},
                                    "redact_columns": {"type": "array", "items": {"type": "string"}},
                                },
                            },
                        },
                        {
                            "name": "deploy_edge_app",
                            "description": "Build and deploy Next.js SSR bundle",
                            "tags": ["nextjs", "deploy"],
                            "inputSchema": {
                                "type": "object",
                                "properties": {"project_dir": {"type": "string"}, "region": {"type": "string"}},
                            },
                        },
                        {
                            "name": "explain_sql_query",
                            "description": "Run PostgreSQL EXPLAIN ANALYZE",
                            "tags": ["sql", "postgres"],
                            "inputSchema": {
                                "type": "object",
                                "properties": {"dsn": {"type": "string"}, "query": {"type": "string"}},
                            },
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        return skills_dir, tools_json

    def test_progressive_disclosure_reduces_token_bloat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skills_dir, tools_json = self._build_fixture_registry(Path(tmp))
            registry = SkillToolRegistry()
            self.assertEqual(registry.load_skills_dir(skills_dir), 3)
            self.assertEqual(registry.load_tools_json(tools_json), 3)

            decision = ProgressiveDisclosureRouter(registry).route(
                "scan csv dataset for uupdp pii", top_k_skills=1, top_k_tools=1
            )
            self.assertEqual(decision.selected_skills[0]["name"], "uupdp-audit")
            self.assertEqual(decision.selected_tools[0]["name"], "scan_csv_pii")
            self.assertGreater(decision.savings_percent, 40.0)
            self.assertLess(decision.disclosed_tokens, decision.baseline_tokens)

    def test_stateless_mcp_gateway_calls_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills_dir, tools_json = self._build_fixture_registry(root)
            registry = SkillToolRegistry()
            registry.load_skills_dir(skills_dir)
            registry.load_tools_json(tools_json)

            cat_resp = handle_gateway_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "discover_catalog", "arguments": {}},
                },
                registry,
            )
            catalog = json.loads(cat_resp["result"]["content"][0]["text"])
            self.assertEqual(len(catalog["skills"]), 3)

            hyd_resp = handle_gateway_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "hydrate_skill", "arguments": {"name": "sql-tuning"}},
                },
                registry,
            )
            hydrated = json.loads(hyd_resp["result"]["content"][0]["text"])
            self.assertIn("EXPLAIN ANALYZE", hydrated["instructions"])

            out_report = root / "report.json"
            rc = cli_main(
                [
                    "route",
                    "--query",
                    "deploy nextjs app",
                    "--skills-dir",
                    str(skills_dir),
                    "--tools-json",
                    str(tools_json),
                    "--out",
                    str(out_report),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(out_report.exists())


if __name__ == "__main__":
    unittest.main()
