#!/usr/bin/env python3
"""
kkMemo Sensitive Data Scrubber & Secret Scanner (Production-Hardened, Zero-Dependency)
Honors the architectural security boundary: "私仓不等于端到端加密，不上传凭据"
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple


def _ensure_utf8_stdio() -> None:
    """Ensure UTF-8 stdout/stderr and child-process defaults on Windows (cp1252/cp936 safe)."""
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        enc = getattr(stream, "encoding", None) or ""
        if enc.lower().replace("-", "") != "utf8" and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


_ensure_utf8_stdio()

UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
SHELL_VAR_PLACEHOLDER_RE = re.compile(
    r"^\$(?:[A-Z_][A-Z0-9_]*(?:/[^\s\"']*)?|[a-z_][a-z0-9_]*(?:/[^\s\"']+|\.[A-Za-z_][A-Za-z0-9_]*\(\)))$"
)

SAFE_PLACEHOLDERS = {
    "your_api_key",
    "your-api-key",
    "your_secret_key",
    "your-secret-key",
    "your_token_here",
    "your-token-here",
    "your_password",
    "your-password",
    "your_password_here",
    "your-password-here",
    "changeme",
    "placeholder",
    "example",
    "example_token",
    "example-token",
    "none",
    "null",
    "undefined",
    "true",
    "false",
    "redacted",
}

SAFE_PREFIXES = (
    "[redacted:",
    "redacted",
    "your_",
    "your-",
    "<your",
    "example",
    "placeholder",
    "changeme",
    "replace_me",
    "replace-me",
    "dummy",
    "sample_",
    "sample-",
)


def is_safe_placeholder(val: str) -> bool:
    """Return True if `val` is clearly a non-secret placeholder, shell var ref, or already redacted."""
    s = (val or "").strip().strip("\"'")
    if not s:
        return True
    lower = s.lower()
    if s.startswith(("[REDACTED:", "$(", "${")) or lower.startswith("$env:") or SHELL_VAR_PLACEHOLDER_RE.fullmatch(s):
        return True
    if s.startswith("<") and s.endswith(">"):
        return True
    if lower in SAFE_PLACEHOLDERS:
        return True
    if any(lower.startswith(p) for p in SAFE_PREFIXES):
        return True
    if set(s) <= {"x", "X", "*", "."}:
        return True
    return False


def _is_likely_sk_key(token: str) -> bool:
    """
    Distinguish real OpenAI/OpenRouter/LLM `sk-...` API keys from git branch/feature slugs
    such as `sk-feature-audio-transcription-v2`.
    """
    if not token.startswith("sk-"):
        return False
    rest = token[3:]
    has_explicit_prefix = False
    for sub in ("proj-", "svcacct-", "ant-", "live-", "test-", "or-v1-"):
        if rest.startswith(sub):
            rest = rest[len(sub) :]
            has_explicit_prefix = True
            break

    if is_safe_placeholder(rest):
        return False
    if not any(c.isupper() or c.isdigit() for c in rest):
        return False

    if has_explicit_prefix:
        return True

    # For bare `sk-` without explicit prefix, reject pure lowercase kebab-case slugs
    if not any(c.isupper() for c in rest) and "-" in rest:
        segments = [seg for seg in rest.split("-") if seg]
        if len(segments) >= 2 and all(
            re.fullmatch(r"(?:[a-z]{1,18}[0-9]{0,2}|v[0-9]+|[0-9]{1,4})", seg)
            for seg in segments
        ):
            return False

    return True


def _redact_simple_regex(
    text: str,
    pattern: re.Pattern[str],
    replacement: str,
    validator: Optional[Callable[[re.Match[str]], bool]] = None,
) -> Tuple[str, int]:
    count = 0

    def _cb(m: re.Match[str]) -> str:
        nonlocal count
        if validator is not None and not validator(m):
            return m.group(0)
        count += 1
        return m.expand(replacement)

    updated = pattern.sub(_cb, text)
    return updated, count


PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]+?-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
)
AGE_SECRET_KEY_RE = re.compile(r"\bAGE-SECRET-KEY-1[A-Z0-9]{50,}\b")
BCRYPT_HASH_RE = re.compile(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}")
ARGON2_HASH_RE = re.compile(r"\$argon2(?:id|i|d)\$[^\s\"'`]{20,}")
ANTHROPIC_RE = re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")
OPENAI_RE = re.compile(r"\bsk-(?:proj-|svcacct-|live-|test-|or-v1-)?[A-Za-z0-9_-]{20,}\b")
NOTION_RE = re.compile(r"\b(?:ntn_[A-Za-z0-9]{24,}|secret_[A-Za-z0-9]{32,})\b")
AI_PROVIDER_RE = re.compile(
    r"\b(?:gsk_[A-Za-z0-9]{20,}|xai-[A-Za-z0-9]{20,}|pplx-[A-Za-z0-9]{20,}|tvly-[A-Za-z0-9_-]{16,}|r8_[A-Za-z0-9]{20,}|re_[A-Za-z0-9_]{20,})\b"
)
SENDGRID_RE = re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b")
GITHUB_RE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")
GITLAB_RE = re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")
AWS_RE = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
ALIYUN_RE = re.compile(r"\bLTAI[A-Za-z0-9]{12,24}\b")
STRIPE_RE = re.compile(r"\b(?:sk_live|rk_live|whsec)_[A-Za-z0-9]{16,}\b")
SLACK_RE = re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")
GOOGLE_API_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")
GOOGLE_OAUTH_RE = re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}\b")
HF_RE = re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")
PKG_RE = re.compile(r"\b(?:npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_-]{20,})\b")
TG_RE = re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b")
DISCORD_BOT_RE = re.compile(r"\b[MN][A-Za-z0-9]{23,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}\b")
WEBHOOK_URL_RE = re.compile(
    r"https://(?:discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]{20,}|"
    r"open\.(?:feishu|larksuite)\.cn/open-apis/bot/v2/hook/[0-9a-fA-F-]{16,}|"
    r"qyapi\.weixin\.qq\.com/cgi-bin/webhook/send\?key=[0-9a-fA-F-]{16,})"
)
JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")

URL_CRED_RE = re.compile(
    r"(?i)((?:https?|postgres(?:ql)?|mysql|mariadb|mongodb|redis|amqp|ldap|s?ftp)(?:\+[a-z0-9_]+)?s?://[^/\s:@]*:)([^/\s@]+)(@)"
)
BEARER_RE = re.compile(r"(?i)(Bearer\s+)(?!\[REDACTED)([A-Za-z0-9._~+/=-]{16,})")
BASIC_AUTH_RE = re.compile(
    r"(?i)((?:Proxy-)?Authorization\s*:\s*Basic\s+)(?!\[REDACTED)([^\s\"'<>]{6,})"
)
COOKIE_HEADER_RE = re.compile(
    r"(?im)(\b(?:Set-)?Cookie\s*:\s*)(?!\[REDACTED)([^\r\n]+)"
)
ENV_SECRET_RE = re.compile(
    r"(?i)((?:\b[A-Z0-9_]*_)?(?:PASSWORD|PASSWD|PWD|DB_PASS|REDIS_PASS|MYSQL_PASS|PG_PASS|"
    r"SECRET(?:_ACCESS)?_KEY|MASTER_KEY|ENCRYPTION[_-]?KEY|PRIVATE[_-]?KEY|API[_-]?KEY|"
    r"CLIENT_SECRET|SIGNING_SECRET|WEBHOOK_SECRET|JWT_SECRET|SESSION_SECRET|API_SECRET|"
    r"AUTH[_-]?SECRET|NEXTAUTH[_-]?SECRET|APP[_-]?SECRET|COOKIE[_-]?SECRET|CSRF[_-]?SECRET|"
    r"ACCESS[_-]?TOKEN|AUTH[_-]?TOKEN|REFRESH[_-]?TOKEN|BOT[_-]?TOKEN|GITHUB[_-]?TOKEN|"
    r"API[_-]?TOKEN|APP[_-]?TOKEN|NOTION[_-]?TOKEN|CLOUDFLARE[_-]?TOKEN|DISCORD[_-]?TOKEN|"
    r"VERCEL[_-]?TOKEN|NPM[_-]?TOKEN|HF[_-]?TOKEN|FLY[_-]?TOKEN|SUPABASE[_-]?KEY))"
    r"([\"']?\s*[:=]\s*)"
    r"(?:([\"'])([^\"'\r\n]{6,})\3|([^\s\"',;}\]]{6,}))"
)
CN_MNEMONIC_RE = re.compile(
    r"(助记词[ \t]*(?:(?:是|为)[ \t]*[:：]?|[:：=])[ \t]*[\"']?)([^,，。；;\"'`\r\n（）()]{8,})"
)
CN_CRED_RE = re.compile(
    r"((?:密码|口令|密钥|秘钥|私钥|助记词)[ \t]*(?:(?:是|为)[ \t]*[:：]?|[:：=])[ \t]*[\"']?)([^\s,，。；;\"'`、（）]{4,})"
)


def redact_text(text: str) -> Tuple[str, List[Dict[str, object]]]:
    """
    Scrub sensitive credentials from `text`.
    Returns (redacted_text, findings) where each finding has rule and count.
    """
    if not text:
        return text, []

    findings: List[Dict[str, object]] = []
    redacted = text

    def _record(rule: str, cnt: int) -> None:
        if cnt > 0:
            findings.append({"rule": rule, "count": cnt})

    # 1. Fixed / regex-validated token patterns
    simple_rules: List[Tuple[str, re.Pattern[str], str, Optional[Callable[[re.Match[str]], bool]]]] = [
        ("PRIVATE_KEY_BLOCK", PRIVATE_KEY_RE, "[REDACTED:PRIVATE_KEY_BLOCK]", None),
        ("AGE_SECRET_KEY", AGE_SECRET_KEY_RE, "[REDACTED:AGE_SECRET_KEY]", None),
        ("PASSWORD_HASH", BCRYPT_HASH_RE, "[REDACTED:PASSWORD_HASH]", None),
        ("PASSWORD_HASH", ARGON2_HASH_RE, "[REDACTED:PASSWORD_HASH]", None),
        ("ANTHROPIC_API_KEY", ANTHROPIC_RE, "[REDACTED:ANTHROPIC_API_KEY]", lambda m: not is_safe_placeholder(m.group(0))),
        ("OPENAI_API_KEY", OPENAI_RE, "[REDACTED:OPENAI_API_KEY]", lambda m: _is_likely_sk_key(m.group(0))),
        ("NOTION_TOKEN", NOTION_RE, "[REDACTED:NOTION_TOKEN]", lambda m: not is_safe_placeholder(m.group(0))),
        ("AI_PROVIDER_KEY", AI_PROVIDER_RE, "[REDACTED:AI_PROVIDER_KEY]", lambda m: not is_safe_placeholder(m.group(0))),
        ("SENDGRID_API_KEY", SENDGRID_RE, "[REDACTED:SENDGRID_API_KEY]", None),
        ("GITHUB_TOKEN", GITHUB_RE, "[REDACTED:GITHUB_TOKEN]", None),
        ("GITLAB_TOKEN", GITLAB_RE, "[REDACTED:GITLAB_TOKEN]", None),
        ("AWS_ACCESS_KEY", AWS_RE, "[REDACTED:AWS_ACCESS_KEY]", None),
        ("ALIYUN_ACCESS_KEY", ALIYUN_RE, "[REDACTED:ALIYUN_ACCESS_KEY]", None),
        ("STRIPE_KEY", STRIPE_RE, "[REDACTED:STRIPE_KEY]", None),
        ("SLACK_TOKEN", SLACK_RE, "[REDACTED:SLACK_TOKEN]", None),
        ("GOOGLE_API_KEY", GOOGLE_API_RE, "[REDACTED:GOOGLE_API_KEY]", None),
        ("GOOGLE_OAUTH_TOKEN", GOOGLE_OAUTH_RE, "[REDACTED:GOOGLE_OAUTH_TOKEN]", None),
        ("HUGGINGFACE_TOKEN", HF_RE, "[REDACTED:HUGGINGFACE_TOKEN]", None),
        ("NPM_OR_PYPI_TOKEN", PKG_RE, "[REDACTED:PACKAGE_TOKEN]", None),
        ("TELEGRAM_BOT_TOKEN", TG_RE, "[REDACTED:TELEGRAM_BOT_TOKEN]", None),
        ("DISCORD_BOT_TOKEN", DISCORD_BOT_RE, "[REDACTED:DISCORD_BOT_TOKEN]", None),
        ("BOT_WEBHOOK_URL", WEBHOOK_URL_RE, "[REDACTED:BOT_WEBHOOK_URL]", None),
        ("JWT_TOKEN", JWT_RE, "[REDACTED:JWT_TOKEN]", None),
    ]
    for rule_name, pat, repl, validator in simple_rules:
        redacted, cnt = _redact_simple_regex(redacted, pat, repl, validator)
        _record(rule_name, cnt)

    # 2. URL credentials (skip placeholders and already redacted values)
    redacted, url_cnt = _redact_simple_regex(
        redacted,
        URL_CRED_RE,
        r"\1[REDACTED:URL_PASSWORD]\3",
        lambda m: not is_safe_placeholder(m.group(2)),
    )
    _record("URL_CREDENTIALS", url_cnt)

    # 3. Bearer tokens (do NOT redact standard UUIDs or placeholders)
    def _should_redact_bearer(m: re.Match[str]) -> bool:
        val = m.group(2)
        if UUID_RE.fullmatch(val) or is_safe_placeholder(val):
            return False
        return True

    redacted, bearer_cnt = _redact_simple_regex(
        redacted,
        BEARER_RE,
        r"\1[REDACTED:BEARER_TOKEN]",
        _should_redact_bearer,
    )
    _record("BEARER_TOKEN", bearer_cnt)

    # 4. Authorization: Basic <base64>
    redacted, basic_cnt = _redact_simple_regex(
        redacted,
        BASIC_AUTH_RE,
        r"\1[REDACTED:BASIC_AUTH]",
        lambda m: not is_safe_placeholder(m.group(2)) and not UUID_RE.fullmatch(m.group(2)),
    )
    _record("BASIC_AUTH", basic_cnt)

    # 5. Cookie / Set-Cookie HTTP headers
    cookie_cnt = 0

    def _replace_cookie(m: re.Match[str]) -> str:
        nonlocal cookie_cnt
        prefix = m.group(1)
        raw_val = m.group(2)
        stripped = raw_val.strip()
        if is_safe_placeholder(stripped):
            return m.group(0)
        if "=" not in stripped and (len(stripped) < 12 or " " in stripped):
            return m.group(0)
        tail = ""
        if stripped.endswith("`") and stripped.count("`") == 1:
            tail = "`"
        cookie_cnt += 1
        return f"{prefix}[REDACTED:COOKIE_HEADER]{tail}"

    redacted = COOKIE_HEADER_RE.sub(_replace_cookie, redacted)
    _record("COOKIE_HEADER", cookie_cnt)

    # 6. Prefixed .env / config secret assignments
    env_cnt = 0

    def _replace_env_secret(m: re.Match[str]) -> str:
        nonlocal env_cnt
        key_name = m.group(1)
        sep = m.group(2)
        quote = m.group(3) or ""
        val = m.group(4) if m.group(4) is not None else (m.group(5) or "")
        if is_safe_placeholder(val):
            return m.group(0)
        if key_name.upper() == "PWD" and val.startswith(("/", "~/")):
            return m.group(0)
        env_cnt += 1
        return f"{key_name}{sep}{quote}[REDACTED:GENERIC_SECRET]{quote}"

    redacted = ENV_SECRET_RE.sub(_replace_env_secret, redacted)
    _record("GENERIC_SECRET_ASSIGNMENT", env_cnt)

    # 7. Chinese natural-language credential expressions
    cn_cnt = 0
    cn_safe = {"待填入", "未设置", "保密", "未知", "示例密码"}

    def _replace_mnemonic(m: re.Match[str]) -> str:
        nonlocal cn_cnt
        prefix = m.group(1)
        val = m.group(2).strip()
        if is_safe_placeholder(val) or val in cn_safe or "、" in val:
            return m.group(0)
        cn_cnt += 1
        return f"{prefix}[REDACTED:CN_CREDENTIAL]"

    redacted = CN_MNEMONIC_RE.sub(_replace_mnemonic, redacted)

    def _replace_cn(m: re.Match[str]) -> str:
        nonlocal cn_cnt
        prefix = m.group(1)
        val = m.group(2)
        if is_safe_placeholder(val) or val in cn_safe or "、" in val:
            return m.group(0)
        if re.search(r"[\u4e00-\u9fff]", val) and (
            not re.search(r"[A-Za-z0-9]", val)
            or val.startswith(("什么", "在哪", "怎么", "如何", "没有", "为空", "已禁", "不入", "自托管"))
        ):
            return m.group(0)
        cn_cnt += 1
        return f"{prefix}[REDACTED:CN_CREDENTIAL]"

    redacted = CN_CRED_RE.sub(_replace_cn, redacted)
    _record("CN_CREDENTIAL", cn_cnt)

    return redacted, findings


def scan_file(filepath: Path, in_place: bool = False) -> List[Dict[str, object]]:
    """Scan a single regular text file (never following symlinks) and optionally redact in-place."""
    if filepath.is_symlink():
        return []
    try:
        raw_bytes = filepath.read_bytes()
    except OSError:
        return []
    if b"\x00" in raw_bytes[:4096]:
        return []
    original = raw_bytes.decode("utf-8", errors="replace")

    redacted, findings = redact_text(original)
    if findings and in_place and redacted != original:
        filepath.write_text(redacted, encoding="utf-8")
    return findings


def scan_path(
    target: Path,
    in_place: bool = False,
    extensions: Optional[Tuple[str, ...]] = (
        ".md", ".json", ".jsonl", ".yaml", ".yml", ".txt", ".toml", ".ini", ".conf", ".cfg", ".env"
    ),
) -> Dict[str, List[Dict[str, object]]]:
    """Scan a file or directory recursively for secrets without following symlinks."""
    report: Dict[str, List[Dict[str, object]]] = {}
    if target.is_symlink():
        return report
    if target.is_file():
        findings = scan_file(target, in_place=in_place)
        if findings:
            report[str(target)] = findings
        return report

    skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv"}
    skip_files = {".kkmemo.lock", ".kkai.lock", ".DS_Store"}
    extra_exact_names = {".cursorrules"}

    for root, dirs, files in os.walk(target, followlinks=False):
        dirs[:] = [
            d for d in dirs
            if d not in skip_dirs and not (Path(root) / d).is_symlink()
        ]
        for fname in files:
            if fname in skip_files or fname.startswith((".kkmemo_fts.db", ".kkai_fts.db")):
                continue
            if extensions and not (
                fname.endswith(extensions)
                or fname in extra_exact_names
                or fname.startswith(".env.")
            ):
                continue
            fpath = Path(root) / fname
            if fpath.is_symlink():
                continue
            findings = scan_file(fpath, in_place=in_place)
            if findings:
                report[str(fpath)] = findings
    return report


def main(argv: Optional[List[str]] = None) -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="kkMemo sensitive data scrubber and secret scanner."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="File or directory to scan (default: current directory)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check mode: exit with code 1 if any unredacted secrets are found.",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Redact secrets in-place in matching files.",
    )
    args = parser.parse_args(argv)

    raw_target = Path(args.path)
    if raw_target.is_symlink():
        print(f"[redact] Skipped symlink target: {raw_target}", file=sys.stderr)
        return 0
    target = raw_target.expanduser().resolve()
    if not target.exists():
        print(f"[redact] Error: path not found: {target}", file=sys.stderr)
        return 2

    report = scan_path(target, in_place=args.in_place)
    if not report:
        print(f"[redact] Clean! No unredacted secrets detected in {target}")
        return 0

    total_hits = sum(
        int(item["count"]) for items in report.values() for item in items
    )
    action_label = "Redacted" if args.in_place else "Detected"
    print(f"[redact] {action_label} {total_hits} secret pattern(s) across {len(report)} file(s):")
    for fpath, items in report.items():
        summary = ", ".join(f"{i['rule']}({i['count']})" for i in items)
        print(f"  - {fpath}: {summary}")

    if args.check and not args.in_place:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
