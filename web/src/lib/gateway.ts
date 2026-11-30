import fs from "node:fs";
import path from "node:path";

export interface RouteTelemetry {
  query: string;
  selected_skills: Array<{ name: string; description: string }>;
  selected_tools: Array<{ name: string; description: string }>;
  baseline_tokens: number;
  disclosed_tokens: number;
  saved_tokens: number;
  savings_percent: number;
}

export function loadRouteReport(
  reportPath = path.join(process.cwd(), "public", "route-report.json")
): RouteTelemetry | null {
  if (!fs.existsSync(reportPath)) {
    return null;
  }
  return JSON.parse(fs.readFileSync(reportPath, "utf-8")) as RouteTelemetry;
}
