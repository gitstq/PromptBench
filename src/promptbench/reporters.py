"""
Report generators for PromptBench.
Supports table, JSON, CSV, and HTML output formats.
"""

import json
import csv
import io
from datetime import datetime
from typing import Dict, List, Any, Optional

from .runner import BenchmarkReport, TestResult


class BaseReporter:
    """Abstract base class for report generators."""

    @staticmethod
    def generate(report: BenchmarkReport) -> str:
        raise NotImplementedError


class TableReporter(BaseReporter):
    """Generate rich terminal table output."""

    @staticmethod
    def generate(report: BenchmarkReport) -> str:
        try:
            from rich.console import Console
            from rich.table import Table
            from rich.panel import Panel
            from rich.columns import Columns
            from rich import box
        except ImportError:
            return JSONReporter.generate(report)

        console = Console()
        output = io.StringIO()
        console = Console(file=output, force_terminal=True)

        # Header
        console.print()
        console.print(Panel(
            f"[bold cyan]🧪 PromptBench[/bold cyan] — [white]{report.config_name}[/white]\n"
            f"[dim]{report.total_models} models × {report.total_tests} test cases | "
            f"Duration: {report.total_duration_ms/1000:.1f}s | {report.timestamp}[/dim]",
            box=box.ROUNDED,
        ))

        # Leaderboard
        leaderboard = report.get_leaderboard()
        if leaderboard:
            table = Table(
                title="📊 Leaderboard",
                box=box.DOUBLE_EDGE,
                show_lines=True,
                title_style="bold magenta",
            )
            table.add_column("Rank", style="bold", width=6, justify="center")
            table.add_column("Model", style="cyan", min_width=20)
            table.add_column("Provider", style="dim", min_width=10)
            table.add_column("Score", justify="right", min_width=8)
            table.add_column("Pass Rate", justify="right", min_width=10)
            table.add_column("Avg Latency", justify="right", min_width=12)
            table.add_column("Tokens", justify="right", min_width=10)
            table.add_column("Est. Cost", justify="right", min_width=10)

            for i, entry in enumerate(leaderboard, 1):
                medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"  {i}"
                score_color = "green" if entry["weighted_score"] >= 70 else "yellow" if entry["weighted_score"] >= 40 else "red"
                pass_color = "green" if entry["pass_rate"] >= 80 else "yellow" if entry["pass_rate"] >= 50 else "red"

                table.add_row(
                    medal,
                    entry["model"],
                    entry["provider"],
                    f"[{score_color}]{entry['weighted_score']:.1f}%[/{score_color}]",
                    f"[{pass_color}]{entry['pass_rate']:.1f}%[/{pass_color}]",
                    f"{entry['avg_latency_ms']:.0f}ms",
                    f"{entry['total_tokens']:,}",
                    f"${entry['total_cost_usd']:.4f}",
                )

            console.print(table)

        # Detailed results per model
        for model_name, results in report.results.items():
            console.print()
            console.print(f"[bold blue]🔍 {model_name}[/bold blue] — Detailed Results")

            detail_table = Table(
                box=box.SIMPLE_HEAVY,
                show_lines=False,
                title_style="bold",
            )
            detail_table.add_column("ID", style="dim", width=8)
            detail_table.add_column("Category", width=14)
            detail_table.add_column("Status", width=8, justify="center")
            detail_table.add_column("Score", width=8, justify="right")
            detail_table.add_column("Details", style="dim", max_width=60)

            for result in results:
                if result.has_error:
                    detail_table.add_row(
                        result.test_case.id,
                        result.test_case.category,
                        "[red]✗ ERR[/red]",
                        "N/A",
                        result.response.error[:57] if result.response else "Unknown error",
                    )
                else:
                    score_pct = (result.total_score / result.total_max_score * 100) if result.total_max_score > 0 else 0
                    status = "[green]✓ PASS[/green]" if result.passed else "[red]✗ FAIL[/red]"
                    score_color = "green" if score_pct >= 70 else "yellow" if score_pct >= 40 else "red"

                    # Get first evaluator detail
                    detail = ""
                    if result.scores:
                        detail = result.scores[0].details[:57]

                    detail_table.add_row(
                        result.test_case.id,
                        result.test_case.category,
                        status,
                        f"[{score_color}]{score_pct:.0f}%[/{score_color}]",
                        detail,
                    )

            console.print(detail_table)

        console.print()
        return output.getvalue()


