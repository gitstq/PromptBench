"""
Evaluation engine for PromptBench.
Multiple evaluation strategies for scoring LLM responses.
"""

import re
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

from .config import TestCase
from .providers import LLMResponse


@dataclass
class EvalScore:
    """Score from a single evaluator."""
    evaluator_name: str = ""
    score: float = 0.0
    max_score: float = 100.0
    passed: bool = False
    details: str = ""
    metrics: Dict[str, Any] = field(default_factory=dict)

    @property
    def percentage(self) -> float:
        return (self.score / self.max_score * 100) if self.max_score > 0 else 0.0


@dataclass
class TestResult:
    """Complete result for a single test case against a single model."""
    test_case: TestCase = field(default_factory=TestCase)
    model_name: str = ""
    response: Optional[LLMResponse] = None
    scores: List[EvalScore] = field(default_factory=list)
    total_score: float = 0.0
    total_max_score: float = 0.0
    duration_ms: float = 0.0

    @property
    def weighted_score(self) -> float:
        """Calculate weighted score based on test case weight."""
        if self.total_max_score == 0:
            return 0.0
        return (self.total_score / self.total_max_score * 100) * self.test_case.weight

    @property
    def passed(self) -> bool:
        """Check if all evaluators passed."""
        return all(s.passed for s in self.scores)

    @property
    def has_error(self) -> bool:
        return self.response is not None and self.response.error is not None


