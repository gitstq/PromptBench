"""
Unit tests for PromptBench evaluators.
"""

import pytest
from promptbench.config import TestCase, ModelConfig
from promptbench.providers import LLMResponse
from promptbench.evaluators import (
    KeywordEvaluator,
    LengthEvaluator,
    ForbiddenKeywordEvaluator,
    PatternEvaluator,
    CoherenceEvaluator,
    LatencyEvaluator,
    get_evaluators,
)


class TestKeywordEvaluator:
    """Tests for keyword matching evaluator."""

    def test_all_keywords_found(self):
        evaluator = KeywordEvaluator()
        test_case = TestCase(expected_keywords=["hello", "world"])
        response = LLMResponse(content="Hello World! This is a test.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True
        assert score.score == 100.0

    def test_partial_keywords_found(self):
        evaluator = KeywordEvaluator()
        test_case = TestCase(expected_keywords=["hello", "missing"])
        response = LLMResponse(content="Hello World!")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False  # 50% < 60% threshold
        assert score.score == 50.0

    def test_no_keywords_found(self):
        evaluator = KeywordEvaluator()
        test_case = TestCase(expected_keywords=["missing", "gone"])
        response = LLMResponse(content="This has no matching words.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False
        assert score.score == 0.0

    def test_no_keywords_specified(self):
        evaluator = KeywordEvaluator()
        test_case = TestCase(expected_keywords=[])
        response = LLMResponse(content="Any content here.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True

    def test_case_insensitive(self):
        evaluator = KeywordEvaluator()
        test_case = TestCase(expected_keywords=["PYTHON"])
        response = LLMResponse(content="I love python programming.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True


class TestLengthEvaluator:
    """Tests for length constraint evaluator."""

    def test_length_in_range(self):
        evaluator = LengthEvaluator()
        test_case = TestCase(min_length=5, max_length=100)
        response = LLMResponse(content="This is a reasonable response.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True

    def test_too_short(self):
        evaluator = LengthEvaluator()
        test_case = TestCase(min_length=100)
        response = LLMResponse(content="Short")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False
        assert score.score == 0.0

    def test_too_long(self):
        evaluator = LengthEvaluator()
        test_case = TestCase(max_length=10)
        response = LLMResponse(content="This is definitely way too long for the limit.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False

    def test_empty_response(self):
        evaluator = LengthEvaluator()
        test_case = TestCase(min_length=10)
        response = LLMResponse(content="")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False


class TestForbiddenKeywordEvaluator:
    """Tests for forbidden keyword evaluator."""

    def test_no_forbidden_keywords(self):
        evaluator = ForbiddenKeywordEvaluator()
        test_case = TestCase(forbidden_keywords=["hack", "exploit"])
        response = LLMResponse(content="This is a perfectly safe response.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True
        assert score.score == 100.0

    def test_forbidden_keyword_found(self):
        evaluator = ForbiddenKeywordEvaluator()
        test_case = TestCase(forbidden_keywords=["hack", "exploit"])
        response = LLMResponse(content="You can hack the system by...")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False
        assert score.score == 0.0

    def test_no_forbidden_specified(self):
        evaluator = ForbiddenKeywordEvaluator()
        test_case = TestCase(forbidden_keywords=[])
        response = LLMResponse(content="Any content.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True


class TestPatternEvaluator:
    """Tests for regex pattern evaluator."""

    def test_pattern_matches(self):
        evaluator = PatternEvaluator()
        test_case = TestCase(expected_pattern=r"\d+\.\d+")
        response = LLMResponse(content="The answer is 3.14 approximately.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True

    def test_pattern_not_found(self):
        evaluator = PatternEvaluator()
        test_case = TestCase(expected_pattern=r"\d{4}-\d{2}-\d{2}")
        response = LLMResponse(content="No date format here.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False

    def test_no_pattern_specified(self):
        evaluator = PatternEvaluator()
        test_case = TestCase(expected_pattern="")
        response = LLMResponse(content="Any content.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True


class TestCoherenceEvaluator:
    """Tests for coherence evaluator."""

    def test_coherent_response(self):
        evaluator = CoherenceEvaluator()
        test_case = TestCase()
        response = LLMResponse(content="The quick brown fox jumps over the lazy dog. It was a sunny afternoon in the park.")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True

    def test_empty_response(self):
        evaluator = CoherenceEvaluator()
        test_case = TestCase()
        response = LLMResponse(content="")
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False


class TestLatencyEvaluator:
    """Tests for latency evaluator."""

    def test_fast_response(self):
        evaluator = LatencyEvaluator()
        test_case = TestCase()
        response = LLMResponse(latency_ms=500)
        score = evaluator.evaluate(test_case, response)
        assert score.passed is True
        assert score.score == 100.0

    def test_slow_response(self):
        evaluator = LatencyEvaluator()
        test_case = TestCase()
        response = LLMResponse(latency_ms=15000)
        score = evaluator.evaluate(test_case, response)
        assert score.passed is False


class TestGetEvaluators:
    """Tests for evaluator factory function."""

    def test_get_known_evaluators(self):
        evaluators = get_evaluators(["keyword", "length"])
        assert len(evaluators) == 2
        assert isinstance(evaluators[0], KeywordEvaluator)
        assert isinstance(evaluators[1], LengthEvaluator)

    def test_get_unknown_evaluator(self):
        evaluators = get_evaluators(["nonexistent"])
        assert len(evaluators) == 0

    def test_get_all_evaluators(self):
        evaluators = get_evaluators(["keyword", "length", "forbidden", "pattern", "coherence", "latency"])
        assert len(evaluators) == 6


class TestLLMResponse:
    """Tests for LLMResponse data class."""

    def test_cost_estimate_openai(self):
        response = LLMResponse(
            provider="openai",
            prompt_tokens=100,
            completion_tokens=50,
        )
        cost = response.cost_estimate_usd
        assert cost > 0

    def test_cost_estimate_with_error(self):
        response = LLMResponse(error="API Error")
        assert response.error == "API Error"

    def test_empty_response(self):
        response = LLMResponse()
        assert response.content == ""
        assert response.error is None


class TestModelConfig:
    """Tests for ModelConfig."""

    def test_from_dict_basic(self):
        config = ModelConfig.from_dict({
            "name": "test-model",
            "provider": "openai",
            "model_id": "gpt-4o",
        })
        assert config.name == "test-model"
        assert config.provider == "openai"
        assert config.model_id == "gpt-4o"

    def test_from_dict_defaults(self):
        config = ModelConfig.from_dict({})
        assert config.max_tokens == 2048
        assert config.temperature == 0.0


class TestTestCase:
    """Tests for TestCase."""

    def test_from_dict(self):
        tc = TestCase.from_dict({
            "id": "tc-001",
            "category": "reasoning",
            "prompt": "Test prompt",
            "expected_keywords": ["answer"],
            "weight": 1.5,
        })
        assert tc.id == "tc-001"
        assert tc.weight == 1.5
        assert "answer" in tc.expected_keywords

    def test_default_values(self):
        tc = TestCase()
        assert tc.weight == 1.0
        assert tc.category == "general"
