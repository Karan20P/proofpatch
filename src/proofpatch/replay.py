import json
from pathlib import Path

from .artifacts import fingerprints
from .models import Bundle
from .provider import ProviderError


class ReplayProvider:
    """Explicit deterministic transcript replay, never a live-model substitute."""

    model = "fixture-replay-no-live-model"

    def __init__(self, transcript: Path, bundle: Bundle):
        raw = transcript.read_bytes()
        if len(raw) > 100_000:
            raise ValueError("Replay exceeds 100000 bytes")
        data = json.loads(raw)
        if data.get("input_hashes") != fingerprints(bundle):
            raise ValueError("Replay input hash mismatch: transcript is only valid for its exact fixture")
        self.steps = iter(data["steps"])

    async def complete(self, messages: list[dict], tools: list[dict] | None) -> dict:
        try:
            step = next(self.steps)
        except StopIteration:
            raise ProviderError("Replay transcript exhausted") from None
        if step["stage"] != ("investigate" if tools else "verify"):
            raise ProviderError("Replay stage mismatch")
        return {"message": step["message"], "usage": {}}
