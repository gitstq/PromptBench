"""
LLM Provider adapters for PromptBench.
Supports OpenAI, Anthropic, DeepSeek, Gemini, and custom endpoints.
"""

import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

from .config import ModelConfig


@dataclass
class LLMResponse:
    """Standardized LLM response."""
    content: str = ""
    model: str = ""
    provider: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    finish_reason: str = ""
    raw_response: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    @property
    def cost_estimate_usd(self) -> float:
        """Estimate cost based on token counts (approximate pricing)."""
        pricing = {
            "openai": {"input": 0.000003, "output": 0.000015},
            "anthropic": {"input": 0.000003, "output": 0.000015},
            "deepseek": {"input": 0.00000027, "output": 0.0000011},
            "gemini": {"input": 0.00000075, "output": 0.000003},
            "qwen": {"input": 0.0000004, "output": 0.0000012},
        }
        rates = pricing.get(self.provider, pricing["openai"])
        return (self.prompt_tokens * rates["input"]) + (self.completion_tokens * rates["output"])


class BaseProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, config: ModelConfig):
        self.config = config

    @abstractmethod
    async def complete(self, prompt: str, system_prompt: str = "") -> LLMResponse:
        """Send a completion request to the LLM."""
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """Validate the provider configuration."""
        pass


class OpenAIProvider(BaseProvider):
    """OpenAI API provider (also compatible with DeepSeek, Qwen, and other OpenAI-compatible APIs)."""

    def validate_config(self) -> bool:
        if not self.config.api_key:
            return False
        if not self.config.model_id:
            return False
        return True

    async def complete(self, prompt: str, system_prompt: str = "") -> LLMResponse:
        import httpx

        url = self.config.base_url or "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.config.model_id,
            "messages": messages,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
        }

        start_time = time.time()
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(url, headers=headers, json=payload)
                latency = (time.time() - start_time) * 1000

                if resp.status_code != 200:
                    return LLMResponse(
                        error=f"HTTP {resp.status_code}: {resp.text[:200]}",
                        model=self.config.model_id,
                        provider=self.config.provider,
                        latency_ms=latency,
                    )

                data = resp.json()
                choice = data.get("choices", [{}])[0]
                message = choice.get("message", {})
                usage = data.get("usage", {})

                return LLMResponse(
                    content=message.get("content", ""),
                    model=data.get("model", self.config.model_id),
                    provider=self.config.provider,
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    total_tokens=usage.get("total_tokens", 0),
                    latency_ms=latency,
                    finish_reason=choice.get("finish_reason", ""),
                    raw_response=data,
                )
        except httpx.TimeoutException:
            return LLMResponse(
                error=f"Request timed out after {self.config.timeout}s",
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )
        except Exception as e:
            return LLMResponse(
                error=str(e),
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )


class AnthropicProvider(BaseProvider):
    """Anthropic Claude API provider."""

    def validate_config(self) -> bool:
        if not self.config.api_key:
            return False
        if not self.config.model_id:
            return False
        return True

    async def complete(self, prompt: str, system_prompt: str = "") -> LLMResponse:
        import httpx

        url = self.config.base_url or "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.config.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.config.model_id,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt

        start_time = time.time()
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(url, headers=headers, json=payload)
                latency = (time.time() - start_time) * 1000

                if resp.status_code != 200:
                    return LLMResponse(
                        error=f"HTTP {resp.status_code}: {resp.text[:200]}",
                        model=self.config.model_id,
                        provider=self.config.provider,
                        latency_ms=latency,
                    )

                data = resp.json()
                content_blocks = data.get("content", [])
                text = "".join(b.get("text", "") for b in content_blocks if b.get("type") == "text")
                usage = data.get("usage", {})

                return LLMResponse(
                    content=text,
                    model=data.get("model", self.config.model_id),
                    provider=self.config.provider,
                    prompt_tokens=usage.get("input_tokens", 0),
                    completion_tokens=usage.get("output_tokens", 0),
                    total_tokens=usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
                    latency_ms=latency,
                    finish_reason=data.get("stop_reason", ""),
                    raw_response=data,
                )
        except httpx.TimeoutException:
            return LLMResponse(
                error=f"Request timed out after {self.config.timeout}s",
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )
        except Exception as e:
            return LLMResponse(
                error=str(e),
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )


class GeminiProvider(BaseProvider):
    """Google Gemini API provider."""

    def validate_config(self) -> bool:
        if not self.config.api_key:
            return False
        if not self.config.model_id:
            return False
        return True

    async def complete(self, prompt: str, system_prompt: str = "") -> LLMResponse:
        import httpx

        model_id = self.config.model_id
        url = self.config.base_url or f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={self.config.api_key}"

        parts = []
        if system_prompt:
            parts.append({"text": system_prompt})
        parts.append({"text": prompt})

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": self.config.max_tokens,
                "temperature": self.config.temperature,
            },
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        start_time = time.time()
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                resp = await client.post(url, json=payload)
                latency = (time.time() - start_time) * 1000

                if resp.status_code != 200:
                    return LLMResponse(
                        error=f"HTTP {resp.status_code}: {resp.text[:200]}",
                        model=self.config.model_id,
                        provider=self.config.provider,
                        latency_ms=latency,
                    )

                data = resp.json()
                candidates = data.get("candidates", [{}])
                content = candidates[0].get("content", {})
                parts = content.get("parts", [])
                text = "".join(p.get("text", "") for p in parts)
                usage = data.get("usageMetadata", {})

                return LLMResponse(
                    content=text,
                    model=model_id,
                    provider=self.config.provider,
                    prompt_tokens=usage.get("promptTokenCount", 0),
                    completion_tokens=usage.get("candidatesTokenCount", 0),
                    total_tokens=usage.get("totalTokenCount", 0),
                    latency_ms=latency,
                    finish_reason=candidates[0].get("finishReason", ""),
                    raw_response=data,
                )
        except httpx.TimeoutException:
            return LLMResponse(
                error=f"Request timed out after {self.config.timeout}s",
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )
        except Exception as e:
            return LLMResponse(
                error=str(e),
                model=self.config.model_id,
                provider=self.config.provider,
                latency_ms=(time.time() - start_time) * 1000,
            )


def get_provider(config: ModelConfig) -> BaseProvider:
    """Factory function to get the appropriate provider instance."""
    provider_map = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "deepseek": OpenAIProvider,  # DeepSeek uses OpenAI-compatible API
        "gemini": GeminiProvider,
        "qwen": OpenAIProvider,  # Qwen uses OpenAI-compatible API
    }

    provider_cls = provider_map.get(config.provider, OpenAIProvider)

    # Set default base URLs for known providers
    if not config.base_url:
        default_urls = {
            "deepseek": "https://api.deepseek.com/v1/chat/completions",
            "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        }
        if config.provider in default_urls:
            config.base_url = default_urls[config.provider]

    return provider_cls(config)
