"""Read explicitly selected operator configuration; never execute dotenv syntax."""
import os
from pathlib import Path

KEYS = {"PROOFPATCH_BASE_URL", "PROOFPATCH_MODEL", "PROOFPATCH_API_KEY"}


def settings(env_file: Path | None = None) -> dict[str, str]:
    values = {}
    if env_file is not None:
        with env_file.open("rb") as handle:
            raw = handle.read(16_385)
        if len(raw) > 16_384:
            raise ValueError("Configuration file exceeds 16384 bytes")
        for number, raw_line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(f"Invalid configuration syntax on line {number}")
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip()
            if key not in KEYS or key in values:
                raise ValueError(f"Unknown or duplicate configuration key on line {number}")
            if value.startswith(("'", '"')):
                if len(value) < 2 or value[-1] != value[0]:
                    raise ValueError(f"Unclosed configuration quote on line {number}")
                value = value[1:-1]
            values[key] = value
    # Existing environment wins over explicit-file defaults; never mutate it.
    return {key: os.environ.get(key, values.get(key, "")) for key in KEYS}
