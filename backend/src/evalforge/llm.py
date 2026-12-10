"""One small interface over the model providers, so the worker doesn't care which one it calls.

Each provider's official SDK already retries rate limits, overloads and timeouts with
backoff, so we don't write our own retry loop. We only turn its errors into ModelCallError.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import anthropic
import openai

TIMEOUT_SECONDS = 120.0
MAX_RETRIES = 3
# Thinking/reasoning models spend tokens before they answer, so a low limit can mean no answer.
OUT_OF_TOKENS = "Used up max tokens before answering. Try a higher max tokens."


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int | None
    output_tokens: int | None


class ModelCallError(Exception):
    """A model call failed. `fatal` means every other item would fail the same way."""

    def __init__(self, message: str, *, fatal: bool = False) -> None:
        super().__init__(message[:500])
        self.fatal = fatal


class LLMClient(Protocol):
    async def complete(
        self, *, model: str, prompt: str, max_tokens: int, temperature: float | None
    ) -> Completion: ...

    async def close(self) -> None: ...


ClientFactory = Callable[[str, str], LLMClient]


class AnthropicClient:
    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES
        )

    async def complete(
        self, *, model: str, prompt: str, max_tokens: int, temperature: float | None
    ) -> Completion:
        # Current Claude models reject sampling settings, so temperature is never sent.
        try:
            message = await self._client.messages.create(
                model=model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            raise ModelCallError("Anthropic rejected your API key.", fatal=True) from exc
        except anthropic.NotFoundError as exc:
            raise ModelCallError(f"Anthropic has no model called '{model}'.", fatal=True) from exc
        except anthropic.APIStatusError as exc:
            raise ModelCallError(f"Anthropic returned {exc.status_code}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise ModelCallError("Couldn't reach Anthropic.") from exc

        if message.stop_reason == "refusal":
            raise ModelCallError("The model declined to answer.")
        text = "".join(block.text for block in message.content if block.type == "text")
        if not text and message.stop_reason == "max_tokens":
            raise ModelCallError(OUT_OF_TOKENS)
        return Completion(text, message.usage.input_tokens, message.usage.output_tokens)

    async def close(self) -> None:
        await self._client.close()


class OpenAIClient:
    def __init__(self, api_key: str) -> None:
        self._client = openai.AsyncOpenAI(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES
        )

    async def complete(
        self, *, model: str, prompt: str, max_tokens: int, temperature: float | None
    ) -> Completion:
        try:
            response = await self._client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_completion_tokens=max_tokens,
                temperature=openai.omit if temperature is None else temperature,
            )
        except (openai.AuthenticationError, openai.PermissionDeniedError) as exc:
            raise ModelCallError("OpenAI rejected your API key.", fatal=True) from exc
        except openai.NotFoundError as exc:
            raise ModelCallError(f"OpenAI has no model called '{model}'.", fatal=True) from exc
        except openai.APIStatusError as exc:
            raise ModelCallError(f"OpenAI returned {exc.status_code}: {exc.message}") from exc
        except openai.APIConnectionError as exc:
            raise ModelCallError("Couldn't reach OpenAI.") from exc

        choice = response.choices[0]
        if choice.finish_reason == "content_filter":
            raise ModelCallError("The model's answer was blocked by OpenAI's content filter.")
        if not choice.message.content and choice.finish_reason == "length":
            raise ModelCallError(OUT_OF_TOKENS)
        usage = response.usage
        return Completion(
            choice.message.content or "",
            usage.prompt_tokens if usage else None,
            usage.completion_tokens if usage else None,
        )

    async def close(self) -> None:
        await self._client.close()


def make_client(provider: str, api_key: str) -> LLMClient:
    if provider == "anthropic":
        return AnthropicClient(api_key)
    if provider == "openai":
        return OpenAIClient(api_key)
    raise ValueError(f"Unknown provider: {provider}")
