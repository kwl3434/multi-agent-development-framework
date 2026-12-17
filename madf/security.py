"""Secrets, child process environment, argument checks and approvals."""
from __future__ import annotations

import os
import re

SECRET_NAME = re.compile(r"(API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|_PAT$|^PAT$|DATABASE_URL|_DSN$)", re.I)
SECRET_VALUE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    r"|\bsk-[A-Za-z0-9_-]{20,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}"
    r"|\bAIza[0-9A-Za-z_-]{30,}|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bglpat-[A-Za-z0-9_-]{20,}|\bnpm_[A-Za-z0-9]{30,}"
    r"|\b(?:sk|rk)_live_[A-Za-z0-9]{16,}"
    r"|\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", re.S)
FORBIDDEN_ARG = re.compile(r"dangerous|bypass|danger-full-access|skip-permissions|--trust\b|--yolo", re.I)
SHELL_META = re.compile(r'[&|<>^%!"\r\n]')
MASK = "[REDACTED]"


class SecurityError(Exception):
    pass


def _env_secrets():
    return [v for k, v in os.environ.items() if SECRET_NAME.search(k) and len(v) >= 12 and not v.isdigit()]


def has_secret(text):
    return bool(SECRET_VALUE.search(text)) or any(v in text for v in _env_secrets())


def redact(text):
    if not text:
        return text
    for value in sorted(_env_secrets(), key=len, reverse=True):
        text = text.replace(value, MASK)
    return SECRET_VALUE.sub(MASK, text)


def child_env(own=(), extra=None):
    """Copy the environment without secrets. `own` lists prefixes that belong to the agent being started."""
    own = tuple(own)
    env = {k: v for k, v in os.environ.items() if not SECRET_NAME.search(k) or (own and k.upper().startswith(own))}
    env.update(extra or {})
    return env


def check_argv(argv):
    """Reject permission bypass flags and arguments that cmd.exe would reinterpret."""
    for arg in argv[1:]:
        if arg.startswith("-") and FORBIDDEN_ARG.search(arg) or arg in ("bypassPermissions", "danger-full-access"):
            raise SecurityError("forbidden argument: " + arg)
    if os.name == "nt" and argv[0].lower().endswith((".cmd", ".bat")):
        for arg in argv[1:]:
            if SHELL_META.search(arg):
                raise SecurityError("unsafe argument for a batch file: " + arg[:60])


def required_approvals(tasks):
    need = set()
    if any(t.access == "write" for t in tasks):
        need.add("write")
    if any(t.verify for t in tasks):
        need.add("run")
    return need


def check_policy(tasks, policy):
    """Limits set in the user's own config file. A plan can never loosen them."""
    if policy.get("max_access") == "read" and any(t.access == "write" for t in tasks):
        raise SecurityError("policy.max_access is read")
    allowed = policy.get("allow_verify")
    if allowed is not None:
        for t in tasks:
            for cmd in t.verify:
                if not any(cmd[:len(prefix)] == prefix for prefix in allowed):
                    raise SecurityError("policy.allow_verify does not include: " + " ".join(cmd))
