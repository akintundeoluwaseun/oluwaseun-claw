"""OpenAI-compatible adapter for local servers such as llama.cpp's `llama-server` (MIT).

The same interface can later point at a cloud provider, but this app never
requires one: the default and tested path is a server on this computer.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from claw.logging_setup import log_event

from claw.models.base import (
    ChatMessage,
    ModelAdapter,
    ModelAuthFailed,
    ModelError,
    ModelInfo,
    ModelNotFound,
    ModelRateLimited,
    ModelResponseError,
    ModelServerUnavailable,
)


# Where the OpenAI-shaped routes live under a given address.
#
# The path used to be hardcoded as "/v1/...", which quietly demanded that the
# address be given without its own "/v1". Every provider documents its address
# WITH the version in it - x.ai says https://api.x.ai/v1 - so pasting what the
# documentation says produced https://api.x.ai/v1/v1/chat/completions and a 404
# that looked like a bad key. Google is worse: its OpenAI-compatible routes sit
# under /v1beta/openai, so no amount of retyping could ever reach them.
#
# So the version is derived from the address instead of assumed: if the address
# already ends in a version segment, the routes hang directly off it.
_VERSIONED = re.compile(r"/(v\d+[a-z0-9]*|openai)/?$", re.IGNORECASE)


def api_root(base_url: str) -> str:
    """The address with any trailing slash removed, ready for a route."""
    return base_url.rstrip("/")


def route(base_url: str, name: str) -> str:
    """The path to `name` ("models", "chat/completions") under this address."""
    root = api_root(base_url)
    return f"/{name}" if _VERSIONED.search(root) else f"/v1/{name}"


class OpenAICompatAdapter(ModelAdapter):
    provider = "openai_compatible"
    api_key: str = ""  # Claw's own engine uses a random key per launch
    vision: bool = False
    max_tokens: int = 1536  # bounds every answer so a confused model can't run forever

    def missing_model_hint(self) -> str:
        return "Start the server with that model loaded, or pick a model the server lists."

    async def list_models(self) -> list[ModelInfo]:
        data = await self._request("GET", route(self.base_url, "models"), timeout=10)
        items = data.get("data")
        if not isinstance(items, list):
            raise ModelResponseError("The model server returned an unexpected model list.")
        return [ModelInfo(name=m["id"]) for m in items if isinstance(m, dict) and isinstance(m.get("id"), str)]

    async def context_window(self) -> int | None:
        """How many tokens this server will actually accept, or None if it won't say.

        Worth asking rather than assuming, because llama.cpp clamps -c DOWN to
        the model's trained context: starting the engine with -c 8192 and a
        model trained at 2048 gives a server with 2048, and nothing told Claw.
        Budgeting against the figure that was requested rather than the one in
        force means a long run is cut off by a 400 from the server instead of
        being trimmed to fit.

        /props is llama-server's own report and sits at the root, not under the
        version prefix. Anything else answers 404, which is not an error worth
        raising: a provider that will not say simply gets the caller's default.
        """
        try:
            data = await self._request("GET", "/props", timeout=10)
        except ModelError:
            return None
        for value in (data.get("n_ctx"),
                      (data.get("default_generation_settings") or {}).get("n_ctx")):
            if isinstance(value, int) and value > 0:
                return value
        return None

    async def chat(self, messages: list[ChatMessage], json_schema: dict[str, Any] | None = None) -> str:
        self.require_model()
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [m.model_dump() for m in messages],
            "temperature": self.temperature,
            "stream": False,
            "max_tokens": self.max_tokens,
        }
        if json_schema is not None:
            # llama-server: schema-constrained JSON via response_format.json_object.schema
            body["response_format"] = {"type": "json_object", "schema": json_schema}
        data = await self._request("POST", route(self.base_url, "chat/completions"),
                                   json=body, timeout=self.timeout_s)
        _log_timings(data)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelResponseError("The model server returned a reply without message content.") from exc
        if not isinstance(content, str):
            raise ModelResponseError("The model server returned non-text content.")
        return content

    async def chat_stream(self, messages: list[ChatMessage], on_text) -> str:
        """A plain reply, word by word: `on_text(text_so_far)` is called as it grows.

        For Talk replies. On a 2-core laptop the Light brain writes about ten words a second, so a
        full answer takes 10-20 s; shown as it is written, the first words appear in about one."""
        self.require_model()
        body = {"model": self.model, "messages": [m.model_dump() for m in messages],
                "temperature": self.temperature, "stream": True, "max_tokens": self.max_tokens}
        url = f"{api_root(self.base_url)}{route(self.base_url, 'chat/completions')}"
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        text = ""
        try:
            async with httpx.AsyncClient(timeout=self.timeout_s, trust_env=False) as client:
                async with client.stream("POST", url, json=body, headers=headers) as resp:
                    if resp.status_code >= 400:
                        await resp.aread()
                        raise ModelError(f"The model server returned an error ({resp.status_code}): {resp.text[:300]}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        chunk = line[5:].strip()
                        if chunk == "[DONE]":
                            break
                        try:
                            import json as _json  # noqa: PLC0415
                            data = _json.loads(chunk)
                        except ValueError:
                            continue
                        _log_timings(data)
                        for choice in data.get("choices") or []:
                            piece = (choice.get("delta") or {}).get("content")
                            if isinstance(piece, str) and piece:
                                text += piece
                                on_text(text)
        except httpx.HTTPError as exc:
            if text:
                return text  # keep what was said before the line dropped
            raise ModelServerUnavailable(f"Network error talking to the model server: {exc}") from exc
        return text

    async def prime(self, system: str) -> None:
        """Have the engine read S-CLAW's fixed instructions now, while nobody is waiting, so the
        first real request finds them in llama-server's prompt cache. One token is written."""
        body = {"model": self.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": "ok"}],
                "temperature": 0, "max_tokens": 1, "stream": False}
        data = await self._request("POST", route(self.base_url, "chat/completions"), json=body, timeout=self.timeout_s)
        _log_timings(data)

    async def see(self, png: bytes, question: str) -> str:
        """Ask about a screenshot (needs a model loaded with its vision file)."""
        import base64

        if not self.vision:
            raise ModelError("This brain can't read images.", "Use a brain that reads screenshots (Settings → Claw's brain).")
        url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": [{"type": "text", "text": question}, {"type": "image_url", "image_url": {"url": url}}]}],
            "temperature": 0.1,
            "max_tokens": 800,
            "stream": False,
        }
        data = await self._request("POST", route(self.base_url, "chat/completions"),
                                   json=body, timeout=self.timeout_s)
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelResponseError("The brain returned no description of the image.") from exc

    async def _request(self, method: str, path: str, *, timeout: float, json: Any = None) -> dict[str, Any]:
        url = f"{api_root(self.base_url)}{path}"
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                resp = await client.request(method, url, json=json, headers=headers)
        except httpx.ConnectError as exc:
            raise ModelServerUnavailable(
                f"Could not connect to the model server at {self.base_url}.",
                "Start it first, for example:  llama-server -m model.gguf --port 8080",
            ) from exc
        except httpx.TimeoutException as exc:
            raise ModelServerUnavailable(
                f"The model server at {self.base_url} did not answer in time.",
                "Try a smaller model or raise the timeout in Settings.",
            ) from exc
        except httpx.HTTPError as exc:
            raise ModelServerUnavailable(f"Network error talking to the model server: {exc}") from exc
        if resp.status_code == 404:
            raise ModelNotFound(f"The server does not provide the model '{self.model}'.", self.missing_model_hint())
        if resp.status_code >= 500 and re.search(r"does not match|failed to parse|parse error|grammar", resp.text, re.I):
            # The answer came out malformed or was cut off: a bad reply, not a broken engine.
            raise ModelResponseError("The brain's answer was cut off or malformed.")
        if resp.status_code in (401, 403):
            # The provider answered: the credential is the problem, not the network.
            # The body is not repeated here because a provider may echo the key back.
            raise ModelAuthFailed(
                "The AI service refused the API key.",
                "Check the key and the address in Settings → Claw's brain.",
            )
        if resp.status_code == 429:
            raise ModelRateLimited(
                "The AI service is rate limiting this key.",
                "Wait a moment and try again, or check your plan's limits.",
            )
        if resp.status_code >= 400:
            raise ModelError(f"The model server returned an error ({resp.status_code}): {resp.text[:500]}")
        try:
            data = resp.json()
        except ValueError as exc:
            raise ModelResponseError("The model server returned a reply that is not valid JSON.") from exc
        if not isinstance(data, dict):
            raise ModelResponseError("The model server returned an unexpected reply.")
        return data


log = logging.getLogger("claw.model")


def _log_timings(data: Any) -> None:
    """llama-server says how long it spent reading the prompt and writing the answer, and how much of
    the prompt it reused from its cache. Logged per call: it is how slowness on a weak laptop is found."""
    t = data.get("timings") if isinstance(data, dict) else None
    if not isinstance(t, dict):
        return
    try:
        log_event(log, "model timings", prompt_tokens=t.get("prompt_n"), cached_tokens=t.get("cache_n"),
                  prompt_s=round((t.get("prompt_ms") or 0) / 1000, 2), reply_tokens=t.get("predicted_n"),
                  reply_s=round((t.get("predicted_ms") or 0) / 1000, 2))
    except Exception:  # noqa: BLE001 - logging must never fail a call
        pass
