from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""
    risk: str = "low"
    recommendation: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "risk": self.risk,
            "recommendation": self.recommendation,
        }


DANGEROUS_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\bformat\s+[a-z]:",
    r"\bdel\s+/[fsq]\b",
    r"\brmdir\s+/s\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\breg\s+delete\b",
    r"\bdiskpart\b",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r"\bchmod\s+777\b",
    r"\bpowershell\b.*\b-enc\b",
    r"\bcurl\b.*\|\s*(bash|sh|powershell)",
    r"\bwget\b.*\|\s*(bash|sh|powershell)",
]

SENSITIVE_PATH_HINTS = [
    "windows/system32",
    "program files",
    "/etc/",
    "/bin/",
    "/usr/bin/",
    "/system/",
]


def evaluate_command(command: str) -> GuardrailResult:
    text = str(command or "").strip()
    lowered = text.lower().replace("\\", "/")
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, lowered):
            return GuardrailResult(
                False,
                reason=f"Blocked risky command pattern: {pattern}",
                risk="critical",
                recommendation="Use a safer, explicit tool action or ask for a dry-run first.",
            )
    if any(hint in lowered for hint in SENSITIVE_PATH_HINTS) and any(word in lowered for word in ("delete", "remove", "write", "overwrite", "move")):
        return GuardrailResult(
            False,
            reason="Blocked file operation targeting a sensitive system path.",
            risk="high",
            recommendation="Operate inside your project or user workspace instead.",
        )
    return GuardrailResult(True, reason="Command passed local guardrails.", risk="low")


def evaluate_path(path: str, write: bool = False) -> GuardrailResult:
    raw = str(path or "").strip()
    if not raw:
        return GuardrailResult(False, reason="Missing path.", risk="low")
    try:
        p = Path(raw).expanduser()
    except Exception as exc:
        return GuardrailResult(False, reason=f"Invalid path: {exc}", risk="low")
    normalized = str(p).lower().replace("\\", "/")
    if write and any(hint in normalized for hint in SENSITIVE_PATH_HINTS):
        return GuardrailResult(False, reason="Writes to sensitive system paths are blocked.", risk="high")
    home = str(Path.home()).lower().replace("\\", "/")
    cwd = str(Path.cwd()).lower().replace("\\", "/")
    if write and not (normalized.startswith(home) or normalized.startswith(cwd)):
        return GuardrailResult(False, reason="Writes are limited to your home folder or current project folder.", risk="medium")
    return GuardrailResult(True, reason="Path passed local guardrails.", risk="low")


def guardrail_summary() -> dict[str, Any]:
    return {
        "enabled": True,
        "blocked_patterns": len(DANGEROUS_PATTERNS),
        "sensitive_path_hints": SENSITIVE_PATH_HINTS,
        "policy": "Local guardrails block destructive shell/file commands and sensitive write paths.",
    }
