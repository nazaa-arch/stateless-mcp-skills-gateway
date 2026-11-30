import { loadRouteReport } from "../lib/gateway";

export default function GatewayInspectorPage() {
  const report = loadRouteReport();

  return (
    <main style={{ maxWidth: 880, margin: "0 auto", padding: "2.5rem 1.5rem", fontFamily: "system-ui" }}>
      <h1>Stateless MCP &amp; Agent Skills Gateway</h1>
      <p>AAIF Progressive Disclosure Inspector (Anti-Tool-Bloat)</p>
      {!report ? (
        <p>Jalankan CLI <code>python -m gateway.cli route --query &quot;...&quot; --out web/public/route-report.json</code> untuk melihat telemetri.</p>
      ) : (
        <section>
          <p>
            Query: <strong>{report.query}</strong> | Penghematan Token:{" "}
            <strong>{report.savings_percent}%</strong> ({report.saved_tokens} token dihemat dari baseline {report.baseline_tokens})
          </p>
          <h2>Skills Teraktivasi</h2>
          <ul>{report.selected_skills.map((s) => <li key={s.name}><code>{s.name}</code> — {s.description}</li>)}</ul>
          <h2>MCP Tools Teraktivasi</h2>
          <ul>{report.selected_tools.map((t) => <li key={t.name}><code>{t.name}</code> — {t.description}</li>)}</ul>
        </section>
      )}
    </main>
  );
}
