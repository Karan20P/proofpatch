import json
from typing import Protocol
from urllib.parse import urlsplit

import httpx


class Provider(Protocol):
    model: str

    async def complete(self, messages: list[dict], tools: list[dict] | None) -> dict: ...


class ProviderError(Exception):
    """Safe exception: no request headers, response text or credentials."""

    def __init__(self, kind: str, retryable: bool = False):
        super().__init__(kind)
        self.retryable = retryable


class HTTPProvider:
    def __init__(self, base_url: str, model: str, api_key: str, *, client: httpx.AsyncClient | None = None):
        parsed = urlsplit(base_url)
        local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme not in {"https", "http"} or (parsed.scheme == "http" and not local):
            raise ValueError("Use HTTPS or an explicit loopback HTTP model endpoint")
        if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Endpoint cannot contain credentials, query parameters or fragments")
        if not model.strip():
            raise ValueError("Model name is required")
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self._key = api_key
        self._client = client

    async def complete(self, messages: list[dict], tools: list[dict] | None) -> dict:
        payload = {"model": self.model, "messages": messages, "max_tokens": 2000}
        if tools:
            payload.update(tools=tools, tool_choice="auto", parallel_tool_calls=False)
        else:
            payload["response_format"] = {"type": "json_object"}
        if self._client is not None:
            return await self._request(self._client, payload)
        async with httpx.AsyncClient(timeout=120, follow_redirects=False, trust_env=False) as client:
            return await self._request(client, payload)

    async def _request(self, client: httpx.AsyncClient, payload: dict) -> dict:
        try:
            async with client.stream("POST", self.url, json=payload,
                                     headers={"Authorization": f"Bearer {self._key}"},
                                     follow_redirects=False, timeout=120) as response:
                if response.status_code != 200:
                    code = response.status_code
                    raise ProviderError(f"Model endpoint returned HTTP {code}", code == 429 or 500 <= code < 600)
                raw = bytearray()
                async for part in response.aiter_bytes():
                    raw.extend(part)
                    if len(raw) > 2_000_000:
                        raise ProviderError("Model response exceeded 2000000 bytes")
            data = json.loads(raw)
            message = data["choices"][0]["message"]
            if not isinstance(message, dict):
                raise ValueError("Invalid message")
            return {"message": message, "usage": data.get("usage", {})}
        except httpx.TransportError as exc:
            raise ProviderError(f"Model transport failure: {type(exc).__name__}", True) from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError("Malformed model response") from None