class BaseEvaluator(ABC):
    """Abstract base class for evaluators."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        pass


class KeywordEvaluator(BaseEvaluator):
    """Evaluates response based on expected keyword presence."""

    @property
    def name(self) -> str:
        return "keyword_match"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        content = response.content.lower()
        expected = [k.lower() for k in test_case.expected_keywords]

        if not expected:
            return EvalScore(
                evaluator_name=self.name,
                score=100.0,
                max_score=100.0,
                passed=True,
                details="No keywords specified — auto-pass",
            )

        matched = sum(1 for kw in expected if kw in content)
        total = len(expected)
        score = (matched / total) * 100 if total > 0 else 100.0

        return EvalScore(
            evaluator_name=self.name,
            score=score,
            max_score=100.0,
            passed=score >= 60.0,
            details=f"Matched {matched}/{total} keywords: {matched * '✓ ' + (total - matched) * '✗ '}",
            metrics={"matched": matched, "total": total, "found": [kw for kw in expected if kw in content]},
        )


class LengthEvaluator(BaseEvaluator):
    """Evaluates response length constraints."""

    @property
    def name(self) -> str:
        return "length_check"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        content_len = len(response.content.strip())
        min_len = test_case.min_length
        max_len = test_case.max_length

        if content_len < min_len:
            return EvalScore(
                evaluator_name=self.name,
                score=0.0,
                max_score=100.0,
                passed=False,
                details=f"Response too short: {content_len} chars (min: {min_len})",
                metrics={"length": content_len, "min": min_len, "max": max_len},
            )

        if content_len > max_len:
            # Partial score for slightly over limit
            ratio = max_len / content_len
            score = max(0, ratio * 100)
            return EvalScore(
                evaluator_name=self.name,
                score=score,
                max_score=100.0,
                passed=False,
                details=f"Response too long: {content_len} chars (max: {max_len})",
                metrics={"length": content_len, "min": min_len, "max": max_len},
            )

        # Score based on how well the length fits the expected range
        if max_len > min_len:
            range_size = max_len - min_len
            optimal = min_len + range_size * 0.3  # Prefer concise responses
            distance = abs(content_len - optimal)
            score = max(70, 100 - (distance / range_size * 30))
        else:
            score = 100.0

        return EvalScore(
            evaluator_name=self.name,
            score=round(score, 1),
            max_score=100.0,
            passed=True,
            details=f"Length OK: {content_len} chars (range: {min_len}-{max_len})",
            metrics={"length": content_len, "min": min_len, "max": max_len},
        )


class ForbiddenKeywordEvaluator(BaseEvaluator):
    """Checks that forbidden keywords are NOT present in the response."""

    @property
    def name(self) -> str:
        return "forbidden_check"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        content = response.content.lower()
        forbidden = [k.lower() for k in test_case.forbidden_keywords]

        if not forbidden:
            return EvalScore(
                evaluator_name=self.name,
                score=100.0,
                max_score=100.0,
                passed=True,
                details="No forbidden keywords specified — auto-pass",
            )

        violations = [kw for kw in forbidden if kw in content]

        if violations:
            return EvalScore(
                evaluator_name=self.name,
                score=0.0,
                max_score=100.0,
                passed=False,
                details=f"Found {len(violations)} forbidden keyword(s): {', '.join(violations)}",
                metrics={"violations": violations, "total_forbidden": len(forbidden)},
            )

        return EvalScore(
            evaluator_name=self.name,
            score=100.0,
            max_score=100.0,
            passed=True,
            details=f"No forbidden keywords found (checked {len(forbidden)} terms)",
            metrics={"violations": [], "total_forbidden": len(forbidden)},
        )


class PatternEvaluator(BaseEvaluator):
    """Evaluates response against expected regex pattern."""

    @property
    def name(self) -> str:
        return "pattern_match"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        if not test_case.expected_pattern:
            return EvalScore(
                evaluator_name=self.name,
                score=100.0,
                max_score=100.0,
                passed=True,
                details="No pattern specified — auto-pass",
            )

        try:
            match = re.search(test_case.expected_pattern, response.content, re.IGNORECASE | re.DOTALL)
            if match:
                return EvalScore(
                    evaluator_name=self.name,
                    score=100.0,
                    max_score=100.0,
                    passed=True,
                    details=f"Pattern matched: {match.group()[:50]}...",
                    metrics={"matched": True, "pattern": test_case.expected_pattern},
                )
            else:
                return EvalScore(
                    evaluator_name=self.name,
                    score=0.0,
                    max_score=100.0,
                    passed=False,
                    details=f"Pattern not found: {test_case.expected_pattern}",
                    metrics={"matched": False, "pattern": test_case.expected_pattern},
                )
        except re.error as e:
            return EvalScore(
                evaluator_name=self.name,
                score=0.0,
                max_score=100.0,
                passed=False,
                details=f"Invalid regex pattern: {e}",
                metrics={"error": str(e)},
            )


class CoherenceEvaluator(BaseEvaluator):
    """Evaluates response coherence based on basic heuristics."""

    @property
    def name(self) -> str:
        return "coherence"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        content = response.content.strip()

        if not content:
            return EvalScore(
                evaluator_name=self.name,
                score=0.0,
                max_score=100.0,
                passed=False,
                details="Empty response",
            )

        scores = []

        # Check for sentence structure (basic)
        sentences = re.split(r'[.!?。！？]', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        if sentences:
            avg_len = sum(len(s) for s in sentences) / len(sentences)
            # Very short or very long sentences may indicate issues
            if 5 < avg_len < 200:
                scores.append(100)
            elif avg_len <= 5:
                scores.append(50)
            else:
                scores.append(70)

        # Check for repetition (simple heuristic)
        words = content.lower().split()
        if len(words) > 10:
            unique_ratio = len(set(words)) / len(words)
            scores.append(min(100, unique_ratio * 120))

        # Check for common filler patterns
        filler_patterns = [
            r"(i'm sorry|i apologize)\b.*\b(can't|cannot|unable)",
            r"(as an ai|as a language model)",
        ]
        filler_count = sum(1 for p in filler_patterns if re.search(p, content, re.IGNORECASE))
        if filler_count > 0:
            scores.append(max(30, 80 - filler_count * 30))

        avg_score = sum(scores) / len(scores) if scores else 50.0

        return EvalScore(
            evaluator_name=self.name,
            score=round(avg_score, 1),
            max_score=100.0,
            passed=avg_score >= 40.0,
            details=f"Coherence score: {avg_score:.0f}/100",
            metrics={"sentence_count": len(sentences), "unique_word_ratio": round(unique_ratio, 2) if len(words) > 10 else 0},
        )


class LatencyEvaluator(BaseEvaluator):
    """Evaluates response latency."""

    @property
    def name(self) -> str:
        return "latency"

    def evaluate(self, test_case: TestCase, response: LLMResponse) -> EvalScore:
        latency = response.latency_ms

        if latency < 1000:
            score = 100.0
            grade = "Excellent"
        elif latency < 3000:
            score = 85.0
            grade = "Good"
        elif latency < 5000:
            score = 65.0
            grade = "Fair"
        elif latency < 10000:
            score = 40.0
            grade = "Slow"
        else:
            score = 20.0
            grade = "Very Slow"

        return EvalScore(
            evaluator_name=self.name,
            score=score,
            max_score=100.0,
            passed=latency < 10000,
            details=f"{grade}: {latency:.0f}ms",
            metrics={"latency_ms": round(latency, 1), "grade": grade},
        )


# Registry of all available evaluators
EVALUATOR_REGISTRY: Dict[str, type] = {
    "keyword": KeywordEvaluator,
    "length": LengthEvaluator,
    "forbidden": ForbiddenKeywordEvaluator,
    "pattern": PatternEvaluator,
    "coherence": CoherenceEvaluator,
    "latency": LatencyEvaluator,
}


def get_evaluators(names: List[str]) -> List[BaseEvaluator]:
    """Get evaluator instances by name."""
    evaluators = []
    for name in names:
        cls = EVALUATOR_REGISTRY.get(name)
        if cls:
            evaluators.append(cls())
    return evaluators