class JSONReporter(BaseReporter):
    """Generate JSON report."""

    @staticmethod
    def generate(report: BenchmarkReport) -> str:
        data = {
            "benchmark": {
                "name": report.config_name,
                "timestamp": report.timestamp,
                "total_tests": report.total_tests,
                "total_models": report.total_models,
                "duration_ms": round(report.total_duration_ms, 1),
            },
            "leaderboard": report.get_leaderboard(),
            "models": {},
        }

        for model_name, results in report.results.items():
            model_data = {
                "summary": report.model_summaries.get(model_name, {}),
                "results": [],
            }
            for r in results:
                result_data = {
                    "test_id": r.test_case.id,
                    "category": r.test_case.category,
                    "passed": r.passed,
                    "has_error": r.has_error,
                    "weighted_score": round(r.weighted_score, 2),
                    "duration_ms": round(r.duration_ms, 1),
                }
                if r.response:
                    result_data["response"] = {
                        "content": r.response.content[:500],
                        "prompt_tokens": r.response.prompt_tokens,
                        "completion_tokens": r.response.completion_tokens,
                        "latency_ms": round(r.response.latency_ms, 1),
                    }
                    if r.response.error:
                        result_data["error"] = r.response.error
                result_data["scores"] = [
                    {
                        "evaluator": s.evaluator_name,
                        "score": s.score,
                        "passed": s.passed,
                        "details": s.details,
                    }
                    for s in r.scores
                ]
                model_data["results"].append(result_data)
            data["models"][model_name] = model_data

        return json.dumps(data, indent=2, ensure_ascii=False)


class CSVReporter(BaseReporter):
    """Generate CSV report."""

    @staticmethod
    def generate(report: BenchmarkReport) -> str:
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow([
            "Model", "Provider", "Test ID", "Category", "Status",
            "Score (%)", "Weighted Score", "Latency (ms)",
            "Prompt Tokens", "Completion Tokens", "Cost (USD)", "Details"
        ])

        for model_name, results in report.results.items():
            summary = report.model_summaries.get(model_name, {})
            provider = summary.get("provider", "")

            for r in results:
                score_pct = (r.total_score / r.total_max_score * 100) if r.total_max_score > 0 else 0
                status = "PASS" if r.passed else ("ERROR" if r.has_error else "FAIL")
                detail = ""
                if r.has_error and r.response:
                    detail = r.response.error[:100]
                elif r.scores:
                    detail = r.scores[0].details[:100]

                writer.writerow([
                    model_name,
                    provider,
                    r.test_case.id,
                    r.test_case.category,
                    status,
                    f"{score_pct:.1f}",
                    f"{r.weighted_score:.2f}",
                    f"{r.response.latency_ms:.0f}" if r.response else "N/A",
                    r.response.prompt_tokens if r.response else "N/A",
                    r.response.completion_tokens if r.response else "N/A",
                    f"{r.response.cost_estimate_usd:.6f}" if r.response else "N/A",
                    detail,
                ])

        return output.getvalue()


