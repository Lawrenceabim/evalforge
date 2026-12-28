"""One small interface over everything a run can ask, so the worker doesn't care which one it is:
the model providers, and DocuMind, an app that answers questions from its documents.

Each model provider's official SDK already retries rate limits, overloads and timeouts with
backoff, so we don't write our own retry loop. We only turn its errors into ModelCallError.
"""

import asyncio
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import anthropic
import httpx2
import openai

from evalforge.core.config import get_settings

TIMEOUT_SECONDS = 120.0
MAX_RETRIES = 3
# Thinking/reasoning models spend tokens before they answer, so a low limit can mean no answer.
OUT_OF_TOKENS = "Used up max tokens before answering. Try a higher max tokens."


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    # Set by clients that sometimes wait before asking, so the wait isn't counted as thinking.
    latency_ms: int | None = None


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


# DocuMind's own model gives up after 180 seconds, so wait a little longer for its reason.
DOCUMIND_TIMEOUT_SECONDS = 200.0
# DocuMind limits answers per minute and per day. Sit out the first, stop the run at the second.
LONGEST_WAIT_SECONDS = 60.0
MAX_WAITS = 5


def is_knowledge_base(model: str) -> bool:
    """For DocuMind, `model` says which knowledge base to ask: '<organisation id>/<its id>'.

    Both parts end up in the request path, so nothing but two ids may pass.
    """
    parts = model.split("/")
    try:
        return len(parts) == 2 and all(str(uuid.UUID(part)) == part for part in parts)
    except ValueError:
        return False


class DocuMindClient:
    def __init__(
        self, base_url: str, api_key: str, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        # Redirects are not followed (the default), so the key only ever goes to base_url.
        self._client = httpx2.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=DOCUMIND_TIMEOUT_SECONDS,
            transport=transport,
        )

    async def complete(
        self, *, model: str, prompt: str, max_tokens: int, temperature: float | None
    ) -> Completion:
        # DocuMind chooses its own model and settings, so the last two are never sent.
        if not is_knowledge_base(model):
            raise ModelCallError(f"'{model}' isn't a DocuMind knowledge base.", fatal=True)
        organisation, knowledge_base = model.split("/")
        path = f"/api/v1/organisations/{organisation}/knowledge-bases/{knowledge_base}/answers/"

        for _ in range(MAX_WAITS):
            started = time.perf_counter()
            response = await self._post(path, prompt)
            latency_ms = round((time.perf_counter() - started) * 1000)
            if response.status_code != 429:
                return Completion(_documind_answer(response), None, None, latency_ms)
            wait = _retry_after(response)
            if wait > LONGEST_WAIT_SECONDS:  # the daily limit
                raise ModelCallError(f"DocuMind: {_detail(response)}", fatal=True)
            await asyncio.sleep(wait)
        raise ModelCallError(f"DocuMind: {_detail(response)}")

    async def _post(self, path: str, question: str) -> httpx2.Response:
        try:
            return await self._client.post(path, json={"question": question})
        except httpx2.ConnectError as exc:
            raise ModelCallError("Couldn't reach DocuMind. Is it running?", fatal=True) from exc
        except httpx2.TimeoutException as exc:
            raise ModelCallError("DocuMind took too long to answer.") from exc
        except httpx2.HTTPError as exc:
            raise ModelCallError("The connection to DocuMind broke off.") from exc

    async def close(self) -> None:
        await self._client.aclose()


def _documind_answer(response: httpx2.Response) -> str:
    status = response.status_code
    if status in (401, 403):
        raise ModelCallError("DocuMind rejected your API key.", fatal=True)
    if status == 404:
        raise ModelCallError(
            "DocuMind has no such knowledge base, or your API key can't read it.", fatal=True
        )
    if status == 400 and not isinstance(_json(response), dict):
        # Django answers a host name it doesn't know with a web page, not with JSON.
        host = response.request.url.host
        raise ModelCallError(
            f"DocuMind doesn't accept the address '{host}'. "
            "Add it to DJANGO_ALLOWED_HOSTS in DocuMind's .env file.",
            fatal=True,
        )
    if status != 200:
        raise ModelCallError(f"DocuMind returned {status}: {_detail(response)}")
    try:
        body = response.json()
        text = str(body["answer"])
        numbers = {str(citation["number"]) for citation in body["citations"]}
    except (ValueError, KeyError, TypeError) as exc:
        raise ModelCallError("DocuMind sent a reply in an unknown format.") from exc
    # Take out citation marks such as " [1]". Otherwise an expected answer of "1" would pass
    # because of the mark, and exact match could never pass.
    return re.sub(r"\s*\[(\d+)\]", lambda m: "" if m.group(1) in numbers else m.group(), text)


def _retry_after(response: httpx2.Response) -> float:
    try:
        return max(1.0, float(response.headers["Retry-After"]))
    except (KeyError, ValueError):
        return LONGEST_WAIT_SECONDS


def _json(response: httpx2.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def _detail(response: httpx2.Response) -> str:
    """DocuMind's own explanation: {"detail": "..."}, or {"question": ["..."]}."""
    body = _json(response)
    if not isinstance(body, dict):
        return "no explanation"
    if "detail" in body:
        return str(body["detail"])
    return "; ".join(f"{name}: {problem}" for name, problem in body.items())


def make_client(provider: str, api_key: str) -> LLMClient:
    if provider == "anthropic":
        return AnthropicClient(api_key)
    if provider == "openai":
        return OpenAIClient(api_key)
    if provider == "documind":
        url = get_settings().documind_url
        if url is None:
            raise ModelCallError("This EvalForge isn't connected to a DocuMind.", fatal=True)
        return DocuMindClient(url, api_key)
    raise ValueError(f"Unknown provider: {provider}")
