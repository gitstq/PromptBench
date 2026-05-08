"""
Unit tests for PromptBench reporters.
"""

import json
import pytest
from promptbench.config import TestCase, ModelConfig
from promptbench.providers import LLMResponse
from promptbench.evaluators import EvalScore, TestResult
from promptbench.runner import BenchmarkReport
from promptbench.reporters import (
    TableReporter,
    JSONReporter,
    CSVReporter,
    HTMLReporter,
    get_reporter,
)


def _make_test_result(test_id="tc-001", category="reasoning", passed=True, score=85.0):
    """Helper to create a TestResult."""
    tc = TestCase(id=test_id, category=category, weight=1.0)
    response = LLMResponse(
        content="This is a test response.",
        model="gpt-4o",
        provider="openai",
        prompt_tokens=50,
        completion_tokens=30,
        latency_ms=500,
    )
    eval_score = EvalScore(
        evaluator_name="keyword_match",
        score=score,
        max_score=100.0,
        passed=passed,
        details="Matched 3/3 keywords",
    )
    return TestResult(
        test_case=tc,
        model_name="gpt-4o",
        response=response,
        scores=[eval_score],
        total_score=score,
        total_max_score=100.0,
        duration_ms=500,
    )


def _make_report():
    """Helper to create a BenchmarkReport."""
    report = BenchmarkReport(
        config_name="test-bench",
        total_tests=2,
        total_models=1,
        timestamp="2026-05-08 12:00:00",
    )
    report.results["gpt-4o"] = [
        _make_test_result("tc-001", "reasoning", True, 85.0),
        _make_test_result("tc-002", "coding", True, 90.0),
    ]
    report.model_summaries["gpt-4o"] = {
        "provider": "openai",
        "model_id": "gpt-4o",
        "weighted_score": 87.5,
        "pass_rate": 100.0,
        "passed": 2,
        "total": 2,
        "avg_latency_ms": 500.0,
        "total_cost_usd": 0.001,
        "total_tokens": 160,
    }
    return report


class TestJSONReporter:
    def test_generates_valid_json(self):
        report = _make_report()
        output = JSONReporter.generate(report)
        data = json.loads(output)
        assert data["benchmark"]["name"] == "test-bench"
        assert data["benchmark"]["total_tests"] == 2
        assert "gpt-4o" in data["models"]
        assert len(data["leaderboard"]) == 1

    def test_includes_leaderboard(self):
        report = _make_report()
        output = JSONReporter.generate(report)
        data = json.loads(output)
        assert data["leaderboard"][0]["model"] == "gpt-4o"
        assert data["leaderboard"][0]["weighted_score"] == 87.5


class TestCSVReporter:
    def test_generates_valid_csv(self):
        report = _make_report()
        output = CSVReporter.generate(report)
        lines = output.strip().split("\n")
        assert len(lines) == 3  # header + 2 data rows
        assert "Model" in lines[0]
        assert "gpt-4o" in lines[1]

    def test_has_required_columns(self):
        report = _make_report()
        output = CSVReporter.generate(report)
        header = output.split("\n")[0]
        assert "Model" in header
        assert "Score" in header
        assert "Status" in header


class TestHTMLReporter:
    def test_generates_valid_html(self):
        report = _make_report()
        output = HTMLReporter.generate(report)
        assert "<!DOCTYPE html>" in output
        assert "</html>" in output
        assert "PromptBench" in output
        assert "gpt-4o" in output

    def test_contains_leaderboard(self):
        report = _make_report()
        output = HTMLReporter.generate(report)
        assert "Leaderboard" in output or "leaderboard" in output.lower()


class TestTableReporter:
    def test_generates_output(self):
        report = _make_report()
        output = TableReporter.generate(report)
        assert len(output) > 0
        assert "gpt-4o" in output or "GPT" in output.upper()


class TestGetReporter:
    def test_get_known_reporter(self):
        reporter = get_reporter("json")
        assert isinstance(reporter, JSONReporter)

    def test_get_default_reporter(self):
        reporter = get_reporter("unknown")
        assert isinstance(reporter, TableReporter)

    def test_get_all_reporters(self):
        for fmt in ["table", "json", "csv", "html"]:
            reporter = get_reporter(fmt)
            assert reporter is not None