class HTMLReporter(BaseReporter):
    """Generate standalone HTML report."""

    @staticmethod
    def generate(report: BenchmarkReport) -> str:
        leaderboard = report.get_leaderboard()

        # Build model detail sections
        model_sections = ""
        for model_name, results in report.results.items():
            rows = ""
            for r in results:
                if r.has_error:
                    status = '<span class="badge error">ERROR</span>'
                    score = "N/A"
                    detail = r.response.error if r.response else "Unknown"
                else:
                    score_pct = (r.total_score / r.total_max_score * 100) if r.total_max_score > 0 else 0
                    status = '<span class="badge pass">PASS</span>' if r.passed else '<span class="badge fail">FAIL</span>'
                    score = f"{score_pct:.0f}%"
                    detail = r.scores[0].details if r.scores else ""

                rows += f"""
                <tr>
                    <td><code>{r.test_case.id}</code></td>
                    <td>{r.test_case.category}</td>
                    <td>{status}</td>
                    <td><strong>{score}</strong></td>
                    <td class="dim">{detail[:80]}</td>
                </tr>"""

            model_sections += f"""
            <div class="model-section">
                <h2>🔍 {model_name}</h2>
                <table>
                    <thead>
                        <tr><th>ID</th><th>Category</th><th>Status</th><th>Score</th><th>Details</th></tr>
                    </thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>"""

        # Build leaderboard table
        lb_rows = ""
        for i, entry in enumerate(leaderboard, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"#{i}"
            lb_rows += f"""
            <tr>
                <td>{medal}</td>
                <td><strong>{entry['model']}</strong></td>
                <td>{entry['provider']}</td>
                <td>{entry['weighted_score']:.1f}%</td>
                <td>{entry['pass_rate']:.1f}%</td>
                <td>{entry['avg_latency_ms']:.0f}ms</td>
                <td>{entry['total_tokens']:,}</td>
                <td>${entry['total_cost_usd']:.4f}</td>
            </tr>"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PromptBench Report — {report.config_name}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0d1117; color: #c9d1d9; padding: 2rem; }}
        .header {{ text-align: center; margin-bottom: 2rem; }}
        .header h1 {{ color: #58a6ff; font-size: 2rem; }}
        .header p {{ color: #8b949e; margin-top: 0.5rem; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 2rem; background: #161b22; border-radius: 8px; overflow: hidden; }}
        th {{ background: #21262d; color: #c9d1d9; padding: 12px 16px; text-align: left; font-weight: 600; }}
        td {{ padding: 10px 16px; border-bottom: 1px solid #30363d; }}
        tr:hover {{ background: #1c2128; }}
        .badge {{ padding: 2px 8px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }}
        .badge.pass {{ background: #1a3a2a; color: #3fb950; }}
        .badge.fail {{ background: #3a1a1a; color: #f85149; }}
        .badge.error {{ background: #3a2a1a; color: #d29922; }}
        .dim {{ color: #8b949e; font-size: 0.85rem; }}
        code {{ background: #30363d; padding: 2px 6px; border-radius: 4px; font-size: 0.85rem; }}
        .model-section {{ margin-bottom: 2rem; }}
        .model-section h2 {{ color: #58a6ff; margin-bottom: 1rem; font-size: 1.3rem; }}
        .footer {{ text-align: center; color: #484f58; margin-top: 2rem; font-size: 0.85rem; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧪 PromptBench Report</h1>
            <p>{report.config_name} | {report.total_models} models × {report.total_tests} tests | {report.timestamp}</p>
        </div>

        <h2 style="color:#bc8cff;margin-bottom:1rem;">📊 Leaderboard</h2>
        <table>
            <thead>
                <tr><th>Rank</th><th>Model</th><th>Provider</th><th>Score</th><th>Pass Rate</th><th>Avg Latency</th><th>Tokens</th><th>Cost</th></tr>
            </thead>
            <tbody>{lb_rows}</tbody>
        </table>

        {model_sections}

        <div class="footer">
            Generated by PromptBench v1.0.0 | MIT License
        </div>
    </div>
</body>
</html>"""

        return html


# Reporter registry
REPORTER_REGISTRY: Dict[str, type] = {
    "table": TableReporter,
    "json": JSONReporter,
    "csv": CSVReporter,
    "html": HTMLReporter,
}


def get_reporter(format_name: str) -> BaseReporter:
    """Get reporter instance by format name."""
    cls = REPORTER_REGISTRY.get(format_name.lower(), TableReporter)
    return cls()
