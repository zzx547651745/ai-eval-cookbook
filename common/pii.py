"""Unified PII detection, scrubbing, and post-scrub verification utilities.

Designed for Ch 05 (dataset export), Ch 20 (OTel trace export audit),
Ch 21 (production badcase flywheel), and Capstone closed-loop governance.

Rule of thumb enforced by this module:
- Never set ``pii_scrubbed = True`` unless a full recursive scan across all
  fields (inputs, outputs, tool arguments, nested metadata) succeeded with
  zero residual findings and review gates are satisfied.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any

PII_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "secret_token",
        re.compile(r"(?<![A-Za-z0-9_-])(?:sk-[A-Za-z0-9_-]{12,}|Bearer\s+[A-Za-z0-9._-]{12,})(?![A-Za-z0-9._-])"),
        "[REDACTED_SECRET]",
    ),
    (
        "email",
        re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9.-])"),
        "[REDACTED_EMAIL]",
    ),
    (
        "national_id",
        re.compile(
            r"(?<![0-9A-Za-z])[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?![0-9A-Za-z])"
        ),
        "[REDACTED_ID]",
    ),
    (
        "bank_card",
        re.compile(r"(?<!\d)(?:\d{4}[-\s]?){3}\d{4,7}(?!\d)"),
        "[REDACTED_CARD]",
    ),
    (
        "phone",
        re.compile(r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}(?!\d)"),
        "[REDACTED_PHONE]",
    ),
]


def _numeric_as_text(value: Any) -> str | None:
    """Convert non-boolean integer/integral-float values to digits for PII scanning."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return str(int(value))
    return None


def scan_text_pii(text: str) -> list[dict[str, str]]:
    """Detect PII matches in a single string without mutating it."""
    findings: list[dict[str, str]] = []
    for pii_type, pattern, _ in PII_PATTERNS:
        for match in pattern.finditer(text):
            raw = match.group(0)
            preview = f"{raw[:2]}***{raw[-2:]}" if len(raw) > 4 else "***"
            findings.append({"type": pii_type, "preview": preview})
    return findings


def scrub_text_pii(text: str) -> tuple[str, list[str], int]:
    """Scrub all configured PII classes from text and return (scrubbed, types_found, count)."""
    scrubbed = text
    types_found: list[str] = []
    total_count = 0
    for pii_type, pattern, replacement in PII_PATTERNS:
        scrubbed, n = pattern.subn(replacement, scrubbed)
        if n > 0:
            types_found.append(pii_type)
            total_count += n
    return scrubbed, types_found, total_count


def sanitize_identifier(
    identifier: Any,
    *,
    prefix: str = "ID-REDACTED",
    salt: str = "ai-eval-cookbook-id-v1",
) -> tuple[str, bool, list[str]]:
    """Stably pseudonymize an identifier if it contains PII so distinct inputs do not collide.

    Returns ``(safe_identifier, was_redacted, detected_types)``.
    """
    raw = "" if identifier is None else str(identifier)
    if not raw:
        return "", False, []
    findings = scan_text_pii(raw)
    if not findings:
        return raw, False, []
    digest = hashlib.sha256(f"{salt}|{raw}".encode("utf-8")).hexdigest()[:12].upper()
    types = sorted({f["type"] for f in findings})
    return f"{prefix}-{digest}", True, types


def audit_pii(obj: Any, path: str = "$") -> list[dict[str, str]]:
    """Recursively scan any nested dict/list/string/numeric structure for residual PII."""
    findings: list[dict[str, str]] = []
    if isinstance(obj, str):
        for item in scan_text_pii(obj):
            findings.append({"path": path, **item})
    elif isinstance(obj, dict):
        for key, value in obj.items():
            key_text = key if isinstance(key, str) else _numeric_as_text(key)
            if key_text is not None:
                for item in scan_text_pii(key_text):
                    findings.append({"path": f"{path}.<key>", **item})
            findings.extend(audit_pii(value, f"{path}.{key}"))
    elif isinstance(obj, (list, tuple)):
        for idx, value in enumerate(obj):
            findings.extend(audit_pii(value, f"{path}[{idx}]"))
    else:
        num_text = _numeric_as_text(obj)
        if num_text is not None:
            for item in scan_text_pii(num_text):
                findings.append({"path": path, **item})
    return findings


def _scrub_recursive(obj: Any, detected_types: set[str], counts: list[int]) -> Any:
    if isinstance(obj, str):
        scrubbed, found, n = scrub_text_pii(obj)
        detected_types.update(found)
        counts[0] += n
        return scrubbed
    if isinstance(obj, dict):
        out: dict[Any, Any] = {}
        for k, v in obj.items():
            new_k = k
            if isinstance(k, str):
                sk, found_k, nk = scrub_text_pii(k)
                if nk > 0:
                    detected_types.update(found_k)
                    counts[0] += nk
                    digest = hashlib.sha256(k.encode("utf-8")).hexdigest()[:8]
                    new_k = f"{sk}_{digest}"
            elif _numeric_as_text(k) is not None:
                sk, found_k, nk = scrub_text_pii(_numeric_as_text(k) or "")
                if nk > 0:
                    detected_types.update(found_k)
                    counts[0] += nk
                    digest = hashlib.sha256(str(k).encode("utf-8")).hexdigest()[:8]
                    new_k = f"{sk}_{digest}"
            out[new_k] = _scrub_recursive(v, detected_types, counts)
        return out
    if isinstance(obj, list):
        return [_scrub_recursive(v, detected_types, counts) for v in obj]
    if isinstance(obj, tuple):
        return tuple(_scrub_recursive(v, detected_types, counts) for v in obj)
    num_text = _numeric_as_text(obj)
    if num_text is not None:
        scrubbed, found, n = scrub_text_pii(num_text)
        if n > 0:
            detected_types.update(found)
            counts[0] += n
            return scrubbed
    return obj


def scrub_and_verify_pii(
    obj: Any,
    *,
    require_human_review: bool = False,
    human_reviewed: bool = False,
) -> tuple[Any, dict[str, Any]]:
    """Recursively scrub an arbitrary payload and verify zero PII remains across all fields.

    Returns ``(scrubbed_obj, audit_report)``.
    ``audit_report["pii_scrubbed"]`` is True ONLY when verification passes with
    zero residual findings AND review requirements are satisfied.
    """
    detected_types: set[str] = set()
    counts = [0]
    scrubbed = _scrub_recursive(obj, detected_types, counts)
    residual = audit_pii(scrubbed)

    if residual:
        status = "RESIDUAL_DETECTED"
        pii_scrubbed = False
    elif require_human_review and not human_reviewed:
        status = "PENDING_REVIEW"
        pii_scrubbed = False
    else:
        status = "VERIFIED_CLEAN"
        pii_scrubbed = True

    return scrubbed, {
        "pii_status": status,
        "pii_scrubbed": pii_scrubbed,
        "detected_types": sorted(detected_types),
        "scrubbed_count": counts[0],
        "residual_findings": residual,
    }
