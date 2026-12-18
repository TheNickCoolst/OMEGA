"""Epistemic status, claims, evidence checks and reproducibility hashes."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
import math
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Status(str, Enum):
    UNVERIFIED = "UNVERIFIED"
    HYPOTHESIS = "HYPOTHESIS"
    CONJECTURE = "CONJECTURE"
    NUMERICALLY_SUPPORTED = "NUMERICALLY_SUPPORTED"
    FORMALLY_VERIFIED = "FORMALLY_VERIFIED"
    EMPIRICALLY_SUPPORTED = "EMPIRICALLY_SUPPORTED"
    REFUTED = "REFUTED"


STATUS_VALUES = [s.value for s in Status]

# Evidence kinds used by the verification engine.
EVIDENCE_KINDS = (
    "formal",
    "z3",
    "symbolic",
    "exact",
    "interval",
    "numeric",
    "critic",
    "literature",
    "property",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)


def stable_for_hash(obj: Any) -> Any:
    """Canonicalize floats to 6 significant digits for cross-platform hashes.

    Numeric evidence can differ in the last bits across CPUs, BLAS kernels or
    library patch versions. Rounding to 6 significant digits keeps hashes
    reproducible across runners while still changing when a result changes
    meaningfully.
    """
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return repr(obj)
        # Numerical zeros (e.g. a computed eigenvalue of 1e-16) must not
        # change the hash across CPUs or BLAS kernels.
        if abs(obj) < 1e-13:
            return 0.0
        rounded = float(f"{obj:.6g}")
        return 0.0 if rounded == 0 else rounded
    if isinstance(obj, dict):
        return {str(k): stable_for_hash(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [stable_for_hash(v) for v in obj]
    return obj


def sha256_of(obj: Any) -> str:
    return hashlib.sha256(canonical_json(stable_for_hash(obj)).encode("utf-8")).hexdigest()


@dataclass
class Check:
    """One verification check attached to a claim."""

    name: str
    kind: str
    passed: bool
    detail: str = ""
    data: dict = field(default_factory=dict)
    refutes: bool = False
    essential: bool = True

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "kind": self.kind,
            "passed": bool(self.passed),
            "detail": self.detail,
            "data": self.data,
            "refutes": bool(self.refutes),
            "essential": bool(self.essential),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Check":
        return cls(
            name=d["name"],
            kind=d.get("kind", "symbolic"),
            passed=bool(d.get("passed", False)),
            detail=d.get("detail", ""),
            data=d.get("data", {}),
            refutes=bool(d.get("refutes", False)),
            essential=bool(d.get("essential", True)),
        )


@dataclass
class Claim:
    """A scientific or mathematical statement with evidence and status."""

    id: str
    title: str
    statement: str
    status: str = Status.UNVERIFIED.value
    assumptions: list[str] = field(default_factory=list)
    scope: str = ""
    evidence: list[dict] = field(default_factory=list)
    task_id: str = ""
    hypothesis_id: str = ""
    cycle: int = 0
    updated_at: str = ""
    reproducibility_hash: str = ""
    notes: str = ""

    def compute_hash(self) -> str:
        payload = {
            "id": self.id,
            "title": self.title,
            "statement": self.statement,
            "assumptions": self.assumptions,
            "scope": self.scope,
            "status": self.status,
            "evidence": self.evidence,
        }
        return sha256_of(payload)

    def finalize(self, status: str | None = None) -> "Claim":
        if status is not None:
            self.status = status
        self.updated_at = utc_now()
        self.reproducibility_hash = self.compute_hash()
        return self

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "statement": self.statement,
            "status": self.status,
            "assumptions": list(self.assumptions),
            "scope": self.scope,
            "evidence": list(self.evidence),
            "task_id": self.task_id,
            "hypothesis_id": self.hypothesis_id,
            "cycle": self.cycle,
            "updated_at": self.updated_at,
            "reproducibility_hash": self.reproducibility_hash,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Claim":
        return cls(
            id=d["id"],
            title=d.get("title", ""),
            statement=d.get("statement", ""),
            status=d.get("status", Status.UNVERIFIED.value),
            assumptions=list(d.get("assumptions", [])),
            scope=d.get("scope", ""),
            evidence=list(d.get("evidence", [])),
            task_id=d.get("task_id", ""),
            hypothesis_id=d.get("hypothesis_id", ""),
            cycle=int(d.get("cycle", 0)),
            updated_at=d.get("updated_at", ""),
            reproducibility_hash=d.get("reproducibility_hash", ""),
            notes=d.get("notes", ""),
        )
