"""
Benchmark runner - the core execution engine for PromptBench.
Orchestrates test execution across models and test cases.
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from .config import BenchmarkConfig, ModelConfig, TestCase
from .providers import get_provider, LLMResponse, BaseProvider
from .evaluators import get_evaluators, TestResult, EvalScore


@dataclass
class BenchmarkReport:
    """Complete benchmark report with all results."""
    config_name: str = ""
    total_tests: int = 0
    total_models: int = 0
    results: Dict[str, List[TestResult]] = field(default_factory=dict)  # model_name -> results
    model_summaries: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    total_duration_ms: float = 0.0
    timestamp: str = ""

    def get_leaderboard(self) -> List[Dict[str, Any]]:
        """Get models ranked by weighted score."""
        leaderboard = []
        for model_name, summary in self.model_summaries.items():
            leaderboard.append({
                "model": model_name,
                "provider": summary.get("provider", ""),
                "weighted_score": summary.get("weighted_score", 0),
                "pass_rate": summary.get("pass_rate", 0),
                "avg_latency_ms": summary.get("avg_latency_ms", 0),
                "total_cost_usd": summary.get("total_cost_usd", 0),
                "total_tokens": summary.get("total_tokens", 0),
            })
        return sorted(leaderboard, key=lambda x: x["weighted_score"], reverse=True)


class BenchmarkRunner:
    """Main benchmark execution engine."""

    def __init__(self, config: BenchmarkConfig):
        self.config = config
        self._providers: Dict[str, BaseProvider] = {}
        self._results: Dict[str, List[TestResult]] = {}

    def _init_providers(self):
        """Initialize LLM providers for all configured models."""
        for model_config in self.config.models:
            provider = get_provider(model_config)
            if not self.config.dry_run and not provider.validate_config():
                raise ValueError(
                    f"Invalid configuration for model '{model_config.name}': "
                    f"API key or model ID missing. "
                    f"Set {model_config.provider.upper()}_API_KEY environment variable."
                )
            self._providers[model_config.name] = provider

    async def _run_single_test(
        self,
        model_config: ModelConfig,
        test_case: TestCase,
        system_prompt: str = "",
    ) -> TestResult:
        """Run a single test case against a single model."""
        provider = self._providers[model_config.name]
        evaluators = get_evaluators(self.config.evaluators)

        start_time = time.time()

        # Execute with retries
        response: Optional[LLMResponse] = None
        last_error = None
        for attempt in range(self.config.retries + 1):
            response = await provider.complete(test_case.prompt, system_prompt)
            if response.error is None:
                break
            last_error = response.error
            if attempt < self.config.retries:
                await asyncio.sleep(1 * (attempt + 1))

        duration = (time.time() - start_time) * 1000

        if response is None or response.error is not None:
            # Create error result
            return TestResult(
                test_case=test_case,
                model_name=model_config.name,
                response=response,
                scores=[],
                duration_ms=duration,
            )

        # Run all evaluators
        scores = []
        for evaluator in evaluators:
            score = evaluator.evaluate(test_case, response)
            scores.append(score)

        total_score = sum(s.score for s in scores)
        total_max = sum(s.max_score for s in scores)

        return TestResult(
            test_case=test_case,
            model_name=model_config.name,
            response=response,
            scores=scores,
            total_score=total_score,
            total_max_score=total_max,
            duration_ms=duration,
        )

    async def run(self, system_prompt: str = "") -> BenchmarkReport:
        """Execute the full benchmark."""
        self._init_providers()

        start_time = time.time()
        self._results = {}

        for model_config in self.config.models:
            model_results: List[TestResult] = []

            for test_case in self.config.test_cases:
                if self.config.dry_run:
                    # In dry run mode, just show what would be tested
                    result = TestResult(
                        test_case=test_case,
                        model_name=model_config.name,
                        duration_ms=0,
                    )
                else:
                    result = await self._run_single_test(
                        model_config, test_case, system_prompt
                    )
                model_results.append(result)

            self._results[model_config.name] = model_results

        total_duration = (time.time() - start_time) * 1000

        # Build report
        report = BenchmarkReport(
            config_name=self.config.name,
            total_tests=len(self.config.test_cases),
            total_models=len(self.config.models),
            results=self._results,
            total_duration_ms=total_duration,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
        )

        # Calculate model summaries
        for model_name, results in self._results.items():
            model_config = next(
                (m for m in self.config.models if m.name == model_name), None
            )
            passed = sum(1 for r in results if r.passed and not r.has_error)
            total = len(results)
            total_weighted = sum(r.weighted_score for r in results)
            max_weighted = sum(r.test_case.weight * 100 for r in results)

            total_tokens = 0
            total_cost = 0.0
            total_latency = 0.0
            latency_count = 0

            for r in results:
                if r.response and not r.has_error:
                    total_tokens += r.response.total_tokens
                    total_cost += r.response.cost_estimate_usd
                    total_latency += r.response.latency_ms
                    latency_count += 1

            report.model_summaries[model_name] = {
                "provider": model_config.provider if model_config else "",
                "model_id": model_config.model_id if model_config else "",
                "weighted_score": round(total_weighted / max_weighted * 100, 1) if max_weighted > 0 else 0,
                "pass_rate": round(passed / total * 100, 1) if total > 0 else 0,
                "passed": passed,
                "total": total,
                "avg_latency_ms": round(total_latency / latency_count, 1) if latency_count > 0 else 0,
                "total_cost_usd": round(total_cost, 6),
                "total_tokens": total_tokens,
            }

        return report
