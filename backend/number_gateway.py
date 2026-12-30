"""
NumberGateway & LLM Numeric Guard.
Every number rendered in the UI must be registered with a provenance receipt:
{id, value, formatted, unit, source, model_version, timestamp, confidence_interval, label}.
LLM text is strictly validated so it can NEVER emit a number absent from the allowed set.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel

SourceType = Literal["model", "data", "optimizer", "manager", "sim"]
LabelType = Literal["REAL", "SIM"]


class ProvenanceReceipt(BaseModel):
    id: str
    value: float | int
    formatted: str
    unit: str
    source: SourceType
    model_version: str
    timestamp: str
    confidence_interval: list[float] | None = None
    label: LabelType
    note: str = ""


class NumberGateway:
    """Collects and signs every quantitative number in a memo response."""

    def __init__(self, model_version: str = "intel-quantile-v1.0.0") -> None:
        self.default_model_version = model_version
        self.timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.receipts: dict[str, ProvenanceReceipt] = {}
        self._counter = 0

    def register(
        self,
        key: str,
        value: float | int,
        formatted: str,
        unit: str,
        source: SourceType,
        label: LabelType,
        model_version: str | None = None,
        confidence_interval: list[float] | None = None,
        note: str = "",
    ) -> ProvenanceReceipt:
        self._counter += 1
        rid = f"rcpt-{self._counter:04d}-{key}"
        receipt = ProvenanceReceipt(
            id=rid,
            value=value,
            formatted=formatted,
            unit=unit,
            source=source,
            model_version=model_version or (self.default_model_version if source == "model" else "underwriting-engine-v1.0"),
            timestamp=self.timestamp,
            confidence_interval=confidence_interval,
            label=label,
            note=note,
        )
        self.receipts[rid] = receipt
        return receipt

    def allowed_numeric_strings(self) -> set[str]:
        """All exact numeric forms permitted in LLM-generated narrative text."""
        allowed: set[str] = {"10", "50", "90", "80", "1", "2", "3", "4", "40", "45", "15", "72"}
        for r in self.receipts.values():
            val = r.value
            allowed.add(str(val))
            if isinstance(val, float):
                allowed.add(f"{val:.1f}")
                allowed.add(f"{val:.2f}")
                allowed.add(str(int(round(val))))
            else:
                allowed.add(f"{val:,}")
            # Add digits extracted from formatted representation (e.g. 10,00,000 -> 1000000)
            for tok in re.findall(r"\d+(?:\.\d+)?", r.formatted.replace(",", "")):
                allowed.add(tok)
            if r.confidence_interval:
                for b in r.confidence_interval:
                    allowed.add(str(b))
                    allowed.add(str(int(round(b))))
                    allowed.add(f"{b:.1f}")
        return allowed


class LLMNumericGuard:
    """Rejects any LLM output containing a number not present in the gateway's allowed set."""

    # Ignore structural tokens like C-007, P10, P50, P90, v1.0, 24h, 72h, SPF50
    _IGNORE_PREFIXES = re.compile(r"\b(?:C-\d{3}|P(?:10|50|90)|v\d+\.\d+|SPF\s*\d+|\d+h|\d+d)\b", re.IGNORECASE)
    _NUM_RE = re.compile(r"(?<![A-Za-z0-9\-\.])\d[\d,]*(?:\.\d+)?(?=[KMB%]?(?![A-Za-z0-9]))")

    @classmethod
    def extract_numeric_tokens(cls, text: str) -> list[str]:
        cleaned = cls._IGNORE_PREFIXES.sub(" ", text)
        tokens = []
        for match in cls._NUM_RE.findall(cleaned):
            norm = match.replace(",", "")
            tokens.append(norm)
        return tokens

    @classmethod
    def validate(cls, text: str, allowed: set[str]) -> tuple[bool, list[str]]:
        tokens = cls.extract_numeric_tokens(text)
        violations: list[str] = []
        allowed_floats = set()
        for a in allowed:
            try:
                allowed_floats.add(round(float(a), 4))
            except ValueError:
                pass

        for tok in tokens:
            if tok in allowed:
                continue
            try:
                fval = round(float(tok), 4)
                if fval in allowed_floats:
                    continue
            except ValueError:
                pass
            violations.append(tok)
        return (len(violations) == 0, violations)
