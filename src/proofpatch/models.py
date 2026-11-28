from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SourceEntry(StrictModel):
    path: str
    title: str = Field(min_length=1, max_length=500)
    url: str | None = None
    synthetic: bool = False


@dataclass(frozen=True)
class Source:
    id: str
    entry: SourceEntry
    text: str | None
    raw: bytes | None

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines() if self.text is not None else []


@dataclass(frozen=True)
class Bundle:
    root: Path
    draft: str
    draft_bytes: bytes
    manifest_bytes: bytes
    sources: dict[str, Source]


@dataclass(frozen=True)
class Claim:
    id: str
    text: str
    start: int
    end: int
    citations: tuple[str, ...]
    ambiguous: bool = False


class Evidence(StrictModel):
    source_id: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    quote: str = Field(min_length=1, max_length=20000)


class Finding(StrictModel):
    claim_id: str
    status: Literal["supported", "overstated", "contradicted", "insufficient_evidence", "out_of_scope"]
    explanation: str = Field(min_length=1, max_length=3000)
    evidence: list[Evidence] = Field(default_factory=list, max_length=10)
    replacement: str | None = Field(default=None, max_length=2000)
    verified: bool = False


class Verification(StrictModel):
    accepted: bool
    reason: str = Field(min_length=1, max_length=2000)
