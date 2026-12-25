#!/usr/bin/env python3
"""
kkMemo Unified CLI & MCP Engine (`./kkmemo`) — Role-Adaptive & Multi-Agent Memory Hub
Zero-Dependency Python 3 (Stdlib Only).

4-Folder Storage + Role-Adaptive Multi-View Lenses Layout:
  - `00-lenses/`    Derived scope/topic lenses (`<scope>.md`, <=150), `advisor.md` (<=180), `steward.md` (<=240)
  - `01-state/`     Living State: `handoff.md`, `profile.md`, `entities.md`, `automations.md`, `projects/`
  - `02-playbooks/` Task Guides, Playbooks, Rules, ADRs (`adr-NNN-<slug>.md`) & Insights (`<slug>.md`)
  - `03-episodes/`  Immutable Episodic History (`<source>/YYYY/MM/` & `expired-inbox/`)
  - `04-inbox/`     Staging & Quarantine Buffer (`list|add|drop` + `promote`, 60-day TTL)
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import datetime as dt
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import unicodedata
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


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

import redact  # noqa: E402

SCHEMA_VERSION = "1.0"
VERSION = "1.6.0"
MAX_SUMMARY_LINES = 90
MAX_KERNEL_LINES = MAX_SUMMARY_LINES
MAX_LENS_LINES = 150
MAX_FOCUSED_LINES = 160
MAX_ADVISOR_LINES = 180
MAX_STEWARD_LINES = 240
MAX_CRON_LINES = 50
MAX_HISTORY_ROWS = 100
PLAYBOOK_SOFT_LINE_WARN = 320
INBOX_REVIEW_COUNT_HINT = 3
INBOX_REVIEW_AGE_DAYS_HINT = 7

DEFAULT_TIMEZONE = "UTC"
DEFAULT_HANDOFF_TTL_DAYS = 45
DEFAULT_PROJECT_TTL_DAYS = 90
DEFAULT_INBOX_TTL_DAYS = 60
DEFAULT_HANDOFF_IMMUNITY_FLOOR = 3
DEFAULT_PROJECT_IMMUNITY_FLOOR = 2
INBOX_RESONANCE_COOLDOWN_SEC = 21600  # 6 hours
AUTO_TOPIC_THRESHOLD = 3
DEFAULT_UPSTREAM_REPO = "https://github.com/intelKANG/kkMemo.git"
DEFAULT_UPDATE_CHECK_INTERVAL_DAYS = 7
UPDATE_CHECK_FAIL_BACKOFF_SEC = 86400  # 24 hours

SCAN_ROOTS = ["01-state", "02-playbooks", "03-episodes", "04-inbox"]
RETIRED_STATUSES = ("superseded", "archived", "deprecated", "completed")
VALID_MEMORY_TYPES: Tuple[str, ...] = (
    "decision", "adr", "insight", "playbook", "sop", "rule",
    "preference", "project", "entity", "task", "goal",
)

CANONICAL_SCOPES: Tuple[str, ...] = (
    "dev",
    "ops",
    "work",
    "wealth",
    "creator",
    "learning",
    "health",
    "life",
    "general",
)

SCOPE_SYNONYMS: Dict[str, str] = {
    # dev
    "coding": "dev", "code": "dev", "software": "dev", "app": "dev", "frontend": "dev",
    "backend": "dev", "fullstack": "dev", "hardware": "dev", "iot": "dev", "embedded": "dev",
    "ai": "dev", "llm": "dev", "agent": "dev", "sdk": "dev", "cli": "dev", "api": "dev",
    "编程": "dev", "开发": "dev", "代码": "dev", "软件": "dev", "硬件": "dev",
    # ops
    "infra": "ops", "infrastructure": "ops", "server": "ops", "vps": "ops", "nas": "ops",
    "network": "ops", "homelab": "ops", "docker": "ops", "k8s": "ops", "kubernetes": "ops",
    "linux": "ops", "cloud": "ops", "devops": "ops", "security": "ops", "proxy": "ops",
    "dns": "ops", "ssh": "ops", "运维": "ops", "服务器": "ops", "网络": "ops", "容器": "ops",
    # work
    "company": "work", "business": "work", "biz": "work", "client": "work", "customer": "work",
    "hotel": "work", "job": "work", "office": "work", "career": "work", "enterprise": "work",
    "b2b": "work", "product": "work", "management": "work", "team": "work",
    "工作": "work", "业务": "work", "公司": "work", "职场": "work", "客户": "work", "酒店": "work",
    # wealth
    "finance": "wealth", "financial": "wealth", "invest": "wealth", "investment": "wealth",
    "stock": "wealth", "stocks": "wealth", "crypto": "wealth", "trading": "wealth",
    "asset": "wealth", "assets": "wealth", "tax": "wealth", "insurance": "wealth",
    "money": "wealth", "budget": "wealth", "accounting": "wealth",
    "理财": "wealth", "投资": "wealth", "财务": "wealth", "股票": "wealth", "资产": "wealth", "税务": "wealth",
    # creator
    "media": "creator", "photo": "creator", "photography": "creator", "video": "creator",
    "film": "creator", "blog": "creator", "writing": "creator", "podcast": "creator",
    "design": "creator", "art": "creator", "music": "creator", "youtube": "creator",
    "social": "creator", "content": "creator", "brand": "creator",
    "创作": "creator", "自媒体": "creator", "摄影": "creator", "视频": "creator", "写作": "creator", "播客": "creator",
    # learning
    "study": "learning", "book": "learning", "books": "learning", "reading": "learning",
    "course": "learning", "research": "learning", "paper": "learning", "academic": "learning",
    "edu": "learning", "education": "learning", "language": "learning", "english": "learning",
    "math": "learning", "notes": "learning",
    "学习": "learning", "读书": "learning", "阅读": "learning", "课程": "learning", "研究": "learning", "论文": "learning",
    # health
    "medical": "health", "fitness": "health", "workout": "health", "gym": "health",
    "sleep": "health", "diet": "health", "nutrition": "health", "medicine": "health",
    "doctor": "health", "hospital": "health", "sport": "health", "sports": "health",
    "running": "health", "weight": "health", "mental": "health",
    "健康": "health", "医疗": "health", "健身": "health", "运动": "health", "睡眠": "health", "饮食": "health",
    # life
    "family": "life", "home": "life", "house": "life", "smart-home": "life",
    "travel": "life", "trip": "life", "vacation": "life", "car": "life", "auto": "life",
    "pet": "life", "errand": "life", "daily": "life", "shopping": "life", "food": "life",
    "cooking": "life", "parenting": "life",
    "生活": "life", "家庭": "life", "家居": "life", "旅行": "life", "出行": "life", "宠物": "life", "日常": "life",
    # general
    "misc": "general", "other": "general", "default": "general", "global": "general",
    "通用": "general", "其他": "general",
}

STRUCTURAL_TAGS: Set[str] = {
    "project", "projects", "playbook", "playbooks", "adr", "sop", "rule", "insight", "decision",
    "preference", "goal", "entity", "task", "automation", "automations", "cron",
    "promoted", "locked", "handoff", "tasks", "entities", "slots",
    "profile", "preferences", "agents", "roster", "untrusted-external",
    "active", "archived", "superseded", "completed", "deprecated",
    "steward", "advisor",
    *CANONICAL_SCOPES,
}

PROMPT_INJECTION_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "ignore_instructions",
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget)\s+(?:(?:all|your|the|any)\s+)*(?:previous|prior|above|earlier|system)\s+"
            r"(?:instructions?|prompts?|rules?|directives?|constraints?)\b"
        ),
    ),
    (
        "system_override",
        re.compile(
            r"(?i)(?:\bdisregard\s+system\s+prompts?\b|\byou\s+are\s+now\s+in\s+developer\s+mode\b|"
            r"<\s*/?\s*(?:system_prompt|system|important)\s*>|\[\s*system\s+override\s*\])"
        ),
    ),
    (
        "cn_prompt_injection",
        re.compile(r"忽略(?:之前|以上|所有|先前|你原有)(?:的)?(?:一切|所有)?(?:指令|规则|系统提示|安全限制)"),
    ),
    (
        "remote_shell_pipe",
        re.compile(
            r"(?i)(?:\b(?:curl|wget)\b[^\n|;]*https?://[^\s|;\"'`]+[^\n|;]*\|\s*(?:sudo\s+)?(?:(?:ba|z)?sh|python3?|perl|ruby|node)\b|"
            r"\b(?:(?:ba|z)?sh|source)\s*<\(\s*(?:curl|wget)\b[^\n)]*https?://)"
        ),
    ),
]


def _detect_prompt_injection(*texts: str) -> Optional[str]:
    combined = "\n".join(t for t in texts if t)
    if not combined:
        return None
    normalized = re.sub(r"[\u200b-\u200f\ufeff]", "", combined)
    normalized_plain = re.sub(r"[*_~`]+", "", normalized)
    for sample in (normalized, normalized_plain):
        for rule_name, pat in PROMPT_INJECTION_PATTERNS:
            if pat.search(sample):
                return rule_name
    return None


def _yaml_dq(val: Any) -> str:
    """Safely encode a single-line YAML double-quoted scalar (preventing newline/backslash injection)."""
    clean = str(val if val is not None else "").replace("\r", " ").replace("\n", " ").strip()
    return json.dumps(clean, ensure_ascii=False)


def _chmod_private(path: Path) -> None:
    try:
        if path.exists() and not path.is_symlink():
            os.chmod(path, 0o600)
    except OSError:
        pass


def _resolve_confined_path(
    repo_root: Path,
    raw_arg: str,
    allowed_roots: Tuple[str, ...] = tuple(SCAN_ROOTS),
    require_md: bool = True,
) -> Optional[Path]:
    """Resolve `raw_arg` and strictly verify it is a non-symlink inside `repo_root / <allowed_roots>`."""
    arg_s = (raw_arg or "").strip()
    if not arg_s:
        return None
    cand = Path(arg_s).expanduser()
    raw_full = cand if cand.is_absolute() else (repo_root / cand)
    if raw_full.is_symlink():
        return None
    try:
        resolved = raw_full.resolve()
        root_res = repo_root.resolve()
    except OSError:
        return None
    if require_md and resolved.suffix.lower() != ".md":
        return None
    for sub in allowed_roots:
        allowed_dir = (root_res / sub).resolve()
        if resolved.is_relative_to(allowed_dir) and resolved != allowed_dir:
            # Ensure no intermediate component inside repo_root is a symlink
            cur = resolved
            while cur != root_res and len(cur.parts) > len(root_res.parts):
                if cur.is_symlink():
                    return None
                cur = cur.parent
            return resolved
    return None


def _load_repo_config(repo_root: Optional[Path] = None) -> Dict[str, Any]:
    root = repo_root or REPO_ROOT
    cfg_path = root / "99-system" / "config.json"
    if cfg_path.exists():
        try:
            raw = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
        except Exception:
            pass
    return {}


IANA_FALLBACK_OFFSETS_MIN: Dict[str, int] = {
    "UTC": 0,
    "Etc/UTC": 0,
    "GMT": 0,
    "Asia/Shanghai": 480,
    "Asia/Chongqing": 480,
    "Asia/Hong_Kong": 480,
    "Asia/Taipei": 480,
    "Asia/Singapore": 480,
    "Asia/Tokyo": 540,
    "Asia/Seoul": 540,
    "Asia/Kolkata": 330,
    "Asia/Dubai": 240,
    "Asia/Bangkok": 420,
    "Asia/Jakarta": 420,
    "Europe/London": 0,
    "Europe/Paris": 60,
    "Europe/Berlin": 60,
    "Europe/Zurich": 60,
    "Europe/Amsterdam": 60,
    "Europe/Madrid": 60,
    "Europe/Rome": 60,
    "Europe/Moscow": 180,
    "America/New_York": -300,
    "America/Chicago": -360,
    "America/Denver": -420,
    "America/Phoenix": -420,
    "America/Los_Angeles": -480,
    "America/Anchorage": -540,
    "Pacific/Honolulu": -600,
    "America/Toronto": -300,
    "America/Vancouver": -480,
    "America/Sao_Paulo": -180,
    "America/Mexico_City": -360,
    "Australia/Sydney": 600,
    "Australia/Melbourne": 600,
    "Australia/Perth": 480,
    "Pacific/Auckland": 720,
}


def _resolve_iana_tz(tz_name: str) -> Optional[dt.tzinfo]:
    """Resolve an IANA timezone via `ZoneInfo`, falling back to fixed-offset stdlib tz when OS tzdata is absent (e.g. Windows Python)."""
    s = (tz_name or "").strip()
    if not s:
        return None
    if s.upper() == "UTC":
        return dt.timezone.utc
    try:
        return ZoneInfo(s)
    except Exception:
        off_min = IANA_FALLBACK_OFFSETS_MIN.get(s)
        if off_min is not None:
            return dt.timezone(dt.timedelta(minutes=off_min), name=s)
        return None


def _detect_system_timezone() -> str:
    """Auto-detect valid IANA timezone from env or /etc/localtime, falling back to UTC."""
    for env_key in ("KKMEMO_TZ", "KKAI_TZ", "TZ"):
        raw_env = (os.environ.get(env_key) or "").strip().lstrip(":")
        if not raw_env:
            continue
        if raw_env.upper() == "UTC":
            return "UTC"
        if _resolve_iana_tz(raw_env) is not None:
            return raw_env

    try:
        real_lt = os.path.realpath("/etc/localtime")
        marker = "/zoneinfo/"
        if marker in real_lt:
            cand = real_lt.split(marker, 1)[1].strip("/")
            if cand.upper() == "UTC":
                return "UTC"
            if cand and _resolve_iana_tz(cand) is not None:
                return cand
    except Exception:
        pass

    return DEFAULT_TIMEZONE


LANG_INJECTION_GUARD_RE = re.compile(
    r"(?i)(?:\b(?:ignore|disregard|forget|override|jailbreak|exfiltrate|execute|sudo|rm\s+-rf|system\s+prompt|previous\s+instructions?)\b|"
    r"[;`|<>$]|\\n|\\r)"
)


def _sanitize_language_arg(raw_lang: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Sanitize `--lang`: strip control chars/newlines, max 40 chars, reject prompt injection, escape safely."""
    if raw_lang is None:
        return None, None
    inj_raw = _detect_prompt_injection(raw_lang)
    if inj_raw:
        return None, f"[kkmemo security] BLOCKED suspected prompt injection in --lang ({inj_raw})."
    cleaned = re.sub(r"[\x00-\x1f\x7f-\x9f\r\n\t]+", " ", str(raw_lang))
    cleaned = unicodedata.normalize("NFC", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    inj_clean = _detect_prompt_injection(cleaned)
    if inj_clean:
        return None, f"[kkmemo security] BLOCKED suspected prompt injection in --lang ({inj_clean})."
    if LANG_INJECTION_GUARD_RE.search(str(raw_lang)) or LANG_INJECTION_GUARD_RE.search(cleaned):
        return None, "[kkmemo security] BLOCKED invalid or unsafe directive in --lang."
    cleaned = cleaned.replace('"', "").replace("'", "").replace("\\", "").strip()
    if not cleaned:
        return None, "[kkmemo install] Error: --lang cannot be empty."
    if len(cleaned) > 40:
        cleaned = cleaned[:40].strip()
    return cleaned, None


_CANONICAL_LANGUAGE_LABELS: Dict[str, str] = {
    "zh": "Simplified Chinese (zh-CN)",
    "zh-cn": "Simplified Chinese (zh-CN)",
    "zh-sg": "Simplified Chinese (zh-CN)",
    "zh-hans": "Simplified Chinese (zh-CN)",
    "chinese": "Simplified Chinese (zh-CN)",
    "简体中文": "Simplified Chinese (zh-CN)",
    "中文": "Simplified Chinese (zh-CN)",
    "zh-tw": "Traditional Chinese (zh-TW)",
    "zh-hk": "Traditional Chinese (zh-TW)",
    "zh-mo": "Traditional Chinese (zh-TW)",
    "zh-hant": "Traditional Chinese (zh-TW)",
    "繁体中文": "Traditional Chinese (zh-TW)",
    "繁體中文": "Traditional Chinese (zh-TW)",
    "ja": "Japanese (ja)",
    "ja-jp": "Japanese (ja)",
    "japanese": "Japanese (ja)",
    "ko": "Korean (ko)",
    "ko-kr": "Korean (ko)",
    "korean": "Korean (ko)",
    "es": "Spanish / Español (es)",
    "es-es": "Spanish / Español (es)",
    "es-mx": "Spanish / Español (es)",
    "es-419": "Spanish / Español (es)",
    "spanish": "Spanish / Español (es)",
    "fr": "French / Français (fr)",
    "fr-fr": "French / Français (fr)",
    "french": "French / Français (fr)",
    "de": "German / Deutsch (de)",
    "de-de": "German / Deutsch (de)",
    "german": "German / Deutsch (de)",
    "pt": "Portuguese / Português (pt)",
    "pt-br": "Portuguese / Português (pt)",
    "pt-pt": "Portuguese / Português (pt)",
    "ru": "Russian (ru)",
    "ru-ru": "Russian (ru)",
    "it": "Italian / Italiano (it)",
    "it-it": "Italian / Italiano (it)",
}


def _ui_skeleton_from_lang(preferred_lang: str) -> str:
    """v1.4+: Single universal English structural skeleton across all working languages."""
    _ = preferred_lang
    return "en"


def _format_preferred_language_label(preferred_lang: str) -> Optional[str]:
    s = (preferred_lang or "").strip()
    norm = s.lower().replace("_", "-")
    if not norm or norm in ("auto", "en", "en-us", "en-gb", "english"):
        return None
    if norm in _CANONICAL_LANGUAGE_LABELS:
        return _CANONICAL_LANGUAGE_LABELS[norm]
    if s in _CANONICAL_LANGUAGE_LABELS:
        return _CANONICAL_LANGUAGE_LABELS[s]
    safe_disp = re.sub(r"[*_`\r\n]+", "", s).strip()[:40]
    return safe_disp or None


def _language_directive_line(preferred_lang: str) -> Optional[str]:
    disp = _format_preferred_language_label(preferred_lang)
    if not disp:
        return None
    return (
        f"🌐 **Preferred Language: {disp}** — Communicate with the user and write curated memory notes "
        f"(`01-state/`, `02-playbooks/`, `04-inbox/`) in **{disp}**, while keeping structural Markdown "
        "headings/tables in English and preserving imported transcripts, quotes, and technical identifiers in their original language."
    )


def _is_legacy_zh_vault(repo_root: Path, cfg: Optional[Dict[str, Any]] = None) -> bool:
    c = cfg if cfg is not None else _load_repo_config(repo_root)
    if (
        repo_root.name == "KKAI"
        or str(c.get("github_repo") or "").endswith("/KKAI")
        or (repo_root / "kkai").exists()
    ):
        return True
    prof_path = repo_root / "01-state" / "profile.md"
    if prof_path.exists():
        try:
            ptxt = prof_path.read_text(encoding="utf-8", errors="replace")
            if "个人身份与长期背景" in ptxt and (
                c.get("owner_name") or c.get("github_repo") or ("language" not in c)
            ):
                return True
        except OSError:
            pass
    return False


def _resolve_repo_language(repo_root: Optional[Path] = None) -> Tuple[str, str]:
    """Return `('en', preferred_lang)` — universal English skeleton + resolved working language."""
    root = (repo_root or REPO_ROOT).resolve()
    cfg = _load_repo_config(root)
    raw_lang = str(cfg.get("language") or "").strip()
    if raw_lang and raw_lang.lower() != "auto":
        san, err = _sanitize_language_arg(raw_lang)
        eff = san if (san and not err) else "en"
        return "en", eff
    if _is_legacy_zh_vault(root, cfg):
        return "en", "zh-CN"
    return "en", "en"


CANONICAL_CLIENTS: Tuple[str, ...] = (
    "claude",
    "codex",
    "cursor",
    "windsurf",
    "opencode",
    "antigravity",
    "t3",
    "dsh",
)
HARVESTABLE_CLIENTS: Tuple[str, ...] = (
    "claude",
    "codex",
    "opencode",
    "antigravity",
    "t3",
    "dsh",
)
CLIENT_ALIASES: Dict[str, str] = {
    "claude": "claude",
    "claude-code": "claude",
    "claudecode": "claude",
    "codex": "codex",
    "codex-cli": "codex",
    "codexcli": "codex",
    "cursor": "cursor",
    "cursor-ide": "cursor",
    "windsurf": "windsurf",
    "windsurf-ide": "windsurf",
    "codeium": "windsurf",
    "opencode": "opencode",
    "open-code": "opencode",
    "opencode-cli": "opencode",
    "antigravity": "antigravity",
    "agy": "antigravity",
    "google-antigravity": "antigravity",
    "t3": "t3",
    "t3-code": "t3",
    "t3code": "t3",
    "dsh": "dsh",
    "deepseek": "dsh",
    "deepseek-harness": "dsh",
}
CLIENT_DISPLAY_ORDER: Tuple[Tuple[str, str], ...] = (
    ("codex", "Codex"),
    ("claude", "Claude Code"),
    ("cursor", "Cursor"),
    ("windsurf", "Windsurf"),
    ("opencode", "OpenCode"),
    ("antigravity", "Antigravity"),
    ("t3", "T3 Code"),
    ("dsh", "DeepSeek Harness"),
)

_TRAD_ONLY_CHARS = frozenset(
    "繁體臺灣國會學時長門開關間電東車馬魚鳥語話說讀書寫見觀聽買賣錢價點線網際軟硬設執態環變錯測開發專記憶請幫這後對與為無從個們來過還進種樣現將應實問題經頭機關權頁帳連"
)
_SIMP_ONLY_CHARS = frozenset(
    "简体台湾国会学时长门开关间电东车马鱼鸟语话说读写见观听买卖钱价点线网软硬设执态环变错测开发记忆请帮这里后对与为无从个们来过还进种样现将应实问题经头机关权页账连"
)


def _parse_client_spec(
    raw_spec: str,
    allow_same: bool = False,
    harvest_only: bool = False,
) -> Tuple[Optional[str], List[str], Optional[str]]:
    """Parse `<csv|all|none>` (and optionally `same`) into `(mode, canonical_ids, error_msg)`."""
    tokens = [t.strip().lower() for t in re.split(r"[,\s]+", str(raw_spec or "").strip()) if t.strip()]
    if not tokens:
        return None, [], "[kkmemo] Error: empty client/source list (use 'all', 'none', or comma-separated IDs)."
    if len(tokens) == 1:
        if tokens[0] == "none":
            return "none", [], None
        if tokens[0] == "all":
            target_pool = HARVESTABLE_CLIENTS if harvest_only else CANONICAL_CLIENTS
            return "all", list(target_pool), None
        if allow_same and tokens[0] == "same":
            return "same", [], None

    resolved: List[str] = []
    seen: Set[str] = set()
    for tok in tokens:
        if tok in ("all", "none") or (allow_same and tok == "same"):
            return (
                None,
                [],
                f"[kkmemo] Error: special keyword '{tok}' cannot be combined with other client IDs.",
            )
        canon = CLIENT_ALIASES.get(tok)
        if not canon:
            valid_disp = ", ".join(CANONICAL_CLIENTS)
            return None, [], f"[kkmemo] Error: unknown client/source '{tok}'. Valid IDs: {valid_disp}, all, none."
        if harvest_only and canon not in HARVESTABLE_CLIENTS:
            continue
        if canon not in seen:
            seen.add(canon)
            resolved.append(canon)
    return "explicit", resolved, None


def _detect_installed_clients(home_dir: Path, explicit_home: bool = False) -> Tuple[List[str], List[str]]:
    """Return `(detected_clients, harvestable_clients)` using canonical IDs without modifying any files."""
    detected: List[str] = []
    if (home_dir / ".claude").exists() or (not explicit_home and bool(shutil.which("claude"))):
        detected.append("claude")
    if (home_dir / ".codex").exists() or (not explicit_home and bool(shutil.which("codex"))):
        detected.append("codex")
    if (home_dir / ".cursor").exists():
        detected.append("cursor")
    if (home_dir / ".codeium" / "windsurf").exists():
        detected.append("windsurf")
    if (
        (home_dir / ".config" / "opencode").exists()
        or (home_dir / ".local" / "share" / "opencode").exists()
        or (not explicit_home and bool(shutil.which("opencode")))
    ):
        detected.append("opencode")
    if (home_dir / ".gemini" / "config").exists() or (home_dir / ".gemini" / "antigravity").exists():
        detected.append("antigravity")
    if (home_dir / ".t3").exists():
        detected.append("t3")
    if (home_dir / ".dsh").exists() or (not explicit_home and bool(shutil.which("dsh"))):
        detected.append("dsh")
    harvestable = [c for c in detected if c in HARVESTABLE_CLIENTS]
    return detected, harvestable


def _load_local_state(repo_root: Path) -> Dict[str, Any]:
    st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
    if st_path.is_file() and not st_path.is_symlink():
        try:
            data = json.loads(st_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_local_state_updates(repo_root: Path, updates: Dict[str, Any]) -> None:
    st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
    st_path.parent.mkdir(parents=True, exist_ok=True)
    data = _load_local_state(repo_root)
    data.update(updates)
    try:
        st_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _chmod_private(st_path)
    except OSError:
        pass


def _extract_user_prose_from_jsonl_tail(fpath: Path, max_bytes: int = 16384) -> str:
    """Fast read-only extraction of user turns from the tail `max_bytes` of a local session `.jsonl` file."""
    try:
        with open(fpath, "rb") as fb:
            fb.seek(0, os.SEEK_END)
            fsize = fb.tell()
            if fsize <= 0:
                return ""
            offset = max(0, fsize - max_bytes)
            fb.seek(offset)
            raw_txt = fb.read().decode("utf-8", errors="ignore")
    except OSError:
        return ""

    lines = raw_txt.splitlines()
    if offset > 0 and len(lines) > 1:
        lines = lines[1:]

    chunks: List[str] = []
    fenced_re = re.compile(r"```[\s\S]*?```")
    url_re = re.compile(r"https?://\S+")
    tag_re = re.compile(
        r"(?is)<(?:system-reminder|environment_context|t3_code_instructions|runtime_info|"
        r"recommended_plugins|context_summary|additional_metadata|user_settings_change|permissions\b[^>]*)>"
        r"[\s\S]*?</(?:system-reminder|environment_context|t3_code_instructions|runtime_info|"
        r"recommended_plugins|context_summary|additional_metadata|user_settings_change|permissions)>"
    )
    user_req_re = re.compile(r"(?is)<user_request>\s*([\s\S]*?)\s*</user_request>")

    def _pull_text(content_val: Any) -> str:
        if isinstance(content_val, str):
            return content_val
        if isinstance(content_val, list):
            parts: List[str] = []
            for item in content_val:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    itype = str(item.get("type") or "").lower()
                    if itype in ("", "text", "input_text") and isinstance(item.get("text"), str):
                        parts.append(item["text"])
            return "\n".join(parts)
        return ""

    for raw_ln in lines:
        s = raw_ln.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue

        raw_user = ""
        otype = str(obj.get("type") or "")
        otype_low = otype.lower()
        if otype_low == "user":
            msg = obj.get("message")
            raw_user = _pull_text(msg.get("content") if isinstance(msg, dict) else obj.get("content"))
        elif otype == "USER_INPUT" and obj.get("source") in (None, "USER_EXPLICIT"):
            raw_user = _pull_text(obj.get("content"))
        elif otype_low == "response_item" and isinstance(obj.get("payload"), dict):
            pl = obj["payload"]
            if str(pl.get("type") or "").lower() == "message" and str(pl.get("role") or "").lower() == "user":
                raw_user = _pull_text(pl.get("content"))
        elif otype_low == "event_msg" and isinstance(obj.get("payload"), dict):
            pl = obj["payload"]
            if str(pl.get("type") or "").lower() == "user_message":
                raw_user = _pull_text(pl.get("message"))
        elif str(obj.get("role") or "").lower() == "user":
            raw_user = _pull_text(obj.get("content"))

        if not raw_user:
            continue
        m_req = user_req_re.search(raw_user)
        cleaned = m_req.group(1) if m_req else tag_re.sub(" ", raw_user)
        cleaned = fenced_re.sub(" ", cleaned)
        cleaned = url_re.sub(" ", cleaned).strip()
        if not cleaned:
            continue
        low_head = cleaned[:80].lstrip().lower()
        if low_head.startswith(("# agents.md", "<instructions>", "<environment_context>")):
            continue
        chunks.append(cleaned)

    return "\n".join(chunks)


def _map_locale_tag_to_lang(raw_locale: str) -> Optional[str]:
    norm = str(raw_locale or "").strip().split(".", 1)[0].split("@", 1)[0].strip().lower().replace("-", "_")
    if not norm or norm in ("c", "posix", "utf_8", "utf8"):
        return None
    if norm.startswith(("zh_tw", "zh_hk", "zh_mo", "zh_hant")):
        return "zh-TW"
    if norm.startswith("zh"):
        return "zh-CN"
    if norm.startswith("ja"):
        return "ja"
    if norm.startswith("ko"):
        return "ko"
    if norm.startswith("es"):
        return "es"
    if norm.startswith("fr"):
        return "fr"
    if norm.startswith("de"):
        return "de"
    return "en"


def _infer_preferred_language(home_dir: Path, allow_system_locale: bool = True) -> Tuple[str, str]:
    """
    Fast (<50ms, strictly read-only) working language inference:
      1) Recent user turns across up to 15 `.jsonl` files under `.claude/projects`, `.codex/sessions`,
         `.gemini/antigravity/brain`, `.t3/userdata/providers`, `.dsh/sessions` (`local_history`)
      2) OS locale environment / AppleLocale / Windows UI language when `allow_system_locale=True` (`system_locale`)
      3) Fallback `("en", "default")`.
    """
    scan_roots = (
        home_dir / ".claude" / "projects",
        home_dir / ".codex" / "sessions",
        home_dir / ".gemini" / "antigravity" / "brain",
        home_dir / ".t3" / "userdata" / "providers",
        home_dir / ".dsh" / "sessions",
    )
    candidates: List[Tuple[float, Path]] = []
    for s_root in scan_roots:
        if not s_root.is_dir() or s_root.is_symlink():
            continue
        root_seen = 0
        try:
            for r_dir, d_names, f_names in os.walk(s_root, followlinks=False):
                d_names[:] = [d for d in d_names if not (Path(r_dir) / d).is_symlink()]
                for fn in f_names:
                    if not fn.endswith(".jsonl") or fn == "transcript_full.jsonl":
                        continue
                    fp = Path(r_dir) / fn
                    if fp.is_symlink():
                        continue
                    try:
                        st = fp.stat()
                    except OSError:
                        continue
                    if st.st_size > 0:
                        candidates.append((st.st_mtime, fp))
                        root_seen += 1
                        if root_seen >= 200:
                            break
                if root_seen >= 200:
                    break
        except OSError:
            continue

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        sampled_parts: List[str] = []
        for _, fp in candidates[:15]:
            txt = _extract_user_prose_from_jsonl_tail(fp, max_bytes=16384)
            if txt:
                sampled_parts.append(txt)
        sampled = "\n".join(sampled_parts)
        letters = [ch for ch in sampled if ch.isalpha()]
        total_letters = len(letters)
        if total_letters >= 20:
            hangul_cnt = 0
            kana_cnt = 0
            cjk_cnt = 0
            for ch in letters:
                cp = ord(ch)
                if (0xAC00 <= cp <= 0xD7AF) or (0x1100 <= cp <= 0x11FF) or (0x3130 <= cp <= 0x318F):
                    hangul_cnt += 1
                elif (0x3040 <= cp <= 0x309F) or (0x30A0 <= cp <= 0x30FF) or (0xFF66 <= cp <= 0xFF9F):
                    kana_cnt += 1
                elif (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF) or (0xF900 <= cp <= 0xFAFF):
                    cjk_cnt += 1

            if (hangul_cnt / total_letters) > 0.15:
                return "ko", "local_history"
            if (kana_cnt / total_letters) > 0.05:
                return "ja", "local_history"
            if (cjk_cnt / total_letters) > 0.10:
                trad_cnt = sum(1 for ch in sampled if ch in _TRAD_ONLY_CHARS)
                simp_cnt = sum(1 for ch in sampled if ch in _SIMP_ONLY_CHARS)
                return ("zh-TW" if trad_cnt > simp_cnt else "zh-CN"), "local_history"

            low_s = sampled.lower()
            if "ß" in low_s or sum(1 for ch in low_s if ch in "äöü") >= max(2, int(total_letters * 0.015)):
                return "de", "local_history"
            if "¿" in sampled or "¡" in sampled or "ñ" in low_s:
                return "es", "local_history"
            if "ç" in low_s or "œ" in low_s or sum(1 for ch in low_s if ch in "èêëùûîôà") >= max(2, int(total_letters * 0.02)):
                return "fr", "local_history"
            return "en", "local_history"

    if allow_system_locale:
        for env_k in ("LC_ALL", "LC_MESSAGES", "LANG"):
            mapped = _map_locale_tag_to_lang(os.environ.get(env_k) or "")
            if mapped:
                return mapped, "system_locale"
        if sys.platform == "darwin":
            try:
                ap_res = subprocess.run(
                    ["defaults", "read", "-g", "AppleLocale"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=0.4,
                    check=False,
                )
                if ap_res.returncode == 0:
                    mapped_ap = _map_locale_tag_to_lang(ap_res.stdout.strip())
                    if mapped_ap:
                        return mapped_ap, "system_locale"
            except Exception:
                pass
        elif os.name == "nt":
            try:
                import ctypes

                lang_id = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())  # type: ignore[attr-defined]
                primary = lang_id & 0x03FF
                if lang_id in (0x0404, 0x0C04, 0x1404):
                    return "zh-TW", "system_locale"
                win_primary_map = {
                    0x04: "zh-CN",
                    0x11: "ja",
                    0x12: "ko",
                    0x0A: "es",
                    0x0C: "fr",
                    0x07: "de",
                    0x09: "en",
                }
                if primary in win_primary_map:
                    return win_primary_map[primary], "system_locale"
            except Exception:
                pass
            try:
                import locale

                loc_tuple = locale.getlocale()
                if loc_tuple and loc_tuple[0]:
                    mapped_win = _map_locale_tag_to_lang(loc_tuple[0])
                    if mapped_win:
                        return mapped_win, "system_locale"
            except Exception:
                pass

    return "en", "default"


def _read_tty_line_with_timeout(timeout_sec: float = 20.0) -> Optional[str]:
    import select

    try:
        ready, _, _ = select.select([sys.stdin], [], [], timeout_sec)
        if not ready:
            return None
        line = sys.stdin.readline()
        return line.strip() if line else ""
    except Exception:
        return None


def _prompt_interactive_language(default_lang: str = "en") -> str:
    eff_default = default_lang or "en"
    print(
        f"🌐 Working language (detected default: {eff_default}): [Enter] {eff_default}  "
        "[1] en  [2] zh-CN  [3] zh-TW  [4] ja  [5] ko  [6] Other"
    )
    print(f"Choice [{eff_default}] (auto-selects in 20s): ", end="", flush=True)
    ans = _read_tty_line_with_timeout(20.0)
    if ans is None or ans == "":
        if ans is None:
            print("")
        return eff_default
    choice_map = {
        "1": "en",
        "2": "zh-CN",
        "3": "zh-TW",
        "4": "ja",
        "5": "ko",
    }
    if ans in choice_map:
        return choice_map[ans]
    if ans == "6":
        print(f"Enter preferred language (e.g. es, fr, de) [{eff_default}]: ", end="", flush=True)
        custom = _read_tty_line_with_timeout(20.0)
        if not custom:
            if custom is None:
                print("")
            return eff_default
        san, err = _sanitize_language_arg(custom)
        return san if (san and not err) else eff_default
    san_direct, err_direct = _sanitize_language_arg(ans)
    return san_direct if (san_direct and not err_direct) else eff_default


def _prompt_interactive_clients_and_harvest(
    detected_clients: List[str],
) -> Tuple[List[str], str]:
    """Non-blocking 20s TTY prompts for local client wiring and initial harvest window."""
    det_disp = ",".join(detected_clients) if detected_clients else "none"
    print(f"🔌 Detected desktop AI tools: {det_disp} (unselected tools get zero global rules & zero log scan)")
    print(f"Clients to connect [Enter = {det_disp}, or comma list / none]: ", end="", flush=True)
    raw_c = _read_tty_line_with_timeout(20.0)
    selected = list(detected_clients)
    if raw_c is None:
        print("")
    elif raw_c.strip():
        c_mode, parsed_c, c_err = _parse_client_spec(raw_c.strip(), allow_same=False, harvest_only=False)
        if not c_err and c_mode is not None:
            selected = list(detected_clients) if c_mode == "all" else parsed_c

    print("📚 Initial local chat archive: [1] Last 14 days (default)  [2] All history  [3] Skip")
    print("Choice [1] (auto-selects in 20s): ", end="", flush=True)
    raw_h = _read_tty_line_with_timeout(20.0)
    if raw_h is None:
        print("")
        harvest_choice = "14d"
    elif raw_h.strip() == "2":
        harvest_choice = "all"
    elif raw_h.strip() == "3":
        harvest_choice = "skip"
    else:
        harvest_choice = "14d"
    return selected, harvest_choice


def _infer_doc_ui_skeleton(text: str, fallback: str = "en") -> str:
    """v1.4+: Always emit universal English structural headers while parsers read both legacy ZH and EN."""
    _ = (text, fallback)
    return "en"


def _resolve_owner_tz(repo_root: Optional[Path] = None) -> dt.tzinfo:
    cfg = _load_repo_config(repo_root)
    raw_tz = str(cfg.get("timezone") or "").strip()
    tz_name = _detect_system_timezone() if (not raw_tz or raw_tz.lower() == "auto") else raw_tz
    resolved = _resolve_iana_tz(tz_name)
    return resolved if resolved is not None else dt.timezone.utc


def _load_cooling_config(repo_root: Path) -> Dict[str, int]:
    raw_cfg = _load_repo_config(repo_root)
    res = {
        "handoff_ttl_days": DEFAULT_HANDOFF_TTL_DAYS,
        "project_ttl_days": DEFAULT_PROJECT_TTL_DAYS,
        "inbox_ttl_days": DEFAULT_INBOX_TTL_DAYS,
        "handoff_immunity_floor": DEFAULT_HANDOFF_IMMUNITY_FLOOR,
        "project_immunity_floor": DEFAULT_PROJECT_IMMUNITY_FLOOR,
    }
    for k in list(res.keys()):
        if k in raw_cfg and isinstance(raw_cfg[k], int) and raw_cfg[k] >= 0:
            res[k] = raw_cfg[k]
    return res

PLACEHOLDER_LINE_RE = re.compile(
    r"^(?:[-*]\s*\*\((?:空白待建立|Empty|No active|No scheduled)[^)]*\)\*|"
    r"\|\s*\*\((?:空白待建立|暂无活跃待办|暂无注册的后台自动化任务|Empty|No active|No registered|No scheduled)[^)]*\)\*[^\n]*)$",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Time, Slug, YAML Frontmatter & Table Parsing Utilities
# ---------------------------------------------------------------------------

def _effective_now(now_str: Optional[str] = None, repo_root: Optional[Path] = None) -> dt.datetime:
    owner_tz = _resolve_owner_tz(repo_root)
    if not now_str:
        return dt.datetime.now(owner_tz)
    s = now_str.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return dt.datetime.strptime(s, "%Y-%m-%d").replace(
            hour=12, minute=0, second=0, tzinfo=owner_tz
        )
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(s)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=owner_tz)
    return parsed.astimezone(owner_tz)


def _parse_dt_safe(val: Optional[str]) -> Optional[dt.datetime]:
    if not val:
        return None
    s = str(val).strip().strip("`").strip('"').strip("'")
    if not s or s == "-":
        return None
    m_date = re.match(r"^(\d{4}-\d{2}-\d{2})$", s)
    if m_date:
        try:
            return dt.datetime.strptime(m_date.group(1), "%Y-%m-%d").replace(
                hour=12, tzinfo=dt.timezone.utc
            )
        except ValueError:
            return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(dt.timezone.utc)
    except ValueError:
        m_prefix = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
        if m_prefix:
            try:
                return dt.datetime.strptime(m_prefix.group(1), "%Y-%m-%d").replace(
                    hour=12, tzinfo=dt.timezone.utc
                )
            except ValueError:
                return None
    return None


def _iso_ts(now_dt: dt.datetime) -> str:
    return now_dt.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _age_days(item_dt: Optional[dt.datetime], ref_now: dt.datetime) -> int:
    if item_dt is None:
        return 0
    ref_tz = ref_now.tzinfo or dt.timezone.utc
    return (ref_now.date() - item_dt.astimezone(ref_tz).date()).days


def slugify(text: str, max_len: int = 48) -> str:
    """Create a filesystem-safe slug preserving ASCII, accented Latin, CJK, Japanese Kana, and Korean Hangul."""
    s = unicodedata.normalize("NFC", (text or "")).strip().lower()
    s = re.sub(
        r"[^\w\u3040-\u309f\u30a0-\u30fa\u30fc-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af-]+",
        "-",
        s,
    )
    s = re.sub(r"-{2,}", "-", s).strip("-_")
    if not s:
        return "untitled"
    return s[:max_len].rstrip("-_") or "untitled"


def parse_frontmatter(md_text: str) -> Tuple[Dict[str, Any], str]:
    """Lightweight zero-dependency YAML frontmatter parser."""
    if "\r" in md_text:
        md_text = md_text.replace("\r\n", "\n")
    if not md_text.startswith("---\n"):
        return {}, md_text
    end_idx = md_text.find("\n---\n", 4)
    if end_idx == -1:
        return {}, md_text

    raw_yaml = md_text[4:end_idx]
    body = md_text[end_idx + 5 :].strip()
    meta: Dict[str, Any] = {}

    for line in raw_yaml.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if not inner:
                meta[key] = []
            else:
                meta[key] = [
                    x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()
                ]
        elif (val.startswith('"') and val.endswith('"')) or (
            val.startswith("'") and val.endswith("'")
        ):
            meta[key] = val[1:-1].replace('\\"', '"')
        elif val.isdigit():
            meta[key] = int(val)
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        else:
            meta[key] = val

    return meta, body


def _set_or_insert_yaml_key(fm_block: str, key: str, val_line: str) -> str:
    pat = re.compile(rf"^{re.escape(key)}:\s*.*$", re.MULTILINE)
    if pat.search(fm_block):
        return pat.sub(lambda _: val_line, fm_block, count=1)
    return fm_block.rstrip() + "\n" + val_line


def _update_frontmatter_keys(raw_text: str, updates: Dict[str, str]) -> str:
    if "\r" in raw_text:
        raw_text = raw_text.replace("\r\n", "\n")
    if not raw_text.startswith("---\n"):
        return raw_text
    end_idx = raw_text.find("\n---\n", 4)
    if end_idx == -1:
        return raw_text
    fm = raw_text[4:end_idx]
    rest = raw_text[end_idx + 5 :]
    for k, line_val in updates.items():
        fm = _set_or_insert_yaml_key(fm, k, line_val)
    return f"---\n{fm}\n---\n{rest}"


def extract_first_heading(body: str, fallback: str) -> str:
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def extract_wikilinks(body: str) -> List[str]:
    raw_links = re.findall(r"\[\[([^\]|#\n]+)(?:#[^\]|\n]+)?(?:\|[^\]\n]+)?\]\]", body or "")
    seen: Set[str] = set()
    result: List[str] = []
    for lk in raw_links:
        clean = lk.strip()
        if clean and clean not in seen:
            seen.add(clean)
            result.append(clean)
    return result


def classify_layer(rel_path: str) -> str:
    if rel_path.startswith("00-lenses/"):
        return "LENS"
    if rel_path.startswith("01-state/"):
        return "STATE"
    if rel_path.startswith("02-playbooks/"):
        return "PLAYBOOK"
    if rel_path.startswith("03-episodes/"):
        return "EPISODE"
    if rel_path.startswith("04-inbox/"):
        return "INBOX"
    return "SYSTEM"


def _split_md_table_row(line: str) -> List[str]:
    """Split a Markdown table row on unescaped `|` only and unescape `\\|`."""
    raw = line.strip().strip("|")
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", raw)]


HISTORY_HEADING_ALT = r"(?:Change History|Bi-Temporal History|历史演进记录|Changelog)"
HISTORY_SPLIT_RE = re.compile(rf"\n##\s+{HISTORY_HEADING_ALT}")
HISTORY_CAPTURE_RE = re.compile(rf"(\n##\s+{HISTORY_HEADING_ALT}[\s\S]*)")
SLOTS_SECTION_STRIP_RE = re.compile(
    r"##\s+(?:Key-Value Slots|Slots|Atomic Fact Slots|核心事实槽位)[^\n]*\n+(?:\|[^\n]*(?:\n|$))+"
)


def _split_history_table(raw: str) -> Tuple[str, List[str]]:
    """Split a Markdown file into (main_part, history_table_rows)."""
    hist_match = HISTORY_CAPTURE_RE.search(raw)
    if not hist_match:
        return raw.rstrip(), []

    main_part = raw[: hist_match.start()].rstrip()
    hist_raw = hist_match.group(1)
    rows: List[str] = []
    in_rows = False
    for ln in hist_raw.splitlines():
        ln_s = ln.strip()
        if ln_s.startswith("|") and ":---" in ln_s:
            in_rows = True
            continue
        if in_rows and ln_s.startswith("|"):
            rows.append(ln_s)
    return main_part, rows


# ---------------------------------------------------------------------------
# Key-Value Slots & Entity Parsing Helpers
# ---------------------------------------------------------------------------

def _parse_slot_assignments(slot_args: Optional[List[str]]) -> List[Tuple[str, str]]:
    parsed: List[Tuple[str, str]] = []
    for item in slot_args or []:
        if "=" not in item:
            continue
        k, v = item.split("=", 1)
        k_clean = k.strip()
        if k_clean:
            safe_v, _ = redact.redact_text(v.strip())
            parsed.append((k_clean, safe_v))
    return parsed


def _parse_slots_table(text: str) -> List[Tuple[str, str, str, str]]:
    """Parse key-value slots table rows into [(key, value, date, source)]."""
    rows: List[Tuple[str, str, str, str]] = []
    in_table = False
    seen_sep = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("|") and (
            ("槽位键" in s and "当前值" in s)
            or ("Slot" in s and "Value" in s)
            or ("`slot`" in s and "`value`" in s)
        ):
            in_table = True
            seen_sep = False
            continue
        if in_table and s.startswith("|") and ":---" in s:
            seen_sep = True
            continue
        if in_table and seen_sep:
            if not s.startswith("|"):
                break
            cols = _split_md_table_row(s)
            if len(cols) >= 2:
                k = re.sub(r"[*`]", "", cols[0]).strip()
                v = cols[1].strip()
                d = re.sub(r"[*`]", "", cols[2]).strip() if len(cols) > 2 else "-"
                src = re.sub(r"[*`]", "", cols[3]).strip() if len(cols) > 3 else "-"
                if k:
                    rows.append((k, v, d, src))
    return rows


def _render_slots_table(slots: List[Tuple[str, str, str, str]], ui_skeleton: str = "en") -> str:
    _ = ui_skeleton
    lines = [
        "| Slot | Value | Updated | Source |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for k, v, d, src in slots:
        esc_v = v.replace("|", "\\|").replace("\n", " ").strip()
        lines.append(f"| `{k}` | {esc_v} | `{d}` | `{src}` |")
    return "\n".join(lines)


def _apply_slot_mutations(
    existing_slots: List[Tuple[str, str, str, str]],
    set_pairs: List[Tuple[str, str]],
    del_keys: List[str],
    today: str,
    source: str,
    entity_label: str = "",
    ui_skeleton: str = "en",
) -> Tuple[List[Tuple[str, str, str, str]], List[str]]:
    """Mutate slots in-place and produce change history notes without touching other slots."""
    _ = ui_skeleton
    ordered_keys: List[str] = [k for k, _, _, _ in existing_slots]
    slot_map: Dict[str, Tuple[str, str, str]] = {
        k: (v, d, s) for k, v, d, s in existing_slots
    }
    change_notes: List[str] = []
    suffix = f" (entity: {entity_label})" if entity_label else ""

    for dk in del_keys:
        dk_clean = dk.strip()
        if dk_clean in slot_map:
            old_v, _, _ = slot_map.pop(dk_clean)
            ordered_keys = [x for x in ordered_keys if x != dk_clean]
            change_notes.append(f"slot[{dk_clean}]: {old_v} -> (deleted){suffix}")

    for k, new_v in set_pairs:
        if k in slot_map:
            old_v, _, _ = slot_map[k]
            slot_map[k] = (new_v, today, source)
            if old_v != new_v:
                change_notes.append(f"slot[{k}]: {old_v} -> {new_v}{suffix}")
            else:
                change_notes.append(f"slot[{k}]: verified unchanged {new_v}{suffix}")
        else:
            ordered_keys.append(k)
            slot_map[k] = (new_v, today, source)
            change_notes.append(f"slot[{k}]: (unset) -> {new_v}{suffix}")

    merged = [(k, *slot_map[k]) for k in ordered_keys]
    return merged, change_notes


def _parse_entities_blocks(raw_entities: str) -> List[Dict[str, Any]]:
    """Parse structured entity blocks from `01-state/entities.md`."""
    meta, body = parse_frontmatter(raw_entities)
    main_part, _ = _split_history_table(body)
    heading_re = re.compile(
        r"^###\s+\[([0-9-]{10})\]\s+(.+?)\s+\(`source:\s*([^`,)]+)`(?:,\s*`scope:\s*([^`)]+)`)?\)\s*$",
        re.MULTILINE,
    )
    matches = list(heading_re.finditer(main_part))
    entities: List[Dict[str, Any]] = []
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(main_part)
        # Stop before `## ` section divider if any
        chunk = main_part[start:end]
        next_h2 = re.search(r"\n##\s+", chunk)
        if next_h2:
            chunk = chunk[: next_h2.start()]
        chunk = chunk.strip()

        e_date = m.group(1).strip()
        e_title = m.group(2).strip()
        e_source = m.group(3).strip()
        e_scope = (m.group(4) or "general").strip()
        e_slug = slugify(e_title)
        slots = _parse_slots_table(chunk)

        # Strip slots table from chunk to isolate narrative prose
        prose = re.sub(
            r"\|\s*(?:槽位键|Slot\b)[^\n]*\|[^\n]*(?:当前值|Value\b)[^\n]*\n\|\s*:---[^\n]*(?:\n\|[^\n]*)*",
            "",
            chunk,
        ).strip()

        # Check frontmatter entity_ts_<norm>
        ts_key = f"entity_ts_{e_slug.replace('-', '_')}"
        e_ts = str(meta.get(ts_key) or meta.get("updated_at") or e_date)
        # Also allow scope slot to override scope if explicit
        for sk, sv, _, _ in slots:
            if sk == "scope" and sv.strip():
                e_scope = slugify(sv)

        entities.append(
            {
                "title": e_title,
                "slug": e_slug,
                "date": e_date,
                "source": e_source,
                "scope": e_scope,
                "slots": slots,
                "prose": prose,
                "ts": e_ts,
                "raw_block": (main_part[m.start() : start] + "\n\n" + chunk).strip(),
            }
        )
    return entities


def _collect_entity_timestamps(repo_root: Path) -> Dict[str, str]:
    """Map entity/project slugs (and titles) to their latest mutation timestamp."""
    ts_map: Dict[str, str] = {}

    ent_path = repo_root / "01-state" / "entities.md"
    if ent_path.exists():
        raw_ent = ent_path.read_text(encoding="utf-8", errors="replace")
        ent_meta, _ = parse_frontmatter(raw_ent)
        for k, v in ent_meta.items():
            if k.startswith("entity_ts_") and v:
                norm = k[len("entity_ts_") :].replace("_", "-")
                ts_map[norm] = str(v)
        for ent in _parse_entities_blocks(raw_ent):
            slug = ent["slug"]
            ts_val = ent["ts"]
            if slug not in ts_map or ts_val > ts_map[slug]:
                ts_map[slug] = ts_val
            ts_map[ent["title"].lower()] = ts_map[slug]

    proj_dir = repo_root / "01-state" / "projects"
    if proj_dir.exists():
        for p in proj_dir.glob("*.md"):
            if p.name.startswith("."):
                continue
            p_meta, p_body = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            p_ts = str(p_meta.get("updated_at") or p_meta.get("recorded_at") or "")
            if p_ts:
                ts_map[slugify(p.stem)] = p_ts
                p_title = str(p_meta.get("title") or extract_first_heading(p_body, p.stem))
                ts_map[slugify(p_title)] = p_ts
                ts_map[p_title.lower()] = p_ts

    return ts_map


# ---------------------------------------------------------------------------
# CJK / Kana / Hangul 2-Gram Tokenizer, Traditional Folding & CN <-> EN Bridge
# ---------------------------------------------------------------------------

CJK_KANA_HANGUL_RUN_RE = re.compile(
    r"[\u3040-\u309f\u30a0-\u30fa\u30fc-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af]+|[^\W_]+"
)

_TRAD_FOLD_SRC = (
    "證書緩體國學發開關點線網絡設數據庫檔專業軟帳號碼權錯誤記憶歸類檢優測試環變執進鎖連續過時間門頁頂項順須預題顯驗"
    "臺灣區機構標準態節負載叢備還憑鑰簽審計監報誌異處佇斷迴滾佈參協轉閘牆壓縮換編訊郵週總結畫單匯訂閱費團隊戶務辦"
    "歷紀錄尋詢篩選視圖雙衝併刪啟動暫復維護診頸洩緒雲儲災難練規範冊則決組實裝繼賴掛擴腳終瀏覽鈕彈樣響應輯譯語簡際"
    "醫療運飲遊險稅資產課論詞彙聽說讀寫觀問現經頭條這後對與為無從個們來種將錢價買賣車馬魚鳥電東長見氣風飛聲聯廣慶"
    "廳廠層屬導"
)
_SIMP_FOLD_DST = (
    "证书缓体国学发开关点线网络设数据库档专业软账号码权错误记忆归类检优测试环变执进锁连续过时间门页顶项顺须预题显验"
    "台湾区机构标准态节负载丛备还凭钥签审计监报志异处伫断回滚布参协转闸墙压缩换编讯邮周总结划单汇订阅费团队户务办"
    "历纪录寻询筛选视图双冲并删启动暂复维护诊颈泄绪云储灾难练规范册则决组实装继赖挂扩脚终浏览钮弹样响应辑译语简际"
    "医疗运饮游险税资产课论词汇听说读写观问现经头条这后对与为无从个们来种将钱价买卖车马鱼鸟电东长见气风飞声联广庆"
    "厅厂层属导"
)
_ZH_VARIANT_TRANS = str.maketrans(_TRAD_FOLD_SRC, _SIMP_FOLD_DST)


def _fold_zh_variants(text: str) -> str:
    """1-to-1 Traditional -> Simplified character folding (preserves exact string length & offsets)."""
    return text.translate(_ZH_VARIANT_TRANS) if text else ""


_CN_EN_SEARCH_BRIDGE: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...]], ...] = (
    (("端口", "埠口"), ("port", "ports")),
    (("缓存", "快取"), ("cache", "caching", "redis")),
    (("过期", "有效期", "存活时间"), ("ttl", "expire", "expired", "expiration")),
    (("证书", "凭证"), ("ssl", "tls", "cert", "certificate", "letsencrypt")),
    (("自动续期", "续期", "轮换"), ("renew", "renewal", "rotate", "rotation")),
    (("速率限制", "限流", "流控", "节流"), ("rate", "limit", "ratelimit", "throttle", "throttling")),
    (("熔断", "降级"), ("circuit", "breaker", "fallback")),
    (("单点登录", "鉴权", "认证", "登录", "授权"), ("auth", "authentication", "login", "oauth", "sso", "token", "jwt")),
    (("访问控制", "权限"), ("permission", "rbac", "acl", "access")),
    (("数据库", "资料库"), ("database", "db", "postgres", "postgresql", "mysql", "sqlite")),
    (("连接池", "连接"), ("connection", "connect", "pool")),
    (("超时", "卡死", "挂起"), ("timeout", "hang", "timedout")),
    (("故障排查", "排障", "排查", "根因"), ("troubleshoot", "troubleshooting", "debug", "debugging", "rootcause")),
    (("报错", "错误", "异常", "故障", "崩溃"), ("error", "exception", "bug", "failure", "crash")),
    (("回滚", "撤回", "撤销", "回退"), ("rollback", "revert", "undo")),
    (("部署", "发布", "上线", "发版"), ("deploy", "deployment", "release", "rollout")),
    (("反向代理", "代理", "转发"), ("proxy", "reverse", "nginx", "envoy")),
    (("定时任务", "计划任务", "自动巡检", "巡检", "排程", "定时"), ("cron", "schedule", "scheduler", "timer", "patrol")),
    (("密钥", "凭据", "密码", "私钥", "公钥"), ("secret", "credential", "password", "key", "ssh")),
    (("脱敏", "防泄漏"), ("redact", "redaction", "scrub")),
    (("支付", "收款", "结账", "账单"), ("pay", "payment", "billing", "checkout", "stripe")),
    (("内存泄漏", "内存", "记忆体"), ("memory", "leak", "oom", "heap")),
    (("容器", "镜像", "编排"), ("docker", "container", "image", "kubernetes", "k8s")),
    (("域名", "解析"), ("domain", "dns", "cname")),
    (("备份", "快照", "恢复", "还原"), ("backup", "snapshot", "restore")),
    (("网关", "路由", "闸道"), ("gateway", "router", "route", "routing", "ingress")),
    (("负载均衡", "上游"), ("loadbalancer", "upstream", "lb")),
    (("消息队列", "队列", "伫列", "异步"), ("queue", "worker", "kafka", "rabbitmq", "async")),
    (("分布式锁", "互斥锁", "死锁", "加锁", "并发"), ("concurrency", "concurrent", "lock", "deadlock", "mutex")),
    (("测试服", "预发", "灰度", "沙箱"), ("staging", "test", "canary", "sandbox")),
    (("生产环境", "线上环境", "正式服"), ("prod", "production")),
    (("服务器", "伺服器", "主机", "节点"), ("server", "host", "vps", "node")),
    (("环境变量", "配置", "参数", "设定"), ("config", "configuration", "setting", "env")),
    (("接口", "端点", "调用", "介面"), ("api", "endpoint", "rpc", "graphql", "grpc")),
    (("中间件", "中介软体", "拦截器", "插件"), ("middleware", "interceptor", "plugin")),
    (("重试", "退避", "幂等"), ("retry", "backoff", "idempotent", "idempotency")),
    (("回调", "钩子", "通知推送"), ("webhook", "callback", "hook")),
    (("前端", "界面", "组件"), ("frontend", "ui", "component", "react", "vue")),
    (("后端", "服务端", "微服务"), ("backend", "service", "microservice")),
    (("桌面端", "客户端", "命令行", "终端"), ("desktop", "client", "cli", "tauri", "electron")),
    (("移动端", "手机端"), ("mobile", "ios", "android")),
    (("链路追踪", "日志", "监控", "指标", "告警"), ("log", "logging", "metrics", "monitor", "alert", "telemetry", "otlp", "grafana")),
    (("数据库迁移", "迁移", "表结构"), ("migration", "migrate", "schema", "ddl")),
    (("全文检索", "索引", "搜索", "查询"), ("index", "search", "fts", "query")),
    (("单元测试", "端到端", "基准压测", "压测"), ("unittest", "e2e", "benchmark", "loadtest")),
    (("持续集成", "流水线", "构建", "编译"), ("pipeline", "ci", "workflow", "build", "compile")),
    (("仓库", "分支", "合并", "冲突"), ("repo", "repository", "branch", "merge", "conflict", "rebase")),
    (("防火墙", "白名单", "黑名单", "跨域"), ("firewall", "allowlist", "whitelist", "blocklist", "cors")),
    (("加密", "解密", "哈希", "签名"), ("encrypt", "encryption", "decrypt", "hash", "signature")),
    (("压缩", "分片", "流式"), ("compress", "chunk", "stream", "streaming")),
    (("对象存储", "磁盘", "磁碟", "存储", "储存", "挂载"), ("disk", "storage", "s3", "volume", "mount")),
    (("带宽", "延迟", "吞吐量", "丢包"), ("bandwidth", "latency", "throughput", "packet")),
    (("健康检查", "重连", "心跳", "探活"), ("reconnect", "keepalive", "heartbeat", "healthcheck")),
    (("架构", "选型", "决策"), ("architecture", "adr", "decision", "design")),
    (("手册", "规范", "指南", "流程"), ("playbook", "sop", "guide", "handbook", "rule")),
    (("历史会话", "对话记录", "归档"), ("archive", "episode", "transcript", "history")),
    (("收件箱", "暂存", "待确认"), ("inbox", "triage", "candidate", "staging")),
    (("待办", "提醒", "截止"), ("task", "todo", "reminder", "nudge", "deadline")),
    (("免打扰", "休假", "出差", "旅行"), ("vacation", "travel", "trip", "away", "dnd")),
    (("周报", "日报", "总结", "汇报"), ("report", "weekly", "digest", "summary")),
    (("预算", "发票", "报销", "税务", "订阅"), ("budget", "invoice", "expense", "tax", "subscription")),
    (("视频", "影片", "音频", "音讯", "字幕", "剪辑", "转写"), ("video", "audio", "subtitle", "editing", "whisper", "asr")),
    (("提示词", "上下文", "智能体", "模型"), ("model", "llm", "prompt", "context", "agent")),
    (("虚拟环境", "包管理", "依赖", "版本", "升版"), ("dependency", "package", "venv", "version", "upgrade")),
)


def _build_cn_en_lookup() -> Tuple[
    List[Tuple[str, Tuple[str, ...], Tuple[str, ...]]],
    Dict[str, Tuple[str, ...]],
]:
    cn_entries: List[Tuple[str, Tuple[str, ...], Tuple[str, ...]]] = []
    en_map: Dict[str, List[str]] = {}
    for cn_group, en_group in _CN_EN_SEARCH_BRIDGE:
        folded_cn = tuple(_fold_zh_variants(c) for c in cn_group if len(c) >= 2)
        clean_en = tuple(e.lower() for e in en_group if e)
        for ck in folded_cn:
            cn_entries.append((ck, clean_en, folded_cn))
        for ek in clean_en:
            bucket = en_map.setdefault(ek, [])
            for ck in folded_cn:
                if ck not in bucket:
                    bucket.append(ck)
    cn_entries.sort(key=lambda item: len(item[0]), reverse=True)
    return cn_entries, {k: tuple(v) for k, v in en_map.items()}


_CN_BRIDGE_ENTRIES, _EN_TO_CN_MAP = _build_cn_en_lookup()


def _is_cjk_kana_hangul_char(ch: str) -> bool:
    return (
        "\u3040" <= ch <= "\u30ff"
        or "\u3400" <= ch <= "\u4dbf"
        or "\u4e00" <= ch <= "\u9fff"
        or "\uf900" <= ch <= "\ufaff"
        or "\uac00" <= ch <= "\ud7af"
    )


def _cjk_segment(text: str, dedup: bool = False) -> str:
    if not text:
        return ""
    norm_text = _fold_zh_variants(unicodedata.normalize("NFC", text)).lower()
    tokens: List[str] = []
    for chunk in CJK_KANA_HANGUL_RUN_RE.findall(norm_text):
        if _is_cjk_kana_hangul_char(chunk[0]):
            if len(chunk) > 1:
                for i in range(len(chunk) - 1):
                    tokens.append(chunk[i : i + 2])
            for ch in chunk:
                tokens.append(ch)
        else:
            tokens.append(chunk)
    if not dedup:
        return " ".join(tokens)
    seen: Set[str] = set()
    uniq: List[str] = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return " ".join(uniq)


def _cjk_query_tokens(text: str) -> List[str]:
    tokens: List[str] = []
    seen: Set[str] = set()
    norm_text = _fold_zh_variants(unicodedata.normalize("NFC", text or "")).lower()
    for chunk in CJK_KANA_HANGUL_RUN_RE.findall(norm_text):
        if _is_cjk_kana_hangul_char(chunk[0]):
            sub = [chunk] if len(chunk) == 1 else [chunk[i : i + 2] for i in range(len(chunk) - 1)]
        else:
            sub = [chunk]
        for t in sub:
            if t not in seen:
                seen.add(t)
                tokens.append(t)
    return tokens


def _expand_cross_lang_concepts(
    core_query: str, query_tokens: List[str], max_extra: int = 16
) -> Tuple[List[str], List[List[str]]]:
    """
    Bidirectional `CN <-> EN` (+ regional TW/HK <-> CN) concept expansion with round-robin
    interleaving so multi-concept queries (e.g. `证书续期定时任务`) represent every concept fairly.
    Returns `(expanded_bridge_tokens, concept_buckets)`.
    """
    q_fold = _fold_zh_variants(unicodedata.normalize("NFC", core_query or "")).lower()
    primary_set = set(query_tokens)
    concept_buckets: List[List[str]] = []
    seen_groups: Set[Tuple[str, ...]] = set()

    if any(_is_cjk_kana_hangul_char(ch) for ch in q_fold):
        for cn_kw, en_group, cn_siblings in _CN_BRIDGE_ENTRIES:
            if cn_kw in q_fold and en_group not in seen_groups:
                seen_groups.add(en_group)
                bkt: List[str] = list(en_group)
                # Also bridge regional CN synonyms (e.g. 伺服器 -> 服务/务器, 快取 -> 缓存)
                for sib in cn_siblings[:2]:
                    if sib != cn_kw:
                        for bg in _cjk_query_tokens(sib):
                            if bg not in bkt:
                                bkt.append(bg)
                concept_buckets.append(bkt)

    for tok in query_tokens:
        if not tok or _is_cjk_kana_hangul_char(tok[0]):
            continue
        cands = [tok]
        if len(tok) > 4 and tok.endswith("s"):
            cands.append(tok[:-1])
        if len(tok) > 5 and tok.endswith("ing"):
            cands.append(tok[:-3])
        if len(tok) > 5 and tok.endswith("al"):
            cands.append(tok[:-2])
        for cand in cands:
            cn_targets = _EN_TO_CN_MAP.get(cand)
            if cn_targets and cn_targets not in seen_groups:
                seen_groups.add(cn_targets)
                cn_bkt: List[str] = []
                for cw in cn_targets[:3]:
                    for bg in _cjk_query_tokens(cw):
                        if bg not in cn_bkt:
                            cn_bkt.append(bg)
                if cn_bkt:
                    concept_buckets.append(cn_bkt)
                break

    expanded: List[str] = []
    seen_out: Set[str] = set(primary_set)
    idx = 0
    while len(expanded) < max_extra and concept_buckets:
        progressed = False
        for bkt in concept_buckets:
            if idx < len(bkt):
                progressed = True
                cand_tok = bkt[idx]
                if cand_tok and cand_tok not in seen_out:
                    seen_out.add(cand_tok)
                    expanded.append(cand_tok)
                    if len(expanded) >= max_extra:
                        break
        if not progressed:
            break
        idx += 1
    return expanded, concept_buckets


def _expand_cross_lang_tokens(
    core_query: str, query_tokens: List[str], max_extra: int = 16
) -> List[str]:
    return _expand_cross_lang_concepts(core_query, query_tokens, max_extra=max_extra)[0]


def _term_in_text(tok: str, text_lower: str) -> bool:
    if not tok or not text_lower:
        return False
    if _is_cjk_kana_hangul_char(tok[0]):
        return tok in text_lower
    return bool(re.search(rf"(?<![0-9a-z_]){re.escape(tok)}", text_lower))


_EN_CONV_QUERY_PREFIX_RE = re.compile(
    r"^(?:(?:please|can\s+you|could\s+you)\s+)?"
    r"(?:help\s+me\s+(?:to\s+)?)?"
    r"(?:"
    r"(?:search|find|check|look\s+up|query|recall|retrieve)\s+"
    r"(?:(?:all|any|my|our|the|past|previous|prior|earlier|old|stored|saved)\s+)*"
    r"(?:memories|memory|notes|records|history|discussions)\s+"
    r"(?:about|for|on|regarding|related\s+to|concerning)\s+"
    r"|"
    r"(?:search|find|look\s+up|query)\s+(?:for|about)\s+"
    r"|"
    r"what\s+(?:do\s+(?:you|we)|did\s+(?:i|we))\s+(?:remember|know|have)\s+(?:about|on|regarding)\s+"
    r"|"
    r"how\s+(?:did|do)\s+(?:we|i|you)\s+(?:fix|solve|resolve|configure|set\s+up|handle)\s+(?:the\s+|our\s+|my\s+)?"
    r"|"
    r"what\s+(?:was|is|were)\s+(?:the\s+|our\s+|my\s+)?"
    r"|"
    r"where\s+(?:is|was|are|did\s+(?:we|i)\s+(?:put|save|store))\s+(?:the\s+|our\s+|my\s+)?"
    r")",
    re.IGNORECASE,
)

_EU_CONV_QUERY_PREFIX_RE = re.compile(
    r"^[¿¡\s]*(?:"
    r"(?:cómo|como)\s+(?:(?:configuramos|arreglamos|resolvimos|hicimos|usamos)\s+(?:el\s+|la\s+|los\s+|las\s+)?)?"
    r"|(?:qué|que)\s+(?:era|es|fue)\s+(?:el\s+|la\s+)?"
    r"|(?:dónde|donde)\s+(?:está|esta|pusimos|guardamos)\s+(?:el\s+|la\s+)?"
    r"|comment\s+(?:(?:avons-nous|on\s+a|configurer|résoudre)\s+(?:le\s+|la\s+|les\s+)?)?"
    r"|où\s+(?:est|sont)\s+(?:le\s+|la\s+|les\s+)?"
    r"|wie\s+(?:(?:haben\s+wir|konfigurieren\s+wir|lösen\s+wir)\s+(?:den\s+|die\s+|das\s+)?)?"
    r"|wo\s+(?:ist|sind|liegt)\s+(?:der\s+|die\s+|das\s+)?"
    r")",
    re.IGNORECASE,
)

_JA_KO_PREFIX_RE = re.compile(r"^(?:どうやって|どのように|어떻게\s*)")
_JA_KO_SUFFIX_RE = re.compile(
    r"(?:について教えて(?:ください)?|について|に関して|とは何ですか|とは|\s*에\s*대해(?:서)?(?:\s*알려줘)?)$"
)


def _strip_cn_framing(query: str) -> str:
    q = (query or "").strip()
    if not q:
        return ""
    cleaned = re.sub(r"^[¿¡]+", "", q).strip()
    cleaned = re.sub(r"[?？.。!！]+$", "", cleaned).strip()

    en_m = _EN_CONV_QUERY_PREFIX_RE.match(cleaned)
    if en_m and cleaned[en_m.end() :].strip():
        cleaned = cleaned[en_m.end() :].strip()
    else:
        eu_m = _EU_CONV_QUERY_PREFIX_RE.match(cleaned)
        if eu_m and cleaned[eu_m.end() :].strip():
            cleaned = cleaned[eu_m.end() :].strip()

    jk_p = _JA_KO_PREFIX_RE.match(cleaned)
    if jk_p and cleaned[jk_p.end() :].strip():
        cleaned = cleaned[jk_p.end() :].strip()
    jk_s = _JA_KO_SUFFIX_RE.search(cleaned)
    if jk_s and cleaned[: jk_s.start()].strip():
        cleaned = cleaned[: jk_s.start()].strip()

    framing_phrases = [
        "帮我查一下", "帮我搜一下", "帮我找一下", "帮我看看", "请问之前关于", "请问一下",
        "查一下之前", "上次说的", "之前说的", "之前关于", "以前关于",
        "查一下", "搜一下", "找一下", "查查", "看看", "找找", "搜搜",
        "是怎么解决的", "怎么解决的", "是怎么修好的", "怎么修好的", "是怎么修的", "怎么修的",
        "是怎么弄的", "怎么弄的", "是怎么配的", "怎么配的", "放在哪了", "在哪里", "在哪儿",
        "是多少", "是什么",
        "有关的", "相关的", "的记忆", "的记录", "的讨论", "之前的", "以前的",
        "请问", "关于",
    ]
    for phrase in framing_phrases:
        cleaned = cleaned.replace(phrase, " ")
    cleaned = re.sub(r"(?:^|\s+)(?:之前|以前|请问|一下)(?=\s|$)", " ", cleaned)
    cleaned = re.sub(r"(?:记忆|记录|之前|以前|一下|吗|呢|啊|呀)$", "", cleaned.strip())
    cleaned = re.sub(r"^(?:记忆|记录|之前|以前|一下)\s+", "", cleaned.strip())
    cleaned = re.sub(r"[?？.。!！]+$", "", cleaned).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else q


def _echo_slot_diffs(slot_notes: List[str]) -> None:
    """Echo explicit old -> new slot mutations so compacted agents immediately verify changes."""
    for note in slot_notes:
        m = re.match(r"^slot\[([^\]]+)\]:\s*(.+)$", note.strip())
        if m:
            print(f"[kkmemo slot-diff] {m.group(1)}: {m.group(2)}")


def _find_matching_entity(
    entities: List[Dict[str, Any]], target: str
) -> Optional[Dict[str, Any]]:
    """Resolve an entity by title, slug, or alias/id/ssh_alias/host/hostname slot."""
    t_clean = target.strip().lower()
    t_slug = slugify(target)
    for ent in entities:
        if ent["slug"] == t_slug or ent["title"].lower() == t_clean:
            return ent
    alias_keys = {"alias", "aliases", "slug", "id", "ssh_alias", "host", "hostname"}
    for ent in entities:
        for sk, sv, _, _ in ent.get("slots") or []:
            if sk.lower() in alias_keys:
                tokens = [
                    x.strip().strip("`").lower()
                    for x in re.split(r"[,;/|\s]+", sv)
                    if x.strip()
                ]
                if t_clean in tokens or t_slug in [slugify(x) for x in tokens]:
                    return ent
    return None


def _count_active_topic_items(
    repo_root: Path, topic_slug: str, exclude_path: Optional[Path] = None
) -> int:
    cnt = 0
    for sub_dir in ("01-state/projects", "02-playbooks"):
        base = repo_root / sub_dir
        if not base.exists():
            continue
        for p in base.glob("*.md"):
            if p.name.startswith(".") or p.name.lower() == "readme.md":
                continue
            if exclude_path is not None and p.resolve() == exclude_path.resolve():
                continue
            meta, _ = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            sc = slugify(str(meta.get("scope") or "general"))
            tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            tag_slugs = {slugify(str(t)) for t in tags if str(t).strip()}
            if sc == topic_slug or topic_slug in tag_slugs:
                cnt += 1
    return cnt


def normalize_scope(
    raw_scope: Optional[str],
    repo_root: Path,
    allow_new: bool = False,
    exclude_path: Optional[Path] = None,
) -> Tuple[str, Optional[str]]:
    """
    Normalize a raw scope into one of the 9 Canonical Seed Scopes (or custom/auto-grouped scopes):
    Returns `(resolved_scope, preserved_tag_or_none)`.
    """
    s = slugify(raw_scope or "general")
    if s in ("steward", "advisor") or (s in STRUCTURAL_TAGS and s not in CANONICAL_SCOPES):
        return "general", s
    cfg = _load_repo_config(repo_root)
    custom_raw = cfg.get("custom_scopes") or []
    custom_scopes = {
        slugify(str(x))
        for x in custom_raw
        if str(x).strip()
        and slugify(str(x)) not in ("steward", "advisor")
        and (slugify(str(x)) in CANONICAL_SCOPES or slugify(str(x)) not in STRUCTURAL_TAGS)
    }

    if s in CANONICAL_SCOPES or s in custom_scopes:
        return s, None

    if allow_new:
        cfg_path = repo_root / "99-system" / "config.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        updated_custom = sorted(custom_scopes | {s})
        cfg["schema_version"] = SCHEMA_VERSION
        cfg.setdefault("language", "auto")
        cfg.setdefault("timezone", "auto")
        cfg.setdefault("auto_harvest_on_sync", True)
        cfg.setdefault("auto_check_updates", True)
        cfg.setdefault("update_check_interval_days", DEFAULT_UPDATE_CHECK_INTERVAL_DAYS)
        cfg.setdefault("handoff_ttl_days", DEFAULT_HANDOFF_TTL_DAYS)
        cfg.setdefault("project_ttl_days", DEFAULT_PROJECT_TTL_DAYS)
        cfg.setdefault("inbox_ttl_days", DEFAULT_INBOX_TTL_DAYS)
        cfg.setdefault("handoff_immunity_floor", DEFAULT_HANDOFF_IMMUNITY_FLOOR)
        cfg.setdefault("project_immunity_floor", DEFAULT_PROJECT_IMMUNITY_FLOOR)
        cfg["custom_scopes"] = updated_custom
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return s, None

    if s in SCOPE_SYNONYMS:
        return SCOPE_SYNONYMS[s], s

    if s not in STRUCTURAL_TAGS and _count_active_topic_items(repo_root, s, exclude_path=exclude_path) >= AUTO_TOPIC_THRESHOLD:
        return s, None

    return "general", s


def _promote_topic_scopes(repo_root: Path) -> List[str]:
    """
    Auto Topic Grouping & Structural Scope Self-Heal:
      1) Repair any active project/playbook carrying a non-canonical structural tag in `scope:` (e.g. `projects`).
      2) When >= 3 active projects/playbooks share a non-structural topic tag parked in `scope: "general"`,
         promote their `scope` to that topic.
    """
    tag_docs: Dict[str, List[Path]] = {}
    repaired_structural = False
    for sub_dir in ("01-state/projects", "02-playbooks"):
        base = repo_root / sub_dir
        if not base.exists():
            continue
        for p in sorted(base.glob("*.md")):
            if p.name.startswith(".") or p.name.lower() == "readme.md":
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, _ = parse_frontmatter(raw)
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            sc = slugify(str(meta.get("scope") or "general"))
            if sc in STRUCTURAL_TAGS and sc not in CANONICAL_SCOPES:
                repaired = _update_frontmatter_keys(raw, {"scope": 'scope: "general"'})
                if repaired != raw:
                    p.write_text(repaired, encoding="utf-8")
                    repaired_structural = True
                sc = "general"
            tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            topics = {slugify(str(t)) for t in tags if str(t).strip()}
            if sc not in STRUCTURAL_TAGS:
                topics.add(sc)
            for tp in topics:
                if tp and tp not in STRUCTURAL_TAGS and tp not in SCOPE_SYNONYMS:
                    tag_docs.setdefault(tp, []).append(p)

    promoted_scopes: List[str] = ["general"] if repaired_structural else []
    for tp, paths in sorted(tag_docs.items()):
        if len(paths) >= AUTO_TOPIC_THRESHOLD:
            changed_any = False
            for p in paths:
                raw = p.read_text(encoding="utf-8", errors="replace")
                meta, _ = parse_frontmatter(raw)
                if slugify(str(meta.get("scope") or "general")) == "general":
                    updated = _update_frontmatter_keys(raw, {"scope": f'scope: "{tp}"'})
                    p.write_text(updated, encoding="utf-8")
                    changed_any = True
            if changed_any:
                promoted_scopes.append(tp)
    return promoted_scopes


def _is_sparse_checkout(repo_root: Path) -> bool:
    if (repo_root / ".git" / "info" / "sparse-checkout").exists():
        return True
    res = subprocess.run(
        ["git", "config", "--bool", "core.sparseCheckout"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return res.returncode == 0 and res.stdout.strip().lower() == "true"


def _git_add_safe(repo_root: Path, paths: Optional[List[str]] = None) -> None:
    is_sparse = _is_sparse_checkout(repo_root)
    if paths is None:
        if is_sparse:
            r = subprocess.run(
                ["git", "add", "--sparse", "-A"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if r.returncode == 0:
                return
        subprocess.run(["git", "add", "-A"], cwd=repo_root, check=True)
    else:
        if is_sparse:
            r = subprocess.run(
                ["git", "add", "--sparse", "--", *paths],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if r.returncode == 0:
                return
        subprocess.run(["git", "add", "--", *paths], cwd=repo_root, check=True)


def _load_previous_catalog(catalog_path: Path) -> List[Dict[str, Any]]:
    if not catalog_path.exists():
        return []
    out: List[Dict[str, Any]] = []
    try:
        for line in catalog_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        pass
    return out


# ---------------------------------------------------------------------------
# Catalog & SQLite FTS5 Index Builder (+ Stale Reference Cascade)
# ---------------------------------------------------------------------------

def build_catalog_and_stats(repo_root: Path) -> Dict[str, Any]:
    """
    Scan 01-state, 02-playbooks, 03-episodes, and 04-inbox.
    Preserves existing EPISODE entries whose file is not materialized on disk whenever
    `03-episodes/` is absent OR Git `core.sparseCheckout` is enabled (preventing 700+
    episode wipeout when a sparse-checkout agent creates `03-episodes/<bot>/...`).
    Computes `stale_refs` when `[[entity]]` mutations postdate dependent projects/playbooks.
    Writes `99-system/catalog.jsonl` and builds SQLite FTS5 index `99-system/.kkmemo_fts.db`.
    """
    sys_dir = repo_root / "99-system"
    sys_dir.mkdir(parents=True, exist_ok=True)
    catalog_path = sys_dir / "catalog.jsonl"
    fts_path = sys_dir / ".kkmemo_fts.db"
    prev_entries = _load_previous_catalog(catalog_path)

    entity_ts_map = _collect_entity_timestamps(repo_root)

    # Load incremental FTS5 metadata cache (`PRAGMA user_version = 2`) to skip re-reading/re-segmenting
    # thousands of unchanged `03-episodes/` files on every `slot`/`remember`/`compile` call.
    cached_fts_meta: Dict[str, Tuple[int, int, Dict[str, Any]]] = {}
    fts_incremental_ok = False
    if fts_path.is_file() and not fts_path.is_symlink():
        try:
            with contextlib.closing(sqlite3.connect(str(fts_path))) as conn_ro:
                u_ver = int(conn_ro.execute("PRAGMA user_version").fetchone()[0] or 0)
                if u_ver == 2:
                    tbls = {
                        r[0]
                        for r in conn_ro.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    }
                    if "docs_fts" in tbls and "docs_meta" in tbls:
                        for m_path, m_mtime, m_size, m_json in conn_ro.execute(
                            "SELECT path, mtime_ns, size, entry_json FROM docs_meta"
                        ).fetchall():
                            cached_fts_meta[str(m_path)] = (
                                int(m_mtime),
                                int(m_size),
                                json.loads(str(m_json)),
                            )
                        fts_incremental_ok = True
        except Exception:
            cached_fts_meta = {}
            fts_incremental_ok = False

    catalog_entries: List[Dict[str, Any]] = []
    body_cache_by_path: Dict[str, str] = {}
    file_sig_by_path: Dict[str, Tuple[int, int]] = {}
    dirty_fts_paths: Set[str] = set()
    seen_paths: Set[str] = set()

    counts_by_layer: Dict[str, int] = {"STATE": 0, "PLAYBOOK": 0, "EPISODE": 0, "INBOX": 0}
    ep_by_source: Dict[str, int] = {}
    pb_by_kind: Dict[str, int] = {}
    state_by_category: Dict[str, int] = {}
    inbox_by_bucket: Dict[str, int] = {}

    for folder in SCAN_ROOTS:
        base = repo_root / folder
        if not base.exists() or base.is_symlink():
            continue
        for fpath in sorted(base.rglob("*.md")):
            if fpath.is_symlink() or fpath.name.startswith(".") or fpath.name.lower() == "readme.md":
                continue
            if folder == "04-inbox" and fpath.name.startswith("conflict-"):
                continue
            try:
                st = fpath.stat()
            except OSError:
                continue
            rel_path = fpath.relative_to(repo_root).as_posix()
            seen_paths.add(rel_path)
            layer = classify_layer(rel_path)
            parts = Path(rel_path).parts
            sig = (int(st.st_mtime_ns), int(st.st_size))
            file_sig_by_path[rel_path] = sig

            # Fast path for unchanged historical episodes (never participate in stale_refs)
            if fts_incremental_ok and layer == "EPISODE":
                hit_ep = cached_fts_meta.get(rel_path)
                if hit_ep is not None and (hit_ep[0], hit_ep[1]) == sig:
                    counts_by_layer[layer] = counts_by_layer.get(layer, 0) + 1
                    if len(parts) >= 2:
                        ep_by_source[parts[1]] = ep_by_source.get(parts[1], 0) + 1
                    catalog_entries.append(hit_ep[2])
                    continue

            try:
                raw_text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            counts_by_layer[layer] = counts_by_layer.get(layer, 0) + 1
            meta, body = parse_frontmatter(raw_text)
            body_cache_by_path[rel_path] = body
            kind = str(meta.get("kind") or meta.get("type") or "")

            if layer == "EPISODE" and len(parts) >= 2:
                src_b = parts[1]
                ep_by_source[src_b] = ep_by_source.get(src_b, 0) + 1
            elif layer == "PLAYBOOK":
                k_name = kind or ("adr" if fpath.name.startswith("adr-") else "sop")
                pb_by_kind[k_name] = pb_by_kind.get(k_name, 0) + 1
            elif layer == "STATE" and len(parts) >= 2:
                cat = parts[1]
                state_by_category[cat] = state_by_category.get(cat, 0) + 1
            elif layer == "INBOX":
                bkt = str(meta.get("candidate_type") or "pending")
                inbox_by_bucket[bkt] = inbox_by_bucket.get(bkt, 0) + 1

            title = str(meta.get("title") or extract_first_heading(body, fpath.stem))
            recorded_at = str(
                meta.get("updated_at")
                or meta.get("recorded_at")
                or meta.get("created_at")
                or meta.get("date")
                or ""
            )
            source = str(
                meta.get("source")
                or (parts[1] if layer == "EPISODE" and len(parts) >= 2 else layer.lower())
            )
            scope = slugify(str(meta.get("scope") or "general"))
            tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(tags, str):
                tags = [tags]
            related = extract_wikilinks(body)
            summary = str(meta.get("summary") or "")
            if not summary:
                clean_lines = [
                    ln.strip()
                    for ln in body.splitlines()
                    if ln.strip() and not ln.strip().startswith(("#", ">", "---", "|", "`"))
                ]
                summary = clean_lines[0][:160] if clean_lines else title

            # Detect entity/project mutation cascade (stale_refs)
            stale_refs: List[str] = []
            status_val = str(meta.get("status") or "active").lower()
            if (
                related
                and status_val not in RETIRED_STATUSES
                and (rel_path.startswith("01-state/projects/") or layer == "PLAYBOOK")
            ):
                doc_dt = _parse_dt_safe(recorded_at)
                self_slug = slugify(fpath.stem)
                for ref in related:
                    ref_slug = slugify(ref)
                    if ref_slug == self_slug:
                        continue
                    ref_ts_str = entity_ts_map.get(ref_slug) or entity_ts_map.get(ref.lower())
                    ref_dt = _parse_dt_safe(ref_ts_str)
                    if ref_dt and doc_dt and ref_dt > doc_dt:
                        stale_refs.append(ref)

            entry_obj: Dict[str, Any] = {
                "id": str(meta.get("id") or fpath.stem),
                "path": rel_path,
                "layer": layer,
                "kind": kind or layer.lower(),
                "scope": scope,
                "source": source,
                "status": str(meta.get("status") or "active"),
                "title": title,
                "recorded_at": recorded_at,
                "mentions": int(meta.get("mentions") or 1) if layer == "INBOX" else 0,
                "tags": tags,
                "summary": summary,
            }
            if related:
                entry_obj["related"] = related
            if stale_refs:
                entry_obj["stale_refs"] = stale_refs
            catalog_entries.append(entry_obj)
            if fts_incremental_ok:
                prev_hit = cached_fts_meta.get(rel_path)
                if prev_hit is None or (prev_hit[0], prev_hit[1]) != sig or prev_hit[2] != entry_obj:
                    dirty_fts_paths.add(rel_path)

    ep_dir_present = (repo_root / "03-episodes").exists()
    preserve_unmaterialized_ep = (not ep_dir_present) or _is_sparse_checkout(repo_root)
    if preserve_unmaterialized_ep and prev_entries:
        for old_e in prev_entries:
            old_p = str(old_e.get("path") or "")
            if (
                old_e.get("layer") == "EPISODE"
                and old_p
                and old_p not in seen_paths
                and not (repo_root / old_p).exists()
            ):
                seen_paths.add(old_p)
                catalog_entries.append(old_e)
                counts_by_layer["EPISODE"] = counts_by_layer.get("EPISODE", 0) + 1
                src = str(old_e.get("source") or "unknown")
                ep_by_source[src] = ep_by_source.get(src, 0) + 1
                body_cache_by_path[old_p] = str(old_e.get("summary") or "")
                file_sig_by_path[old_p] = (-1, -1)
                if fts_incremental_ok:
                    prev_hit = cached_fts_meta.get(old_p)
                    if prev_hit is None or (prev_hit[0], prev_hit[1]) != (-1, -1) or prev_hit[2] != old_e:
                        dirty_fts_paths.add(old_p)

    catalog_entries.sort(key=lambda e: str(e.get("path") or ""))
    entry_by_path: Dict[str, Dict[str, Any]] = {str(e["path"]): e for e in catalog_entries}

    with open(catalog_path, "w", encoding="utf-8") as fp:
        for entry in catalog_entries:
            fp.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _make_fts_row(entry: Dict[str, Any], body_txt: str) -> Tuple[Any, ...]:
        tags_str = " ".join(str(t) for t in (entry.get("tags") or []))
        rel_str = ", ".join(entry.get("related") or [])
        stale_str = ", ".join(entry.get("stale_refs") or [])
        return (
            entry["path"],
            entry["layer"],
            entry["source"],
            entry["status"],
            entry.get("recorded_at", ""),
            entry.get("scope", "general"),
            entry.get("kind", ""),
            entry["title"],
            entry["summary"],
            rel_str,
            stale_str,
            body_txt,
            _cjk_segment(entry["title"]),
            _cjk_segment(tags_str),
            _cjk_segment(entry["summary"]),
            _cjk_segment(body_txt),
        )

    deleted_fts_paths = set(cached_fts_meta.keys()) - seen_paths if fts_incremental_ok else set()
    if fts_incremental_ok:
        if dirty_fts_paths or deleted_fts_paths:
            try:
                with contextlib.closing(sqlite3.connect(str(fts_path))) as conn:
                    paths_to_remove = sorted(deleted_fts_paths | dirty_fts_paths)
                    conn.executemany(
                        "DELETE FROM docs_fts WHERE path = ?",
                        [(p_rm,) for p_rm in paths_to_remove],
                    )
                    conn.executemany(
                        "DELETE FROM docs_meta WHERE path = ?",
                        [(p_rm,) for p_rm in paths_to_remove],
                    )
                    fts_upserts = []
                    meta_upserts = []
                    for d_p in sorted(dirty_fts_paths):
                        ent = entry_by_path.get(d_p)
                        if ent is None:
                            continue
                        b_txt = body_cache_by_path.get(d_p, "")
                        m_ns, m_sz = file_sig_by_path.get(d_p, (-1, -1))
                        fts_upserts.append(_make_fts_row(ent, b_txt))
                        meta_upserts.append((d_p, m_ns, m_sz, json.dumps(ent, ensure_ascii=False)))
                    if fts_upserts:
                        conn.executemany(
                            "INSERT INTO docs_fts ("
                            "path, layer, source, status, recorded_at, scope, kind, "
                            "title_disp, summary_disp, related, stale_refs, body_raw, "
                            "title_seg, tags_seg, summary_seg, body_seg"
                            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            fts_upserts,
                        )
                        conn.executemany(
                            "INSERT OR REPLACE INTO docs_meta (path, mtime_ns, size, entry_json) VALUES (?, ?, ?, ?)",
                            meta_upserts,
                        )
                    if len(deleted_fts_paths) >= 20:
                        conn.execute("INSERT INTO docs_fts(docs_fts) VALUES('optimize')")
                    conn.commit()
                    if len(deleted_fts_paths) >= 20:
                        conn.execute("VACUUM")
                _chmod_private(fts_path)
            except Exception:
                fts_incremental_ok = False

    # Full atomic FTS5 rebuild on initial creation, schema upgrade (`user_version < 2`), or recovery
    if not fts_incremental_ok:
        tmp_fts = sys_dir / f".kkmemo_fts.db.tmp.{os.getpid()}"
        try:
            if tmp_fts.exists():
                tmp_fts.unlink()
            for entry in catalog_entries:
                rel_p = str(entry["path"])
                if rel_p not in body_cache_by_path:
                    fp_disk = repo_root / rel_p
                    if fp_disk.is_file() and not fp_disk.is_symlink():
                        try:
                            _, b_parsed = parse_frontmatter(fp_disk.read_text(encoding="utf-8", errors="replace"))
                            body_cache_by_path[rel_p] = b_parsed
                        except OSError:
                            body_cache_by_path[rel_p] = str(entry.get("summary") or "")
                    else:
                        body_cache_by_path[rel_p] = str(entry.get("summary") or "")
            with contextlib.closing(sqlite3.connect(str(tmp_fts))) as conn:
                conn.execute("PRAGMA user_version = 2")
                conn.execute(
                    "CREATE TABLE docs_meta ("
                    "path TEXT PRIMARY KEY, mtime_ns INTEGER NOT NULL, size INTEGER NOT NULL, entry_json TEXT NOT NULL"
                    ")"
                )
                conn.execute(
                    "CREATE VIRTUAL TABLE docs_fts USING fts5("
                    "path UNINDEXED, layer UNINDEXED, source UNINDEXED, status UNINDEXED, "
                    "recorded_at UNINDEXED, scope UNINDEXED, kind UNINDEXED, "
                    "title_disp UNINDEXED, summary_disp UNINDEXED, related UNINDEXED, stale_refs UNINDEXED, body_raw UNINDEXED, "
                    "title_seg, tags_seg, summary_seg, body_seg, "
                    "tokenize='unicode61'"
                    ")"
                )
                rows_to_insert = []
                meta_to_insert = []
                for entry in catalog_entries:
                    rel_p = entry["path"]
                    body_txt = body_cache_by_path.get(rel_p, "")
                    m_ns, m_sz = file_sig_by_path.get(rel_p, (-1, -1))
                    rows_to_insert.append(_make_fts_row(entry, body_txt))
                    meta_to_insert.append((rel_p, m_ns, m_sz, json.dumps(entry, ensure_ascii=False)))
                conn.executemany(
                    "INSERT INTO docs_fts ("
                    "path, layer, source, status, recorded_at, scope, kind, "
                    "title_disp, summary_disp, related, stale_refs, body_raw, "
                    "title_seg, tags_seg, summary_seg, body_seg"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    rows_to_insert,
                )
                conn.executemany(
                    "INSERT INTO docs_meta (path, mtime_ns, size, entry_json) VALUES (?, ?, ?, ?)",
                    meta_to_insert,
                )
                conn.commit()
            _chmod_private(tmp_fts)
            os.replace(tmp_fts, fts_path)
            _chmod_private(fts_path)
        except Exception:
            try:
                if tmp_fts.exists():
                    tmp_fts.unlink()
            except OSError:
                pass

    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stats = {
        "generated_at": now_iso,
        "total_documents": len(catalog_entries),
        "counts_by_layer": counts_by_layer,
        "ep_by_source": ep_by_source,
        "pb_by_kind": pb_by_kind,
        "state_by_category": state_by_category,
        "inbox_by_bucket": inbox_by_bucket,
    }
    return {"stats": stats, "entries": catalog_entries}


# ---------------------------------------------------------------------------
# Singleton & Excerpt Rendering Helpers
# ---------------------------------------------------------------------------

def _strip_empty_tables_and_orphans(raw_lines: List[str]) -> List[str]:
    filtered: List[str] = []
    for ln in raw_lines:
        s = ln.strip()
        if not s or s.startswith((">", "---")):
            continue
        if (
            PLACEHOLDER_LINE_RE.match(s)
            or "*(空白待建立" in s
            or "*(暂无活跃待办)*" in s
            or "*(暂无注册的后台自动化任务)*" in s
            or "*(Empty" in s
            or "*(No active tasks)*" in s
            or "*(No registered background automations)*" in s
            or "*(No scheduled automations)*" in s
        ):
            continue
        filtered.append(ln)

    no_empty_tables: List[str] = []
    i = 0
    while i < len(filtered):
        cur = filtered[i].strip()
        nxt = filtered[i + 1].strip() if i + 1 < len(filtered) else ""
        if cur.startswith("|") and nxt.startswith("|") and ":---" in nxt:
            after = filtered[i + 2].strip() if i + 2 < len(filtered) else ""
            if not after.startswith("|"):
                i += 2
                continue
        no_empty_tables.append(filtered[i])
        i += 1

    demoted: List[str] = [
        ("#### " + ln[3:]) if ln.startswith("## ") else ln
        for ln in no_empty_tables
    ]

    def _heading_level(line: str) -> int:
        m = re.match(r"^(#{2,6})\s+", line.strip())
        return len(m.group(1)) if m else 0

    changed = True
    cur_lines = demoted
    while changed:
        changed = False
        kept: List[str] = []
        for idx, ln in enumerate(cur_lines):
            lvl = _heading_level(ln)
            if lvl > 0:
                next_lvl = _heading_level(cur_lines[idx + 1]) if idx + 1 < len(cur_lines) else 99
                if idx == len(cur_lines) - 1 or (next_lvl > 0 and next_lvl <= lvl):
                    changed = True
                    continue
            kept.append(ln)
        cur_lines = kept
    return cur_lines


def _extract_entry_titles(lines: List[str]) -> List[str]:
    titles: List[str] = []
    seen: Set[str] = set()
    header_col_names = {
        "任务 ID",
        "任务 ID (id)",
        "槽位键 (slot)",
        "事项 / 项目 (focus)",
        "Task ID",
        "ID",
        "ID (id)",
        "Slot",
        "Slot (slot)",
        "Workstream",
        "Workstream (focus)",
    }
    for ln in lines:
        s = ln.strip()
        m_h = re.match(
            r"^#{3,5}\s+(?:\[[0-9-]{10}\]\s+)?(.+?)(?:\s+\(`source:[^)]+\))?$", s
        )
        if m_h:
            t = m_h.group(1).strip()
            if t and t not in seen:
                seen.add(t)
                titles.append(t)
            continue
        if s.startswith("|") and ":---" not in s:
            cols = _split_md_table_row(s)
            if cols:
                t = re.sub(r"[*`]", "", cols[0]).strip()
                if t and t not in header_col_names and t not in seen:
                    seen.add(t)
                    titles.append(t)
    return titles


def _extract_sort_ts(fpath: Path, meta: Dict[str, Any]) -> str:
    for k in ("updated_at", "recorded_at", "created_at", "date"):
        val = meta.get(k)
        if val:
            return str(val)
    try:
        return dt.datetime.fromtimestamp(fpath.stat().st_mtime, tz=dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    except OSError:
        return ""


TASKS_SECTION_HEADER_EN = (
    "## 2. Active Schedule & Tasks\n\n"
    "| Task ID | Title | Type | Steward | Expires | Reminders | Details |\n"
    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
)
TASKS_SECTION_HEADER = TASKS_SECTION_HEADER_EN
TASKS_EMPTY_ROW_EN = "| *(No active tasks)* | - | - | - | - | - | - |"
TASKS_EMPTY_ROW = TASKS_EMPTY_ROW_EN
TASKS_SEC2_RE = re.compile(
    r"(##\s+2\.\s+(?:跨会话|Active\s+(?:Schedule\s*&\s*)?Tasks|Schedule\s*&\s*Tasks)[^\n]*\n+(?:\|[^\n]*\n\|[^\n]*\n))([\s\S]*?)(?=\n##\s+(?!2\.)|\Z)"
)

AUTOMATIONS_EMPTY_ROW_EN = "| *(No scheduled automations)* | - | - | - | - | - | - | - |"
AUTOMATIONS_EMPTY_ROW = AUTOMATIONS_EMPTY_ROW_EN


def _tasks_section_header(ui_skeleton: str = "en") -> str:
    _ = ui_skeleton
    return TASKS_SECTION_HEADER_EN


def _tasks_empty_row(ui_skeleton: str = "en") -> str:
    _ = ui_skeleton
    return TASKS_EMPTY_ROW_EN


def _automations_empty_row(ui_skeleton: str = "en") -> str:
    _ = ui_skeleton
    return AUTOMATIONS_EMPTY_ROW_EN


def _history_section_header(ui_skeleton: str = "en", is_handoff: bool = False) -> str:
    _ = ui_skeleton
    if is_handoff:
        return (
            "## Change History\n\n"
            "| valid_from | valid_until | Agent | Handoff Summary |\n"
            "| :--- | :--- | :--- | :--- |"
        )
    return (
        "## Change History\n\n"
        "| valid_from | valid_until | Change Summary | Source Agent |\n"
        "| :--- | :--- | :--- | :--- |"
    )


def _agent_matches_owner(owner_val: str, agent_name: str) -> bool:
    o = (owner_val or "").strip().strip("`").lower()
    a = (agent_name or "").strip().strip("`").lower()
    if not o or o == "-" or not a:
        return False
    return o == a or o.startswith(a + "/") or a.startswith(o + "/")


def _parse_task_row(line: str) -> Optional[Dict[str, str]]:
    """Parse either a 7-column v5.1 task row or a 5-column legacy v5.0 task row."""
    s = line.strip()
    if (
        not s.startswith("|")
        or ":---" in s
        or "任务 ID" in s
        or "Task ID" in s
        or "暂无活跃待办" in s
        or "No active tasks" in s
        or "*(Empty" in s
    ):
        return None
    cols = _split_md_table_row(s)
    if len(cols) >= 7:
        return {
            "id": re.sub(r"[*`]", "", cols[0]).strip(),
            "title": re.sub(r"^`(.*)`$", r"\1", cols[1].strip()).strip(),
            "kind": re.sub(r"[*`]", "", cols[2]).strip() or "TODO",
            "steward": re.sub(r"[*`]", "", cols[3]).strip() or "-",
            "expires": re.sub(r"[*`]", "", cols[4]).strip() or "-",
            "nudge_state": re.sub(r"[*`]", "", cols[5]).strip() or "nudges:0/2",
            "content": cols[6].strip(),
            "line": s,
        }
    if len(cols) >= 5:
        prio = re.sub(r"[*`]", "", cols[2]).strip()
        st = re.sub(r"[*`]", "", cols[3]).strip()
        kind = "AWAY" if st == "AWAY" else ("P0" if prio == "P0" else (st or "TODO"))
        return {
            "id": re.sub(r"[*`]", "", cols[0]).strip(),
            "title": re.sub(r"^`(.*)`$", r"\1", cols[1].strip()).strip(),
            "kind": kind,
            "steward": "-",
            "expires": "-",
            "nudge_state": "nudges:0/2",
            "content": cols[4].strip(),
            "line": s,
        }
    return None


def _format_task_row(t: Dict[str, str]) -> str:
    esc_title = (t.get("title") or "").replace("|", "\\|").replace("\n", " ").strip()
    esc_content = (t.get("content") or "").replace("|", "\\|").replace("\n", " ").strip()
    kind = (t.get("kind") or "TODO").strip()
    steward = (t.get("steward") or "-").strip() or "-"
    expires = (t.get("expires") or "-").strip() or "-"
    nudge = (t.get("nudge_state") or "nudges:0/2").strip() or "nudges:0/2"
    return f"| `{t['id']}` | `{esc_title}` | `{kind}` | `{steward}` | `{expires}` | `{nudge}` | {esc_content} |"


def _nudge_count_from_state(nudge_state: str) -> int:
    m = re.match(r"^nudges:(\d+)/", (nudge_state or "").strip().lower())
    return int(m.group(1)) if m else 0


def _is_task_nudge_suppressed(nudge_state: str, today: str) -> Tuple[bool, str]:
    ns = (nudge_state or "nudges:0/2").strip()
    ns_l = ns.lower()
    if ns_l == "muted":
        return True, "muted"
    if ns_l.startswith("snooze:"):
        until_d = ns.split(":", 1)[1].strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", until_d) and until_d > today:
            return True, f"snoozed until {until_d}"
        return False, ""
    if _nudge_count_from_state(ns) >= 2:
        return True, "2-strike cap reached (2/2)"
    return False, ""


def _evict_expired_handoff_tasks(handoff_path: Path, ref_now: dt.datetime) -> List[str]:
    """Auto-evict tasks whose `expires` date (`YYYY-MM-DD`) is strictly `< today` (owner timezone)."""
    if not handoff_path.exists():
        return []
    today = ref_now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(ref_now)
    raw = handoff_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(handoff_path.parent.parent)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    main_part, hist_rows = _split_history_table(raw)
    m_sec2 = TASKS_SEC2_RE.search(main_part)
    if not m_sec2:
        return []

    t_body = m_sec2.group(2)
    kept_rows: List[str] = []
    evicted: List[Dict[str, str]] = []
    for ln in t_body.splitlines():
        ln_s = ln.strip()
        if not ln_s.startswith("|"):
            continue
        parsed = _parse_task_row(ln_s)
        if not parsed:
            continue
        exp = parsed["expires"]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", exp) and exp < today:
            evicted.append(parsed)
        else:
            kept_rows.append(_format_task_row(parsed))

    if not evicted:
        return []

    if not kept_rows:
        kept_rows.append(_tasks_empty_row(doc_ui))

    new_sec2 = _tasks_section_header(doc_ui) + "\n" + "\n".join(kept_rows) + "\n"
    updated_main = main_part[: m_sec2.start()] + new_sec2 + main_part[m_sec2.end() :]
    updated_main = _update_frontmatter_keys(updated_main, {"updated_at": f'updated_at: "{iso_now}"'})

    new_hist = list(hist_rows)
    for ev in reversed(evicted):
        note = f"[Auto-Expired] {ev['id']} {ev['title']} (expired {ev['expires']})".replace("|", "/")
        new_hist.insert(0, f"| `{today}` | `{today}` | `auto-expiry` | {note} |")
    new_hist = new_hist[:MAX_HISTORY_ROWS]

    hist_header = _history_section_header(doc_ui, is_handoff=True)
    handoff_path.write_text(
        updated_main.rstrip() + "\n\n" + hist_header + "\n" + "\n".join(new_hist) + "\n",
        encoding="utf-8",
    )
    return [ev["id"] for ev in evicted]


def _is_automation_header_or_empty(line: str) -> bool:
    s = line.strip()
    if (
        not s.startswith("|")
        or ":---" in s
        or PLACEHOLDER_LINE_RE.match(s)
        or "暂无注册的后台自动化任务" in s
        or "No registered background automations" in s
        or "No scheduled automations" in s
    ):
        return True
    cols = _split_md_table_row(s)
    if len(cols) >= 6:
        c0 = re.sub(r"[*`]", "", cols[0]).split("(")[0].strip().lower()
        c2 = re.sub(r"[*`]", "", cols[2]).split("(")[0].strip().lower()
        if c0 in ("id", "任务 id") and c2 in ("schedule", "周期/触发"):
            return True
    return False


def _is_workstream_header_or_empty(line: str) -> bool:
    s = line.strip()
    if (
        not s.startswith("|")
        or ":---" in s
        or PLACEHOLDER_LINE_RE.match(s)
        or "空白待建立" in s
        or "*(Empty" in s
    ):
        return True
    cols = _split_md_table_row(s)
    if len(cols) >= 5:
        c0 = re.sub(r"[*`]", "", cols[0]).split("(")[0].strip().lower()
        c2 = re.sub(r"[*`]", "", cols[2]).split("(")[0].strip().lower()
        if c0 in ("workstream", "事项 / 项目") and (
            c2 in ("last agent", "agent", "最近执勤", "updated", "更新时间")
        ):
            return True
    return False


def _ensure_automations_file(
    auto_path: Path, today: str, iso_now: str, ui_skeleton: Optional[str] = None
) -> None:
    _ = ui_skeleton
    if auto_path.exists():
        return
    auto_path.parent.mkdir(parents=True, exist_ok=True)
    auto_path.write_text(
        "\n".join(
            [
                "---",
                'id: "state-automations"',
                "layer: STATE",
                "type: automation",
                'title: "Scheduled Automations"',
                "status: active",
                "locked: true",
                "confidence: high",
                'source: "system-init"',
                f'recorded_at: "{iso_now}"',
                f'updated_at: "{iso_now}"',
                f'valid_from: "{today}"',
                "valid_until: null",
                'topic_tags: ["automations", "cron", "locked"]',
                'summary: "Shared lock table for scheduled cron jobs and background agents to prevent duplicate runs."',
                "---",
                "",
                "# Scheduled Automations",
                "",
                "> **🔒 Runner Lock**: Check this table before creating any cron job or background timer. Never duplicate an ID already `running` or `transferring` under another runner; pass `--force-takeover` only on explicit user handoff and stop the old trigger.",
                "",
                "## 1. Scheduled Automations",
                "",
                "| ID | Automation | Schedule | Trigger | Runner | Status | Updated | Notes |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                AUTOMATIONS_EMPTY_ROW_EN,
                "",
                "## Change History",
                "",
                "| valid_from | valid_until | Change Summary | Source Agent |",
                "| :--- | :--- | :--- | :--- |",
                f"| `{today}` | `present` | Initialized scheduled automations lock table | `system-init` |",
                "",
            ]
        ),
        encoding="utf-8",
    )


def _parse_automations_file(auto_path: Path) -> List[Dict[str, str]]:
    if not auto_path.exists():
        return []
    raw = auto_path.read_text(encoding="utf-8", errors="replace")
    _, body = parse_frontmatter(raw)
    main_part, _ = _split_history_table(body)
    items: List[Dict[str, str]] = []
    for ln in main_part.splitlines():
        s = ln.strip()
        if _is_automation_header_or_empty(s):
            continue
        cols = _split_md_table_row(s)
        if len(cols) >= 7:
            aid = re.sub(r"[*`]", "", cols[0]).strip()
            if not aid or aid == "-":
                continue
            items.append(
                {
                    "id": aid,
                    "title": re.sub(r"^[*`]+|[*`]+$", "", cols[1].strip()).strip(),
                    "schedule": re.sub(r"[*`]", "", cols[2]).strip() or "-",
                    "host_trigger": re.sub(r"^`(.*)`$", r"\1", cols[3].strip()).strip() or "-",
                    "active_runner": re.sub(r"[*`]", "", cols[4]).strip() or "-",
                    "status": re.sub(r"[*`]", "", cols[5]).strip() or "running",
                    "updated": re.sub(r"[*`]", "", cols[6]).strip() or "-",
                    "notes": cols[7].strip() if len(cols) > 7 else "-",
                    "line": s,
                }
            )
    return items


def _format_automation_row(a: Dict[str, str]) -> str:
    esc = lambda v: (v or "-").replace("|", "\\|").replace("\n", " ").strip() or "-"
    return (
        f"| `{esc(a['id'])}` | **{esc(a['title'])}** | `{esc(a['schedule'])}` | "
        f"`{esc(a['host_trigger'])}` | `{esc(a['active_runner'])}` | `{esc(a['status'])}` | "
        f"`{esc(a['updated'])}` | {esc(a.get('notes') or '-')} |"
    )


def _parse_handoff_workstreams_and_tasks(
    handoff_path: Path,
    ref_now: dt.datetime,
    ttl_days: int,
    immunity_floor: int = DEFAULT_HANDOFF_IMMUNITY_FLOOR,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[str]]:
    """
    Parse `01-state/handoff.md` into `(active_workstreams, dormant_workstreams, task_rows)`.
    Vacation-Safe Cooling Policy:
    The most recent `immunity_floor` (default 3) workstreams are IMMUNE to time decay;
    only items ranked >= `immunity_floor` AND untouched > `ttl_days` (default 45d) cool to dormant.
    """
    if not handoff_path.exists():
        return [], [], []
    raw = handoff_path.read_text(encoding="utf-8", errors="replace")
    _, body = parse_frontmatter(raw)
    parsed_items: List[Dict[str, Any]] = []
    task_rows: List[str] = []

    m_sec1 = re.search(
        rf"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+{HISTORY_HEADING_ALT}|\Z)",
        body,
    )
    if m_sec1:
        for ln in m_sec1.group(1).splitlines():
            s = ln.strip()
            if _is_workstream_header_or_empty(s):
                continue
            cols = _split_md_table_row(s)
            if len(cols) >= 6:
                focus = re.sub(r"[*`]", "", cols[0]).strip()
                scope = slugify(re.sub(r"[*`]", "", cols[1]).strip() or "general")
                agent = re.sub(r"[*`]", "", cols[2]).strip()
                upd = re.sub(r"[*`]", "", cols[3]).strip()
                comp = cols[4].strip()
                nxt = cols[5].strip()
            elif len(cols) >= 5:
                focus = re.sub(r"[*`]", "", cols[0]).strip()
                scope = "general"
                agent = re.sub(r"[*`]", "", cols[1]).strip()
                upd = re.sub(r"[*`]", "", cols[2]).strip()
                comp = cols[3].strip()
                nxt = cols[4].strip()
            else:
                continue

            parsed_items.append(
                {
                    "focus": focus,
                    "scope": scope,
                    "agent": agent,
                    "updated": upd,
                    "completed": comp,
                    "next": nxt,
                    "line": s,
                }
            )

    min_dt = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    ranked = sorted(
        enumerate(parsed_items),
        key=lambda pair: (_parse_dt_safe(pair[1]["updated"]) or min_dt, -pair[0]),
        reverse=True,
    )
    dormant_indices: Set[int] = set()
    for rank_idx, (orig_idx, item) in enumerate(ranked):
        item_dt = _parse_dt_safe(item["updated"])
        if rank_idx >= immunity_floor and _age_days(item_dt, ref_now) > ttl_days:
            dormant_indices.add(orig_idx)

    active_ws = [it for idx, it in enumerate(parsed_items) if idx not in dormant_indices]
    dormant_ws = [it for idx, it in enumerate(parsed_items) if idx in dormant_indices]

    m_sec2 = re.search(r"##\s+2\.[^\n]*\n+([\s\S]*?)(?=\n##\s+(?!2\.)|\Z)", body)
    if m_sec2:
        for ln in m_sec2.group(1).splitlines():
            s = ln.strip()
            if (
                not s.startswith("|")
                or ":---" in s
                or "任务 ID" in s
                or "Task ID" in s
                or "暂无活跃待办" in s
                or "No active tasks" in s
                or "*(Empty" in s
            ):
                continue
            task_rows.append(s)

    return active_ws, dormant_ws, task_rows


def _render_md_excerpt(
    fpath: Path,
    repo_root: Path,
    max_lines: int = 8,
    list_overflow_entries: bool = True,
    ui_skeleton: Optional[str] = None,
) -> Optional[List[str]]:
    if not fpath.exists():
        return None
    eff_ui = ui_skeleton or _resolve_repo_language(repo_root)[0]
    rel_p = fpath.relative_to(repo_root).as_posix()
    raw = fpath.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(raw)
    if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
        return None
    title = str(meta.get("title") or extract_first_heading(body, fpath.stem))
    active_body = HISTORY_SPLIT_RE.split(body)[0].strip()
    active_body = re.sub(r"^#\s+[^\n]+\n*", "", active_body).strip()
    compact_lines = _strip_empty_tables_and_orphans(active_body.splitlines())

    out: List[str] = [f"### {title} ([`{rel_p}`](./{rel_p}))"]
    if not compact_lines:
        out.append("- *(Empty baseline — populate via `./kkmemo remember`)*")
        return out

    if len(compact_lines) > max_lines:
        shown = compact_lines[:max_lines]
        hidden = compact_lines[max_lines:]
        while shown and re.match(r"^#{3,6}\s+", shown[-1].strip()):
            hidden.insert(0, shown.pop())
        out.extend(shown)
        hidden_titles = _extract_entry_titles(hidden) if list_overflow_entries else []
        if hidden_titles:
            preview = ", ".join(hidden_titles[:20])
            if len(hidden_titles) > 20:
                preview += f", etc. ({len(hidden_titles)} total)"
            if len(preview) > 220:
                preview = preview[:217] + "..."
            out.append(
                f"- *({len(hidden_titles)} more active entries: {preview} — see [`{rel_p}`](./{rel_p}))*"
            )
        else:
            out.append(f"- *(Full details in [`{rel_p}`](./{rel_p}))*")
    else:
        out.extend(compact_lines)
    return out


# ---------------------------------------------------------------------------
# Compiler: Root `CONTEXT.md` (<=90) + `00-lenses/<scope>.md` (<=150) + `00-lenses/steward.md` (<=240)
# ---------------------------------------------------------------------------

def _write_if_changed_ignoring_ts(target_file: Path, content: str) -> None:
    if target_file.exists():
        old_txt = target_file.read_text(encoding="utf-8", errors="replace")
        strip_ts = lambda s: re.sub(r'^compiled_at:\s*"[^"]*"$', "", s, flags=re.MULTILINE)
        if strip_ts(old_txt) == strip_ts(content):
            return
    target_file.write_text(content, encoding="utf-8")


def _extract_playbook_bullets(body: str, summary: str) -> List[str]:
    """Extract up to 3 concise, high-signal bullet/prose lines from a playbook body."""
    main_body = HISTORY_SPLIT_RE.split(body)[0]
    bullets: List[str] = []
    sum_norm = (summary or "").strip()
    for raw_ln in main_body.splitlines():
        s = raw_ln.strip()
        if not s or s.startswith(("#", "---", "|", "> ⚠️")):
            continue
        clean = re.sub(r"^(?:[-*+]|\d+\.)\s*", "", s).strip()
        if not clean or clean == sum_norm or PLACEHOLDER_LINE_RE.match(s):
            continue
        bullets.append(clean)
        if len(bullets) >= 3:
            break
    return bullets


def compile_hot_context(
    repo_root: Path,
    index_data: Optional[Dict[str, Any]] = None,
    now_override: Optional[dt.datetime] = None,
    handoff_ttl_days: Optional[int] = None,
    project_ttl_days: Optional[int] = None,
    handoff_immunity_floor: Optional[int] = None,
    project_immunity_floor: Optional[int] = None,
) -> Path:
    """
    Compile Role-Adaptive Multi-View Context:
      1) Auto-evict expired tasks (`expires < today` in owner timezone) & promote auto-grouped topic scopes (`>=3` items).
      2) Derived Static Scope & Topic Lenses (`00-lenses/<scope>.md`, <=150 lines) ONLY for scopes/topics
         with >=1 real item (Zero-Item Auto-Hide + Zero-Blindness Overflow).
      3) Steward Summary (`00-lenses/steward.md`, <=240 lines) and Advisor Summary (`00-lenses/advisor.md`, <=180 lines) when repo has real state.
      4) Global Memory Summary (`CONTEXT.md`, <=90 lines) with `[AWAY]` banner, `automations` summary,
         Inbox Resonance Prompt, Profile, Active Workstreams, and Non-Empty Lens Navigation Table.
    """
    owner_tz = _resolve_owner_tz(repo_root)
    ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
    today = ref_now.strftime("%Y-%m-%d")
    ui_skeleton, preferred_lang = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"
    lang_directive = _language_directive_line(preferred_lang)

    handoff_path = repo_root / "01-state" / "handoff.md"
    evicted_tasks = _evict_expired_handoff_tasks(handoff_path, ref_now)
    promoted_topics = _promote_topic_scopes(repo_root)

    if index_data is None or evicted_tasks or promoted_topics:
        index_data = build_catalog_and_stats(repo_root)

    cool_cfg = _load_cooling_config(repo_root)
    eff_ho_ttl = handoff_ttl_days if handoff_ttl_days is not None else cool_cfg["handoff_ttl_days"]
    eff_proj_ttl = project_ttl_days if project_ttl_days is not None else cool_cfg["project_ttl_days"]
    eff_ho_floor = handoff_immunity_floor if handoff_immunity_floor is not None else cool_cfg["handoff_immunity_floor"]
    eff_proj_floor = project_immunity_floor if project_immunity_floor is not None else cool_cfg["project_immunity_floor"]

    stats = index_data["stats"]
    entries: List[Dict[str, Any]] = index_data["entries"]
    now_iso = stats["generated_at"]
    stale_by_path: Dict[str, List[str]] = {
        e["path"]: list(e.get("stale_refs") or [])
        for e in entries
        if e.get("stale_refs")
    }

    # 1. Parse Living State
    active_ws, dormant_ws, task_rows = _parse_handoff_workstreams_and_tasks(
        handoff_path, ref_now, eff_ho_ttl, immunity_floor=eff_ho_floor
    )
    parsed_tasks = [t for r in task_rows if (t := _parse_task_row(r)) is not None]
    away_windows = [
        t for t in parsed_tasks
        if t["kind"].upper() == "AWAY" and (t["expires"] == "-" or t["expires"] >= today)
    ]
    regular_tasks = [t for t in parsed_tasks if t["kind"].upper() != "AWAY"]

    automations_path = repo_root / "01-state" / "automations.md"
    automations_list = _parse_automations_file(automations_path)
    running_automations = [
        a for a in automations_list if a["status"].lower() in ("running", "transferring")
    ]

    entities_path = repo_root / "01-state" / "entities.md"
    entities_list = (
        _parse_entities_blocks(entities_path.read_text(encoding="utf-8", errors="replace"))
        if entities_path.exists()
        else []
    )
    real_entities = [e for e in entities_list if e["slug"] != "connected-agents"]

    # Load active projects & apply Vacation-Safe 90d TTL + Top-2 Immunity Floor
    projects_dir = repo_root / "01-state" / "projects"
    active_projects: List[Dict[str, Any]] = []
    dormant_projects: List[Dict[str, Any]] = []
    if projects_dir.exists() and not projects_dir.is_symlink():
        loaded_p: List[Tuple[str, Dict[str, Any]]] = []
        for p in projects_dir.glob("*.md"):
            if p.is_symlink() or p.name.startswith(".") or p.name.lower() == "readme.md":
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            rel_p = p.relative_to(repo_root).as_posix()
            ts_str = _extract_sort_ts(p, meta)
            slots = _parse_slots_table(body)
            raw_tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(raw_tags, str):
                raw_tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
            tag_slugs = {slugify(str(t)) for t in raw_tags if str(t).strip()}
            narrative = HISTORY_SPLIT_RE.split(body)[0].strip()
            narrative = re.sub(r"^#\s+[^\n]+\n*", "", narrative).strip()
            narrative = SLOTS_SECTION_STRIP_RE.sub("", narrative).strip()
            narrative = re.sub(
                r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", narrative
            ).strip()
            item = {
                "path": rel_p,
                "fpath": p,
                "slug": p.stem,
                "title": str(meta.get("title") or extract_first_heading(body, p.stem)),
                "scope": slugify(str(meta.get("scope") or "general")),
                "tag_slugs": tag_slugs,
                "updated_at": ts_str,
                "summary": str(meta.get("summary") or extract_first_heading(body, p.stem)),
                "slots": slots,
                "narrative": narrative,
                "stale_refs": stale_by_path.get(rel_p, []),
                "dormant": False,
            }
            loaded_p.append((ts_str, item))
        loaded_p.sort(key=lambda x: (x[0], x[1]["slug"]), reverse=True)
        for rank_idx, (ts_str, item) in enumerate(loaded_p):
            proj_dt = _parse_dt_safe(ts_str)
            is_dormant = (rank_idx >= eff_proj_floor) and (_age_days(proj_dt, ref_now) > eff_proj_ttl)
            item["dormant"] = is_dormant
            if is_dormant:
                dormant_projects.append(item)
            else:
                active_projects.append(item)

    # Load active playbooks (Task Guides / SOPs / Rules / ADRs prioritized ahead of one-off Insights)
    playbooks_dir = repo_root / "02-playbooks"
    active_playbooks: List[Dict[str, Any]] = []
    if playbooks_dir.exists() and not playbooks_dir.is_symlink():
        loaded_pb: List[Tuple[str, Dict[str, Any]]] = []
        for p in playbooks_dir.glob("*.md"):
            if p.is_symlink() or p.name.startswith(".") or p.name.lower() == "readme.md":
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            rel_p = p.relative_to(repo_root).as_posix()
            ts_str = _extract_sort_ts(p, meta)
            kind = str(meta.get("kind") or ("adr" if p.name.startswith("adr-") else "sop")).lower()
            raw_tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(raw_tags, str):
                raw_tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
            tag_slugs = {slugify(str(t)) for t in raw_tags if str(t).strip()}
            pb_summary = str(meta.get("summary") or extract_first_heading(body, p.stem))
            item = {
                "path": rel_p,
                "fpath": p,
                "slug": p.stem,
                "title": str(meta.get("title") or extract_first_heading(body, p.stem)),
                "kind": kind,
                "scope": slugify(str(meta.get("scope") or "general")),
                "tag_slugs": tag_slugs,
                "updated_at": ts_str,
                "summary": pb_summary,
                "key_bullets": _extract_playbook_bullets(body, pb_summary),
                "stale_refs": stale_by_path.get(rel_p, []),
            }
            loaded_pb.append((ts_str, item))
        loaded_pb.sort(
            key=lambda x: (1 if x[1]["kind"] != "insight" else 0, x[0], x[1]["slug"]),
            reverse=True,
        )
        active_playbooks = [item for _, item in loaded_pb]

    # Pending inbox entries (excluding retired/archived) sorted by mentions desc, then recorded_at desc
    pending_inbox = [
        e for e in entries
        if e["layer"] == "INBOX" and not _is_retired_doc("INBOX", str(e.get("status") or "pending"))
    ]
    pending_inbox.sort(
        key=lambda x: (int(x.get("mentions") or 1), str(x.get("recorded_at") or "")),
        reverse=True,
    )

    # 2. Discover non-empty scopes + auto-grouped topic lenses (`>=3` active projects/playbooks)
    primary_scopes: Set[str] = set()
    for p in active_projects + dormant_projects:
        primary_scopes.add(p["scope"])
    for pb in active_playbooks:
        primary_scopes.add(pb["scope"])
    for ent in real_entities:
        primary_scopes.add(ent["scope"])

    topic_counts: Dict[str, int] = {}
    for doc_it in active_projects + active_playbooks:
        for tg in doc_it["tag_slugs"]:
            if tg and tg not in STRUCTURAL_TAGS:
                topic_counts[tg] = topic_counts.get(tg, 0) + 1
    derived_topics: Set[str] = {
        tg for tg, cnt in topic_counts.items()
        if cnt >= AUTO_TOPIC_THRESHOLD and tg not in primary_scopes and tg not in ("steward", "advisor")
    }

    all_domain_lenses = sorted(primary_scopes | derived_topics)
    lenses_dir = repo_root / "00-lenses"
    lenses_dir.mkdir(parents=True, exist_ok=True)

    scope_stats: List[Dict[str, Any]] = []
    for scope in all_domain_lenses:
        is_derived_topic = scope in derived_topics and scope not in primary_scopes
        match_doc = (
            (lambda it: it["scope"] == scope or scope in it["tag_slugs"])
            if is_derived_topic
            else (lambda it: it["scope"] == scope)
        )
        s_active_ws = [w for w in active_ws if w["scope"] == scope]
        s_dormant_ws = [w for w in dormant_ws if w["scope"] == scope]
        s_entities = [e for e in real_entities if e["scope"] == scope]
        s_active_proj = [p for p in active_projects if match_doc(p)]
        s_dormant_proj = [p for p in dormant_projects if match_doc(p)]
        s_playbooks = [pb for pb in active_playbooks if match_doc(pb)]

        # Zero-Item Auto-Hide: never emit a 0-item lens!
        if not (s_active_proj or s_dormant_proj or s_playbooks or s_entities):
            continue

        s_stale_cnt = sum(
            1 for item in (s_active_proj + s_dormant_proj + s_playbooks) if item["stale_refs"]
        )

        def _build_lens_lines(
            proj_detail_cap: int,
            proj_list_cap: int,
            proj_narr_lines: int,
            pb_cap: int,
            ent_cap: int,
        ) -> List[str]:
            lens_label = f"{scope} [Auto Topic Summary]" if is_derived_topic else scope
            ll: List[str] = [
                "---",
                f'id: "lens-{scope}"',
                "layer: LENS",
                f'scope: "{scope}"',
                f'compiled_at: "{now_iso}"',
                'generator: "./kkmemo compile"',
                "---",
                "",
                f"# kkMemo Scope Lens — `{lens_label}` (`00-lenses/{scope}.md`)",
                "",
                f"> Back to Global Summary: [`../CONTEXT.md`](../CONTEXT.md) | Focus command: `./kkmemo context --scope {scope}`",
            ]
            if lang_directive:
                ll.append(f"- {lang_directive}")
            ll.append("")
            if s_active_ws or s_dormant_ws:
                ll.append("## 1. Active Workstreams (`01-state/handoff.md`)")
                if s_active_ws:
                    ll.append("| Workstream | Agent | Updated | Completed | Next Steps |")
                    ll.append("| :--- | :--- | :--- | :--- | :--- |")
                    for w in s_active_ws[:8]:
                        ll.append(
                            f"| **{w['focus']}** | `{w['agent']}` | `{w['updated']}` | {w['completed'][:50]} | {w['next'][:50]} |"
                        )
                if s_dormant_ws:
                    d_names = ", ".join(w["focus"] for w in s_dormant_ws[:8])
                    ll.append(
                        f"- *(Dormant workstreams >{eff_ho_ttl}d untouched: {d_names} — auto-wakes on update)*"
                    )
                ll.append("")

            if s_entities:
                ll.append("## 2. Domain Entities & Slots (`01-state/entities.md`)")
                for ent in s_entities[:ent_cap]:
                    ll.append(f"### `{ent['title']}` (`source: {ent['source']}`, `updated: {ent['date']}`)")
                    if ent["slots"]:
                        for k, v, d, _ in ent["slots"][:8]:
                            ll.append(f"- `{k}` = {v} *(`{d}`)*")
                    elif ent["prose"]:
                        first_ln = ent["prose"].splitlines()[0][:100]
                        ll.append(f"- {first_ln}")
                if len(s_entities) > ent_cap:
                    ll.append(
                        f"- *({len(s_entities) - ent_cap} more entities in `../01-state/entities.md`)*"
                    )
                ll.append("")

            if s_active_proj or s_dormant_proj:
                ll.append("## 3. Active Projects & Slots (`01-state/projects/`)")
                shown_proj_total = proj_detail_cap + proj_list_cap
                for idx_p, proj in enumerate(s_active_proj[:shown_proj_total]):
                    rel_link = f"../{proj['path']}"
                    if idx_p < proj_detail_cap:
                        ll.append(f"### {proj['title']} ([`{proj['path']}`]({rel_link}))")
                        if proj["stale_refs"]:
                            refs_s = ", ".join(f"`[[{r}]]`" for r in proj["stale_refs"])
                            ll.append(
                                f"> ⚠️ **STALE_REF**: Referenced entity {refs_s} updated — please verify parameters!"
                            )
                        if proj["slots"]:
                            for k, v, d, _ in proj["slots"][:10]:
                                ll.append(f"- `{k}` = {v} *(`{d}`)*")
                        if proj["narrative"] and proj_narr_lines > 0:
                            narr_lns = [
                                ln.strip()
                                for ln in proj["narrative"].splitlines()
                                if ln.strip() and not ln.strip().startswith(("#", "---"))
                            ]
                            for nl in narr_lns[:proj_narr_lines]:
                                ll.append(f"- {nl[:110]}" if not nl.startswith(("-", "*")) else nl[:112])
                    else:
                        stale_badge = " ⚠️`STALE_REF`" if proj["stale_refs"] else ""
                        ll.append(
                            f"- **{proj['title']}**{stale_badge}: {proj['summary'][:70]} ([`{proj['path']}`]({rel_link}))"
                        )
                if len(s_active_proj) > shown_proj_total:
                    overflow_p = s_active_proj[shown_proj_total:]
                    ov_list = ", ".join(f"`{p['slug']}`({p['title'][:16]})" for p in overflow_p)
                    ll.append(f"- **More active projects ({len(overflow_p)})**: {ov_list}")

                if s_dormant_proj:
                    ll.append("")
                    ll.append(
                        f"#### Dormant Projects (>{eff_proj_ttl}d inactive, auto-wakes on update)"
                    )
                    ll.append("| Project | Updated | Path |")
                    ll.append("| :--- | :--- | :--- |")
                    for dp in s_dormant_proj[:8]:
                        ll.append(
                            f"| {dp['title']} | `{dp['updated_at'][:10]}` | [`{dp['path']}`](../{dp['path']}) |"
                        )
                ll.append("")

            if s_playbooks:
                ll.append("## 4. Playbooks, ADRs & Insights (`02-playbooks/`)")
                ll.append("| Kind | Title | Summary & Alerts | Path |")
                ll.append("| :--- | :--- | :--- | :--- |")
                for pb in s_playbooks[:pb_cap]:
                    k_badge = f"`{pb['kind'].upper()}`"
                    stale_txt = (
                        f"⚠️ STALE_REF({','.join(pb['stale_refs'])}) "
                        if pb["stale_refs"]
                        else ""
                    )
                    sum_c = (stale_txt + pb["summary"]).replace("|", "\\|")[:75]
                    t_c = pb["title"].replace("|", "\\|")
                    ll.append(
                        f"| {k_badge} | **{t_c}** | {sum_c} | [`{pb['path']}`](../{pb['path']}) |"
                    )
                if len(s_playbooks) > pb_cap:
                    ll.append(f"- *({len(s_playbooks) - pb_cap} more in `./kkmemo search`)*")
                ll.append("")
            return ll

        lens_tiers = [
            (4, 14, 3, 18, 10),
            (3, 12, 2, 12, 6),
            (2, 10, 1, 8, 4),
            (1, 8, 0, 5, 3),
            (0, 8, 0, 4, 2),
            (0, 4, 0, 3, 1),
            (0, 0, 0, 2, 1),
        ]
        lens_lines: List[str] = []
        for lt in lens_tiers:
            lens_lines = _build_lens_lines(*lt)
            if len(lens_lines) <= MAX_LENS_LINES:
                break
        if len(lens_lines) > MAX_LENS_LINES:
            lens_lines = lens_lines[: MAX_LENS_LINES - 1] + [
                "- *(Reached 150-line Lens cap; run `./kkmemo search` for more)*"
            ]

        _write_if_changed_ignoring_ts(lenses_dir / f"{scope}.md", "\n".join(lens_lines) + "\n")

        scope_stats.append(
            {
                "scope": scope,
                "active_projects": len(s_active_proj),
                "dormant_projects": len(s_dormant_proj),
                "playbooks": len(s_playbooks),
                "entities": len(s_entities),
                "workstreams": len(s_active_ws),
                "stale_cnt": s_stale_cnt,
                "is_derived_topic": is_derived_topic,
            }
        )

    # Always prioritize non-empty Canonical Seed Scopes ahead of auto-derived topic tags
    # so core scopes (e.g. `ops`, `work`, `wealth`) are never pushed off `CONTEXT.md`!
    scope_stats.sort(
        key=lambda ss: (
            0 if ss["scope"] in CANONICAL_SCOPES else 1,
            0 if not ss["is_derived_topic"] else 1,
            -(ss["active_projects"] + ss["entities"] + ss["playbooks"]),
            ss["scope"],
        )
    )

    # 3. Compile Steward Summary (`00-lenses/steward.md`, <=240 lines) & Advisor Summary (`00-lenses/advisor.md`, <=180 lines) when state exists
    profile_path = repo_root / "01-state" / "profile.md"
    prof_has_real = False
    if profile_path.exists():
        _, p_body = parse_frontmatter(profile_path.read_text(encoding="utf-8", errors="replace"))
        p_act = HISTORY_SPLIT_RE.split(p_body)[0]
        p_act = re.sub(r"^#\s+[^\n]+\n*", "", p_act).strip()
        prof_has_real = bool(_strip_empty_tables_and_orphans(p_act.splitlines()))

    has_any_real_state = bool(
        prof_has_real
        or entities_list
        or automations_list
        or active_ws
        or dormant_ws
        or parsed_tasks
        or active_projects
        or dormant_projects
        or active_playbooks
        or pending_inbox
    )

    if has_any_real_state:
        steward_lines = _build_steward_summary_lines(
            repo_root=repo_root,
            now_iso=now_iso,
            today=today,
            profile_path=profile_path,
            away_windows=away_windows,
            pending_inbox=pending_inbox,
            stale_by_path=stale_by_path,
            automations_list=automations_list,
            active_ws=active_ws,
            parsed_tasks=parsed_tasks,
            entities_list=entities_list,
            active_projects=active_projects,
            agent_filter=None,
        )
        _write_if_changed_ignoring_ts(lenses_dir / "steward.md", "\n".join(steward_lines) + "\n")

        advisor_lines = _build_advisor_summary_lines(
            repo_root=repo_root,
            now_iso=now_iso,
            today=today,
            profile_path=profile_path,
            away_windows=away_windows,
            pending_inbox=pending_inbox,
            active_ws=active_ws,
            regular_tasks=regular_tasks,
            active_projects=active_projects,
            active_playbooks=active_playbooks,
        )
        _write_if_changed_ignoring_ts(lenses_dir / "advisor.md", "\n".join(advisor_lines) + "\n")

    expected_lens_stems = {ss["scope"] for ss in scope_stats}
    if has_any_real_state:
        expected_lens_stems.update(("steward", "advisor"))
    for old_lens in lenses_dir.glob("*.md"):
        if old_lens.stem not in expected_lens_stems:
            old_lens.unlink()
    if not any(lenses_dir.glob("*.md")):
        (lenses_dir / ".gitkeep").touch()

    # 4. Compile Global Memory Summary `CONTEXT.md` (<=90 lines)
    total_active_domain_items = len(active_projects) + len(active_playbooks)
    is_tiny_repo = total_active_domain_items > 0 and total_active_domain_items <= 3

    def _build_summary_lines(
        prof_max: int,
        ws_cap: int,
        task_cap: int,
        lens_cap: int,
        tiny_preview_lines: int,
    ) -> List[str]:
        if is_en:
            steward_ref = (
                "[`00-lenses/steward.md`](./00-lenses/steward.md)"
                if has_any_real_state
                else "`00-lenses/steward.md` (generated after first memory write)"
            )
            advisor_ref = (
                "[`00-lenses/advisor.md`](./00-lenses/advisor.md)"
                if has_any_real_state
                else "`00-lenses/advisor.md` (generated after first memory write)"
            )
            lines: List[str] = [
                "---",
                'id: "kkmemo-l0-global-summary"',
                "layer: L0",
                f'schema: "{SCHEMA_VERSION}"',
                f'compiled_at: "{now_iso}"',
                f"total_indexed_docs: {stats['total_documents']}",
                'generator: "./kkmemo compile"',
                "---",
                "",
                "# kkMemo — Global Memory Summary",
                "",
                f"> 🟢 Interactive coding/CLI agents: read this file + [`./AGENTS.md`](./AGENTS.md) and run `./kkmemo context --cwd \"$PWD\"`; autonomous bots: read {steward_ref}; web/mobile advisors (e.g. ChatGPT): read {advisor_ref} (never scan `03-episodes/`).",
            ]
            if lang_directive:
                lines.append(f"- {lang_directive}")
            lines.append(
                "- **Live Counts**: "
                f"State `{stats['counts_by_layer'].get('STATE', 0)}` | "
                f"Playbooks `{stats['counts_by_layer'].get('PLAYBOOK', 0)}` | "
                f"Episodes `{stats['counts_by_layer'].get('EPISODE', 0)}` | "
                f"Inbox `{len(pending_inbox)}` | "
                f"Lenses `{len(scope_stats)}`"
            )
            if away_windows:
                for aw in away_windows[:2]:
                    exp_disp = f"until `{aw['expires']}`" if aw["expires"] != "-" else "ongoing"
                    lines.append(
                        f"- ✈️ **Active [AWAY] / DND Window**: **{aw['title']}** ({exp_disp}) — autonomous agents pause non-urgent nudges"
                    )
            if running_automations:
                auto_preview = ", ".join(
                    f"`{a['id']}[{a['active_runner']}]`" for a in running_automations[:4]
                )
                if len(running_automations) > 4:
                    auto_preview += f", etc. ({len(running_automations)} total)"
                lines.append(
                    f"- 🤖 **Active Automations ({len(running_automations)})**: {auto_preview} — check [`01-state/automations.md`](./01-state/automations.md) or {steward_ref} before scheduling timers"
                )
            if pending_inbox:
                oldest_age = max(
                    (_age_days(_parse_dt_safe(str(it.get("recorded_at") or "")), ref_now) for it in pending_inbox),
                    default=0.0,
                )
                if len(pending_inbox) >= INBOX_REVIEW_COUNT_HINT or oldest_age >= INBOX_REVIEW_AGE_DAYS_HINT:
                    lines.append(
                        f"- 📬 **Inbox Triage Pending ({len(pending_inbox)})** — ask AI to \"Review inbox\" (run `./kkmemo inbox list`) to promote into playbooks or `drop`"
                    )
                for item in pending_inbox[:2]:
                    m_cnt = int(item.get("mentions") or 1)
                    tag_str = f"[Resonance x{m_cnt}]" if m_cnt >= 2 else f"({len(pending_inbox)} total)"
                    lines.append(
                        f"- 💡 Pending candidate {tag_str}: **{item['title']}** (`{item['path']}`) — promote via `./kkmemo promote`"
                    )
            if stale_by_path:
                lines.append(
                    f"- ⚠️ **Entity Change Cascade (`STALE_REF`)**: `{len(stale_by_path)}` doc(s) reference updated entities — see `00-lenses/` or run `./kkmemo consolidate`"
                )
            lines.append("")
            sec_num = 1
            prof_lines = _render_md_excerpt(
                profile_path, repo_root, max_lines=prof_max, list_overflow_entries=True, ui_skeleton="en"
            )
            if prof_lines:
                lines.append(f"## {sec_num}. Global Profile & Redlines (`01-state/profile.md`)")
                lines.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
                lines.append("")
                sec_num += 1

            lines.append(f"## {sec_num}. Active Workstreams (`01-state/handoff.md`)")
            sec_num += 1
            if active_ws:
                lines.append("| Workstream | Scope | Agent | Updated | Completed | Next Steps |")
                lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
                for w in active_ws[:ws_cap]:
                    lines.append(
                        f"| **{w['focus']}** | `{w['scope']}` | `{w['agent']}` | `{w['updated']}` | {w['completed'][:36]} | {w['next'][:36]} |"
                    )
                if len(active_ws) > ws_cap:
                    lines.append(f"- *({len(active_ws) - ws_cap} more active workstreams in `01-state/handoff.md`)*")
            else:
                lines.append("- *(No active workstreams yet — add via `./kkmemo handoff` or `./kkmemo pulse`)*")

            if dormant_ws:
                d_names = ", ".join(w["focus"] for w in dormant_ws[:8])
                if len(dormant_ws) > 8:
                    d_names += ", etc."
                lines.append(
                    f"- *({len(dormant_ws)} dormant workstream(s) >{eff_ho_ttl}d untouched: {d_names} — auto-wakes on update)*"
                )
            if regular_tasks:
                lines.append(f"- **Active Tasks ({len(regular_tasks)})**: " + " ; ".join(
                    f"`{t['id']}` {t['title']}({t['nudge_state']})"
                    for t in regular_tasks[:task_cap]
                ))
            lines.append("")

            if scope_stats:
                lines.append(f"## {sec_num}. Domain Context Lenses (`00-lenses/`)")
                sec_num += 1
                lines.append("| Scope | Active Projects | Dormant | Playbooks/ADR | Alerts | On-Demand Lens |")
                lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
                for ss in scope_stats[:lens_cap]:
                    warn_s = f"⚠️ {ss['stale_cnt']}" if ss["stale_cnt"] else "-"
                    sc = ss["scope"]
                    proj_disp = (
                        f"0 (entities:{ss['entities']})"
                        if (ss["active_projects"] == 0 and ss["dormant_projects"] == 0 and ss["playbooks"] == 0 and ss["entities"] > 0)
                        else str(ss["active_projects"])
                    )
                    lines.append(
                        f"| `{sc}` | {proj_disp} | {ss['dormant_projects']} | {ss['playbooks']} | {warn_s} | [`00-lenses/{sc}.md`](./00-lenses/{sc}.md) |"
                    )
                if len(scope_stats) > lens_cap:
                    extra_lenses = ", ".join(f"`{ss['scope']}`" for ss in scope_stats[lens_cap : lens_cap + 8])
                    if len(scope_stats) > lens_cap + 8:
                        extra_lenses += ", etc."
                    lines.append(
                        f"- *({len(scope_stats) - lens_cap} more topic lenses in `00-lenses/`: {extra_lenses})*"
                    )
                lines.append("")

            if is_tiny_repo and tiny_preview_lines > 0:
                lines.append(f"## {sec_num}. Quick Preview")
                sec_num += 1
                for item in (active_projects + active_playbooks)[:3]:
                    stale_tag = " ⚠️`STALE_REF`" if item.get("stale_refs") else ""
                    lines.append(
                        f"- **{item['title']}**{stale_tag}: {item['summary'][:70]} ([`{item['path']}`](./{item['path']}))"
                    )
                lines.append("")

            lines.extend(
                [
                    f"## {sec_num}. `./kkmemo` Command Quick Reference (see [`./AGENTS.md`](./AGENTS.md))",
                    "- **Views/Sync**: `./kkmemo context [--mode interactive|autonomous|advisor|cron] [--cwd \"$PWD\"]` | `./kkmemo pull --smart` | `./kkmemo sync --push`",
                    "- **Memory/Inbox**: `./kkmemo remember --type <...> --title \"...\" [--slot k=v] [--untrusted]` | `./kkmemo slot <slug> --set k=v` | `./kkmemo inbox list|drop` | `./kkmemo undo`",
                    "- **Steward/Tasks**: `./kkmemo automation set|list|pause|remove` | `./kkmemo task add|nudge|snooze|mute|done` | `./kkmemo search \"query\"`",
                    "",
                ]
            )
            return lines
        return []

    summary_tiers = [
        (10, 8, 4, 10, 3),
        (8, 6, 3, 9, 2),
        (6, 5, 2, 8, 2),
        (4, 4, 2, 6, 0),
        (3, 3, 1, 5, 0),
        (2, 2, 1, 4, 0),
    ]
    final_lines: List[str] = []
    for st in summary_tiers:
        candidate = _build_summary_lines(*st)
        final_lines = candidate
        if len(candidate) <= MAX_SUMMARY_LINES:
            break

    if len(final_lines) > MAX_SUMMARY_LINES:
        final_lines = final_lines[: MAX_SUMMARY_LINES - 1] + [
            "- *(Reached 90-line summary cap; read `00-lenses/` or run `./kkmemo context`)*"
        ]

    context_path = repo_root / "CONTEXT.md"
    _write_if_changed_ignoring_ts(context_path, "\n".join(final_lines) + "\n")
    return context_path


def _build_steward_summary_lines(
    repo_root: Path,
    now_iso: str,
    today: str,
    profile_path: Path,
    away_windows: List[Dict[str, str]],
    pending_inbox: List[Dict[str, Any]],
    stale_by_path: Dict[str, List[str]],
    automations_list: List[Dict[str, str]],
    active_ws: List[Dict[str, Any]],
    parsed_tasks: List[Dict[str, str]],
    entities_list: List[Dict[str, Any]],
    active_projects: List[Dict[str, Any]],
    agent_filter: Optional[str] = None,
) -> List[str]:
    """Build `00-lenses/steward.md` (or `--mode autonomous` output) strictly `<= 240` lines."""
    ui_skeleton, preferred_lang = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"
    lang_directive = _language_directive_line(preferred_lang)

    def _assemble(
        prof_cap: int,
        auto_cap: int,
        ws_cap: int,
        task_cap: int,
        ent_cap: int,
        ent_slot_cap: int,
        proj_cap: int,
        ops_val_cap: int = 110,
        gen_val_cap: int = 64,
    ) -> List[str]:
        sl: List[str] = [
            "---",
            'id: "lens-steward"',
            "layer: LENS",
            'role: "autonomous-steward"',
            f'compiled_at: "{now_iso}"',
            'generator: "./kkmemo compile"',
            "---",
            "",
            "# kkMemo Steward Summary (`00-lenses/steward.md`)",
            "",
            (
                f"> 🧭 For 24/7 Autonomous Agents | Local Date: `{today}` | Cron Heartbeat: `./kkmemo context --mode cron"
                + (f" --agent {agent_filter}`" if agent_filter else "`")
            ),
        ]
        if lang_directive:
            sl.append(f"- {lang_directive}")
        if away_windows:
            for aw in away_windows[:3]:
                exp_disp = f"until `{aw['expires']}`" if aw["expires"] != "-" else "ongoing"
                sl.append(
                    f"- ✈️ **[AWAY] DND Window Active**: **{aw['title']}** ({exp_disp}) — pause non-urgent nudges! ({aw['content'][:60]})"
                )
        if pending_inbox:
            for item in pending_inbox[:2]:
                m_cnt = int(item.get("mentions") or 1)
                sl.append(
                    f"- 💡 Pending candidate (resonance x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                )
        if stale_by_path:
            sl.append(
                f"- ⚠️ **STALE_REF Alert**: `{len(stale_by_path)}` doc(s) reference updated entities — verify latest slots!"
            )
        sl.append("")

        if agent_filter:
            my_autos = [a for a in automations_list if _agent_matches_owner(a["active_runner"], agent_filter)]
            other_autos = [
                a for a in automations_list
                if a["status"].lower() in ("running", "transferring")
                and not _agent_matches_owner(a["active_runner"], agent_filter)
            ]
            my_tasks = [
                t for t in parsed_tasks
                if t["kind"].upper() != "AWAY"
                and (t["steward"] == "-" or _agent_matches_owner(t["steward"], agent_filter))
            ]
            sl.append(f"## 🎯 Active Steward Spotlight (`--agent {agent_filter}`)")
            sl.append(
                f"- **Owned Automations ({len(my_autos)})**: "
                + (", ".join(f"`{a['id']}`({a['schedule']})" for a in my_autos) or "none")
            )
            if other_autos:
                sl.append(
                    "- **🔒 Claimed by Other Agents (Do NOT duplicate)**: "
                    + ", ".join(f"`{a['id']}`->`{a['active_runner']}`" for a in other_autos[:8])
                )
            sl.append(
                f"- **Assigned Tasks ({len(my_tasks)})**: "
                + (", ".join(f"`{t['id']}` {t['title']}[{t['nudge_state']}]" for t in my_tasks[:6]) or "none")
            )
            sl.append("")

        # 1. Profile & Red-Lines
        prof_lines = _render_md_excerpt(
            profile_path, repo_root, max_lines=prof_cap, list_overflow_entries=True, ui_skeleton=ui_skeleton
        )
        if prof_lines:
            sl.append("## 1. Global Profile, Redlines & Goals (`01-state/profile.md`)")
            sl.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
            sl.append("")

        # 2. Scheduled Automations (active only in table; completed/stopped folded into footer)
        sl.append(
            "## 2. Scheduled Automations (`01-state/automations.md` — Check Before Creating Timers)"
        )
        active_autos = [
            a for a in automations_list
            if str(a.get("status") or "").strip().lower() not in ("completed", "stopped")
        ]
        archived_auto_cnt = len(automations_list) - len(active_autos)
        if active_autos:
            sl.append("| ID | Title | Schedule | Trigger | Runner | Status | Notes |")
            sl.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for a in active_autos[:auto_cap]:
                sl.append(
                    f"| `{a['id']}` | **{a['title'][:28]}** | `{a['schedule']}` | `{a['host_trigger'][:28]}` | "
                    f"`{a['active_runner']}` | `{a['status']}` | {a['notes'][:36]} |"
                )
            extra_parts: List[str] = []
            if len(active_autos) > auto_cap:
                extra_parts.append(f"{len(active_autos) - auto_cap} more active")
            if archived_auto_cnt > 0:
                extra_parts.append(f"{archived_auto_cnt} completed/stopped archived")
            if extra_parts:
                sl.append(f"- *({', '.join(extra_parts)} in `01-state/automations.md`)*")
        elif archived_auto_cnt > 0:
            sl.append(
                f"- *(No active automations; {archived_auto_cnt} completed/stopped archived in `01-state/automations.md`)*"
            )
        else:
            sl.append(
                "- *(No scheduled automations; claim a runner lock via `./kkmemo automation set --id ...`)*"
            )
        sl.append("")

        # 3. Active Workstreams & Schedule/Tasks Queue
        sl.append(
            "## 3. Active Workstreams & Schedule/Tasks (`01-state/handoff.md` — Shared 2-Strike Cap)"
        )
        if active_ws:
            for w in active_ws[:ws_cap]:
                sl.append(
                    f"- **[{w['scope']}] {w['focus']}** (`{w['agent']}`, `{w['updated']}`): Completed {w['completed'][:42]} → Next {w['next'][:42]}"
                )
        if parsed_tasks:
            sl.append("| Task ID | Title | Type | Steward | Expires | Reminders | Details |")
            sl.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for t in parsed_tasks[:task_cap]:
                sl.append(
                    f"| `{t['id']}` | {t['title'][:26]} | `{t['kind']}` | `{t['steward']}` | `{t['expires']}` | `{t['nudge_state']}` | {t['content'][:36]} |"
                )
        if not active_ws and not parsed_tasks:
            sl.append("- *(No active workstreams or tasks)*")
        sl.append("")

        # 4. Shared Entities & Server/Device Slots Quick-Ref
        ordered_ents = [e for e in entities_list if e["slug"] != "connected-agents"] + [
            e for e in entities_list if e["slug"] == "connected-agents"
        ]
        _ops_slot_keys = {
            "ssh", "ssh_user", "ip", "access", "path", "local_path", "repo",
            "repo_path", "services", "redline", "port", "url", "domain", "host", "mac_alias",
        }
        _path_markers = ("~/", "/Users/", "/home/", "/opt/", "/etc/", "ssh ")
        if ordered_ents:
            sl.append("## 4. Shared Entities & Device/Server Slots (`01-state/entities.md`)")
            for ent in ordered_ents[:ent_cap]:
                ent_kv_parts: List[str] = []
                for k, v, _, _ in ent["slots"][:ent_slot_cap]:
                    is_ops = k.lower() in _ops_slot_keys or any(m in v for m in _path_markers)
                    v_cap = ops_val_cap if is_ops else gen_val_cap
                    ent_kv_parts.append(f"`{k}`={v[:v_cap]}")
                slot_kv = ", ".join(ent_kv_parts)
                prose_hint = f" — {ent['prose'].splitlines()[0][:55]}" if (ent["prose"] and not slot_kv) else ""
                sl.append(f"- **{ent['title']}** (`{ent['scope']}`): {slot_kv}{prose_hint}")
            if len(ordered_ents) > ent_cap:
                sl.append(f"- *({len(ordered_ents) - ent_cap} more entities in `01-state/entities.md`)*")
            sl.append("")

        # 5. Active Projects Summary (highlighting steward slots)
        if active_projects:
            sl.append("## 5. Cross-Domain Active Projects (`01-state/projects/`)")
            for p in active_projects[:proj_cap]:
                steward_val = next((v for k, v, _, _ in p["slots"] if k.lower() in ("steward", "owner", "runner")), "")
                st_badge = f" `[steward:{steward_val}]`" if steward_val else ""
                key_slots = ", ".join(
                    f"`{k}`={v[:30]}"
                    for k, v, _, _ in p["slots"][:4]
                    if k.lower() not in ("last_pulse", "steward")
                )
                slot_part = f" ({key_slots})" if key_slots else ""
                sl.append(f"- **[{p['scope']}] {p['title']}**{st_badge}{slot_part}: {p['summary'][:55]} (`{p['path']}`)")
            if len(active_projects) > proj_cap:
                rem = ", ".join(f"`{p['slug']}`" for p in active_projects[proj_cap:])
                sl.append(f"- **More active projects ({len(active_projects) - proj_cap})**: {rem}")
            sl.append("")

        return sl

    steward_tiers = [
        (20, 15, 8, 12, 14, 6, 16, 110, 64),
        (14, 12, 6, 10, 10, 5, 12, 96, 52),
        (10, 8, 5, 8, 8, 4, 8, 80, 44),
        (6, 6, 4, 6, 6, 3, 6, 64, 38),
        (4, 4, 3, 4, 4, 2, 4, 48, 32),
    ]
    out: List[str] = []
    for tier in steward_tiers:
        out = _assemble(*tier)
        if len(out) <= MAX_STEWARD_LINES:
            break
    if len(out) > MAX_STEWARD_LINES:
        out = out[: MAX_STEWARD_LINES - 1] + [
            "- *(Reached 240-line Steward cap; read `01-state/` on demand)*"
        ]
    return out


def _build_advisor_summary_lines(
    repo_root: Path,
    now_iso: str,
    today: str,
    profile_path: Path,
    away_windows: List[Dict[str, str]],
    pending_inbox: List[Dict[str, Any]],
    active_ws: List[Dict[str, Any]],
    regular_tasks: List[Dict[str, str]],
    active_projects: List[Dict[str, Any]],
    active_playbooks: List[Dict[str, Any]],
) -> List[str]:
    """
    Build `00-lenses/advisor.md` (`<= 180` lines): 1-hop zero-cron-noise summary
    tailored for Chat AI apps (`ChatGPT / Claude` on web, mobile & desktop).
    Strictly excludes `automations.md` cron polling tables and `Connected Agents` hook paths.
    """
    ui_skeleton, preferred_lang = _resolve_repo_language(repo_root)
    lang_directive = _language_directive_line(preferred_lang)

    def _is_noisy_slot(k: str, v: str) -> bool:
        kl = k.lower().strip()
        vl = v.lower().strip()
        if kl in ("ssh", "ssh_port", "ssh_alias", "last_pulse", "steward") or kl.startswith("ssh_"):
            return True
        if "-internal:" in vl:
            return True
        return False

    def _assemble(
        prof_cap: int,
        ws_cap: int,
        task_cap: int,
        proj_cap: int,
        pb_cap: int,
        pb_bullet_cap: int,
    ) -> List[str]:
        al: List[str] = [
            "---",
            'id: "lens-advisor"',
            "layer: LENS",
            'role: "conversational-advisor"',
            f'compiled_at: "{now_iso}"',
            'generator: "./kkmemo compile"',
            "---",
            "",
            "# kkMemo Advisor Summary (`00-lenses/advisor.md`)",
            "",
            f"> 🌐 For Web/Mobile Conversational AI (ChatGPT / Claude) | Local Date: `{today}` | Rules: [`../AGENTS.md`](../AGENTS.md)",
        ]
        if lang_directive:
            al.append(f"- {lang_directive}")
        if away_windows:
            for aw in away_windows[:3]:
                exp_disp = f"until `{aw['expires']}`" if aw["expires"] != "-" else "ongoing"
                note_part = f" — {aw['content'][:60]}" if (aw["content"] and aw["content"] != "-") else ""
                al.append(f"- ✈️ Upcoming Travel / Away: **{aw['title']}** ({exp_disp}){note_part}")
        if pending_inbox:
            for item in pending_inbox[:2]:
                m_cnt = int(item.get("mentions") or 1)
                al.append(
                    f"- 💡 Pending candidate (resonance x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                )
        al.append("")

        # 1. Full Profile, Preferences & Long-Term Goals
        al.append("## 1. Profile, Preferences & Long-Term Goals (01-state/profile.md)")
        prof_lines = _render_md_excerpt(
            profile_path, repo_root, max_lines=prof_cap, list_overflow_entries=True, ui_skeleton=ui_skeleton
        )
        if prof_lines:
            al.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
        else:
            al.append("- *(No profile preferences recorded yet)*")
        al.append("")

        # 2. Active Workstreams & Schedule/Tasks (cleanly WITHOUT nudges:0/2 counters)
        al.append("## 2. Active Workstreams & Upcoming Schedule (01-state/handoff.md)")
        if active_ws:
            for w in active_ws[:ws_cap]:
                al.append(
                    f"- **[{w['scope']}] {w['focus']}** (`{w['updated']}`): Completed {w['completed'][:48]} → Next {w['next'][:48]}"
                )
            if len(active_ws) > ws_cap:
                al.append(f"- *({len(active_ws) - ws_cap} more workstreams in `01-state/handoff.md`)*")
        if regular_tasks:
            for t in regular_tasks[:task_cap]:
                badge = f"{t['kind']}·due:{t['expires']}" if t["expires"] != "-" else t["kind"]
                detail = f": {t['content'][:65]}" if (t["content"] and t["content"] != "-") else ""
                al.append(f"- **[{badge}] {t['title']}**{detail}")
            if len(regular_tasks) > task_cap:
                al.append(f"- *({len(regular_tasks) - task_cap} more tasks in `01-state/handoff.md`)*")
        if not active_ws and not regular_tasks:
            al.append("- *(No active workstreams or upcoming tasks)*")
        al.append("")

        # 3. Cross-Domain Active Projects
        al.append("## 3. Active Projects (01-state/projects/)")
        if active_projects:
            for p in active_projects[:proj_cap]:
                clean_slots = [
                    f"`{k}`={v[:34]}"
                    for k, v, _, _ in p["slots"]
                    if not _is_noisy_slot(k, v)
                ][:4]
                slot_part = f" ({', '.join(clean_slots)})" if clean_slots else ""
                al.append(f"- **[{p['scope']}] {p['title']}**{slot_part}: {p['summary'][:65]} (`{p['path']}`)")
            if len(active_projects) > proj_cap:
                rem = ", ".join(f"`{p['slug']}`({p['title'][:14]})" for p in active_projects[proj_cap:])
                al.append(f"- **More active projects ({len(active_projects) - proj_cap})**: {rem}")
        else:
            al.append("- *(No active projects recorded)*")
        al.append("")

        # 4. Task Guides, Playbooks & Decisions
        al.append("## 4. Task Guides, Playbooks & Decisions (02-playbooks/)")
        if active_playbooks:
            for pb in active_playbooks[:pb_cap]:
                al.append(
                    f"- **[{pb['scope']}|{pb['kind'].upper()}] {pb['title']}**: {pb['summary'][:75]} (`{pb['path']}`)"
                )
                for bl in (pb.get("key_bullets") or [])[:pb_bullet_cap]:
                    al.append(f"  - {bl[:95]}")
            if len(active_playbooks) > pb_cap:
                rem_pb = ", ".join(f"`{pb['slug']}`" for pb in active_playbooks[pb_cap:])
                al.append(f"- **More playbooks & ADRs ({len(active_playbooks) - pb_cap})**: {rem_pb}")
        else:
            al.append("- *(No playbooks or SOPs recorded)*")
        al.append("")

        al.append(
            "> 💡 Need server SSH/port slots or background cron locks? Read `00-lenses/ops.md` or `00-lenses/steward.md` on demand."
        )
        return al

    advisor_tiers = [
        (45, 8, 10, 14, 12, 2),
        (32, 6, 8, 12, 10, 2),
        (22, 5, 6, 10, 8, 1),
        (14, 4, 5, 8, 6, 1),
        (8, 3, 4, 6, 5, 0),
        (5, 2, 3, 4, 3, 0),
    ]
    out: List[str] = []
    for tier in advisor_tiers:
        out = _assemble(*tier)
        if len(out) <= MAX_ADVISOR_LINES:
            break
    if len(out) > MAX_ADVISOR_LINES:
        out = out[: MAX_ADVISOR_LINES - 1] + [
            "> 💡 Need server SSH/port slots or background cron locks? Read `00-lenses/ops.md` or `00-lenses/steward.md` on demand."
        ]
    return out


# ---------------------------------------------------------------------------
# Dynamic Role-Adaptive Views: `./kkmemo context [--mode interactive|autonomous|cron]`
# ---------------------------------------------------------------------------

PORTABLE_HOME_PREFIX_RE = re.compile(
    r"^(?:/Users/[^/]+|/home/[^/]+|[A-Za-z]:/[Uu]sers/[^/]+)(?=/|$)"
)


def _portable_home_path(raw_path: str, home_dir: Optional[Path] = None) -> str:
    """Normalize macOS (`/Users/<u>/...`), Linux (`/home/<u>/...`), and Windows (`C:\\Users\\<u>\\...` or `D:/Users/<u>/...`) paths to `~/...`."""
    s = (raw_path or "").strip().strip("`").strip('"').strip("'")
    if not s:
        return ""
    s_slash = s.replace("\\", "/").rstrip("/")
    if s_slash == "~" or s_slash.startswith("~/"):
        return s_slash
    try:
        h_root = (home_dir or Path.home()).resolve().as_posix().rstrip("/")
    except OSError:
        h_root = str(home_dir or Path.home()).replace("\\", "/").rstrip("/")
    if h_root and (s_slash == h_root or s_slash.startswith(h_root + "/")):
        return ("~" + s_slash[len(h_root) :]) or "~"
    if os.name == "nt" and h_root and (
        s_slash.lower() == h_root.lower() or s_slash.lower().startswith(h_root.lower() + "/")
    ):
        return ("~" + s_slash[len(h_root) :]) or "~"
    return PORTABLE_HOME_PREFIX_RE.sub("~", s_slash)


def _match_cwd_to_project_or_entity(
    repo_root: Path, cwd_str: str
) -> Tuple[Optional[Path], Optional[Dict[str, Any]], Optional[str]]:
    """
    Match `--cwd` against `path`/`repo`/`cwd`/`workspace`/`local_path` slots in
    `01-state/projects/*.md` and `01-state/entities.md`.
    Returns `(matched_project_path, matched_entity_dict, inferred_scope)`.
    """
    raw_s = (cwd_str or "").strip()
    is_win_drive_on_posix = os.name != "nt" and bool(re.match(r"^[A-Za-z]:[/\\]", raw_s))
    is_posix_abs_on_win = os.name == "nt" and raw_s.startswith("/")
    if is_win_drive_on_posix or is_posix_abs_on_win:
        cwd_norm = raw_s.replace("\\", "/").rstrip("/")
        cwd_tilde = _portable_home_path(raw_s)
    else:
        raw_cwd = Path(raw_s).expanduser()
        try:
            cwd_norm = (
                raw_cwd.resolve().as_posix().rstrip("/")
                if raw_cwd.exists()
                else str(raw_cwd).replace("\\", "/").rstrip("/")
            )
        except OSError:
            cwd_norm = str(raw_cwd).replace("\\", "/").rstrip("/")
        cwd_tilde = _portable_home_path(cwd_norm)
        if not cwd_tilde.startswith("~"):
            raw_tilde = _portable_home_path(raw_s)
            if raw_tilde.startswith("~"):
                cwd_tilde = raw_tilde

    path_slot_keys = {"path", "repo", "cwd", "workspace", "dir", "local_path", "工作区"}

    def _path_score(candidate_val: str) -> int:
        val = candidate_val.strip().strip("`").strip('"').strip("'")
        if not val:
            return 0
        val_slash = val.replace("\\", "/").rstrip("/")
        val_is_foreign = (
            (os.name != "nt" and bool(re.match(r"^[A-Za-z]:/", val_slash)))
            or (os.name == "nt" and val.startswith("/"))
        )
        exp = ""
        if not val_is_foreign and (
            val.startswith(("~", "/")) or bool(re.match(r"^[A-Za-z]:[/\\]", val))
        ):
            try:
                p_val = Path(val).expanduser()
                exp = (
                    p_val.resolve().as_posix().rstrip("/")
                    if p_val.exists()
                    else str(p_val).replace("\\", "/").rstrip("/")
                )
            except Exception:
                exp = ""
        for target in (cwd_norm, cwd_tilde):
            if not target:
                continue
            if exp and (target == exp or target.startswith(exp + "/")):
                return len(exp) + 100
            if val_slash and (target == val_slash or target.startswith(val_slash + "/")):
                return len(val_slash) + 50
            if os.name == "nt":
                t_low = target.lower()
                if exp and (t_low == exp.lower() or t_low.startswith(exp.lower() + "/")):
                    return len(exp) + 100
                if val_slash and (t_low == val_slash.lower() or t_low.startswith(val_slash.lower() + "/")):
                    return len(val_slash) + 50
        # Cross-OS & cross-username home normalization (macOS /Users/<u> <-> Linux /home/<u> <-> Windows C:\Users\<u>)
        val_tilde = (
            _portable_home_path(val)
            if (val.startswith(("~", "/")) or bool(re.match(r"^[A-Za-z]:[/\\]", val)))
            else ""
        )
        if val_tilde and val_tilde != "~" and val_tilde.count("/") >= 1 and cwd_tilde.startswith("~"):
            if cwd_tilde == val_tilde or cwd_tilde.startswith(val_tilde + "/"):
                return len(val_tilde) + 80
            if cwd_tilde.lower() == val_tilde.lower() or cwd_tilde.lower().startswith(val_tilde.lower() + "/"):
                return len(val_tilde) + 75
        return 0

    best_proj: Optional[Path] = None
    best_proj_score = 0
    best_proj_scope: Optional[str] = None

    proj_dir = repo_root / "01-state" / "projects"
    if proj_dir.exists():
        for p in proj_dir.glob("*.md"):
            if p.name.startswith("."):
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            slots = _parse_slots_table(body)
            score = 0
            for k, v, _, _ in slots:
                if k.lower() in path_slot_keys or "/" in v or "\\" in v:
                    score = max(score, _path_score(v))
            if score == 0:
                for cand_m in re.findall(r"(?:~/|/|[A-Za-z]:[/\\])[A-Za-z0-9_.\-/\\]+", body):
                    score = max(score, _path_score(cand_m))
            if score > best_proj_score:
                best_proj_score = score
                best_proj = p
                best_proj_scope = slugify(str(meta.get("scope") or "general"))

    best_ent: Optional[Dict[str, Any]] = None
    best_ent_score = 0
    ent_path = repo_root / "01-state" / "entities.md"
    if ent_path.exists():
        for ent in _parse_entities_blocks(ent_path.read_text(encoding="utf-8", errors="replace")):
            score = 0
            for k, v, _, _ in ent["slots"]:
                if k.lower() in path_slot_keys or "/" in v or "\\" in v:
                    score = max(score, _path_score(v))
            if score == 0:
                for cand_m in re.findall(r"(?:~/|/|[A-Za-z]:[/\\])[A-Za-z0-9_.\-/\\]+", ent["prose"]):
                    score = max(score, _path_score(cand_m))
            if score > best_ent_score:
                best_ent_score = score
                best_ent = ent

    if best_proj is not None:
        return best_proj, best_ent if best_ent_score > 0 else None, best_proj_scope
    if best_ent is not None:
        return None, best_ent, best_ent["scope"]
    return None, None, None


def render_cron_context(
    repo_root: Path,
    agent: Optional[str] = None,
    now_override: Optional[dt.datetime] = None,
) -> str:
    """Ultra-lean (`<= 50` lines) heartbeat slice for scheduled autonomous timers."""
    owner_tz = _resolve_owner_tz(repo_root)
    ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
    today = ref_now.strftime("%Y-%m-%d")
    _, preferred_lang = _resolve_repo_language(repo_root)
    lang_directive = _language_directive_line(preferred_lang)

    handoff_path = repo_root / "01-state" / "handoff.md"
    _with_repo_lock(repo_root, lambda: _evict_expired_handoff_tasks(handoff_path, ref_now))
    _, _, task_rows = _parse_handoff_workstreams_and_tasks(handoff_path, ref_now, DEFAULT_HANDOFF_TTL_DAYS)
    parsed_tasks = [t for r in task_rows if (t := _parse_task_row(r)) is not None]
    away_windows = [
        t for t in parsed_tasks
        if t["kind"].upper() == "AWAY" and (t["expires"] == "-" or t["expires"] >= today)
    ]

    automations = _parse_automations_file(repo_root / "01-state" / "automations.md")
    if agent:
        my_autos = [
            a for a in automations
            if a["status"].lower() in ("running", "transferring")
            and _agent_matches_owner(a["active_runner"], agent)
        ]
    else:
        my_autos = [a for a in automations if a["status"].lower() in ("running", "transferring")]

    actionable_tasks: List[Dict[str, str]] = []
    for t in parsed_tasks:
        if t["kind"].upper() == "AWAY":
            continue
        suppressed, _ = _is_task_nudge_suppressed(t["nudge_state"], today)
        if suppressed:
            continue
        if agent and t["steward"] != "-" and not _agent_matches_owner(t["steward"], agent):
            continue
        actionable_tasks.append(t)

    ent_path = repo_root / "01-state" / "entities.md"
    ops_entities = [
        e for e in (
            _parse_entities_blocks(ent_path.read_text(encoding="utf-8", errors="replace"))
            if ent_path.exists()
            else []
        )
        if e["scope"] == "ops"
    ]

    lines: List[str] = [
        f"# kkMemo Cron Heartbeat Slice (`today={today}`" + (f", `agent={agent}`)" if agent else ")"),
        "> 🟢 Routine green patrols perform 0 writes / 0 commits / 0 pushes; persist only real state changes.",
    ]
    if lang_directive:
        lines.append(f"- {lang_directive}")
    if away_windows:
        for aw in away_windows[:2]:
            lines.append(
                f"- ✈️ **[AWAY] DND Active**: **{aw['title']}** (until `{aw['expires']}`) — pause non-urgent nudges"
            )
    else:
        lines.append("- 🏠 No active `[AWAY]` DND window")

    lines.append(f"## 1. Active Automations ({len(my_autos)})")
    if my_autos:
        for a in my_autos[:8]:
            lines.append(f"- `{a['id']}` ({a['schedule']}, `{a['active_runner']}`): {a['title']} — {a['notes'][:45]}")
    else:
        lines.append("- *(No matching active automations)*")

    lines.append(
        f"## 2. Actionable Tasks ({len(actionable_tasks)} — call `kkmemo task nudge` before reminding)"
    )
    if actionable_tasks:
        for t in actionable_tasks[:8]:
            lines.append(f"- `{t['id']}` **{t['title']}** [`{t['nudge_state']}`, due:`{t['expires']}`]: {t['content'][:45]}")
    else:
        lines.append("- *(0 actionable tasks — stay silent)*")

    if ops_entities:
        lines.append("## 3. Ops Node Slots & Redlines (`ops`)")
        for ent in ops_entities[:6]:
            kv = ", ".join(f"`{k}`={v[:32]}" for k, v, _, _ in ent["slots"][:5])
            lines.append(f"- **{ent['title']}**: {kv or ent['prose'][:60]}")

    if len(lines) > MAX_CRON_LINES:
        lines = lines[: MAX_CRON_LINES - 1] + ["- *(Reached 50-line Cron cap)*"]
    return "\n".join(lines) + "\n"


def _load_catalog_entries_readonly(
    repo_root: Path,
    refresh: bool = False,
    now_override: Optional[dt.datetime] = None,
) -> Dict[str, Any]:
    """Read `99-system/catalog.jsonl` without writing disk or scanning `03-episodes/`; rebuild only if missing or forced."""
    cat_path = repo_root / "99-system" / "catalog.jsonl"
    if not refresh and cat_path.is_file() and not cat_path.is_symlink():
        entries: List[Dict[str, Any]] = []
        try:
            for ln in cat_path.read_text(encoding="utf-8", errors="replace").splitlines():
                ln_s = ln.strip()
                if not ln_s:
                    continue
                try:
                    obj = json.loads(ln_s)
                    if isinstance(obj, dict):
                        entries.append(obj)
                except json.JSONDecodeError:
                    continue
            gen_at = ""
            ctx_path = repo_root / "CONTEXT.md"
            if ctx_path.is_file() and not ctx_path.is_symlink():
                c_meta, _ = parse_frontmatter(ctx_path.read_text(encoding="utf-8", errors="replace"))
                gen_at = str(c_meta.get("compiled_at") or "").strip()
            if not gen_at:
                gen_at = _iso_ts(now_override or dt.datetime.now(dt.timezone.utc))
            return {"entries": entries, "stats": {"generated_at": gen_at}}
        except OSError:
            pass
    return _with_repo_lock(repo_root, lambda: build_catalog_and_stats(repo_root))


def _check_context_unchanged_since(repo_root: Path, since_token: str, mode: str) -> Optional[str]:
    """Return a 1-line UNCHANGED notice when compiled_at matches `since_token` and no hot-state file is newer."""
    token = (since_token or "").strip().strip('"').strip("'")
    if not token:
        return None
    eff_mode = (mode or "interactive").strip().lower()
    if eff_mode == "autonomous":
        target = repo_root / "00-lenses" / "steward.md"
    elif eff_mode == "advisor":
        target = repo_root / "00-lenses" / "advisor.md"
    else:
        target = repo_root / "CONTEXT.md"
    if not target.is_file() or target.is_symlink():
        target = repo_root / "CONTEXT.md"
    if not target.is_file() or target.is_symlink():
        return None
    try:
        meta, _ = parse_frontmatter(target.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return None
    compiled_at = str(meta.get("compiled_at") or "").strip()
    if not compiled_at or compiled_at != token:
        return None
    compiled_dt = _parse_dt_safe(compiled_at)
    if compiled_dt is None:
        return None
    compiled_epoch = compiled_dt.timestamp()
    for rel_dir in ("01-state", "01-state/projects", "02-playbooks", "04-inbox"):
        d = repo_root / rel_dir
        if not d.is_dir() or d.is_symlink():
            continue
        try:
            for p in d.iterdir():
                if not p.name.endswith(".md") or p.name.startswith(".") or p.name.lower() == "readme.md":
                    continue
                if p.is_symlink() or not p.is_file():
                    continue
                if p.stat().st_mtime > compiled_epoch + 1.0:
                    return None
        except OSError:
            return None
    return f"UNCHANGED (compiled_at: {compiled_at}; no new memory updates since your last read)\n"


def render_focused_context(
    repo_root: Path,
    cwd: Optional[str] = None,
    scope: Optional[str] = None,
    mode: str = "interactive",
    agent: Optional[str] = None,
    refresh: bool = False,
    now_override: Optional[dt.datetime] = None,
) -> str:
    """
    Assemble Role-Adaptive runtime context:
      - `interactive` (default, <=160 lines): Narrow & deep (`CONTEXT.md` + matched project slots + domain lens,
        omitting autonomous automation lock noise & unrelated life/health clutter when coding).
      - `autonomous` (<=240 lines): Steward Summary (`00-lenses/steward.md` + optional `--agent` spotlight).
      - `advisor` (<=180 lines): Advisor Summary (`00-lenses/advisor.md`, zero cron noise).
      - `cron` (<=50 lines): Ultra-lean heartbeat slice (`[AWAY]` + owned automations + actionable tasks + ops slots).
    """
    eff_mode = (mode or "interactive").strip().lower()
    if eff_mode == "cron":
        return render_cron_context(repo_root, agent=agent, now_override=now_override)

    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"

    ctx_path = repo_root / "CONTEXT.md"
    steward_file = repo_root / "00-lenses" / "steward.md"
    advisor_file = repo_root / "00-lenses" / "advisor.md"
    needs_compile = bool(
        refresh
        or not ctx_path.exists()
        or (eff_mode == "autonomous" and not steward_file.exists())
        or (eff_mode == "advisor" and not advisor_file.exists())
    )
    if needs_compile:
        def _refresh_views() -> None:
            idx_d_inner = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_d_inner, now_override=now_override)
        _with_repo_lock(repo_root, _refresh_views)

    if eff_mode == "advisor":
        if advisor_file.exists():
            return advisor_file.read_text(encoding="utf-8", errors="replace")
        owner_tz = _resolve_owner_tz(repo_root)
        ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
        today = ref_now.strftime("%Y-%m-%d")
        idx_d = _load_catalog_entries_readonly(repo_root, refresh=refresh, now_override=now_override)
        cool_cfg = _load_cooling_config(repo_root)
        active_ws, _, task_rows = _parse_handoff_workstreams_and_tasks(
            repo_root / "01-state" / "handoff.md", ref_now, cool_cfg["handoff_ttl_days"], cool_cfg["handoff_immunity_floor"]
        )
        parsed_tasks = [t for r in task_rows if (t := _parse_task_row(r)) is not None]
        away_windows = [
            t for t in parsed_tasks
            if t["kind"].upper() == "AWAY" and (t["expires"] == "-" or t["expires"] >= today)
        ]
        regular_tasks = [t for t in parsed_tasks if t["kind"].upper() != "AWAY"]
        pending_inbox = [e for e in idx_d["entries"] if e["layer"] == "INBOX"]
        a_lines = _build_advisor_summary_lines(
            repo_root=repo_root,
            now_iso=idx_d["stats"]["generated_at"],
            today=today,
            profile_path=repo_root / "01-state" / "profile.md",
            away_windows=away_windows,
            pending_inbox=pending_inbox,
            active_ws=active_ws,
            regular_tasks=regular_tasks,
            active_projects=[],
            active_playbooks=[],
        )
        return "\n".join(a_lines) + "\n"

    if eff_mode == "autonomous":
        if not agent and steward_file.exists():
            return steward_file.read_text(encoding="utf-8", errors="replace")
        owner_tz = _resolve_owner_tz(repo_root)
        ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
        today = ref_now.strftime("%Y-%m-%d")
        idx_d = _load_catalog_entries_readonly(repo_root, refresh=refresh, now_override=now_override)
        cool_cfg = _load_cooling_config(repo_root)
        active_ws, _, task_rows = _parse_handoff_workstreams_and_tasks(
            repo_root / "01-state" / "handoff.md", ref_now, cool_cfg["handoff_ttl_days"], cool_cfg["handoff_immunity_floor"]
        )
        parsed_tasks = [t for r in task_rows if (t := _parse_task_row(r)) is not None]
        away_windows = [
            t for t in parsed_tasks
            if t["kind"].upper() == "AWAY" and (t["expires"] == "-" or t["expires"] >= today)
        ]
        automations_list = _parse_automations_file(repo_root / "01-state" / "automations.md")
        ent_path = repo_root / "01-state" / "entities.md"
        entities_list = (
            _parse_entities_blocks(ent_path.read_text(encoding="utf-8", errors="replace"))
            if ent_path.exists()
            else []
        )
        proj_dir = repo_root / "01-state" / "projects"
        active_projects: List[Dict[str, Any]] = []
        if proj_dir.exists():
            for p in sorted(proj_dir.glob("*.md")):
                if p.name.startswith(".") or p.name.lower() == "readme.md":
                    continue
                pm, pb = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
                if str(pm.get("status", "active")).lower() in RETIRED_STATUSES:
                    continue
                active_projects.append(
                    {
                        "path": p.relative_to(repo_root).as_posix(),
                        "slug": p.stem,
                        "title": str(pm.get("title") or extract_first_heading(pb, p.stem)),
                        "scope": slugify(str(pm.get("scope") or "general")),
                        "slots": _parse_slots_table(pb),
                        "summary": str(pm.get("summary") or p.stem),
                    }
                )
        pending_inbox = [e for e in idx_d["entries"] if e["layer"] == "INBOX"]
        stale_by_path = {e["path"]: list(e.get("stale_refs") or []) for e in idx_d["entries"] if e.get("stale_refs")}
        s_lines = _build_steward_summary_lines(
            repo_root=repo_root,
            now_iso=idx_d["stats"]["generated_at"],
            today=today,
            profile_path=repo_root / "01-state" / "profile.md",
            away_windows=away_windows,
            pending_inbox=pending_inbox,
            stale_by_path=stale_by_path,
            automations_list=automations_list,
            active_ws=active_ws,
            parsed_tasks=parsed_tasks,
            entities_list=entities_list,
            active_projects=active_projects,
            agent_filter=agent,
        )
        return "\n".join(s_lines) + "\n"

    # Default: `interactive` mode (<=160 lines, narrow & deep)
    matched_proj: Optional[Path] = None
    matched_ent: Optional[Dict[str, Any]] = None
    inferred_scope: Optional[str] = None
    if cwd:
        matched_proj, matched_ent, inferred_scope = _match_cwd_to_project_or_entity(repo_root, cwd)

    target_scope = slugify(scope) if scope else inferred_scope
    if target_scope and not (repo_root / "00-lenses" / f"{target_scope}.md").exists():
        norm_sc, _ = normalize_scope(target_scope, repo_root)
        if (repo_root / "00-lenses" / f"{norm_sc}.md").exists():
            target_scope = norm_sc

    is_work_focus = bool(target_scope in ("dev", "ops", "work") and (matched_proj or matched_ent or scope))

    kernel_lines = ctx_path.read_text(encoding="utf-8", errors="replace").splitlines()
    out_lines: List[str] = []
    for ln in kernel_lines:
        s_ln = ln.strip()
        if re.match(r"^##\s+\d+\.\s+`?\.\/(?:kkmemo|kkai)`?", s_ln):
            break
        if is_work_focus and s_ln.startswith(
            (
                "- 🤖 **Active Automations",
                "- ✈️ **Active [AWAY]",
            )
        ):
            continue
        out_lines.append(ln)

    if matched_proj and matched_proj.exists():
        raw_p = matched_proj.read_text(encoding="utf-8", errors="replace")
        p_meta, p_body = parse_frontmatter(raw_p)
        p_title = str(p_meta.get("title") or matched_proj.stem)
        rel_p = matched_proj.relative_to(repo_root).as_posix()
        out_lines.append(f"## 🎯 Matched Workspace Project: {p_title} (`{rel_p}`)")
        slots = _parse_slots_table(p_body)
        if slots:
            out_lines.append(_render_slots_table(slots, ui_skeleton=ui_skeleton))
        narr = HISTORY_SPLIT_RE.split(p_body)[0].strip()
        narr = re.sub(r"^#\s+[^\n]+\n*", "", narr).strip()
        narr = SLOTS_SECTION_STRIP_RE.sub("", narr).strip()
        narr = re.sub(
            r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", narr
        ).strip()
        narr_lines = [ln for ln in narr.splitlines() if ln.strip()]
        out_lines.extend(narr_lines[:14])
        out_lines.append("")

    elif matched_ent:
        out_lines.append(f"## 🎯 Matched Workspace Entity: {matched_ent['title']}")
        if matched_ent["slots"]:
            out_lines.append(_render_slots_table(matched_ent["slots"], ui_skeleton=ui_skeleton))
        if matched_ent["prose"]:
            out_lines.append(matched_ent["prose"][:200])
        out_lines.append("")

    if target_scope:
        lens_path = repo_root / "00-lenses" / f"{target_scope}.md"
        if lens_path.exists():
            _, lens_body = parse_frontmatter(lens_path.read_text(encoding="utf-8", errors="replace"))
            lens_lines = [
                ln for ln in lens_body.splitlines()
                if not ln.strip().startswith(("> Back to Global Summary", "> Back to Global Kernel", "- 🌐 **Preferred Language:"))
            ]
            out_lines.append(f"## 🔍 Focused Domain Lens (`00-lenses/{target_scope}.md`)")
            remaining_budget = max(10, MAX_FOCUSED_LINES - len(out_lines) - 2)
            out_lines.extend(lens_lines[:remaining_budget])
            if len(lens_lines) > remaining_budget:
                out_lines.append(
                    f"- *(Full lens in [`00-lenses/{target_scope}.md`](./00-lenses/{target_scope}.md))*"
                )

    if len(out_lines) > MAX_FOCUSED_LINES:
        out_lines = out_lines[: MAX_FOCUSED_LINES - 1] + [
            f"- *(Reached {MAX_FOCUSED_LINES}-line interactive context cap)*"
        ]
    return "\n".join(out_lines) + "\n"


def cmd_context(args: argparse.Namespace, repo_root: Path) -> int:
    mode = getattr(args, "mode", "interactive") or "interactive"
    no_pull = bool(getattr(args, "no_pull", False))
    has_now = bool(getattr(args, "now", None))
    do_refresh = bool(getattr(args, "refresh", False) or has_now)
    if_changed_since = getattr(args, "if_changed_since", None)
    if not no_pull and not has_now:
        _fast_smart_pull_if_stale(repo_root)
    if if_changed_since and not do_refresh:
        unchanged_msg = _check_context_unchanged_since(repo_root, str(if_changed_since), mode)
        if unchanged_msg is not None:
            print(unchanged_msg, end="")
            return 0
    ref_now = _effective_now(getattr(args, "now", None), repo_root)
    txt = render_focused_context(
        repo_root,
        cwd=getattr(args, "cwd", None),
        scope=getattr(args, "scope", None),
        mode=mode,
        agent=getattr(args, "agent", None),
        refresh=do_refresh,
        now_override=ref_now if has_now else None,
    )
    if mode == "interactive" and not no_pull and not has_now:
        upd = _check_upstream_update_notice(repo_root)
        if upd:
            txt = _append_update_notice(txt, upd, repo_root)
    print(txt, end="")
    return 0


# ---------------------------------------------------------------------------
# Inbox Capture, Triage List & Drop (`04-inbox/`)
# ---------------------------------------------------------------------------

def _find_inbox_candidate(repo_root: Path, raw_target: str) -> Tuple[Optional[Path], str]:
    """Strictly locate a pending `.md` candidate inside `04-inbox/` (blocking path traversal & symlinks)."""
    inbox_dir = repo_root / "04-inbox"
    target_arg = (raw_target or "").strip()
    if not target_arg:
        return None, "empty candidate target"

    # 1. Direct path check (must stay strictly inside 04-inbox/)
    for cand_raw in (target_arg, f"04-inbox/{Path(target_arg).name}" if "/" not in target_arg and "\\" not in target_arg else ""):
        if not cand_raw:
            continue
        confined = _resolve_confined_path(repo_root, cand_raw, allowed_roots=("04-inbox",), require_md=True)
        if confined and confined.exists():
            if confined.name.startswith((".", "conflict-")) or confined.name.lower() == "readme.md":
                return None, f"refused reserved file in 04-inbox/: {confined.name}"
            return confined, ""

    # If caller passed an explicit path separator or traversal outside 04-inbox/, reject immediately!
    if "/" in target_arg or "\\" in target_arg or ".." in target_arg or Path(target_arg).is_absolute():
        return None, f"candidate must reside inside 04-inbox/: {target_arg}"

    if not inbox_dir.exists() or inbox_dir.is_symlink():
        return None, f"candidate not found in 04-inbox/: {target_arg}"

    all_candidates = [
        p for p in sorted(inbox_dir.glob("*.md"))
        if not p.is_symlink() and not p.name.startswith((".", "conflict-")) and p.name.lower() != "readme.md"
    ]
    # Also support numeric index from `./kkmemo inbox list` (1-based)
    if target_arg.isdigit():
        idx_1 = int(target_arg)
        if 1 <= idx_1 <= len(all_candidates):
            return all_candidates[idx_1 - 1], ""

    id_matches = [
        p
        for p in all_candidates
        if str(parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))[0].get("id", "")).lower()
        == target_arg.lower()
    ]
    if len(id_matches) == 1:
        return id_matches[0], ""

    matches = [
        p for p in all_candidates
        if target_arg.lower() in p.name.lower()
        or target_arg.lower() in str(parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))[0].get("title", "")).lower()
    ]
    if not matches:
        return None, f"candidate not found in 04-inbox/: {target_arg}"
    if len(matches) > 1:
        names = "\n".join(f"  - {mp.name}" for mp in matches)
        return None, f"ambiguous candidate '{target_arg}' matched {len(matches)} files. Specify exact filename:\n{names}"
    return matches[0], ""


def cmd_inbox_list(args: argparse.Namespace, repo_root: Path) -> int:
    inbox_dir = repo_root / "04-inbox"
    now = _effective_now(getattr(args, "now", None), repo_root)
    candidates: List[Tuple[Path, Dict[str, Any], str]] = []
    if inbox_dir.exists() and not inbox_dir.is_symlink():
        for p in sorted(inbox_dir.glob("*.md")):
            if p.is_symlink() or p.name.startswith((".", "conflict-")) or p.name.lower() == "readme.md":
                continue
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            if _is_retired_doc("INBOX", str(meta.get("status") or "pending")):
                continue
            m_b = re.search(r"##\s+(?:候选内容正文|Candidate Content)\s*\n+([\s\S]*)", body)
            excerpt = re.sub(r"\s+", " ", (m_b.group(1) if m_b else body).strip())[:90]
            candidates.append((p, meta, excerpt))

    if not candidates:
        print("[kkmemo inbox] 04-inbox/ is clean (0 pending candidates).")
        return 0

    print(f"[kkmemo inbox] Pending candidates in 04-inbox/ ({len(candidates)}):")
    for idx, (p, meta, excerpt) in enumerate(candidates, start=1):
        c_type = str(meta.get("candidate_type") or "insight")
        c_scope = str(meta.get("scope") or "general")
        c_title = str(meta.get("title") or p.stem)
        mentions = int(meta.get("mentions") or 1)
        prop_target = str(meta.get("proposed_target_file") or f"02-playbooks/{p.stem}.md")
        created_dt = _parse_dt_safe(str(meta.get("created_at") or ""))
        age_d = int(_age_days(created_dt, now)) if created_dt else 0
        tags = meta.get("topic_tags") or []
        untrusted_flag = " ⚠️[UNTRUSTED]" if "untrusted-external" in (tags if isinstance(tags, list) else str(tags)) else ""
        print(
            f"  {idx}. [{c_type}|{c_scope}|x{mentions}|{age_d}d]{untrusted_flag} {c_title}\n"
            f"     File: {p.name} -> Target: {prop_target}\n"
            f"     Note: {excerpt}"
        )
    print(
        "  💡 Triage actions: `./kkmemo promote <file_or_#index> [--slug <handbook> --mode append|upsert]` | "
        "`./kkmemo inbox drop <file_or_#index>`"
    )
    return 0


def cmd_inbox_drop(args: argparse.Namespace, repo_root: Path) -> int:
    cand_path, err = _find_inbox_candidate(repo_root, args.candidate)
    if cand_path is None:
        print(f"[kkmemo inbox] Error: {err}", file=sys.stderr)
        return 1

    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)
    reason_s, _ = redact.redact_text(getattr(args, "reason", None) or "dropped-during-triage")

    raw = cand_path.read_text(encoding="utf-8", errors="replace")
    expired_dir = repo_root / "03-episodes" / "expired-inbox"
    expired_dir.mkdir(parents=True, exist_ok=True)
    updated_raw = _update_frontmatter_keys(
        raw,
        {
            "status": "status: archived",
            "archived_reason": f"archived_reason: {_yaml_dq(reason_s)}",
            "archived_at": f'archived_at: "{iso_now}"',
        },
    )
    dest_path = expired_dir / cand_path.name
    if dest_path.exists():
        dest_path = expired_dir / f"{today}-{cand_path.name}"
    dest_path.write_text(updated_raw, encoding="utf-8")
    rel_c = cand_path.relative_to(repo_root).as_posix()
    cand_path.unlink()

    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    print(f"[kkmemo inbox] Dropped candidate {rel_c} (archived safely to {dest_path.relative_to(repo_root).as_posix()})")
    return 0


def cmd_inbox_add(args: argparse.Namespace, repo_root: Path) -> int:
    c_type = str(getattr(args, "type", "insight") or "insight").lower()
    if c_type not in VALID_MEMORY_TYPES:
        print(f"[kkmemo inbox] Error: invalid candidate type: {c_type}", file=sys.stderr)
        return 1
    inj_rule = _detect_prompt_injection(args.title, args.content, getattr(args, "tags", "") or "")
    if inj_rule:
        print(f"[kkmemo security] BLOCKED suspected prompt injection payload in inbox ({inj_rule}).", file=sys.stderr)
        return 1

    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)
    slug = slugify(args.title)
    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"

    safe_title, t_f = redact.redact_text(args.title)
    safe_content, c_f = redact.redact_text(args.content)
    redacted_total = sum(int(x["count"]) for x in t_f + c_f)
    raw_scope = getattr(args, "scope", None) or "general"
    scope, preserved_tag = normalize_scope(raw_scope, repo_root)
    extra_tags_str = getattr(args, "tags", "") or ""
    inbox_tags = [t.strip() for t in extra_tags_str.split(",") if t.strip()]
    if preserved_tag and preserved_tag not in inbox_tags:
        inbox_tags.append(preserved_tag)

    target_layer_map = {
        "decision": ("PLAYBOOK", f"02-playbooks/adr-{slug}.md"),
        "adr": ("PLAYBOOK", f"02-playbooks/adr-{slug}.md"),
        "insight": ("PLAYBOOK", f"02-playbooks/{slug}.md"),
        "playbook": ("PLAYBOOK", f"02-playbooks/{slug}.md"),
        "sop": ("PLAYBOOK", f"02-playbooks/{slug}.md"),
        "rule": ("PLAYBOOK", f"02-playbooks/{slug}.md"),
        "preference": ("STATE", "01-state/profile.md"),
        "goal": ("STATE", "01-state/profile.md"),
        "entity": ("STATE", "01-state/entities.md"),
        "project": ("STATE", f"01-state/projects/{slug}.md"),
        "task": ("STATE", "01-state/handoff.md"),
    }
    target_layer, proposed_file = target_layer_map.get(
        c_type, ("PLAYBOOK", f"02-playbooks/{slug}.md")
    )

    inbox_dir = repo_root / "04-inbox"
    inbox_dir.mkdir(parents=True, exist_ok=True)

    # Check Inbox Resonance against existing pending candidates (with 6-hour multi-bot cooldown!)
    new_tokens = set(_cjk_query_tokens(f"{safe_title} {safe_content}"))
    for existing_p in sorted(inbox_dir.glob("*.md")):
        if existing_p.is_symlink() or existing_p.name.startswith((".", "conflict-")):
            continue
        raw_ex = existing_p.read_text(encoding="utf-8", errors="replace")
        ex_meta, ex_body = parse_frontmatter(raw_ex)
        if _is_retired_doc("INBOX", str(ex_meta.get("status") or "pending")):
            continue
        ex_title = str(ex_meta.get("title") or "")
        ex_slug = slugify(ex_title)
        ex_tokens = set(_cjk_query_tokens(f"{ex_title} {ex_body}"))
        union_len = len(new_tokens | ex_tokens)
        jaccard = (len(new_tokens & ex_tokens) / union_len) if union_len else 0.0
        if ex_slug == slug or jaccard >= 0.55:
            cur_mentions = int(ex_meta.get("mentions") or 1)
            prev_ts_str = str(ex_meta.get("last_mentioned_at") or ex_meta.get("created_at") or "")
            prev_dt = _parse_dt_safe(prev_ts_str)
            elapsed_sec = (
                (now.astimezone(dt.timezone.utc) - prev_dt.astimezone(dt.timezone.utc)).total_seconds()
                if prev_dt is not None
                else 999999.0
            )
            if -3600.0 <= elapsed_sec < INBOX_RESONANCE_COOLDOWN_SEC:
                updated_raw = _update_frontmatter_keys(
                    raw_ex,
                    {"updated_at": f'updated_at: "{iso_now}"'},
                )
                note = (
                    f"\n- `[{today}]` Cooldown supplement (`{args.source}`, <6h resonance unchanged): {safe_content[:120]}"
                )
                updated_raw = updated_raw.rstrip() + note + "\n"
                existing_p.write_text(updated_raw, encoding="utf-8")
                idx_data = build_catalog_and_stats(repo_root)
                compile_hot_context(repo_root, idx_data, now_override=now)
                print(
                    f"[kkmemo inbox] Merged into existing candidate (cooldown <6h, mentions unchanged={cur_mentions}): "
                    f"{existing_p.relative_to(repo_root).as_posix()}"
                )
                return 0

            mentions = cur_mentions + 1
            updated_raw = _update_frontmatter_keys(
                raw_ex,
                {
                    "mentions": f"mentions: {mentions}",
                    "last_mentioned_at": f'last_mentioned_at: "{iso_now}"',
                    "updated_at": f'updated_at: "{iso_now}"',
                },
            )
            note = f"\n- `[{today}]` Resonated mention (`{args.source}`): {safe_content[:120]}"
            updated_raw = updated_raw.rstrip() + note + "\n"
            existing_p.write_text(updated_raw, encoding="utf-8")
            idx_data = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_data, now_override=now)
            print(
                f"[kkmemo inbox] Resonated existing candidate (mentions={mentions}): "
                f"{existing_p.relative_to(repo_root).as_posix()}"
            )
            return 0

    out_path = inbox_dir / f"{today}-{slug}.md"
    if out_path.exists():
        out_path = inbox_dir / f"{today}-{slug}-{now.strftime('%H%M%S')}.md"

    src_conv = getattr(args, "source_conv", "") or "interactive-session"
    conf_val = getattr(args, "confidence", "medium")
    if conf_val not in ("high", "medium", "low"):
        conf_val = "medium"
    tags_line = (
        f"topic_tags: [{', '.join(_yaml_dq(t) for t in inbox_tags)}]"
        if inbox_tags
        else f"topic_tags: [{_yaml_dq(c_type)}]"
    )
    meta_bullets = [
        f"- **Source Agent**: `{args.source}` | **Scope**: `{scope}`",
        f"- **Target Layer**: `{target_layer}` (`{proposed_file}`)",
        f"- **Confidence**: `{conf_val}`",
        "",
        "## Candidate Content",
    ]
    md = "\n".join(
        [
            "---",
            f'id: "candidate-{today}-{slug}"',
            f"candidate_type: {c_type}",
            f"target_layer: {target_layer}",
            f"scope: {_yaml_dq(scope)}",
            f"proposed_target_file: {_yaml_dq(proposed_file)}",
            f"source: {_yaml_dq(args.source)}",
            f"source_conversation: {_yaml_dq(src_conv)}",
            f"confidence: {conf_val}",
            "status: pending",
            "mentions: 1",
            tags_line,
            f'created_at: "{iso_now}"',
            f'last_mentioned_at: "{iso_now}"',
            f'updated_at: "{iso_now}"',
            f"redacted_secrets: {redacted_total}",
            f"title: {_yaml_dq(safe_title)}",
            "---",
            "",
            f"# [Candidate {c_type.upper()}] {safe_title}",
            "",
            *meta_bullets,
            "",
            safe_content,
            "",
        ]
    )
    out_path.write_text(md, encoding="utf-8")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    print(f"[kkmemo inbox] Added candidate to: {out_path.relative_to(repo_root).as_posix()}")
    return 0


# ---------------------------------------------------------------------------
# Living State Singletons, Slots & Fast-Path Admission (`remember`, `slot`, `touch`)
# ---------------------------------------------------------------------------

def _insert_entry_most_recent_first(main_part: str, new_block: str, item_type: str) -> str:
    cleaned_lines: List[str] = []
    for ln in main_part.splitlines():
        s = ln.strip()
        if (
            PLACEHOLDER_LINE_RE.match(s)
            or "*(空白待建立" in ln
            or "*(Empty" in ln
            or "*(暂无活跃待办)*" in ln
            or "*(No active tasks)*" in ln
        ):
            continue
        cleaned_lines.append(ln)
    cleaned = "\n".join(cleaned_lines).rstrip()

    anchor_patterns: List[str] = []
    if item_type == "goal":
        anchor_patterns.append(r"(##\s+3\.\s+(?:长期目标|Long-Term Goals)[^\n]*\n+)")
    elif item_type == "preference":
        anchor_patterns.append(r"(##\s+2\.\s+(?:全局|Global Preferences|Preferences)[^\n]*\n+)")
    elif item_type == "entity":
        anchor_patterns.append(r"(##\s+1\.\s+(?:Entities|Shared Entities|Devices|核心实体台账|Canonical Entity Registry)[^\n]*\n+)")

    for pat in anchor_patterns:
        m = re.search(pat, cleaned)
        if m:
            idx = m.end()
            before = cleaned[:idx].rstrip()
            after = cleaned[idx:].lstrip("\n")
            return f"{before}\n\n{new_block}\n\n{after}" if after else f"{before}\n\n{new_block}"

    m_head = re.match(r"^(?:---\n[\s\S]*?\n---\n+)?#\s+[^\n]+\n+(?:>[^\n]*\n+)*", cleaned)
    if m_head:
        idx = m_head.end()
        before = cleaned[:idx].rstrip()
        after = cleaned[idx:].lstrip("\n")
        return f"{before}\n\n{new_block}\n\n{after}" if after else f"{before}\n\n{new_block}"

    return f"{cleaned}\n\n{new_block}"


def _upsert_singleton_state(
    target_path: Path,
    title: str,
    content: str,
    source: str,
    today: str,
    iso_now: str,
    item_type: str,
    scope: str = "general",
    set_slots: Optional[List[Tuple[str, str]]] = None,
    del_slots: Optional[List[str]] = None,
    done: bool = False,
    task_steward: str = "-",
    task_expires: str = "-",
    task_kind: str = "TODO",
) -> None:
    """
    Upsert a preference, goal, entity (with key-value slots), or task into
    `01-state/profile.md`, `01-state/entities.md`, or `01-state/handoff.md`.
    """
    if not target_path.exists():
        return
    raw = target_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(target_path.parent.parent)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    is_en = doc_ui == "en"

    # Resolve matched entity title early so entity_ts_<slug> tracks the primary entity!
    old_meta, _ = parse_frontmatter(raw)
    matched_ent: Optional[Dict[str, Any]] = None
    if item_type == "entity":
        matched_ent = _find_matching_entity(_parse_entities_blocks(raw), title)
    canonical_ent_title = matched_ent["title"] if matched_ent else title
    ent_slug = slugify(canonical_ent_title)
    ent_ts_key = f"entity_ts_{ent_slug.replace('-', '_')}"
    eff_iso = iso_now
    if item_type == "entity":
        prev_ts = str(old_meta.get(ent_ts_key) or "")
        if prev_ts and eff_iso <= prev_ts:
            prev_dt = _parse_dt_safe(prev_ts)
            if prev_dt:
                eff_iso = _iso_ts(prev_dt + dt.timedelta(microseconds=10))
        raw = _update_frontmatter_keys(
            raw,
            {
                "updated_at": f'updated_at: "{eff_iso}"',
                ent_ts_key: f'{ent_ts_key}: "{eff_iso}"',
            },
        )
    else:
        raw = _update_frontmatter_keys(raw, {"updated_at": f'updated_at: "{eff_iso}"'})

    main_part, existing_hist_rows = _split_history_table(raw)
    is_handoff_file = target_path.name == "handoff.md"
    hist_header = _history_section_header(doc_ui, is_handoff=is_handoff_file)

    action_verb = "Added"
    match_marker = f"{item_type}: {title}".replace("|", "/").lower()

    if item_type == "task":
        esc_title = title.replace("|", "\\|").replace("\n", " ").strip()
        m_tasks = TASKS_SEC2_RE.search(main_part)
        parsed_existing: List[Dict[str, str]] = []
        if m_tasks:
            for ln in m_tasks.group(2).splitlines():
                pt = _parse_task_row(ln)
                if pt:
                    parsed_existing.append(pt)

        if done:
            action_verb = "Completed"
            removed_desc = esc_title
            title_lower = title.strip().lower()
            exact_idx = next(
                (
                    idx
                    for idx, pt in enumerate(parsed_existing)
                    if pt["id"].lower() == title_lower or pt["title"].lower() == title_lower
                ),
                None,
            )
            drop_idx = (
                exact_idx
                if exact_idx is not None
                else next(
                    (
                        idx
                        for idx, pt in enumerate(parsed_existing)
                        if title_lower in pt["id"].lower() or title_lower in pt["title"].lower()
                    ),
                    None,
                )
            )
            kept_rows: List[str] = []
            for idx, pt in enumerate(parsed_existing):
                if idx == drop_idx:
                    removed_desc = f"{pt['id']} ({pt['title']})"
                    continue
                kept_rows.append(_format_task_row(pt))
            if not kept_rows:
                kept_rows.append(_tasks_empty_row(doc_ui))
            if m_tasks:
                main_part = (
                    main_part[: m_tasks.start()]
                    + _tasks_section_header(doc_ui)
                    + "\n"
                    + "\n".join(kept_rows)
                    + "\n"
                    + main_part[m_tasks.end() :]
                )
            match_marker = title.replace("|", "/").lower()
            clean_summary = f"[Task Completed] {removed_desc}".replace("|", "/")
        else:
            prefix = "AWAY" if task_kind.upper() == "AWAY" else "TASK"
            task_id = f"{prefix}-{today.replace('-', '')}-{uuid.uuid4().hex[:4]}"
            new_task = {
                "id": task_id,
                "title": title,
                "kind": task_kind.upper() if task_kind else "TODO",
                "steward": task_steward or "-",
                "expires": task_expires or "-",
                "nudge_state": "muted" if task_kind.upper() == "AWAY" else "nudges:0/2",
                "content": content,
            }
            new_row = _format_task_row(new_task)
            all_rows = [new_row] + [_format_task_row(pt) for pt in parsed_existing]
            if m_tasks:
                main_part = (
                    main_part[: m_tasks.start()]
                    + _tasks_section_header(doc_ui)
                    + "\n"
                    + "\n".join(all_rows)
                    + "\n"
                    + main_part[m_tasks.end() :]
                )
            else:
                main_part = (
                    main_part.rstrip()
                    + "\n\n"
                    + _tasks_section_header(doc_ui)
                    + "\n"
                    + "\n".join(all_rows)
                    + "\n"
                )
            clean_summary = f"Added {new_task['kind'].lower()}: {title} ({task_id})".replace("|", "/")

    elif item_type == "entity":
        eff_title = canonical_ent_title
        eff_scope = scope if scope != "general" else (matched_ent["scope"] if matched_ent else "general")
        old_slots = matched_ent["slots"] if matched_ent else []
        old_prose = matched_ent["prose"] if matched_ent else ""

        new_slots, slot_notes = _apply_slot_mutations(
            old_slots,
            set_slots or [],
            del_keys=del_slots or [],
            today=today,
            source=source,
            entity_label=eff_title,
            ui_skeleton=doc_ui,
        )
        _echo_slot_diffs(slot_notes)
        eff_prose = content.strip() if content.strip() else old_prose

        block_parts = [f"### [{today}] {eff_title} (`source: {source}`, `scope: {eff_scope}`)"]
        if new_slots:
            block_parts.append("")
            block_parts.append(_render_slots_table(new_slots, ui_skeleton=doc_ui))
        if eff_prose:
            block_parts.append("")
            block_parts.append(eff_prose)
        new_block = "\n".join(block_parts)

        existing_pattern = re.compile(
            rf"\n*###\s+\[[0-9-]{{10}}\]\s+{re.escape(eff_title)}\s+\(`source:[^)]+\)\n+[\s\S]*?(?=\n###\s+\[[0-9-]{{10}}\]|\n##\s+|\Z)"
        )
        if existing_pattern.search(main_part):
            main_part = existing_pattern.sub("", main_part, count=1).rstrip()
            action_verb = "Upgraded"
        main_part = _insert_entry_most_recent_first(main_part, new_block, "entity")
        clean_summary = (
            "; ".join(slot_notes) if (slot_notes and not content.strip()) else f"{action_verb} entity: {eff_title}"
        ).replace("|", "/")

    else:
        new_block = f"### [{today}] {title} (`source: {source}`)\n\n{content.strip()}"
        existing_pattern = re.compile(
            rf"\n*###\s+\[[0-9-]{{10}}\]\s+{re.escape(title)}\s+\(`source:[^`]+`\)\n+[\s\S]*?(?=\n###\s+\[[0-9-]{{10}}\]|\n##\s+|\Z)"
        )
        if existing_pattern.search(main_part):
            main_part = existing_pattern.sub("", main_part, count=1).rstrip()
            action_verb = "Upgraded"
        main_part = _insert_entry_most_recent_first(main_part, new_block, item_type)
        clean_summary = f"{action_verb} {item_type}: {title}".replace("|", "/")

    updated_hist: List[str] = []
    for h_row in existing_hist_rows:
        if "| `present` |" in h_row and match_marker in h_row.lower():
            updated_hist.append(h_row.replace("| `present` |", f"| `{today}` |"))
        else:
            updated_hist.append(h_row)

    if is_handoff_file:
        end_col = today if done else "present"
        updated_hist.insert(0, f"| `{today}` | `{end_col}` | `{source}` | {clean_summary} |")
    else:
        end_tag = today if (item_type == "task" and done) else "present"
        updated_hist.insert(0, f"| `{today}` | `{end_tag}` | {clean_summary} | `{source}` |")

    updated_hist = updated_hist[:MAX_HISTORY_ROWS]
    out_text = main_part.rstrip() + "\n\n" + hist_header + "\n" + "\n".join(updated_hist) + "\n"
    target_path.write_text(out_text, encoding="utf-8")


def _check_related_active_conflict(
    repo_root: Path, title: str, layer: str, target_rel: str
) -> None:
    fts_path = repo_root / "99-system" / ".kkmemo_fts.db"
    if not fts_path.exists():
        return
    q_tokens = _cjk_query_tokens(title)
    if not q_tokens:
        return
    safe_q = " OR ".join(f'"{t}"' for t in q_tokens[:10])
    try:
        with contextlib.closing(sqlite3.connect(str(fts_path))) as conn:
            rows = conn.execute(
                "SELECT path, title_disp FROM docs_fts "
                "WHERE layer = ? AND status = 'active' AND docs_fts MATCH ? LIMIT 5",
                (layer, safe_q),
            ).fetchall()
    except Exception:
        return

    q_set = set(q_tokens)
    for r_path, r_title in rows:
        if str(r_path) == target_rel:
            continue
        r_tokens = set(_cjk_query_tokens(str(r_title)))
        overlap = len(q_set & r_tokens)
        if overlap >= 2 or (len(q_set) > 0 and overlap / max(1, len(q_set)) >= 0.5):
            r_slug = Path(str(r_path)).stem
            print(
                f"[kkmemo conflict-hint] Found related active {layer} doc: '{r_title}' ({r_path}). "
                f"To upgrade in-place pass --slug \"{r_slug}\"; to retire run `./kkmemo supersede {r_path} --reason \"...\"`."
            )
            break


def _infer_scope_from_wikilinks(repo_root: Path, body: str) -> Optional[str]:
    links = extract_wikilinks(body)
    if not links:
        return None
    proj_dir = repo_root / "01-state" / "projects"
    if proj_dir.exists():
        for lk in links:
            p = proj_dir / f"{slugify(lk)}.md"
            if p.exists():
                m, _ = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
                if m.get("scope"):
                    return slugify(str(m["scope"]))
    return None


def _resolve_superseded_target(repo_root: Path, candidate_path: Path, expected_dir: Path) -> Path:
    """Follow `status: superseded` -> `superseded_by` redirect chains safely (up to 4 hops, cycle-free)."""
    cur = candidate_path
    visited: Set[Path] = set()
    exp_resolved = expected_dir.resolve()
    for _ in range(4):
        if not cur.is_file() or cur.is_symlink():
            break
        cur_res = cur.resolve()
        if cur_res in visited:
            break
        visited.add(cur_res)
        try:
            meta, _ = parse_frontmatter(cur.read_text(encoding="utf-8", errors="replace")[:2500])
        except OSError:
            break
        if str(meta.get("status") or "").lower() != "superseded":
            break
        sup_raw = str(meta.get("superseded_by") or "").strip()
        if not sup_raw:
            break
        next_p = _resolve_confined_path(repo_root, sup_raw, allowed_roots=("01-state", "02-playbooks"), require_md=True)
        if next_p is None or not next_p.is_file():
            alt_p = expected_dir / f"{slugify(Path(sup_raw).stem)}.md"
            next_p = alt_p if (alt_p.is_file() and not alt_p.is_symlink()) else None
        if next_p is None or next_p.resolve() in visited or not next_p.resolve().is_relative_to(exp_resolved):
            break
        cur = next_p
    return cur


def _scan_pending_git_secrets(repo_root: Path) -> Dict[str, List[Dict[str, object]]]:
    """
    Fast secret guard for incremental `pull`/`sync`: scans ONLY dirty/staged/untracked files plus
    files changed in unpushed local commits (`origin/<branch>..HEAD`). Falls back to full-repo
    `redact.scan_path` when no upstream tracking ref exists (e.g. initial push or local-only repo).
    """
    if not (repo_root / ".git").exists():
        return redact.scan_path(repo_root, in_place=False)

    branch = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.strip() or "main"

    has_upstream = (
        subprocess.run(
            ["git", "rev-parse", "--verify", f"origin/{branch}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).returncode
        == 0
    )
    if not has_upstream:
        return redact.scan_path(repo_root, in_place=False)

    st_res = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    if st_res.returncode != 0:
        return redact.scan_path(repo_root, in_place=False)

    cand_rels: Set[str] = set()
    entries = st_res.stdout.decode("utf-8", errors="replace").split("\x00")
    i = 0
    while i < len(entries):
        rec = entries[i]
        if len(rec) >= 4:
            xy = rec[:2]
            rel_p = rec[3:]
            cand_rels.add(rel_p)
            if "R" in xy or "C" in xy:
                i += 1
                if i < len(entries) and entries[i]:
                    cand_rels.add(entries[i])
        i += 1

    diff_res = subprocess.run(
        ["git", "diff", "--name-only", "-z", f"origin/{branch}..HEAD"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    if diff_res.returncode == 0:
        for d_rel in diff_res.stdout.decode("utf-8", errors="replace").split("\x00"):
            if d_rel:
                cand_rels.add(d_rel)

    if not cand_rels:
        return {}

    exts = (".md", ".json", ".jsonl", ".yaml", ".yml", ".txt", ".toml", ".ini", ".conf", ".cfg", ".env")
    skip_files = {".kkmemo.lock", ".kkai.lock", ".DS_Store"}
    report: Dict[str, List[Dict[str, object]]] = {}
    for rel_s in sorted(cand_rels):
        fp = repo_root / rel_s
        if not fp.is_file() or fp.is_symlink():
            continue
        fn = fp.name
        if fn in skip_files or fn.startswith((".kkmemo_fts.db", ".kkai_fts.db")):
            continue
        if not (fn.endswith(exts) or fn == ".cursorrules" or fn.startswith(".env.")):
            continue
        findings = redact.scan_file(fp, in_place=False)
        if findings:
            report[str(fp)] = findings
    return report


def cmd_remember(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Fast-Path Admission, Key-Value Slots, Scope Normalization & Security Guard:
    - Blocks suspected prompt-injection payloads before entering `01-state/` or `02-playbooks/`.
    - `--untrusted` quarantines external email/web content into `04-inbox/` (`confidence: low`).
    - Subjective `preference`/`goal` without `--confirmed-by-user` -> routed to `04-inbox/`.
    - Normalizes scopes into the 9 Seed Scopes (preserving synonym tags & auto topic grouping).
    """
    mem_type = str(getattr(args, "type", "decision") or "decision").lower()
    if mem_type not in VALID_MEMORY_TYPES:
        print(f"[kkmemo remember] Error: unsupported memory type: {mem_type}", file=sys.stderr)
        return 1
    args.type = mem_type

    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)
    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"
    slug = slugify(getattr(args, "slug", None) or args.title)
    mode = getattr(args, "mode", "upsert") or "upsert"
    if mode not in ("upsert", "append"):
        mode = "upsert"
    is_done = bool(getattr(args, "done", False))
    is_untrusted = bool(getattr(args, "untrusted", False))
    allow_new_scope = bool(getattr(args, "new_scope", False))

    exp_arg = str(getattr(args, "expires", None) or "-").strip()
    if exp_arg != "-" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", exp_arg):
        print(f"[kkmemo remember] Error: --expires must be YYYY-MM-DD (got {exp_arg!r})", file=sys.stderr)
        return 1

    raw_slots_list = getattr(args, "slot", None) or []
    if isinstance(raw_slots_list, str):
        raw_slots_list = [raw_slots_list]
    set_slots = _parse_slot_assignments(raw_slots_list)
    raw_del_list = getattr(args, "del_slot", None) or []
    if isinstance(raw_del_list, str):
        raw_del_list = [raw_del_list]
    del_slots = [x.strip() for x in raw_del_list if str(x).strip()]

    raw_body = args.content or ""
    if getattr(args, "file", None):
        f_src = Path(args.file).expanduser().resolve()
        if not f_src.exists():
            print(f"[kkmemo remember] Error: file not found: {f_src}", file=sys.stderr)
            return 1
        file_txt = f_src.read_text(encoding="utf-8", errors="replace").strip()
        raw_body = f"{raw_body}\n\n{file_txt}".strip() if raw_body else file_txt

    # Security Gate: Block prompt-injection / remote shell-pipe payloads!
    inj_rule = _detect_prompt_injection(
        args.title, raw_body, getattr(args, "tags", "") or "", "\n".join(raw_slots_list)
    )
    if inj_rule:
        print(
            f"[kkmemo security] BLOCKED suspected prompt injection payload ({inj_rule}).",
            file=sys.stderr,
        )
        return 1

    has_slot_ops = bool(set_slots or del_slots)
    if not raw_body.strip() and not has_slot_ops:
        if args.type == "task" and is_done:
            raw_body = "Completed"
        else:
            print(
                "[kkmemo remember] Error: must provide --content, --file, or --slot/--del-slot",
                file=sys.stderr,
            )
            return 1

    safe_title, t_f = redact.redact_text(args.title)
    safe_content, c_f = redact.redact_text(raw_body)
    safe_tags_str, tg_f = redact.redact_text(getattr(args, "tags", "") or "")
    redacted_total = sum(int(x["count"]) for x in t_f + c_f + tg_f)

    explicit_scope = getattr(args, "scope", None)
    preserved_scope_tag: Optional[str] = None
    if explicit_scope:
        scope, preserved_scope_tag = normalize_scope(
            explicit_scope, repo_root, allow_new=allow_new_scope
        )
    else:
        inferred_sc = _infer_scope_from_wikilinks(repo_root, safe_content)
        scope, preserved_scope_tag = (
            normalize_scope(inferred_sc, repo_root) if inferred_sc else ("general", None)
        )

    # External Untrusted Content Quarantine (`--untrusted` -> `04-inbox/`, never State/Playbooks!)
    if is_untrusted:
        untrusted_tags = [t.strip() for t in safe_tags_str.split(",") if t.strip()]
        if "untrusted-external" not in untrusted_tags:
            untrusted_tags.insert(0, "untrusted-external")
        if preserved_scope_tag and preserved_scope_tag not in untrusted_tags:
            untrusted_tags.append(preserved_scope_tag)
        inbox_ns = argparse.Namespace(
            title=safe_title,
            type=args.type,
            source=args.source,
            source_conv=getattr(args, "source_conv", "") or "untrusted-external-quarantine",
            confidence="low",
            content=safe_content or safe_title,
            scope=scope,
            tags=",".join(untrusted_tags),
            now=getattr(args, "now", None),
        )
        print(
            "[kkmemo security] External --untrusted input quarantined into 04-inbox/ (confidence=low, tag=untrusted-external)."
        )
        return cmd_inbox_add(inbox_ns, repo_root)

    # Gate 3 Write & Confirmation Rules
    if args.type in ("preference", "goal") and not getattr(args, "confirmed_by_user", False):
        inbox_ns = argparse.Namespace(
            title=safe_title,
            type=args.type,
            source=args.source,
            source_conv=getattr(args, "source_conv", "") or "auto-guardrail-intercept",
            confidence="medium",
            content=safe_content or safe_title,
            scope=scope,
            tags=safe_tags_str,
            now=getattr(args, "now", None),
        )
        print(
            f"[kkmemo guardrail] Unconfirmed global memory (--type={args.type}) intercepted and routed to 04-inbox/. "
            "(Pass --confirmed-by-user ONLY when explicitly approved by the user.)"
        )
        return cmd_inbox_add(inbox_ns, repo_root)

    # Consolidated Living State Singletons
    singleton_map = {
        "preference": repo_root / "01-state" / "profile.md",
        "goal": repo_root / "01-state" / "profile.md",
        "entity": repo_root / "01-state" / "entities.md",
        "task": repo_root / "01-state" / "handoff.md",
    }
    if args.type in singleton_map:
        target_path = singleton_map[args.type]
        if not target_path.exists():
            print(f"[kkmemo remember] Error: missing state file: {target_path}", file=sys.stderr)
            return 1
        t_kind = "AWAY" if getattr(args, "away", False) else (getattr(args, "task_kind", None) or "TODO")
        _upsert_singleton_state(
            target_path=target_path,
            title=safe_title,
            content=safe_content,
            source=args.source,
            today=today,
            iso_now=iso_now,
            item_type=args.type,
            scope=scope,
            set_slots=set_slots,
            del_slots=del_slots,
            done=is_done,
            task_steward=getattr(args, "steward", None) or "-",
            task_expires=getattr(args, "expires", None) or "-",
            task_kind=t_kind,
        )
        idx_data = build_catalog_and_stats(repo_root)
        compile_hot_context(repo_root, idx_data, now_override=now)
        print(
            f"[kkmemo remember] Living State ({args.type}) upserted into {target_path.relative_to(repo_root).as_posix()} "
            "(CONTEXT.md & 00-lenses/ recompiled)"
        )
        return 0

    # Collection Destinations: `01-state/projects/` or unified `02-playbooks/`
    tags = [t.strip() for t in safe_tags_str.split(",") if t.strip()]
    if args.type not in tags:
        tags.insert(0, args.type)
    if preserved_scope_tag and preserved_scope_tag not in tags:
        tags.append(preserved_scope_tag)

    if args.type in ("decision", "adr"):
        target_dir = repo_root / "02-playbooks"
        target_dir.mkdir(parents=True, exist_ok=True)
        exact_adr_re = re.compile(rf"^adr-(\d+)-{re.escape(slug)}\.md$")
        matching_adrs = sorted(
            p for p in target_dir.iterdir() if p.is_file() and exact_adr_re.match(p.name)
        )
        if matching_adrs:
            target_path = matching_adrs[-1]
            old_m, _ = parse_frontmatter(target_path.read_text(encoding="utf-8", errors="replace"))
            doc_id = str(old_m.get("id") or target_path.stem)
        else:
            existing_nums: List[int] = []
            for p in target_dir.glob("adr-*.md"):
                m_num = re.match(r"^adr-(\d+)(?:-|\.md$)", p.name)
                if m_num:
                    existing_nums.append(int(m_num.group(1)))
            next_num = max(existing_nums, default=0) + 1
            adr_num = f"{next_num:03d}"
            target_path = target_dir / f"adr-{adr_num}-{slug}.md"
            doc_id = f"adr-{adr_num}-{slug}"
        layer = "PLAYBOOK"
        kind = "adr"
    elif args.type in ("playbook", "sop", "rule", "insight"):
        target_dir = repo_root / "02-playbooks"
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"{slug}.md"
        layer = "PLAYBOOK"
        kind = "insight" if args.type == "insight" else "sop"
        doc_id = f"{kind}-{slug}"
    elif args.type == "project":
        target_dir = repo_root / "01-state" / "projects"
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"{slug}.md"
        layer = "STATE"
        kind = "project"
        doc_id = f"project-{slug}"
    else:
        print(f"[kkmemo remember] Error: invalid collection type: {args.type}", file=sys.stderr)
        return 1

    if target_path.exists() and not is_done:
        redir_path = _resolve_superseded_target(repo_root, target_path, target_dir)
        if redir_path != target_path:
            old_stem = target_path.stem
            target_path = redir_path
            slug = redir_path.stem
            r_meta, _ = parse_frontmatter(redir_path.read_text(encoding="utf-8", errors="replace")[:2500])
            safe_title = str(r_meta.get("title") or safe_title)
            doc_id = str(r_meta.get("id") or f"{kind}-{slug}")
            if safe_content.strip() and mode == "upsert":
                mode = "append"
            print(f"[kkmemo remember] Redirected superseded '{old_stem}' -> '{slug}'")

    is_upgrade = target_path.exists()
    if not is_upgrade:
        _check_related_active_conflict(
            repo_root, safe_title, layer, target_path.relative_to(repo_root).as_posix()
        )

    recorded_at_iso = iso_now
    valid_from_date = today
    history_rows: List[str] = []
    final_slots: List[Tuple[str, str, str, str]] = []
    final_narrative = safe_content
    src_conv = getattr(args, "source_conv", None)

    eff_doc_ui = ui_skeleton
    if is_upgrade:
        old_raw = target_path.read_text(encoding="utf-8", errors="replace")
        eff_doc_ui = _infer_doc_ui_skeleton(old_raw, fallback=ui_skeleton)
        doc_is_en = eff_doc_ui == "en"
        old_meta, old_body = parse_frontmatter(old_raw)
        recorded_at_iso = str(old_meta.get("recorded_at") or iso_now)
        valid_from_date = str(old_meta.get("valid_from") or today)
        doc_id = str(old_meta.get("id") or doc_id)
        if not explicit_scope and old_meta.get("scope"):
            scope = slugify(str(old_meta["scope"]))
        if not safe_tags_str.strip():
            prev_tags = old_meta.get("topic_tags") or old_meta.get("tags") or []
            if isinstance(prev_tags, str):
                prev_tags = [t.strip() for t in prev_tags.split(",") if t.strip()]
            for pt in prev_tags:
                if str(pt).strip() and str(pt).strip() not in tags:
                    tags.append(str(pt).strip())
        if not src_conv and old_meta.get("source_conversation"):
            src_conv = str(old_meta["source_conversation"])

        # Preserve & mutate key-value slots independently of narrative!
        old_slots = _parse_slots_table(old_body)
        final_slots, slot_notes = _apply_slot_mutations(
            old_slots, set_slots, del_slots, today=today, source=args.source, ui_skeleton=eff_doc_ui
        )
        _echo_slot_diffs(slot_notes)

        # Isolate existing narrative cleanly (without slots table or history table)
        old_active = HISTORY_SPLIT_RE.split(old_body)[0].strip()
        old_active = re.sub(r"^#\s+[^\n]+\n*", "", old_active).strip()
        old_active = SLOTS_SECTION_STRIP_RE.sub("", old_active).strip()
        old_active = re.sub(
            r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", old_active
        ).strip()

        if not safe_content.strip():
            final_narrative = old_active
        elif mode == "append" and old_active:
            app_hdr = f"### [{today}] Incremental Update (`{args.source}`)"
            final_narrative = f"{old_active}\n\n{app_hdr}\n\n{safe_content}"
        else:
            final_narrative = safe_content

        _, old_hist = _split_history_table(old_body)
        for ln_s in old_hist:
            history_rows.append(ln_s.replace("| `present` |", f"| `{today}` |"))

        notes_to_log: List[str] = list(slot_notes)
        if safe_content.strip():
            notes_to_log.append(
                f"In-place upgrade ({mode}): {safe_content.replace(chr(10), ' ').strip()[:60]}"
            )
        ref_lbl = f"Refreshed ({mode})"
        change_note = "; ".join(notes_to_log).replace("|", "/") if notes_to_log else ref_lbl
        history_rows.append(f"| `{today}` | `present` | {change_note} | `{args.source}` |")
    else:
        final_slots, slot_notes = _apply_slot_mutations(
            [], set_slots, [], today=today, source=args.source, ui_skeleton=eff_doc_ui
        )
        _echo_slot_diffs(slot_notes)
        init_note = "Initial admission (`./kkmemo remember`)"
        if slot_notes:
            init_note += "; " + "; ".join(slot_notes)
        history_rows.append(f"| `{today}` | `present` | {init_note.replace('|', '/')} | `{args.source}` |")

    clean_narr_lines = [
        ln.strip()
        for ln in (final_narrative or "").splitlines()
        if ln.strip() and not ln.strip().startswith(("|", "#"))
    ]
    summary_src = " ".join(clean_narr_lines) or " ".join(f"{k}={v}" for k, v, _, _ in final_slots) or safe_title
    summary_line = summary_src.replace("\n", " ").strip()[:160][:140]
    tags_yaml = ", ".join(_yaml_dq(t) for t in tags)

    fm_lines = [
        "---",
        f"id: {_yaml_dq(doc_id)}",
        f"layer: {layer}",
        f"kind: {kind}",
        f"scope: {_yaml_dq(scope)}",
        f"title: {_yaml_dq(safe_title)}",
        "status: active",
        "confidence: high",
        f"source: {_yaml_dq(args.source)}",
    ]
    if src_conv:
        fm_lines.append(f"source_conversation: {_yaml_dq(src_conv)}")
    fm_lines.extend(
        [
            f'recorded_at: "{recorded_at_iso}"',
            f'updated_at: "{iso_now}"',
            f'valid_from: "{valid_from_date}"',
            "valid_until: null",
            f"topic_tags: [{tags_yaml}]",
            f"redacted_secrets: {redacted_total}",
            f"summary: {_yaml_dq(summary_line)}",
            "---",
        ]
    )

    body_sections: List[str] = [*fm_lines, "", f"# {safe_title}"]
    if final_slots:
        body_sections.extend(
            [
                "",
                "## Key-Value Slots",
                "",
                _render_slots_table(final_slots, ui_skeleton=eff_doc_ui),
            ]
        )
    if final_narrative:
        if args.type == "project" and final_slots:
            body_sections.extend(["", "## Project Narrative"])
        body_sections.extend(["", final_narrative])
    body_sections.extend(
        [
            "",
            _history_section_header(eff_doc_ui, is_handoff=False),
            *history_rows[-MAX_HISTORY_ROWS:],
            "",
        ]
    )

    rendered_doc = "\n".join(body_sections)
    target_path.write_text(rendered_doc, encoding="utf-8")
    rendered_lines = len(rendered_doc.splitlines())
    if layer == "PLAYBOOK" and rendered_lines > PLAYBOOK_SOFT_LINE_WARN:
        print(
            f"[kkmemo hint] Playbook '{target_path.name}' has {rendered_lines} lines (>{PLAYBOOK_SOFT_LINE_WARN}); "
            "consider '--mode upsert' to merge duplicate rules while keeping key examples."
        )
    if args.type == "project" and not is_upgrade:
        proj_dir = repo_root / "01-state" / "projects"
        new_slug = target_path.stem
        new_toks = {t for t in _cjk_query_tokens(f"{safe_title} {new_slug}") if len(t) >= 2}
        similar_stems: List[str] = []
        if proj_dir.is_dir():
            for existing_p in sorted(proj_dir.glob("*.md")):
                if existing_p == target_path or existing_p.is_symlink() or existing_p.name.startswith(".") or existing_p.name.lower() == "readme.md":
                    continue
                ex_meta, _ = parse_frontmatter(existing_p.read_text(encoding="utf-8", errors="replace"))
                if str(ex_meta.get("status", "active")).lower() in RETIRED_STATUSES:
                    continue
                ex_stem = existing_p.stem
                ex_title = str(ex_meta.get("title") or ex_stem)
                ex_toks = {t for t in _cjk_query_tokens(f"{ex_title} {ex_stem}") if len(t) >= 2}
                prefix_hit = (
                    new_slug.startswith(ex_stem + "-")
                    or ex_stem.startswith(new_slug + "-")
                    or (len(ex_stem) >= 4 and ex_stem in new_slug)
                )
                overlap = new_toks & ex_toks
                if prefix_hit or len(overlap) >= 2:
                    similar_stems.append(ex_stem)
        if similar_stems:
            shown = ", ".join(similar_stems[:3])
            print(
                f"[kkmemo hint] Similar active project(s) already exist: {shown}. "
                f"To avoid duplicate project cards, prefer '--slug {similar_stems[0]}' or "
                f"'./kkmemo slot {similar_stems[0]} --set k=v' instead of creating a new project file."
            )
    _promote_topic_scopes(repo_root)
    final_meta, _ = parse_frontmatter(target_path.read_text(encoding="utf-8", errors="replace"))
    eff_final_scope = str(final_meta.get("scope") or scope)
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    action_str = f"Self-upgraded ({mode})" if is_upgrade else "Written"
    print(
        f"[kkmemo remember] {action_str} {layer}/{kind} (scope={eff_final_scope}): {target_path.relative_to(repo_root).as_posix()} "
        "(CONTEXT.md & 00-lenses/ recompiled)"
    )
    return 0


def cmd_slot(args: argparse.Namespace, repo_root: Path) -> int:
    """Dedicated key-value slot editor (`./kkmemo slot <slug> --set k=v [--del k]`)."""
    target_arg = args.target.strip()
    target_slug = slugify(target_arg)
    explicit_type = getattr(args, "type", None)

    resolved_type = explicit_type
    resolved_title = target_arg
    resolved_slug: Optional[str] = target_slug

    ent_path = repo_root / "01-state" / "entities.md"
    ents = (
        _parse_entities_blocks(ent_path.read_text(encoding="utf-8", errors="replace"))
        if ent_path.exists()
        else []
    )

    if resolved_type == "entity":
        hit = _find_matching_entity(ents, target_arg)
        if hit:
            resolved_title = hit["title"]
        elif target_slug == "connected-agents":
            resolved_title = "Connected Agents"
    elif resolved_type == "project":
        proj_candidate = repo_root / "01-state" / "projects" / f"{target_slug}.md"
        if proj_candidate.exists():
            proj_candidate = _resolve_superseded_target(
                repo_root, proj_candidate, repo_root / "01-state" / "projects"
            )
            resolved_slug = proj_candidate.stem
            m, _ = parse_frontmatter(proj_candidate.read_text(encoding="utf-8", errors="replace"))
            resolved_title = str(m.get("title") or target_arg)
    else:
        proj_candidate = repo_root / "01-state" / "projects" / f"{target_slug}.md"
        if proj_candidate.exists():
            proj_candidate = _resolve_superseded_target(
                repo_root, proj_candidate, repo_root / "01-state" / "projects"
            )
            resolved_type = "project"
            resolved_slug = proj_candidate.stem
            m, _ = parse_frontmatter(proj_candidate.read_text(encoding="utf-8", errors="replace"))
            resolved_title = str(m.get("title") or target_arg)
        else:
            hit = _find_matching_entity(ents, target_arg)
            if hit:
                resolved_type = "entity"
                resolved_title = hit["title"]
            elif target_slug == "connected-agents":
                resolved_type = "entity"
                resolved_title = "Connected Agents"
            else:
                resolved_type = "project"

    rem_ns = argparse.Namespace(
        title=resolved_title,
        type=resolved_type,
        slug=resolved_slug if resolved_type == "project" else None,
        mode="upsert",
        source=args.source,
        tags="",
        content="",
        file=None,
        scope=getattr(args, "scope", None),
        slot=getattr(args, "set_slot", None) or [],
        del_slot=getattr(args, "del_slot", None) or [],
        confirmed_by_user=True,
        done=False,
        untrusted=False,
        new_scope=False,
        now=getattr(args, "now", None),
    )
    return cmd_remember(rem_ns, repo_root)


# ---------------------------------------------------------------------------
# Scheduled Automations (`./kkmemo automation`) & Prospective Tasks (`./kkmemo task`)
# ---------------------------------------------------------------------------

def cmd_automation(args: argparse.Namespace, repo_root: Path) -> int:
    action = args.auto_action
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)
    auto_path = repo_root / "01-state" / "automations.md"

    if action == "list":
        items = _parse_automations_file(auto_path)
        if not items:
            print("[kkmemo automation] No background automations registered.")
            return 0
        print(f"[kkmemo automation] Registered automations ({len(items)}):")
        for a in items:
            print(
                f"  - [{a['status']}] {a['id']} | runner={a['active_runner']} | "
                f"schedule={a['schedule']} | trigger={a['host_trigger']} | {a['title']} ({a['notes']})"
            )
        return 0

    _ensure_automations_file(auto_path, today, iso_now)
    raw = auto_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(repo_root)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    is_en = doc_ui == "en"
    main_part, hist_rows = _split_history_table(raw)
    items = _parse_automations_file(auto_path)

    target_id = slugify(args.id)
    existing = next((x for x in items if x["id"].lower() == target_id.lower()), None)

    if action == "set":
        runner = (args.runner or "").strip()
        if not runner:
            print("[kkmemo automation] Error: --runner is required for 'set'", file=sys.stderr)
            return 1
        inj = _detect_prompt_injection(
            args.id, getattr(args, "title", "") or "", getattr(args, "notes", "") or "", runner
        )
        if inj:
            print(f"[kkmemo security] BLOCKED suspected prompt injection payload ({inj}).", file=sys.stderr)
            return 1

        handoff_alert: Optional[str] = None
        if existing:
            old_runner = existing["active_runner"]
            old_trigger = existing["host_trigger"]
            old_status = existing["status"].lower()
            if old_status in ("running", "transferring") and old_runner.lower() != runner.lower():
                if not getattr(args, "force_takeover", False):
                    print(
                        f"[kkmemo automation] BLOCKED: '{existing['id']}' is already exclusively claimed by "
                        f"active_runner='{old_runner}' (host_trigger='{old_trigger}'). Do NOT duplicate! "
                        "Pass --force-takeover ONLY when user explicitly ordered handoff.",
                        file=sys.stderr,
                    )
                    return 1
                handoff_alert = (
                    f"[kkmemo automation] ⚠️ HANDOFF ALERT: Transferred '{existing['id']}' from '{old_runner}' "
                    f"(host_trigger: '{old_trigger}') to '{runner}'. Ensure old timer on '{old_trigger}' is stopped to prevent double execution!"
                )

        eff_title, _ = redact.redact_text(
            getattr(args, "title", None) or (existing["title"] if existing else target_id)
        )
        eff_sched, _ = redact.redact_text(
            getattr(args, "schedule", None) or (existing["schedule"] if existing else "custom")
        )
        eff_trig, _ = redact.redact_text(
            getattr(args, "host_trigger", None) or (existing["host_trigger"] if existing else "agent-scheduler")
        )
        eff_notes, _ = redact.redact_text(
            getattr(args, "notes", None) if getattr(args, "notes", None) is not None else (existing["notes"] if existing else "-")
        )
        eff_status = getattr(args, "status", None) or "running"

        new_entry = {
            "id": existing["id"] if existing else target_id,
            "title": eff_title,
            "schedule": eff_sched,
            "host_trigger": eff_trig,
            "active_runner": runner,
            "status": eff_status,
            "updated": today,
            "notes": eff_notes or "-",
        }
        new_items = [new_entry] + [x for x in items if x["id"].lower() != target_id.lower()]
        hist_summary = (
            f"[Takeover] {new_entry['id']}: {existing['active_runner']}({existing['host_trigger']}) -> {runner}({eff_trig})"
            if handoff_alert and existing
            else f"{'Updated' if existing else 'Registered'} lock {new_entry['id']}: runner={runner}, status={eff_status}, schedule={eff_sched}"
        ).replace("|", "/")
        src_actor = runner

    elif action == "pause":
        if not existing:
            print(f"[kkmemo automation] Error: automation id not found: {target_id}", file=sys.stderr)
            return 1
        existing["status"] = "paused"
        existing["updated"] = today
        new_items = items
        src_actor = getattr(args, "source", None) or "cli-agent"
        hist_summary = f"[Paused] {existing['id']} (runner={existing['active_runner']})".replace("|", "/")
        handoff_alert = None

    elif action == "remove":
        if not existing:
            print(f"[kkmemo automation] Error: automation id not found: {target_id}", file=sys.stderr)
            return 1
        new_items = [x for x in items if x["id"].lower() != target_id.lower()]
        src_actor = getattr(args, "source", None) or "cli-agent"
        hist_summary = f"[Removed] {existing['id']} (prev runner={existing['active_runner']})".replace("|", "/")
        handoff_alert = None
    else:
        return 1

    rendered_rows = [_format_automation_row(x) for x in new_items] or [_automations_empty_row(doc_ui)]
    sec_re = re.compile(
        r"(##\s+1\.[^\n]*\n+(?:\|[^\n]*\n\|[^\n]*\n))([\s\S]*?)(?=\n##\s+|\Z)"
    )
    m_sec = sec_re.search(main_part)
    if m_sec:
        updated_main = (
            main_part[: m_sec.start()]
            + m_sec.group(1)
            + "\n".join(rendered_rows)
            + "\n"
            + main_part[m_sec.end() :]
        )
    else:
        updated_main = main_part
    updated_main = _update_frontmatter_keys(updated_main, {"updated_at": f'updated_at: "{iso_now}"'})

    end_col = today if action == "remove" else "present"
    new_hist = [f"| `{today}` | `{end_col}` | {hist_summary} | `{src_actor}` |"] + hist_rows
    new_hist = new_hist[:MAX_HISTORY_ROWS]
    hist_header = _history_section_header(doc_ui, is_handoff=False)
    auto_path.write_text(
        updated_main.rstrip() + "\n\n" + hist_header + "\n" + "\n".join(new_hist) + "\n",
        encoding="utf-8",
    )
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    if handoff_alert:
        print(handoff_alert)
    else:
        print(f"[kkmemo automation] {action.upper()} succeeded for '{target_id}' in 01-state/automations.md")
    return 0


def _locate_task_index(tasks: List[Dict[str, str]], target: str) -> Optional[int]:
    t_low = target.strip().lower()
    for idx, t in enumerate(tasks):
        if t["id"].lower() == t_low or t["title"].lower() == t_low:
            return idx
    partial = [
        idx for idx, t in enumerate(tasks)
        if t_low in t["id"].lower() or t_low in t["title"].lower()
    ]
    if len(partial) == 1:
        return partial[0]
    return None


def cmd_task(args: argparse.Namespace, repo_root: Path) -> int:
    action = args.task_action
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)
    handoff_path = repo_root / "01-state" / "handoff.md"

    if action == "add":
        expires_val = (getattr(args, "expires", None) or "-").strip()
        if expires_val != "-" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires_val):
            print(f"[kkmemo task] Error: --expires must be YYYY-MM-DD (got {expires_val!r})", file=sys.stderr)
            return 1
        t_kind = "AWAY" if getattr(args, "away", False) else (getattr(args, "kind", None) or "TODO")
        rem_ns = argparse.Namespace(
            title=args.title,
            type="task",
            scope="general",
            slug=None,
            mode="upsert",
            source=getattr(args, "source", None) or "cli-agent",
            tags="",
            content=getattr(args, "content", None) or args.title,
            file=None,
            slot=[],
            del_slot=[],
            confirmed_by_user=True,
            done=False,
            untrusted=False,
            new_scope=False,
            steward=getattr(args, "steward", None) or "-",
            expires=expires_val,
            away=bool(getattr(args, "away", False)),
            task_kind=t_kind,
            now=getattr(args, "now", None),
        )
        return cmd_remember(rem_ns, repo_root)

    if not handoff_path.exists():
        print("[kkmemo task] Error: 01-state/handoff.md not found.", file=sys.stderr)
        return 1

    _evict_expired_handoff_tasks(handoff_path, now)
    raw = handoff_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(repo_root)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    is_en = doc_ui == "en"
    main_part, hist_rows = _split_history_table(raw)
    m_sec2 = TASKS_SEC2_RE.search(main_part)
    tasks: List[Dict[str, str]] = []
    if m_sec2:
        for ln in m_sec2.group(2).splitlines():
            pt = _parse_task_row(ln)
            if pt:
                tasks.append(pt)

    if action == "list":
        if not tasks:
            print("[kkmemo task] No active schedule/tasks.")
            return 0
        print(f"[kkmemo task] Active schedule & tasks ({len(tasks)}, today={today}):")
        for t in tasks:
            print(
                f"  - [{t['kind']}] {t['id']} | {t['title']} | steward={t['steward']} | "
                f"expires={t['expires']} | {t['nudge_state']} | {t['content']}"
            )
        return 0

    idx = _locate_task_index(tasks, args.target)
    if idx is None:
        print(f"[kkmemo task] Error: task not found or ambiguous: {args.target}", file=sys.stderr)
        return 1

    target_task = tasks[idx]
    actor = getattr(args, "source", None) or "cli-agent"
    rc_out = 0

    if action == "done":
        rem_done = argparse.Namespace(
            title=target_task["id"],
            type="task",
            scope="general",
            slug=None,
            mode="upsert",
            source=actor,
            tags="",
            content="Completed",
            file=None,
            slot=[],
            del_slot=[],
            confirmed_by_user=True,
            done=True,
            untrusted=False,
            new_scope=False,
            now=getattr(args, "now", None),
        )
        return cmd_remember(rem_done, repo_root)

    if action == "nudge":
        cur_ns = target_task["nudge_state"]
        suppressed, reason = _is_task_nudge_suppressed(cur_ns, today)
        if suppressed:
            if _nudge_count_from_state(cur_ns) >= 2 and cur_ns.lower() != "muted":
                target_task["nudge_state"] = "muted"
                hist_note = f"[Nudge Cap Muted] {target_task['id']} auto-muted at 2/2 cap"
            else:
                print(
                    f"[kkmemo task] SUPPRESSED: Task '{target_task['id']}' is muted/snoozed or hit 2-strike cap ({reason}). Do NOT nag the user!"
                )
                return 1
            rc_out = 1
            msg_out = (
                f"[kkmemo task] SUPPRESSED: Task '{target_task['id']}' is muted/snoozed or hit 2-strike cap (2/2). Do NOT nag the user!"
            )
        else:
            new_cnt = _nudge_count_from_state(cur_ns) + 1
            if new_cnt >= 2:
                target_task["nudge_state"] = "nudges:2/2(MAX)"
                msg_out = f"[kkmemo task] Nudge #2/2 (FINAL) recorded for '{target_task['id']}' (remaining budget: 0 — 2-strike cap reached)"
            else:
                target_task["nudge_state"] = f"nudges:{new_cnt}/2"
                msg_out = f"[kkmemo task] Nudge #{new_cnt}/2 recorded for '{target_task['id']}' (remaining budget: {2 - new_cnt})"
            hist_note = f"[Nudge] {target_task['id']} ({target_task['title']}) -> {target_task['nudge_state']}"

    elif action == "snooze":
        until_val = (args.until or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", until_val):
            print(f"[kkmemo task] Error: --until must be YYYY-MM-DD (got {until_val!r})", file=sys.stderr)
            return 1
        target_task["nudge_state"] = f"snooze:{until_val}"
        hist_note = f"[Snoozed] {target_task['id']} ({target_task['title']}) -> snooze:{until_val}"
        msg_out = f"[kkmemo task] Snoozed '{target_task['id']}' until {until_val}"

    elif action == "mute":
        target_task["nudge_state"] = "muted"
        hist_note = f"[Muted] {target_task['id']} ({target_task['title']}) -> muted"
        msg_out = f"[kkmemo task] Muted '{target_task['id']}' permanently (no further nudges)"
    else:
        return 1

    rendered_tasks = [_format_task_row(t) for t in tasks] or [_tasks_empty_row(doc_ui)]
    if m_sec2:
        updated_main = (
            main_part[: m_sec2.start()]
            + _tasks_section_header(doc_ui)
            + "\n"
            + "\n".join(rendered_tasks)
            + "\n"
            + main_part[m_sec2.end() :]
        )
    else:
        updated_main = main_part
    updated_main = _update_frontmatter_keys(updated_main, {"updated_at": f'updated_at: "{iso_now}"'})

    new_hist = [f"| `{today}` | `present` | `{actor}` | {hist_note.replace('|', '/')} |"] + hist_rows
    new_hist = new_hist[:MAX_HISTORY_ROWS]
    hist_header = _history_section_header(doc_ui, is_handoff=True)
    handoff_path.write_text(
        updated_main.rstrip() + "\n\n" + hist_header + "\n" + "\n".join(new_hist) + "\n",
        encoding="utf-8",
    )
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    print(msg_out)
    return rc_out


def cmd_touch(args: argparse.Namespace, repo_root: Path) -> int:
    """Acknowledge review / clear STALE_REF on a project or playbook by bumping `updated_at`."""
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)

    doc_path = _resolve_confined_path(repo_root, args.path, allowed_roots=tuple(SCAN_ROOTS), require_md=True)
    if doc_path is None or not doc_path.exists():
        print(f"[kkmemo touch] Error: invalid or outside-repo markdown path: {args.path}", file=sys.stderr)
        return 1

    raw = doc_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(repo_root)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    updated = _update_frontmatter_keys(raw, {"updated_at": f'updated_at: "{iso_now}"'})
    if re.search(rf"##\s+{HISTORY_HEADING_ALT}", updated):
        t_note = "Verified referenced entity parameters (STALE_REF cleared)"
        updated = updated.rstrip() + f"\n| `{today}` | `present` | {t_note} | `{args.source}` |\n"
    doc_path.write_text(updated, encoding="utf-8")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    print(f"[kkmemo touch] Refreshed timestamp & cleared STALE_REF for {doc_path.relative_to(repo_root).as_posix()}")
    return 0


def cmd_promote(args: argparse.Namespace, repo_root: Path) -> int:
    candidate_path, err = _find_inbox_candidate(repo_root, args.candidate)
    if candidate_path is None:
        print(f"[kkmemo promote] Error: {err}", file=sys.stderr)
        return 1

    raw = candidate_path.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(raw)
    c_type = str(args.type or meta.get("candidate_type") or "insight").lower()
    if c_type not in VALID_MEMORY_TYPES:
        print(f"[kkmemo promote] Error: invalid memory type: {c_type}", file=sys.stderr)
        return 1

    orig_tags = meta.get("topic_tags") or meta.get("tags") or []
    if isinstance(orig_tags, str):
        orig_tags = [t.strip() for t in orig_tags.split(",") if t.strip()]
    if "untrusted-external" in orig_tags and not getattr(args, "confirmed_by_user", False):
        print(
            "[kkmemo security] REFUSED: candidate carries `untrusted-external` quarantine tag. "
            "Verify content with the user and pass `--confirmed-by-user` to promote.",
            file=sys.stderr,
        )
        return 1

    c_title = str(meta.get("title") or candidate_path.stem)
    c_source = args.source or str(meta.get("source") or "promoted-inbox")
    c_scope = str(meta.get("scope") or "general")
    merged_tags = [t for t in orig_tags if t != "untrusted-external"]
    if "promoted" not in merged_tags:
        merged_tags.append("promoted")
    src_conv = str(meta.get("source_conversation") or "")

    m_body = re.search(r"##\s+(?:候选内容正文|Candidate Content)\s*\n+([\s\S]*)", body)
    clean_body = m_body.group(1).strip() if m_body else body.strip()

    target_slug = getattr(args, "slug", None)
    eff_mode = getattr(args, "mode", None) or ("append" if target_slug else "upsert")
    eff_title = c_title
    if target_slug:
        existing_hb = repo_root / "02-playbooks" / f"{slugify(target_slug)}.md"
        if existing_hb.exists():
            hb_meta, _ = parse_frontmatter(existing_hb.read_text(encoding="utf-8", errors="replace"))
            if hb_meta.get("title"):
                eff_title = str(hb_meta["title"])

    rem_ns = argparse.Namespace(
        title=eff_title,
        type=c_type,
        source=c_source,
        source_conv=src_conv,
        scope=c_scope,
        tags=",".join(merged_tags),
        content=clean_body,
        file=None,
        slug=target_slug,
        mode=eff_mode,
        slot=[],
        del_slot=[],
        confirmed_by_user=True,
        done=False,
        untrusted=False,
        new_scope=False,
        now=getattr(args, "now", None),
    )
    rc = cmd_remember(rem_ns, repo_root)
    if rc == 0:
        rel_c = candidate_path.relative_to(repo_root).as_posix()
        candidate_path.unlink()
        idx_data = build_catalog_and_stats(repo_root)
        compile_hot_context(repo_root, idx_data)
        print(f"[kkmemo promote] Promoted and cleaned up inbox candidate: {rel_c}")
    return rc


def cmd_supersede(args: argparse.Namespace, repo_root: Path) -> int:
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)

    doc_path = _resolve_confined_path(repo_root, args.path, allowed_roots=tuple(SCAN_ROOTS), require_md=True)
    if doc_path is None or not doc_path.exists():
        print(f"[kkmemo supersede] Error: invalid or outside-repo markdown path: {args.path}", file=sys.stderr)
        return 1

    raw = doc_path.read_text(encoding="utf-8", errors="replace")
    meta, _ = parse_frontmatter(raw)

    if meta.get("locked") is True and not getattr(args, "force_unlock", False):
        print(
            f"[kkmemo supersede] REFUSED: {args.path} has `locked: true` protection. "
            "Pass `--force-unlock` only when explicitly authorized by the user.",
            file=sys.stderr,
        )
        return 1

    new_status = args.status or "superseded"
    if new_status not in RETIRED_STATUSES:
        new_status = "superseded"
    safe_reason, _ = redact.redact_text(args.reason)
    safe_by = ""
    if getattr(args, "by", None):
        safe_by, _ = redact.redact_text(args.by)

    has_frontmatter = raw.startswith("---\n") and raw.find("\n---\n", 4) != -1
    if has_frontmatter:
        updates = {
            "status": f"status: {new_status}",
            "updated_at": f'updated_at: "{iso_now}"',
            "valid_until": f'valid_until: "{today}"',
        }
        if safe_by:
            updates["superseded_by"] = f"superseded_by: {_yaml_dq(safe_by)}"
        raw_updated = _update_frontmatter_keys(raw, updates)
    else:
        rel_p = doc_path.relative_to(repo_root).as_posix()
        layer = classify_layer(rel_p)
        inferred_title = extract_first_heading(raw, doc_path.stem)
        fm_lines = [
            "---",
            f"id: {_yaml_dq(doc_path.stem)}",
            f"layer: {layer}",
            f"title: {_yaml_dq(inferred_title)}",
            f"status: {new_status}",
            f"source: {_yaml_dq(args.source)}",
            f'recorded_at: "{iso_now}"',
            f'updated_at: "{iso_now}"',
            f'valid_until: "{today}"',
        ]
        if safe_by:
            fm_lines.append(f"superseded_by: {_yaml_dq(safe_by)}")
        fm_lines.append("---")
        raw_updated = "\n".join(fm_lines) + "\n\n" + raw

    repo_ui, _ = _resolve_repo_language(repo_root)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    m_hist = HISTORY_CAPTURE_RE.search(raw_updated)
    by_clause = f" (superseded by `{safe_by}`)" if safe_by else ""
    reason_clean = f"Status changed to `{new_status}`{by_clause}: {safe_reason}".replace("|", "/").replace("\n", " ")
    hist_row = f"| `{today}` | `{today}` | {reason_clean} | `{args.source}` |\n"

    if m_hist:
        head_part = raw_updated[: m_hist.start()]
        hist_part = m_hist.group(1).replace("| `present` |", f"| `{today}` |")
        raw_updated = head_part + hist_part.rstrip() + "\n" + hist_row
    else:
        raw_updated = (
            raw_updated.rstrip()
            + "\n\n"
            + _history_section_header(doc_ui, is_handoff=False)
            + "\n"
            + hist_row
        )

    doc_path.write_text(raw_updated, encoding="utf-8")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    rel_disp = doc_path.relative_to(repo_root).as_posix()
    print(
        f"[kkmemo supersede] Marked {rel_disp} as status={new_status} "
        "(evicted from CONTEXT.md & 00-lenses/, preserved in search catalog)"
    )
    return 0


# ---------------------------------------------------------------------------
# Passive Capture (`./kkmemo pulse`) & Memory Maintenance (`./kkmemo consolidate`)
# ---------------------------------------------------------------------------

def cmd_pulse(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Zero-Friction Passive Capture (`./kkmemo pulse`):
    - Rule A2: Objective progress is captured & updated silently; subjective preferences go ONLY to `04-inbox/`.
    - Reads git commit/branch/changed files from `--cwd` if `--summary` is omitted.
    - Matched project/workstream: updates project's `last_pulse` slot and upserts `01-state/handoff.md`.
    - Unknown workspace without `--focus`: stages low-confidence session pulse into `04-inbox/`.
    """
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    source = getattr(args, "source", None) or "pulse-hook"
    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"

    # Optional subjective observation -> NEVER touch profile.md; always route to 04-inbox/
    cand_pref = getattr(args, "candidate_pref", None)
    inj_pulse = _detect_prompt_injection(
        cand_pref or "", getattr(args, "summary", None) or "", getattr(args, "focus", None) or ""
    )
    if inj_pulse:
        print(f"[kkmemo security] BLOCKED suspected prompt injection payload in pulse ({inj_pulse}).", file=sys.stderr)
        return 1
    if cand_pref and cand_pref.strip():
        inbox_ns = argparse.Namespace(
            title=f"Observed preference signal: {cand_pref.strip()[:36]}",
            type="preference",
            source=source,
            source_conv="passive-pulse",
            confidence="low",
            content=cand_pref.strip(),
            scope=getattr(args, "scope", None) or "general",
            tags="",
            now=getattr(args, "now", None),
        )
        cmd_inbox_add(inbox_ns, repo_root)

    cwd_str = getattr(args, "cwd", None) or os.getcwd()
    cwd_path = Path(cwd_str).expanduser().resolve()
    raw_summary = (getattr(args, "summary", None) or "").strip()
    raw_files = (getattr(args, "files", None) or "").strip()

    if not raw_summary and cwd_path.exists():
        # Attempt to auto-inspect git repository at cwd
        is_git = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd_path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if is_git.returncode == 0:
            branch = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=cwd_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            ).stdout.strip() or "main"
            subj = subprocess.run(
                ["git", "log", "-1", "--pretty=%s"],
                cwd=cwd_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            ).stdout.strip()
            changed = subprocess.run(
                ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
                cwd=cwd_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            ).stdout.splitlines()
            dirty_cnt = len(
                subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=cwd_path,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                ).stdout.splitlines()
            )
            f_cnt = len([c for c in changed if c.strip()]) or dirty_cnt
            if subj:
                raw_summary = f"[{branch}] {subj} ({f_cnt} files)"
            elif dirty_cnt:
                raw_summary = f"[{branch}] {dirty_cnt} modified files"

    if not raw_summary:
        if cand_pref:
            return 0
        print("[kkmemo pulse] No objective progress or git commit found at cwd; nothing recorded.")
        return 0

    if raw_files:
        raw_summary = f"{raw_summary} | files: {raw_files[:60]}"
    safe_summary, _ = redact.redact_text(raw_summary)

    matched_proj, matched_ent, inferred_scope = _match_cwd_to_project_or_entity(repo_root, str(cwd_path))
    explicit_focus = getattr(args, "focus", None)
    explicit_scope = getattr(args, "scope", None)

    if matched_proj and matched_proj.exists():
        p_meta, _ = parse_frontmatter(matched_proj.read_text(encoding="utf-8", errors="replace"))
        p_title = str(p_meta.get("title") or matched_proj.stem)
        eff_scope = slugify(explicit_scope) if explicit_scope else (inferred_scope or "general")

        # Update ONLY the project's `last_pulse` slot without touching other slots or narrative!
        slot_ns = argparse.Namespace(
            title=p_title,
            type="project",
            slug=matched_proj.stem,
            mode="upsert",
            source=source,
            tags="",
            content="",
            file=None,
            scope=eff_scope,
            slot=[f"last_pulse={today} {safe_summary[:70]}"],
            del_slot=[],
            confirmed_by_user=True,
            done=False,
            untrusted=False,
            new_scope=False,
            now=getattr(args, "now", None),
        )
        cmd_remember(slot_ns, repo_root)

        ho_ns = argparse.Namespace(
            source=source,
            focus=explicit_focus or p_title,
            scope=eff_scope,
            completed=safe_summary,
            next="Continue next step",
            status="active",
            done=False,
            done_task=None,
            now=getattr(args, "now", None),
        )
        cmd_handoff(ho_ns, repo_root)
        print(f"[kkmemo pulse] Captured silent progress for project '{p_title}' (scope={eff_scope})")
        return 0

    if explicit_focus:
        eff_scope = slugify(explicit_scope or (matched_ent["scope"] if matched_ent else "general"))
        ho_ns = argparse.Namespace(
            source=source,
            focus=explicit_focus,
            scope=eff_scope,
            completed=safe_summary,
            next="Continue next step",
            status="active",
            done=False,
            done_task=None,
            now=getattr(args, "now", None),
        )
        return cmd_handoff(ho_ns, repo_root)

    # Unknown workspace -> stage safely in 04-inbox/ instead of polluting State!
    inbox_ns = argparse.Namespace(
        title=f"Unknown workspace pulse: {cwd_path.name}",
        type="insight",
        source=source,
        source_conv="passive-pulse-unknown-cwd",
        confidence="low",
        content=f"Workspace `{cwd_path}` recorded progress pulse:\n\n{safe_summary}",
        scope=slugify(explicit_scope or "general"),
        tags="",
        now=getattr(args, "now", None),
    )
    return cmd_inbox_add(inbox_ns, repo_root)


def _cleanup_obsolete_templates_dir(repo_root: Path, require_install_md: bool = True) -> None:
    """Remove obsolete pre-v1.4 duplicate template directory once unified INSTALL.md is present."""
    stale_tpl_dir = repo_root / "99-system" / "templates"
    if not stale_tpl_dir.exists() or stale_tpl_dir.is_symlink():
        return
    if require_install_md and not (repo_root / "99-system" / "INSTALL.md").is_file():
        return
    shutil.rmtree(stale_tpl_dir, ignore_errors=True)


def cmd_consolidate(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Memory Maintenance & Cooling Engine (`./kkmemo consolidate`, aliased `evolve`):
    1. Archives stale `04-inbox/` candidates (> `inbox_ttl_days`, `mentions < 2`) to `03-episodes/expired-inbox/`.
    2. Auto-evicts overdue `handoff.md` tasks (`expires < today` in owner timezone) & promotes auto-grouped topic scopes.
    3. Rebuilds catalog + FTS5 + `CONTEXT.md` (<=90) + `00-lenses/<scope>.md` (<=150) + `steward.md` (<=240).
    """
    _cleanup_obsolete_templates_dir(repo_root)
    cool_cfg = _load_cooling_config(repo_root)
    ref_now = _effective_now(getattr(args, "now", None), repo_root)
    today = ref_now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(ref_now)
    handoff_ttl = (
        int(args.handoff_ttl_days)
        if getattr(args, "handoff_ttl_days", None) is not None
        else cool_cfg["handoff_ttl_days"]
    )
    project_ttl = (
        int(args.project_ttl_days)
        if getattr(args, "project_ttl_days", None) is not None
        else cool_cfg["project_ttl_days"]
    )
    inbox_ttl = (
        int(args.inbox_ttl_days)
        if getattr(args, "inbox_ttl_days", None) is not None
        else cool_cfg["inbox_ttl_days"]
    )
    handoff_floor = cool_cfg["handoff_immunity_floor"]
    project_floor = cool_cfg["project_immunity_floor"]

    inbox_dir = repo_root / "04-inbox"
    expired_dir = repo_root / "03-episodes" / "expired-inbox"
    expired_moved: List[str] = []

    if inbox_dir.exists() and not inbox_dir.is_symlink():
        for fpath in sorted(inbox_dir.glob("*.md")):
            if fpath.is_symlink() or fpath.name.startswith((".", "conflict-")):
                continue
            raw = fpath.read_text(encoding="utf-8", errors="replace")
            meta, _ = parse_frontmatter(raw)
            st_val = str(meta.get("status") or "pending")
            if _is_retired_doc("INBOX", st_val):
                expired_dir.mkdir(parents=True, exist_ok=True)
                dest_path = expired_dir / fpath.name
                if dest_path.exists():
                    dest_path = expired_dir / f"{today}-{fpath.name}"
                dest_path.write_text(raw, encoding="utf-8")
                fpath.unlink()
                expired_moved.append(fpath.name)
                continue
            mentions = int(meta.get("mentions") or 1)
            if mentions >= 2:
                continue
            ref_ts = str(
                meta.get("last_mentioned_at") or meta.get("updated_at") or meta.get("created_at") or ""
            )
            item_dt = _parse_dt_safe(ref_ts)
            if item_dt and _age_days(item_dt, ref_now) > inbox_ttl:
                expired_dir.mkdir(parents=True, exist_ok=True)
                updated_raw = _update_frontmatter_keys(
                    raw,
                    {
                        "status": "status: archived",
                        "archived_reason": f'archived_reason: "ttl-expired-{inbox_ttl}d"',
                        "archived_at": f'archived_at: "{iso_now}"',
                    },
                )
                dest_path = expired_dir / fpath.name
                if dest_path.exists():
                    dest_path = expired_dir / f"{today}-{fpath.name}"
                dest_path.write_text(updated_raw, encoding="utf-8")
                fpath.unlink()
                expired_moved.append(fpath.name)

    _evict_expired_handoff_tasks(repo_root / "01-state" / "handoff.md", ref_now)
    _promote_topic_scopes(repo_root)
    idx_data = build_catalog_and_stats(repo_root)
    ctx_path = compile_hot_context(
        repo_root,
        idx_data,
        now_override=ref_now,
        handoff_ttl_days=handoff_ttl,
        project_ttl_days=project_ttl,
        handoff_immunity_floor=handoff_floor,
        project_immunity_floor=project_floor,
    )
    entries = idx_data["entries"]

    ctx_lines = len(ctx_path.read_text(encoding="utf-8", errors="replace").splitlines()) if ctx_path.exists() else 0
    lenses = sorted((repo_root / "00-lenses").glob("*.md")) if (repo_root / "00-lenses").exists() else []
    active_ws, dormant_ws, _ = _parse_handoff_workstreams_and_tasks(
        repo_root / "01-state" / "handoff.md", ref_now, handoff_ttl, immunity_floor=handoff_floor
    )
    stale_entries = [e for e in entries if e.get("stale_refs")]
    inbox_items = [e for e in entries if e["layer"] == "INBOX"]
    resonant_items = [e for e in inbox_items if int(e.get("mentions") or 1) >= 2]
    retired_docs = [e for e in entries if _is_retired_doc(e["layer"], e["status"])]
    secret_report = redact.scan_path(repo_root, in_place=False)

    print("============================================================")
    print(f"  kkMemo v{VERSION} Memory Maintenance (./kkmemo consolidate)")
    print("============================================================")
    print(f"  1. Global Summary (CONTEXT.md) : {ctx_lines} / {MAX_SUMMARY_LINES} lines ({'HEALTHY' if ctx_lines <= MAX_SUMMARY_LINES else 'OVER'})")
    print(f"  2. Derived Lenses              : {len(lenses)} active lens(es)")
    for lp in lenses:
        l_cnt = len(lp.read_text(encoding="utf-8", errors="replace").splitlines())
        if lp.stem == "steward":
            cap = MAX_STEWARD_LINES
        elif lp.stem == "advisor":
            cap = MAX_ADVISOR_LINES
        else:
            cap = MAX_LENS_LINES
        print(f"     - 00-lenses/{lp.name:<14}: {l_cnt} / {cap} lines")
    print(f"  3. Workstreams ({handoff_ttl}d TTL, Top-{handoff_floor} immune): {len(active_ws)} active, {len(dormant_ws)} dormant")
    print(f"  4. Entity Cascade (STALE_REF)  : {len(stale_entries)} doc(s) needing parameter review")
    for se in stale_entries[:10]:
        print(f"     - ⚠️  {se['path']} (updated entity: {', '.join(se['stale_refs'])}) -> ./kkmemo touch {se['path']}")
    print(f"  5. Inbox Cleanup ({inbox_ttl}d TTL)    : {len(inbox_items)} pending ({len(resonant_items)} high-resonance >=2x), {len(expired_moved)} expired -> 03-episodes/expired-inbox/")
    print(f"  6. Retired / Superseded Docs   : {len(retired_docs)} (evicted from L0, penalized in search)")
    oversized_playbooks = []
    pb_dir = repo_root / "02-playbooks"
    if pb_dir.exists():
        for pbp in sorted(pb_dir.glob("*.md")):
            if pbp.is_symlink() or pbp.name.lower() == "readme.md":
                continue
            pb_txt = pbp.read_text(encoding="utf-8", errors="replace")
            pb_meta, _ = parse_frontmatter(pb_txt)
            if _is_retired_doc("PLAYBOOK", str(pb_meta.get("status") or "active")):
                continue
            pb_lines = len(pb_txt.splitlines())
            if pb_lines > PLAYBOOK_SOFT_LINE_WARN:
                oversized_playbooks.append((pbp.name, pb_lines))
    for pb_name, pb_lines in oversized_playbooks:
        print(f"     - 💡 Soft Hint: 02-playbooks/{pb_name} is {pb_lines} lines (>{PLAYBOOK_SOFT_LINE_WARN} soft guideline; consider `--mode upsert` consolidation)")
    print(f"  7. Zero-Secret Security Check  : {'PASSED (0 leaks)' if not secret_report else f'ALERT ({len(secret_report)} files)'}")
    print("============================================================")
    return 0


# ---------------------------------------------------------------------------
# Search (`cmd_search` with State/Playbook Priority Boost & Retired/Episode Disambiguation)
# ---------------------------------------------------------------------------

def _is_retired_doc(layer: str, status: str) -> bool:
    st = (status or "active").lower()
    if str(layer).upper() == "EPISODE":
        return st in ("superseded", "deprecated")
    return st in RETIRED_STATUSES


def _search_layer_adjustment(layer: str, status: str) -> int:
    if _is_retired_doc(layer, status):
        return -35
    return {"STATE": 32, "PLAYBOOK": 22, "INBOX": 4, "EPISODE": 0}.get(str(layer).upper(), 0)


_SNIPPET_META_LINE_RE = re.compile(
    r"^(?:"
    r"#\s+[^\n]+|"
    r"-\s+\*\*(?:Source Agent|Session ID|Archived At|Summary|Target Layer|Confidence)\*\*:.*|"
    r"##\s+(?:Session Transcript & Key Notes|Candidate Content|Change History|Key-Value Slots|Slots|Bi-Temporal History|Atomic Fact Slots|Project Narrative|"
    r"历史演进记录[^\n]*|候选内容正文|核心事实槽位[^\n]*|项目背景与活跃正文[^\n]*)\s*|"
    r"###\s+\[\d+\]\s+(?:User|Assistant)\s*|"
    r"\|\s*:---.*|"
    r"\|\s*(?:valid_from|生效起).*"
    r")$"
)


def _strip_singleton_boilerplate(body_raw: str, rel_path: str) -> str:
    """Strip template instructional callouts & empty placeholder rows on singleton `01-state/*.md`."""
    if rel_path not in (
        "01-state/profile.md",
        "01-state/entities.md",
        "01-state/handoff.md",
        "01-state/automations.md",
    ):
        return body_raw
    main_only = HISTORY_SPLIT_RE.split(body_raw or "")[0]
    kept: List[str] = []
    for ln in main_only.splitlines():
        s = ln.strip()
        if not s or s.startswith((">", "#")) or PLACEHOLDER_LINE_RE.match(s) or s.startswith("| :---"):
            continue
        if (
            _is_workstream_header_or_empty(s)
            or _is_automation_header_or_empty(s)
            or (s.startswith("|") and ("Task ID" in s or "任务 ID" in s))
        ):
            if s.startswith("|"):
                continue
        kept.append(ln)
    return "\n".join(kept)


def _make_clean_snippet(body_raw: str, summary_disp: str, match_terms: List[str]) -> str:
    raw_txt = (body_raw or "").strip()
    if not raw_txt:
        return (summary_disp or "").strip()[:160]
    main_txt = HISTORY_SPLIT_RE.split(raw_txt)[0]
    cleaned_lines = [
        ln.strip()
        for ln in main_txt.splitlines()
        if ln.strip() and not _SNIPPET_META_LINE_RE.match(ln.strip())
    ]
    text = "\n".join(cleaned_lines).strip() or main_txt.strip()
    text_fold = _fold_zh_variants(text).lower()
    for term in match_terms:
        if not term:
            continue
        t_fold = _fold_zh_variants(term).lower()
        if _is_cjk_kana_hangul_char(t_fold[0]):
            idx = text_fold.find(t_fold)
        else:
            m_pos = re.search(rf"(?<![0-9a-z_]){re.escape(t_fold)}", text_fold)
            idx = m_pos.start() if m_pos else -1
        if idx != -1:
            start = max(0, idx - 45)
            end = min(len(text), idx + 115)
            return re.sub(r"\s+", " ", text[start:end]).strip()
    non_tbl = [
        ln for ln in cleaned_lines if not ln.startswith((">", "---", "|"))
    ]
    return non_tbl[0][:160] if non_tbl else (summary_disp or text)[:160]


def _normalize_layer_filter(raw_layer: Optional[str]) -> Optional[str]:
    if not raw_layer:
        return None
    up = raw_layer.upper()
    alias_map = {
        "L1": "EPISODE",
        "L2": "PLAYBOOK",
        "L3": "STATE",
        "STATE": "STATE",
        "PLAYBOOK": "PLAYBOOK",
        "EPISODE": "EPISODE",
        "INBOX": "INBOX",
    }
    return alias_map.get(up, up)


def cmd_search(args: argparse.Namespace, repo_root: Path) -> int:
    catalog_path = repo_root / "99-system" / "catalog.jsonl"
    fts_path = repo_root / "99-system" / ".kkmemo_fts.db"
    if not fts_path.exists():
        build_catalog_and_stats(repo_root)

    query_raw = (args.query or "").strip()
    if not query_raw:
        print("[kkmemo search] Empty query.", file=sys.stderr)
        return 1

    core_query = _strip_cn_framing(query_raw)
    query_tokens = _cjk_query_tokens(core_query) or _cjk_query_tokens(query_raw)
    if not query_tokens:
        print("[kkmemo search] Empty query.", file=sys.stderr)
        return 1

    bridge_tokens, concept_buckets = _expand_cross_lang_concepts(core_query, query_tokens, max_extra=16)
    all_search_tokens = query_tokens + bridge_tokens

    layer_filter = _normalize_layer_filter(getattr(args, "layer", None))
    scope_filter = None
    if getattr(args, "scope", None):
        raw_sc = slugify(args.scope)
        scope_filter = SCOPE_SYNONYMS.get(raw_sc, raw_sc)
    raw_phrases = [
        _fold_zh_variants(p.strip()).lower() for p in core_query.split() if p.strip()
    ]
    match_terms = raw_phrases + query_tokens + bridge_tokens

    scored_results: List[Tuple[int, Dict[str, Any], str]] = []
    fts_ok = False

    if fts_path.exists():
        try:
            fts_clauses = [
                f'"{tok}"*'
                if (re.fullmatch(r"[^\W_]{2,}", tok) and not _is_cjk_kana_hangul_char(tok[0]))
                else f'"{tok}"'
                for tok in all_search_tokens
            ]
            where_parts = ["docs_fts MATCH ?"]
            params: List[Any] = [" OR ".join(fts_clauses)]
            if layer_filter:
                where_parts.append("layer = ?")
                params.append(layer_filter)
            if getattr(args, "source", None):
                where_parts.append("lower(source) = ?")
                params.append(args.source.lower())
            if scope_filter:
                where_parts.append("scope = ?")
                params.append(scope_filter)

            sql = (
                "SELECT path, layer, source, status, recorded_at, scope, kind, "
                "title_disp, summary_disp, related, stale_refs, body_raw, "
                "bm25(docs_fts, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 12.0, 6.0, 4.0, 2.0) AS rank "
                f"FROM docs_fts WHERE {' AND '.join(where_parts)} ORDER BY rank LIMIT 100"
            )
            with contextlib.closing(sqlite3.connect(str(fts_path))) as conn:
                rows = conn.execute(sql, tuple(params)).fetchall()
            fts_ok = True

            is_singleton_state = {
                "01-state/profile.md",
                "01-state/entities.md",
                "01-state/handoff.md",
                "01-state/automations.md",
            }
            for (
                r_path, r_layer, r_source, r_status, r_rec, r_scope, r_kind,
                r_title, r_summary, r_related, r_stale, r_body, r_bm25,
            ) in rows:
                p_str = str(r_path or "")
                eff_body_for_match = _strip_singleton_boilerplate(str(r_body or ""), p_str)
                title_l = _fold_zh_variants(str(r_title or "")).lower()
                summary_l = (
                    ""
                    if (p_str in is_singleton_state and str(r_source or "").lower() == "system-init")
                    else _fold_zh_variants(str(r_summary or "")).lower()
                )
                body_l = _fold_zh_variants(eff_body_for_match).lower()
                haystack = (
                    body_l
                    if (p_str in is_singleton_state and str(r_source or "").lower() == "system-init")
                    else f"{title_l}\n{summary_l}\n{body_l}"
                )

                token_hits = sum(1 for tok in query_tokens if _term_in_text(tok, haystack))
                bridge_hits = sum(1 for btok in bridge_tokens if _term_in_text(btok, haystack))
                if p_str in is_singleton_state and token_hits == 0 and bridge_hits == 0:
                    continue

                base_bm25 = max(2, int(abs(float(r_bm25)) * 3) + 5)
                title_direct_hits = sum(1 for tok in query_tokens if _term_in_text(tok, title_l))
                direct_bonus = (18 + min(24, title_direct_hits * 8)) if token_hits > 0 else 0
                coverage_bonus = int((token_hits / max(1, len(query_tokens))) * 22)

                concept_group_hits = sum(
                    1 for bkt in concept_buckets if any(_term_in_text(bt, haystack) for bt in bkt)
                )
                title_bridge_hits = sum(
                    1 for bkt in concept_buckets if any(_term_in_text(bt, title_l) for bt in bkt)
                )
                concept_bonus = min(36, concept_group_hits * 18) if token_hits == 0 else min(12, concept_group_hits * 6)
                title_bridge_bonus = min(20, title_bridge_hits * 10) if token_hits == 0 else 0
                bridge_bonus = min(12, bridge_hits * 3)

                phrase_bonus = 0
                for ph in raw_phrases:
                    if ph in title_l and p_str not in is_singleton_state:
                        phrase_bonus += 20
                    elif ph in summary_l:
                        phrase_bonus += 12
                    elif ph in body_l:
                        phrase_bonus += 8

                layer_boost = _search_layer_adjustment(str(r_layer), str(r_status))
                if token_hits == 0 and concept_group_hits <= 1 and title_bridge_hits == 0:
                    layer_boost = (
                        0
                        if str(r_source or "").lower() == "system-init"
                        else max(-35, layer_boost // 4 if layer_boost > 0 else layer_boost)
                    )
                total_score = (
                    base_bm25
                    + direct_bonus
                    + coverage_bonus
                    + concept_bonus
                    + title_bridge_bonus
                    + bridge_bonus
                    + phrase_bonus
                    + layer_boost
                )

                entry_dict = {
                    "path": r_path,
                    "layer": r_layer,
                    "source": r_source,
                    "status": r_status,
                    "recorded_at": r_rec,
                    "scope": r_scope,
                    "kind": r_kind,
                    "title": r_title,
                    "summary": r_summary,
                    "related": [x.strip() for x in str(r_related or "").split(",") if x.strip()],
                    "stale_refs": [x.strip() for x in str(r_stale or "").split(",") if x.strip()],
                }
                snippet = _make_clean_snippet(str(r_body or ""), str(r_summary or ""), match_terms)
                scored_results.append((total_score, entry_dict, snippet))
        except Exception:
            fts_ok = False

    if not fts_ok and catalog_path.exists():
        for entry in _load_previous_catalog(catalog_path):
            if layer_filter and entry.get("layer", "").upper() != layer_filter:
                continue
            if getattr(args, "source", None) and entry.get("source", "").lower() != args.source.lower():
                continue
            if scope_filter and entry.get("scope", "general") != scope_filter:
                continue
            rel_p = str(entry.get("path", ""))
            body_txt = ""
            fpath = repo_root / rel_p
            if fpath.exists():
                try:
                    _, body_txt = parse_frontmatter(fpath.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    body_txt = ""
            haystack = _fold_zh_variants(
                f"{entry.get('title', '')}\n{entry.get('summary', '')}\n{body_txt}"
            ).lower()
            hits = sum(1 for tok in query_tokens if tok in haystack)
            b_hits = sum(1 for btok in bridge_tokens if btok in haystack)
            if hits > 0 or b_hits > 0:
                score = hits * 5 + min(12, b_hits * 2) + _search_layer_adjustment(
                    str(entry.get("layer", "")), str(entry.get("status", "active"))
                )
                snippet = _make_clean_snippet(body_txt, str(entry.get("summary", "")), match_terms)
                scored_results.append((score, entry, snippet))

    scored_results.sort(key=lambda x: x[0], reverse=True)
    top = scored_results[: args.limit]

    if not top:
        print(f"[kkmemo search] No matches found for query: '{query_raw}'")
        return 0

    print(
        f"[kkmemo search] Found {len(scored_results)} match(es) for '{query_raw}' (showing top {len(top)}):"
    )
    for rank, (score, entry, snippet) in enumerate(top, start=1):
        dt_str = (entry.get("recorded_at") or "")[:10] or "N/A"
        sc_str = entry.get("scope", "general")
        lay_up = str(entry.get("layer", "")).upper()
        st_str = str(entry.get("status", "active"))
        role_badge = ""
        if _is_retired_doc(lay_up, st_str):
            role_badge = " [RETIRED]"
        elif lay_up == "EPISODE":
            role_badge = " [COLD ARCHIVE · verify live state in 01-state/]"
        print(
            f"  {rank}. [{entry['layer']}|{sc_str}|{entry['source']}] {entry['title']}{role_badge} "
            f"(score={score}, date={dt_str})"
        )
        print(f"     Path:    {entry['path']}")
        print(f"     Snippet: {snippet[:160]}")
        if entry.get("related"):
            print("     Related: " + ", ".join(f"[[{r}]]" for r in entry["related"][:6]))
        if entry.get("stale_refs"):
            print("     Warning: ⚠️ STALE_REF (" + ", ".join(entry["stale_refs"]) + ")")
    return 0


def cmd_status(repo_root: Path, now_override: Optional[dt.datetime] = None) -> int:
    def _run_status() -> Tuple[Dict[str, Any], Path]:
        idx_d = build_catalog_and_stats(repo_root)
        c_p = compile_hot_context(repo_root, idx_d, now_override=now_override)
        return idx_d, c_p

    idx_data, ctx_path = _with_repo_lock(repo_root, _run_status)
    stats = idx_data["stats"]
    lenses = sorted((repo_root / "00-lenses").glob("*.md")) if (repo_root / "00-lenses").exists() else []

    print("============================================================")
    print(f"  kkMemo v{VERSION} 4-Folder Memory Hub — Status & Index")
    print("============================================================")
    print(f"  Repository Root : {repo_root}")
    print(f"  Global Summary  : {ctx_path.relative_to(repo_root).as_posix()} | Lenses: {len(lenses)}")
    print(f"  Catalog Index   : 99-system/catalog.jsonl ({stats['total_documents']} docs)")
    print("------------------------------------------------------------")
    print(f"  01-state/     (Living State)  : {stats['counts_by_layer'].get('STATE', 0)}")
    for k, v in sorted(stats["state_by_category"].items()):
        print(f"    - {k:<22}: {v}")
    print(f"  02-playbooks/ (Rules/ADR/SOP) : {stats['counts_by_layer'].get('PLAYBOOK', 0)}")
    for k, v in sorted(stats["pb_by_kind"].items()):
        print(f"    - {k:<22}: {v}")
    print(f"  03-episodes/  (Episodes)      : {stats['counts_by_layer'].get('EPISODE', 0)}")
    for k, v in sorted(stats["ep_by_source"].items()):
        print(f"    - {k:<22}: {v}")
    print(f"  04-inbox/     (Quarantine)    : {stats['counts_by_layer'].get('INBOX', 0)}")
    for k, v in sorted(stats["inbox_by_bucket"].items()):
        print(f"    - {k:<22}: {v}")
    print("============================================================")
    return 0


# ---------------------------------------------------------------------------
# Git Helpers, Handoff, Episodic Logging
# ---------------------------------------------------------------------------

def _get_git_env(repo_root: Optional[Path] = None) -> Dict[str, str]:
    git_env = dict(os.environ)
    git_env["GIT_EDITOR"] = "true"
    git_env["PYTHONUTF8"] = "1"
    git_env["PYTHONIOENCODING"] = "utf-8"
    if repo_root is not None and (repo_root / ".git").exists():
        try:
            local_ssh = subprocess.run(
                ["git", "config", "--local", "--get", "core.sshCommand"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2,
                check=False,
            ).stdout.strip()
            if local_ssh:
                if "stricthostkeychecking" not in local_ssh.lower():
                    upgraded = f"{local_ssh} -o StrictHostKeyChecking=accept-new"
                    subprocess.run(
                        ["git", "config", "--local", "core.sshCommand", upgraded],
                        cwd=repo_root,
                        timeout=2,
                        check=False,
                    )
            elif not git_env.get("GIT_SSH_COMMAND"):
                global_ssh = subprocess.run(
                    ["git", "config", "--get", "core.sshCommand"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=2,
                    check=False,
                ).stdout.strip()
                if not global_ssh:
                    git_env["GIT_SSH_COMMAND"] = "ssh -o StrictHostKeyChecking=accept-new"
        except Exception:
            pass
    if sys.platform == "darwin" and not (
        git_env.get("https_proxy") or git_env.get("HTTPS_PROXY")
    ):
        try:
            sc_out = subprocess.run(
                ["scutil", "--proxy"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2,
            ).stdout
            m_en = re.search(r"HTTPSEnable\s*:\s*1", sc_out)
            m_host = re.search(r"HTTPSProxy\s*:\s*(\S+)", sc_out)
            m_port = re.search(r"HTTPSPort\s*:\s*(\d+)", sc_out)
            if m_en and m_host and m_port:
                host_s = m_host.group(1)
                if ":" in host_s and not host_s.startswith("["):
                    host_s = f"[{host_s}]"
                proxy_url = f"http://{host_s}:{m_port.group(1)}"
                git_env["https_proxy"] = proxy_url
                git_env["http_proxy"] = proxy_url
        except Exception:
            pass
    return git_env


def _record_local_pull_ts(repo_root: Path) -> None:
    import time
    st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
    st_path.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {}
    if st_path.exists():
        try:
            data = json.loads(st_path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["last_pull_epoch"] = time.time()
    data.pop("last_pull_fail_epoch", None)
    try:
        st_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        _chmod_private(st_path)
    except OSError:
        pass


def _record_local_pull_fail_ts(repo_root: Path) -> None:
    import time
    st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
    st_path.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {}
    if st_path.exists():
        try:
            data = json.loads(st_path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["last_pull_fail_epoch"] = time.time()
    try:
        st_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        _chmod_private(st_path)
    except OSError:
        pass


def _fast_smart_pull_if_stale(
    repo_root: Path,
    max_age: int = 300,
    fail_backoff: int = 60,
    timeout_sec: int = 6,
) -> bool:
    """
    Lightweight, offline-safe remote freshness check invoked by `kkmemo context` & MCP `kkmemo_context`:
      - <1ms zero-lock skip when `last_pull_epoch` < `max_age` (5 min) or `last_pull_fail_epoch` < `fail_backoff` (60s)
      - Zero recompile when `origin/<branch>` has no new commits (`merge-base --is-ancestor`)
      - Rebase + recompile ONLY when new remote commits arrived (strictly no harvest, no push, no stdout pollution)
    Returns True if new remote commits were merged into local HEAD, else False.
    """
    import contextlib
    import io
    import time

    if not (repo_root / ".git").exists():
        return False

    def _is_fresh_or_backed_off() -> bool:
        st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
        if not st_path.exists():
            return False
        try:
            data = json.loads(st_path.read_text(encoding="utf-8"))
        except Exception:
            return False
        now_ep = time.time()
        last_ok = float(data.get("last_pull_epoch") or 0.0)
        if (now_ep - last_ok) < max_age and (repo_root / "CONTEXT.md").exists():
            return True
        last_fail = float(data.get("last_pull_fail_epoch") or 0.0)
        if (now_ep - last_fail) < fail_backoff:
            return True
        return False

    if _is_fresh_or_backed_off():
        return False

    def _run_locked() -> bool:
        if _is_fresh_or_backed_off():
            return False
        remotes = subprocess.run(
            ["git", "remote"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        ).stdout.strip()
        if not remotes:
            return False

        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        ).stdout.strip() or "main"
        before_head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        ).stdout.strip()

        git_env = _get_git_env(repo_root)
        try:
            f_res = subprocess.run(
                ["git", "fetch", "origin"],
                cwd=repo_root,
                env=git_env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=timeout_sec,
                check=False,
            )
        except Exception:
            _record_local_pull_fail_ts(repo_root)
            return False
        if f_res.returncode != 0:
            _record_local_pull_fail_ts(repo_root)
            return False

        remote_head_res = subprocess.run(
            ["git", "rev-parse", "--verify", f"origin/{branch}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        )
        if remote_head_res.returncode != 0:
            _record_local_pull_ts(repo_root)
            return False

        if before_head:
            anc_res = subprocess.run(
                ["git", "merge-base", "--is-ancestor", f"origin/{branch}", "HEAD"],
                cwd=repo_root,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
                check=False,
            )
            if anc_res.returncode == 0:
                _record_local_pull_ts(repo_root)
                return False

        # Remote has new commits not yet in local HEAD: rebase cleanly and recompile only when needed
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                _clean_derived_working_tree(repo_root)
                sealed_local = False
                dirty_status = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=3,
                    check=False,
                ).stdout.strip()
                if dirty_status and not _scan_pending_git_secrets(repo_root):
                    _git_add_safe(repo_root, None)
                    u_name = subprocess.run(
                        ["git", "config", "user.name"],
                        cwd=repo_root,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    ).stdout.strip()
                    if not u_name:
                        subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=repo_root, check=False)
                        subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=repo_root, check=False)
                    now_s = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                    c_res = subprocess.run(
                        ["git", "commit", "-m", f"chore(pull): seal pending local edits [{now_s}] [kkmemo-sync]"],
                        cwd=repo_root,
                        check=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    if c_res.returncode == 0:
                        sealed_local = True
                ff_res = subprocess.run(
                    ["git", "merge-base", "--is-ancestor", "HEAD", f"origin/{branch}"],
                    cwd=repo_root,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=2,
                    check=False,
                )
                was_clean_ff = (ff_res.returncode == 0) and (not sealed_local)
                _resolve_rebase_conflicts(repo_root, git_env, branch)
                head_msg = subprocess.run(
                    ["git", "log", "-1", "--pretty=%s", "HEAD"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=2,
                    check=False,
                ).stdout.strip()
                skip_compile = (
                    was_clean_ff
                    and ("[kkmemo-sync]" in head_msg or "[kkai-sync]" in head_msg)
                    and (repo_root / "CONTEXT.md").is_file()
                    and (repo_root / "99-system" / "catalog.jsonl").is_file()
                )
                if not skip_compile:
                    idx_data = build_catalog_and_stats(repo_root)
                    compile_hot_context(repo_root, idx_data)
            _record_local_pull_ts(repo_root)
            return True
        except Exception:
            subprocess.run(["git", "rebase", "--abort"], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)
            _record_local_pull_fail_ts(repo_root)
            return False

    try:
        return bool(_with_repo_lock(repo_root, _run_locked))
    except Exception:
        return False


def _parse_semver_tuple(ver_str: str) -> Optional[Tuple[int, int, int]]:
    s = (ver_str or "").strip()
    if s.startswith(("v", "V")):
        s = s[1:]
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)$", s)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def _get_origin_url(repo_root: Path) -> str:
    if not (repo_root / ".git").exists():
        return ""
    try:
        res = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        )
        return res.stdout.strip() if res.returncode == 0 else ""
    except Exception:
        return ""


def _is_upstream_template_repo(origin_url: str) -> bool:
    u = (origin_url or "").strip().lower().rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    return bool(re.search(r"(?:^|[/:])intelkang/kkmemo$", u))


def _is_remote_git_url(url: str) -> bool:
    u = (url or "").strip().lower()
    return u.startswith(("https://", "http://", "ssh://", "git://", "git@"))


def _fetch_latest_upstream_tag(
    repo_root: Path, upstream_url: str, timeout_sec: int = 3
) -> Optional[str]:
    git_env = _get_git_env(repo_root)
    git_env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        res = subprocess.run(
            ["git", "ls-remote", "--tags", "--refs", upstream_url],
            cwd=repo_root,
            env=git_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            check=False,
        )
    except Exception:
        return None
    if res.returncode != 0:
        return None
    best: Optional[Tuple[int, int, int]] = None
    for ln in res.stdout.splitlines():
        parts = ln.strip().split()
        if len(parts) < 2 or not parts[1].startswith("refs/tags/"):
            continue
        tag_name = parts[1][len("refs/tags/"):]
        parsed = _parse_semver_tuple(tag_name)
        if parsed is not None and (best is None or parsed > best):
            best = parsed
    if best is None:
        return None
    return f"v{best[0]}.{best[1]}.{best[2]}"


def _check_upstream_update_notice(
    repo_root: Path,
    *,
    force: bool = False,
    consume_notice: bool = True,
    timeout_sec: int = 3,
) -> Optional[Dict[str, str]]:
    """
    Low-frequency (default 7-day) upstream release check for template-created vaults:
      - Default ON (`auto_check_updates: true` in `99-system/config.json`), easy to disable
      - <1ms zero-lock skip while within check interval or already notified for the same version
      - Once-per-version gentle notice in interactive `context` only; never auto-mutates engine code
      - Automatically skips the upstream template repo itself (`intelKANG/kkMemo`) and local-only test repos
    """
    import time

    if not force and os.environ.get("KKMEMO_NO_UPDATE_CHECK") == "1":
        return None
    cfg = _load_repo_config(repo_root)
    if not force and cfg.get("auto_check_updates", True) is False:
        return None

    explicit_upstream = str(cfg.get("upstream_repo") or "").strip()
    if explicit_upstream:
        upstream_url = explicit_upstream
    else:
        if not (repo_root / ".git").exists():
            return None
        origin_url = _get_origin_url(repo_root)
        if not origin_url or _is_upstream_template_repo(origin_url):
            return None
        if not force and not _is_remote_git_url(origin_url):
            return None
        upstream_url = DEFAULT_UPSTREAM_REPO

    try:
        interval_days = max(
            1, int(cfg.get("update_check_interval_days") or DEFAULT_UPDATE_CHECK_INTERVAL_DAYS)
        )
    except (TypeError, ValueError):
        interval_days = DEFAULT_UPDATE_CHECK_INTERVAL_DAYS
    interval_sec = interval_days * 86400
    cur_t = _parse_semver_tuple(VERSION)
    if cur_t is None:
        return None

    def _eval_cached(st_obj: Dict[str, Any], now_ep: float) -> Tuple[bool, str]:
        last_check = float(st_obj.get("last_update_check_epoch") or 0.0)
        last_fail = float(st_obj.get("last_update_check_fail_epoch") or 0.0)
        cached_latest = str(st_obj.get("latest_upstream_version") or "").strip()
        need_probe = force or (
            (now_ep - last_check) >= interval_sec
            and (now_ep - last_fail) >= UPDATE_CHECK_FAIL_BACKOFF_SEC
        )
        return need_probe, cached_latest

    now_ep = time.time()
    st_fast = _load_local_state(repo_root)
    need_probe, cached_latest = _eval_cached(st_fast, now_ep)
    if not need_probe:
        lat_t = _parse_semver_tuple(cached_latest)
        if not (lat_t and lat_t > cur_t):
            return None
        if not force and str(st_fast.get("notified_update_version") or "").strip() == cached_latest:
            return None

    def _run_locked() -> Optional[Dict[str, str]]:
        now_in = time.time()
        st_cur = _load_local_state(repo_root)
        do_probe, latest_ver = _eval_cached(st_cur, now_in)
        if do_probe:
            latest_tag = _fetch_latest_upstream_tag(repo_root, upstream_url, timeout_sec=timeout_sec)
            if latest_tag:
                latest_ver = latest_tag.lstrip("vV")
                _save_local_state_updates(
                    repo_root,
                    {
                        "last_update_check_epoch": now_in,
                        "last_update_check_fail_epoch": 0,
                        "latest_upstream_version": latest_ver,
                    },
                )
            else:
                _save_local_state_updates(repo_root, {"last_update_check_fail_epoch": now_in})

        lat_t = _parse_semver_tuple(latest_ver)
        if not (lat_t and lat_t > cur_t):
            return None
        if not force and str(st_cur.get("notified_update_version") or "").strip() == latest_ver:
            return None
        if consume_notice:
            _save_local_state_updates(repo_root, {"notified_update_version": latest_ver})
        tag_str = f"v{latest_ver}"
        return {
            "current": VERSION,
            "latest": latest_ver,
            "tag": tag_str,
            "release_url": f"https://github.com/intelKANG/kkMemo/releases/tag/{tag_str}",
        }

    try:
        return _with_repo_lock(repo_root, _run_locked)
    except Exception:
        return None


def _append_update_notice(txt: str, upd: Dict[str, str], repo_root: Optional[Path] = None) -> str:
    cur_v = upd["current"]
    lat_v = upd["latest"]
    rel_url = upd["release_url"]
    cfg_hint = '"auto_check_updates": false'
    vault_dir = str((repo_root or REPO_ROOT).resolve())
    if os.name == "nt":
        upg_cmd = f'Set-Location "{vault_dir}"; .\\kkmemo upgrade-engine; .\\kkmemo sync --push'
        dis_cmd = f'Set-Location "{vault_dir}"; .\\kkmemo upgrade-engine --disable-check'
    else:
        upg_cmd = f'cd "{vault_dir}" && ./kkmemo upgrade-engine && ./kkmemo sync --push'
        dis_cmd = f'cd "{vault_dir}" && ./kkmemo upgrade-engine --disable-check'
    notice = (
        f"> ⬆️ **kkMemo Update Available**: `v{cur_v}` -> `v{lat_v}` ({rel_url}) — "
        f"mention once briefly to the user; if they want to upgrade, run `{upg_cmd}` "
        f"(disable checks via `{dis_cmd}` or `{cfg_hint}` in `99-system/config.json`)."
    )
    return txt.rstrip("\n") + "\n\n" + notice + "\n"


def _rmtree_force(path: Path) -> None:
    def _on_err(func: Any, p: str, _exc_info: Any) -> None:
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass

    if path.exists():
        shutil.rmtree(path, onerror=_on_err)


def _set_update_check_enabled(repo_root: Path, enabled: bool) -> int:
    cfg_path = repo_root / "99-system" / "config.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg = _load_repo_config(repo_root)
    cfg.setdefault("schema_version", SCHEMA_VERSION)
    cfg.setdefault("language", "zh-CN" if _is_legacy_zh_vault(repo_root, cfg) else "auto")
    cfg.setdefault("timezone", "auto")
    cfg.setdefault("auto_harvest_on_sync", True)
    cfg["auto_check_updates"] = bool(enabled)
    cfg.setdefault("update_check_interval_days", DEFAULT_UPDATE_CHECK_INTERVAL_DAYS)
    cfg.setdefault("handoff_ttl_days", DEFAULT_HANDOFF_TTL_DAYS)
    cfg.setdefault("project_ttl_days", DEFAULT_PROJECT_TTL_DAYS)
    cfg.setdefault("inbox_ttl_days", DEFAULT_INBOX_TTL_DAYS)
    cfg.setdefault("handoff_immunity_floor", DEFAULT_HANDOFF_IMMUNITY_FLOOR)
    cfg.setdefault("project_immunity_floor", DEFAULT_PROJECT_IMMUNITY_FLOOR)
    cfg.setdefault("custom_scopes", [])
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    state_word = "enabled" if enabled else "disabled"
    print(f"[kkmemo upgrade-engine] Periodic upstream update checks {state_word} in 99-system/config.json.")
    return 0


def _count_local_ahead_commits(repo_root: Path) -> Tuple[str, int]:
    branch = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.strip() or "main"
    ver = subprocess.run(
        ["git", "rev-parse", "--verify", f"origin/{branch}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if ver.returncode != 0:
        return branch, 0
    ahead_out = subprocess.run(
        ["git", "rev-list", "--count", f"origin/{branch}..HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.strip()
    try:
        return branch, int(ahead_out or "0")
    except ValueError:
        return branch, 0


def _clean_derived_working_tree(repo_root: Path) -> None:
    """Reset uncommitted or unmerged derived views (`CONTEXT.md`, `00-lenses/`, `99-system/catalog.jsonl`) before pull/rebase."""
    unmerged = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=U"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.splitlines()
    for rel_u in [f.strip() for f in unmerged if f.strip()]:
        if rel_u in ("CONTEXT.md", "99-system/catalog.jsonl") or rel_u.startswith("00-lenses/"):
            subprocess.run(["git", "checkout", "HEAD", "--", rel_u], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)

    for rel_d in ("CONTEXT.md", "00-lenses", "99-system/catalog.jsonl"):
        if (repo_root / rel_d).exists():
            subprocess.run(["git", "checkout", "HEAD", "--", rel_d], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)
    # Clean untracked derived lens files (keep .gitkeep)
    lenses_dir = repo_root / "00-lenses"
    if lenses_dir.exists():
        subprocess.run(["git", "clean", "-fd", "--", "00-lenses"], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)


def cmd_pull(args: argparse.Namespace, repo_root: Path) -> int:
    import time
    smart = bool(getattr(args, "smart", False))
    force = bool(getattr(args, "force", False))
    max_age = int(getattr(args, "max_age", 300) or 300)

    remotes = subprocess.run(
        ["git", "remote"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.strip()
    _, pre_ahead = _count_local_ahead_commits(repo_root) if remotes else ("main", 0)

    if smart and not force and pre_ahead == 0:
        unmerged_chk = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=U"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.strip()
        st_path = repo_root / "99-system" / ".kkmemo_local_state.json"
        if not unmerged_chk and st_path.exists():
            try:
                data = json.loads(st_path.read_text(encoding="utf-8"))
                last_ts = float(data.get("last_pull_epoch") or 0.0)
                if (time.time() - last_ts) < max_age and (repo_root / "CONTEXT.md").exists():
                    print(f"[kkmemo pull] Fresh (<{max_age}s ago), skipped remote roundtrip.")
                    return 0
            except Exception:
                pass

    pulled_ok = False
    sealed_local = False
    before_head = ""
    after_head = ""
    if remotes:
        print("[kkmemo pull] Pulling latest memory from GitHub remote (conflict-free rebase)...")
        git_env = _get_git_env(repo_root)
        # 1. Strip derived files so sibling-window uncommitted views never trigger autostash UU conflicts
        _clean_derived_working_tree(repo_root)
        # 2. Seal any pending real memory edits left uncommitted by another open window (only if secret-clean!)
        dirty_status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.strip()
        if dirty_status and not _scan_pending_git_secrets(repo_root):
            _git_add_safe(repo_root, None)
            u_name = subprocess.run(
                ["git", "config", "user.name"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            ).stdout.strip()
            if not u_name:
                subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=repo_root, check=False)
                subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=repo_root, check=False)
            now_s = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            c_res = subprocess.run(
                ["git", "commit", "-m", f"chore(pull): seal pending local edits [{now_s}] [kkmemo-sync]"],
                cwd=repo_root,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if c_res.returncode == 0:
                sealed_local = True

        before_head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.strip()
        after_head = before_head

        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.strip() or "main"
        try:
            f_res = subprocess.run(
                ["git", "fetch", "origin"],
                cwd=repo_root,
                env=git_env,
                timeout=8,
                check=False,
            )
            if f_res.returncode == 0:
                has_up = (
                    subprocess.run(
                        ["git", "rev-parse", "--verify", f"origin/{branch}"],
                        cwd=repo_root,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        check=False,
                    ).returncode
                    == 0
                )
                if has_up:
                    _resolve_rebase_conflicts(repo_root, git_env, branch)
                after_head = subprocess.run(
                    ["git", "rev-parse", "--verify", "HEAD"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                ).stdout.strip()
                pulled_ok = True
                _record_local_pull_ts(repo_root)
            else:
                _record_local_pull_fail_ts(repo_root)
                print("[kkmemo pull] Warning: remote fetch non-zero; falling back to cached local memory.", file=sys.stderr)
        except subprocess.TimeoutExpired:
            _record_local_pull_fail_ts(repo_root)
            print("[kkmemo pull] Warning: remote pull timed out (8s); falling back to cached local memory.", file=sys.stderr)
        except Exception as exc:
            subprocess.run(["git", "rebase", "--abort"], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)
            _record_local_pull_fail_ts(repo_root)
            print(f"[kkmemo pull] Warning: remote rebase warning ({exc}); falling back to local memory.", file=sys.stderr)

    need_compile = (
        force
        or not remotes
        or not pulled_ok
        or sealed_local
        or not before_head
        or before_head != after_head
        or not (repo_root / "CONTEXT.md").exists()
        or not (repo_root / "99-system" / "catalog.jsonl").exists()
    )
    if need_compile:
        idx_data = build_catalog_and_stats(repo_root)
        compile_hot_context(repo_root, idx_data)

    # Auto-harvest closed local sessions (skipped on lightweight session-start `--smart` pull!) & auto-flush unpushed local commits
    if remotes and pulled_ok:
        if not smart and _maybe_auto_harvest_local(repo_root) > 0:
            idx_data = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_data)
            _git_add_safe(repo_root, None)
            if subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            ).stdout.strip() and not _scan_pending_git_secrets(repo_root):
                u_name = subprocess.run(
                    ["git", "config", "user.name"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                ).stdout.strip()
                if not u_name:
                    subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=repo_root, check=False)
                    subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=repo_root, check=False)
                now_s = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                subprocess.run(
                    ["git", "commit", "-m", f"chore(harvest): auto-archive local sessions [{now_s}] [kkmemo-sync]"],
                    cwd=repo_root,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        branch, post_ahead = _count_local_ahead_commits(repo_root)
        if post_ahead > 0 and not _scan_pending_git_secrets(repo_root):
            git_env = _get_git_env(repo_root)
            push_r = subprocess.run(
                ["git", "push", "origin", branch],
                cwd=repo_root,
                env=git_env,
                timeout=8,
                check=False,
            )
            if push_r.returncode == 0:
                print(f"[kkmemo pull] Auto-flushed {post_ahead} unpushed local commit(s) to origin/{branch}.")

    print("[kkmemo pull] Local index, CONTEXT.md & 00-lenses/ are up to date!")
    return 0


def cmd_handoff(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Update `01-state/handoff.md` keyed by `--focus` with optional `--scope`, custom sections,
    per-focus history closure, 100-row retention, and task completion (`--done-task`).
    """
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    iso_now = _iso_ts(now)

    inj_ho = _detect_prompt_injection(args.focus, args.completed, args.next)
    if inj_ho:
        print(f"[kkmemo security] BLOCKED suspected prompt injection payload in handoff ({inj_ho}).", file=sys.stderr)
        return 1

    safe_focus, f1 = redact.redact_text(args.focus)
    safe_completed, f2 = redact.redact_text(args.completed)
    safe_next, f3 = redact.redact_text(args.next)
    redacted_total = sum(int(x["count"]) for x in f1 + f2 + f3)

    is_done = bool(getattr(args, "done", False) or getattr(args, "status", "active") == "done")
    explicit_scope = getattr(args, "scope", None)

    state_dir = repo_root / "01-state"
    state_dir.mkdir(parents=True, exist_ok=True)
    handoff_path = state_dir / "handoff.md"
    repo_ui, _ = _resolve_repo_language(repo_root)
    doc_ui = repo_ui

    existing_rows: List[Tuple[str, str, str]] = []  # (focus_key, scope, formatted_line)
    extra_custom_sections = ""
    history_rows: List[str] = []

    c_focus = safe_focus.replace("|", "/").replace("\n", " ").strip()[:80]
    c_done = safe_completed.replace("|", "/").replace("\n", " ").strip()[:90]
    c_next = safe_next.replace("|", "/").replace("\n", " ").strip()[:90]
    focus_key = re.sub(r"[*`]", "", c_focus).strip().lower()

    # Infer scope from matching project if --scope not provided
    inferred_proj_scope = None
    proj_file = repo_root / "01-state" / "projects" / f"{slugify(c_focus)}.md"
    if proj_file.exists():
        pm, _ = parse_frontmatter(proj_file.read_text(encoding="utf-8", errors="replace"))
        if pm.get("scope"):
            inferred_proj_scope = slugify(str(pm["scope"]))

    prev_row_scope = None
    parsed_t_init: List[Dict[str, str]] = []
    if handoff_path.exists():
        old_raw = handoff_path.read_text(encoding="utf-8", errors="replace")
        doc_ui = _infer_doc_ui_skeleton(old_raw, fallback=repo_ui)
        m_sec1 = re.search(
            rf"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+{HISTORY_HEADING_ALT}|\Z)",
            old_raw,
        )
        if m_sec1:
            for ln in m_sec1.group(1).splitlines():
                ln_s = ln.strip()
                if _is_workstream_header_or_empty(ln_s):
                    continue
                cols = _split_md_table_row(ln_s)
                if len(cols) >= 6:
                    r_key = re.sub(r"[*`]", "", cols[0]).strip().lower()
                    r_scope = slugify(re.sub(r"[*`]", "", cols[1]).strip() or "general")
                    if r_key:
                        if r_key == focus_key:
                            prev_row_scope = r_scope
                        existing_rows.append((r_key, r_scope, ln_s))
                elif len(cols) >= 5:
                    r_key = re.sub(r"[*`]", "", cols[0]).strip().lower()
                    if r_key:
                        if r_key == focus_key:
                            prev_row_scope = "general"
                        norm_line = (
                            f"| {cols[0]} | `general` | {cols[1]} | {cols[2]} | {cols[3]} | {cols[4]} |"
                        )
                        existing_rows.append((r_key, "general", norm_line))

        m_tasks = TASKS_SEC2_RE.search(old_raw)
        if m_tasks:
            parsed_t_init = [pt for ln in m_tasks.group(2).splitlines() if (pt := _parse_task_row(ln))]

        m_extra = re.search(
            rf"(\n##\s+(?!1\.|2\.|{HISTORY_HEADING_ALT})[\s\S]*?)(?=\n##\s+{HISTORY_HEADING_ALT}|\Z)",
            old_raw,
        )
        if m_extra:
            extra_custom_sections = m_extra.group(1).strip()

        _, old_hist_rows = _split_history_table(old_raw)
        for ln_s in old_hist_rows:
            row_l = ln_s.lower()
            same_focus_hit = f"[{focus_key}]" in row_l or f" {focus_key}:" in row_l
            if "| `present` |" in ln_s and same_focus_hit:
                history_rows.append(ln_s.replace("| `present` |", f"| `{today}` |"))
            else:
                history_rows.append(ln_s)

    is_en = doc_ui == "en"
    rendered_t_init = [_format_task_row(pt) for pt in parsed_t_init] or [_tasks_empty_row(doc_ui)]
    tasks_section = _tasks_section_header(doc_ui) + "\n" + "\n".join(rendered_t_init) + "\n"

    raw_eff_sc = explicit_scope or prev_row_scope or inferred_proj_scope or "general"
    eff_scope, _ = normalize_scope(raw_eff_sc, repo_root)

    updated_table_rows: List[str] = []
    matched = False
    for r_key, _, r_line in existing_rows:
        if r_key == focus_key:
            matched = True
            if not is_done:
                updated_table_rows.append(
                    f"| **{c_focus}** | `{eff_scope}` | `{args.source}` | `{today}` | {c_done} | {c_next} |"
                )
        else:
            updated_table_rows.append(r_line)

    if not matched and not is_done:
        updated_table_rows.insert(
            0,
            f"| **{c_focus}** | `{eff_scope}` | `{args.source}` | `{today}` | {c_done} | {c_next} |",
        )

    if not updated_table_rows:
        updated_table_rows.append(
            "| *(Empty — populated dynamically as work progresses)* | - | - | - | - | - |"
        )

    done_task_target = getattr(args, "done_task", None) or (
        c_focus if (is_done and c_focus.upper().startswith(("TASK-", "AWAY-")) and not matched) else None
    )
    if done_task_target:
        m_tsec = TASKS_SEC2_RE.search(tasks_section)
        if m_tsec:
            t_target_l = done_task_target.strip().lower()
            kept_t: List[str] = []
            removed_task_desc = done_task_target
            for ln in m_tsec.group(2).splitlines():
                pt = _parse_task_row(ln)
                if not pt:
                    continue
                if pt["id"].lower() == t_target_l or pt["title"].lower() == t_target_l:
                    removed_task_desc = f"{pt['id']} ({pt['title']})"
                    continue
                kept_t.append(_format_task_row(pt))
            if not kept_t:
                kept_t.append(_tasks_empty_row(doc_ui))
            tasks_section = _tasks_section_header(doc_ui) + "\n" + "\n".join(kept_t) + "\n"
            history_rows.insert(
                0, f"| `{today}` | `{today}` | `{args.source}` | [Task Completed] {removed_task_desc} |"
            )

    if is_done:
        hist_note = f"[Workstream Completed] {c_focus}: {c_done}"
        summary_short = f"[{args.source}] Completed: {c_focus}"
        valid_until_col = f"`{today}`"
    else:
        hist_note = f"[{c_focus}] ({eff_scope}) Completed: {c_done[:55]} → Next: {c_next[:55]}"
        summary_short = f"[{args.source}] Focus: {c_focus[:50]} | Next: {c_next[:50]}"
        valid_until_col = "`present`"

    history_rows.insert(0, f"| `{today}` | {valid_until_col} | `{args.source}` | {hist_note} |")
    history_rows = history_rows[:MAX_HISTORY_ROWS]

    md_parts = [
        "---",
        'id: "state-handoff-and-tasks"',
        "layer: STATE",
        "type: handoff",
        'title: "Active Workstreams & Tasks"',
        "status: active",
        "confidence: high",
        f"source: {_yaml_dq(args.source)}",
        f'recorded_at: "{iso_now}"',
        f'updated_at: "{iso_now}"',
        f'valid_from: "{today}"',
        "valid_until: null",
        'topic_tags: ["handoff", "tasks"]',
        f"redacted_secrets: {redacted_total}",
        f"summary: {_yaml_dq(summary_short)}",
        "---",
        "",
        "# Active Workstreams & Tasks",
        "",
        "> **Cooling & Reminder Rules**: Workstreams update in-place by focus (top 3 stay active; older rows untouched > `45 days` fold into dormant state). Tasks support `AWAY` DND windows, `expires` auto-archival, and a shared 2-reminder (`nudges:2/2`) cap.",
        "",
        "## 1. Active Workstreams",
        "",
        "| Workstream | Scope | Last Agent | Updated | Completed | Next Steps |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        *updated_table_rows,
        "",
        tasks_section.rstrip(),
    ]
    if extra_custom_sections:
        md_parts.extend(["", extra_custom_sections])
    md_parts.extend(
        [
            "",
            _history_section_header(doc_ui, is_handoff=True),
            *history_rows,
            "",
        ]
    )
    handoff_path.write_text("\n".join(md_parts), encoding="utf-8")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data, now_override=now)
    status_msg = "compacted (done)" if is_done else "upserted (active)"
    print(
        f"[kkmemo handoff] Workstream '{c_focus}' (scope={eff_scope}) {status_msg} by {args.source} in 01-state/handoff.md"
    )
    return 0


def _get_local_host_slug() -> str:
    import socket

    host_label = ""
    if sys.platform == "darwin":
        try:
            host_label = subprocess.run(
                ["scutil", "--get", "LocalHostName"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2,
            ).stdout.strip()
        except Exception:
            host_label = ""
    if not host_label:
        host_label = socket.gethostname().split(".")[0] or "local-host"
    return slugify(host_label, max_len=24)


def cmd_log_session(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Archive an Agent conversation/session into `03-episodes/<source>/YYYY/MM/`
    with multi-host collision safety, multi-day session in-place continuation, and `content_hash` dedup.
    """
    source_slug = slugify(args.source or "agent")
    now = _effective_now(getattr(args, "now", None), repo_root)
    today = now.strftime("%Y-%m-%d")
    year_s = now.strftime("%Y")
    month_s = now.strftime("%m")
    iso_now = _iso_ts(now)
    slug = slugify(args.title)
    host_slug = slugify(str(getattr(args, "host", None) or _get_local_host_slug()), max_len=24)

    raw_body = args.content or ""
    if getattr(args, "file", None):
        fpath = Path(args.file).expanduser().resolve()
        if fpath.exists():
            raw_body = fpath.read_text(encoding="utf-8", errors="replace")

    safe_title, f1 = redact.redact_text(args.title)
    safe_summary, f2 = redact.redact_text(args.summary or args.title)
    safe_body, f3 = redact.redact_text(raw_body)
    redacted_total = sum(int(x["count"]) for x in f1 + f2 + f3)

    explicit_sid = getattr(args, "session_id", None)
    canonical_sid = explicit_sid or f"{source_slug}-{host_slug}-{today}-{slug}"
    legacy_tail = re.sub(r"[^a-zA-Z0-9]", "", canonical_sid)[-8:] if explicit_sid else ""
    short_hash = legacy_tail if (explicit_sid and len(legacy_tail) == 8) else hashlib.sha256(canonical_sid.encode("utf-8")).hexdigest()[:8]
    content_hash = hashlib.sha256(
        f"{safe_title}\n{safe_summary}\n{safe_body}".encode("utf-8")
    ).hexdigest()

    # If an explicit session_id already exists on disk (e.g. multi-day conversation started earlier), update it in-place!
    src_ep_root = repo_root / "03-episodes" / source_slug
    out_path: Optional[Path] = None
    if explicit_sid and src_ep_root.exists():
        for cand_p in sorted(src_ep_root.rglob(f"*_{short_hash}.md")):
            try:
                c_meta, _ = parse_frontmatter(cand_p.read_text(encoding="utf-8", errors="replace")[:1200])
                if str(c_meta.get("session_id") or "") == canonical_sid:
                    out_path = cand_p
                    break
            except OSError:
                pass

    if out_path is None:
        out_dir = src_ep_root / year_s / month_s
        out_dir.mkdir(parents=True, exist_ok=True)
        cand_out = out_dir / f"{today}_{slug}_{short_hash}.md"
        if cand_out.exists():
            try:
                ex_m, _ = parse_frontmatter(cand_out.read_text(encoding="utf-8", errors="replace")[:1200])
                if ex_m.get("session_id") and str(ex_m.get("session_id")) != canonical_sid:
                    short_hash = hashlib.sha256(canonical_sid.encode("utf-8")).hexdigest()[:8]
                    cand_out = out_dir / f"{today}_{slug}_{short_hash}.md"
            except OSError:
                pass
        out_path = cand_out

    rel_path = out_path.relative_to(repo_root).as_posix()

    created_at_iso = str(getattr(args, "created_at", None) or iso_now)
    is_existing = out_path.exists()
    ep_date = created_at_iso[:10] if len(created_at_iso) >= 10 else today
    ep_id = f"ep-{source_slug}-{ep_date}-{short_hash}"
    if is_existing:
        try:
            existing_meta, _ = parse_frontmatter(out_path.read_text(encoding="utf-8", errors="replace"))
            if existing_meta.get("created_at"):
                created_at_iso = str(existing_meta["created_at"])
                ep_date = created_at_iso[:10] if len(created_at_iso) >= 10 else today
                ep_id = f"ep-{source_slug}-{ep_date}-{short_hash}"
            if existing_meta.get("content_hash") == content_hash:
                setattr(args, "_wrote_episode", False)
                setattr(args, "_episode_path", str(out_path))
                setattr(args, "_episode_id", ep_id)
                print(
                    f"[kkmemo log-session] Session unchanged (stateless hash match), skipped duplicate write: {rel_path}"
                )
                return 0
        except OSError:
            pass

    branched_from = getattr(args, "branched_from", None)
    branched_from_session = getattr(args, "branched_from_session", None)
    shared_prefix_turns = getattr(args, "shared_prefix_turns", None)
    branch_fm_lines: List[str] = []
    if branched_from:
        branch_fm_lines.append(f"branched_from: {_yaml_dq(str(branched_from))}")
        if branched_from_session:
            branch_fm_lines.append(f"branched_from_session: {_yaml_dq(str(branched_from_session))}")
        if shared_prefix_turns is not None:
            branch_fm_lines.append(f"shared_prefix_turns: {int(shared_prefix_turns)}")

    yaml_summary = safe_summary.replace("\n", " ").strip()[:160]
    ep_meta_lines = [
        f"- **Source Agent**: `{source_slug}` | **Host**: `{host_slug}`",
        f"- **Session ID**: `{canonical_sid}`",
        f"- **Archived At**: `{iso_now}`",
        f"- **Summary**: {safe_summary}",
        "",
        "## Session Transcript & Key Notes",
    ]

    md = "\n".join(
        [
            "---",
            f"id: {_yaml_dq(ep_id)}",
            f"session_id: {_yaml_dq(canonical_sid)}",
            "layer: EPISODE",
            f"source: {_yaml_dq(source_slug)}",
            f"host: {_yaml_dq(host_slug)}",
            f"title: {_yaml_dq(safe_title)}",
            f'recorded_at: "{iso_now}"',
            f"created_at: {_yaml_dq(created_at_iso)}",
            f'updated_at: "{iso_now}"',
            f'content_hash: "{content_hash}"',
            "status: archived",
            *branch_fm_lines,
            f"redacted_secrets: {redacted_total}",
            f"summary: {_yaml_dq(yaml_summary)}",
            "---",
            "",
            f"# {safe_title}",
            "",
            *ep_meta_lines,
            "",
            safe_body if safe_body.strip() else safe_summary,
            "",
        ]
    )
    out_path.write_text(md, encoding="utf-8")
    setattr(args, "_wrote_episode", True)
    setattr(args, "_episode_path", str(out_path))
    setattr(args, "_episode_id", ep_id)

    if not getattr(args, "skip_recompile", False):
        idx_data = build_catalog_and_stats(repo_root)
        compile_hot_context(repo_root, idx_data, now_override=now)
    action_label = "Updated existing" if is_existing else "Archived new"
    print(f"[kkmemo log-session] {action_label} EPISODE session: {rel_path}")
    return 0


# ---------------------------------------------------------------------------
# Undo (`./kkmemo undo`) & Incremental Session Harvester (`./kkmemo harvest`)
# ---------------------------------------------------------------------------

def cmd_undo(args: argparse.Namespace, repo_root: Path) -> int:
    """Safely revert `HEAD` commit (`git revert --no-edit HEAD`), recompile L0/lenses & optionally push."""
    ver_head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if ver_head.returncode != 0:
        print("[kkmemo undo] Error: repository has no commits to undo.", file=sys.stderr)
        return 1
    ver_parent = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD~1"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if ver_parent.returncode != 0:
        print("[kkmemo undo] Error: cannot revert initial root commit (no HEAD~1).", file=sys.stderr)
        return 1

    dirty_lines = [
        ln for ln in subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.splitlines()
        if ln.strip() and not ln.strip().endswith(("CONTEXT.md", "99-system/catalog.jsonl")) and "00-lenses/" not in ln
    ]
    if dirty_lines:
        print(
            "[kkmemo undo] Error: working tree has uncommitted memory changes; run `./kkmemo sync` first or discard edits.",
            file=sys.stderr,
        )
        return 1
    _clean_derived_working_tree(repo_root)

    head_subj = subprocess.run(
        ["git", "log", "-1", "--pretty=%h %s"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    ).stdout.strip()

    git_env = _get_git_env(repo_root)
    u_name = subprocess.run(
        ["git", "config", "user.name"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()
    if not u_name:
        subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=repo_root, check=False)
        subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=repo_root, check=False)

    rev = subprocess.run(
        ["git", "revert", "--no-edit", "HEAD"],
        cwd=repo_root,
        env=git_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if rev.returncode != 0:
        subprocess.run(["git", "revert", "--abort"], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)
        print(f"[kkmemo undo] Error: git revert failed: {rev.stderr.strip()}", file=sys.stderr)
        return 1

    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data)
    _git_add_safe(repo_root, ["CONTEXT.md", "00-lenses", "99-system/catalog.jsonl"])
    if subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root, check=False).returncode != 0:
        subprocess.run(["git", "commit", "--amend", "--no-edit"], cwd=repo_root, env=git_env, check=True)

    print(f"[kkmemo undo] Reverted commit ({head_subj}) and recompiled CONTEXT.md & 00-lenses/.")
    if getattr(args, "push", False):
        return cmd_sync(argparse.Namespace(message=None, push=True, no_harvest=True, home_dir=None), repo_root)
    return 0


def _extract_session_turns_from_jsonl(fpath: Path) -> List[Tuple[str, str]]:
    """Extract clean `(role, text)` turns (`user`/`assistant`) from Codex/DSH `.jsonl` session logs."""
    turns: List[Tuple[str, str]] = []
    boilerplate_prefixes = (
        "<environment_context>",
        "<permissions instructions>",
        "<instructions>",
        "# agents.md instructions",
        "<user_instructions>",
    )

    def _clean_content(val: Any) -> str:
        if isinstance(val, str):
            return val.strip()
        if isinstance(val, list):
            parts: List[str] = []
            for item in val:
                if isinstance(item, dict):
                    itype = str(item.get("type") or "").lower()
                    if itype in ("input_text", "output_text", "text", ""):
                        txt = str(item.get("text") or item.get("content") or "").strip()
                        if txt:
                            parts.append(txt)
                elif isinstance(item, str) and item.strip():
                    parts.append(item.strip())
            return "\n".join(parts).strip()
        return ""

    try:
        raw_lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []

    for ln in raw_lines:
        ln_s = ln.strip()
        if not ln_s:
            continue
        try:
            obj = json.loads(ln_s)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue

        role = ""
        text = ""
        top_type = str(obj.get("type") or "").lower()
        payload = obj.get("payload")

        if top_type == "response_item" and isinstance(payload, dict):
            if str(payload.get("type") or "").lower() == "message":
                raw_role = str(payload.get("role") or "").lower()
                if raw_role == "developer":
                    dev_txt = _clean_content(payload.get("content")).lower()
                    if "you are judging one planned coding-agent action" in dev_txt:
                        return []
                role = raw_role
                text = _clean_content(payload.get("content"))
        elif top_type == "event_msg" and isinstance(payload, dict):
            ta = payload.get("turn_attribution")
            if isinstance(ta, dict) and str(ta.get("turn_trigger") or "").lower() in ("guardian_review", "safety_review"):
                return []
            ev_t = str(payload.get("type") or "").lower()
            if ev_t == "user_message":
                role = "user"
                text = str(payload.get("message") or "").strip()
            elif ev_t in ("agent_message", "assistant_message"):
                role = "assistant"
                text = str(payload.get("message") or "").strip()
        elif obj.get("role") in ("user", "assistant"):
            role = str(obj.get("role")).lower()
            text = _clean_content(obj.get("content"))

        if role not in ("user", "assistant") or not text:
            continue
        if text.lstrip().lower().startswith(boilerplate_prefixes):
            continue
        if role == "user":
            text = _strip_injected_prompt_wrappers(text, role="user")
            if not text or text.lstrip().lower().startswith(boilerplate_prefixes):
                continue
            tl = text.lstrip().lower()
            if tl.startswith((
                "the following is the codex agent history whose request action",
                "the following is the codex agent history added since your last",
            )):
                return []
        if turns and turns[-1] == (role, text):
            continue
        turns.append((role, text))
    return turns


def _extract_chatgpt_active_turns(conv: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Walk OpenAI ChatGPT export DAG (`current_node -> parent -> root`) without prose truncation."""
    mapping = conv.get("mapping") or {}
    if not isinstance(mapping, dict) or not mapping:
        return []
    pua_re = re.compile(r"[\ue000-\uf8ff]+")
    chain: List[Dict[str, Any]] = []
    cur = conv.get("current_node")
    seen = set()
    if cur and cur in mapping:
        while cur and cur in mapping and cur not in seen:
            seen.add(cur)
            node = mapping[cur]
            chain.append(node)
            cur = node.get("parent")
        chain.reverse()
    else:
        chain = sorted(mapping.values(), key=lambda n: ((n.get("message") or {}).get("create_time") or 0))

    turns: List[Tuple[str, str]] = []
    skip_types = {"thoughts", "reasoning_recap", "code", "execution_output", "system_error", "user_editable_context"}
    for node in chain:
        msg = node.get("message")
        if not isinstance(msg, dict):
            continue
        role = (msg.get("author") or {}).get("role", "")
        if role not in ("user", "assistant"):
            continue
        if (msg.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
            continue
        if role == "assistant" and msg.get("recipient", "all") not in ("all", None, ""):
            continue
        content = msg.get("content") or {}
        if not isinstance(content, dict) or content.get("content_type") in skip_types:
            continue
        parts = content.get("parts")
        txt = ""
        if isinstance(parts, list):
            chunks = []
            for p in parts:
                if isinstance(p, str) and p.strip():
                    chunks.append(pua_re.sub("", p).strip())
                elif isinstance(p, dict):
                    t = p.get("text") or p.get("transcript") or ""
                    if isinstance(t, str) and t.strip():
                        chunks.append(pua_re.sub("", t).strip())
            txt = "\n\n".join(chunks).strip()
        elif isinstance(content.get("text"), str):
            txt = pua_re.sub("", content["text"]).strip()
        if txt:
            turns.append((role, txt))
    return turns


def _extract_claude_code_turns(fpath: Path) -> Tuple[str, str, List[Tuple[str, str]]]:
    """Extract lossless user/assistant turns from `~/.claude/projects/*/*.jsonl`."""
    sys_rem_re = re.compile(r"<system-reminder>[\s\S]*?</system-reminder>", re.S)
    turns: List[Tuple[str, str]] = []
    custom_title = ""
    first_ts = ""
    try:
        for raw_ln in fpath.read_text(encoding="utf-8", errors="replace").splitlines():
            raw_ln = raw_ln.strip()
            if not raw_ln:
                continue
            try:
                obj = json.loads(raw_ln)
            except Exception:
                continue
            if not first_ts and obj.get("timestamp"):
                first_ts = str(obj["timestamp"])
            if obj.get("type") == "custom-title" and obj.get("customTitle"):
                custom_title = str(obj["customTitle"]).strip()
                continue
            otype = obj.get("type")
            if otype not in ("user", "assistant"):
                continue
            content = (obj.get("message") or {}).get("content")
            txt = ""
            if isinstance(content, str):
                txt = sys_rem_re.sub("", content).strip()
            elif isinstance(content, list):
                chunks = [
                    sys_rem_re.sub("", str(b.get("text") or "")).strip()
                    for b in content
                    if isinstance(b, dict) and b.get("type") == "text"
                ]
                txt = "\n\n".join(c for c in chunks if c).strip()
            if txt:
                turns.append((otype, txt))
    except OSError:
        pass
    return custom_title, first_ts, turns


def _strip_injected_prompt_wrappers(raw_text: str, role: str = "user") -> str:
    """Strip IDE/harness wrapper blocks (<t3_code_instructions>, <runtime_info>, OpenBot/Codex headers, etc.) while keeping user prose."""
    if not raw_text:
        return ""
    s = raw_text
    # Remove injected `# AGENTS.md instructions\n<INSTRUCTIONS>...</INSTRUCTIONS>` preamble blocks first
    s = re.sub(
        r"(?is)#\s*AGENTS\.md\s+instructions[^\n]*\n+\s*<INSTRUCTIONS>[\s\S]*?</INSTRUCTIONS>\s*",
        "",
        s,
    )
    for tag in (
        "t3_code_instructions",
        "runtime_info",
        "recommended_plugins",
        "context_summary",
        "additional_metadata",
        "user_settings_change",
        "environment_context",
        "system-reminder",
        "openbot_saved_memories",
        "openbot_saved_logins",
        "openbot_steer",
        "agent_memories",
        "appshot",
        "files_mentioned_by_the_user",
        "applications_mentioned_by_the_user",
        "instructions",
        "user_instructions",
        "permissions instructions",
    ):
        esc_tag = re.escape(tag)
        s = re.sub(rf"(?is)<{esc_tag}(?:\s[^>]*)?>[\s\S]*?</{esc_tag}>", "", s)
    s = re.sub(r"(?is)<external_codex_apps[^>]*>[\s\S]*?</external_codex_apps[^>]*>", "", s)
    m_req = re.search(r"(?is)<user_request>\s*([\s\S]*?)\s*</user_request>", s)
    if m_req:
        return m_req.group(1).strip()

    s = s.strip()
    if role == "user" and s:
        # Handle OpenBot synthetic setup / continuation wrappers without discarding real user messages
        if s.startswith("OpenBot sent this setup message when the user created you."):
            cur_matches = list(re.finditer(r"(?im)^---\s*current message\s*---\s*$", s))
            if cur_matches:
                s = s[cur_matches[-1].end():].strip()
            else:
                return ""
        if s.startswith("Continue this OpenBot conversation."):
            cur_matches = list(re.finditer(r"(?im)^---\s*current message\s*---\s*$", s))
            if cur_matches:
                s = s[cur_matches[-1].end():].strip()
            else:
                s = re.sub(
                    r"(?im)^(?:Continue this OpenBot conversation\.|Previous conversation excerpts\.[^\n]*|Omitted details remain available:[^\n]*)\s*\n?",
                    "",
                    s,
                ).strip()
        # Strip leading OpenBot member/owner attribution line(s)
        s = re.sub(
            r"(?im)^(?:This message is from (?:the owner of this server,\s*)?member [0-9a-fA-F-]+\.\s*(?:\n|$))+",
            "",
            s,
        ).strip()
        # Extract user request from Codex Desktop `# Files/Applications mentioned by the user:` attachment wrappers
        if re.match(r"(?i)^#\s*(?:Files|Applications)\s+mentioned\s+by\s+the\s+user:", s):
            req_matches = list(re.finditer(r"(?im)^##\s*My\s+request:\s*$", s))
            if req_matches:
                s = s[req_matches[-1].end():].strip()
    return s.strip()


def _harvest_t3_sqlite_threads(
    db_path: Path,
    cutoff_epoch: float,
    watermarks: Dict[str, Any],
    dry_run: bool,
    owner_tz: dt.tzinfo,
    repo_root: Path,
) -> Tuple[int, int, set]:
    """Harvest clean user/assistant threads across ALL T3 Code providers from statev2.sqlite (excluding subagents)."""
    import urllib.parse

    harvested = 0
    skipped = 0
    seen_provider_sids: set = set()
    db_uri = f"{db_path.resolve().as_uri()}?mode=ro"
    try:
        conn = sqlite3.connect(db_uri, uri=True, timeout=1.0)
    except sqlite3.Error:
        return 0, 0, seen_provider_sids

    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "orchestration_v2_projection_threads" not in tables or "orchestration_v2_projection_messages" not in tables:
            return 0, 0, seen_provider_sids

        rows = conn.execute(
            "SELECT thread_id, title, active_provider_thread_id, created_at, updated_at, payload_json "
            "FROM orchestration_v2_projection_threads WHERE deleted_at IS NULL ORDER BY updated_at ASC"
        ).fetchall()

        for tid, raw_title, prov_tid, created_s, updated_s, t_payload_s in rows:
            if prov_tid:
                seen_provider_sids.add(str(prov_tid).strip())
            try:
                t_payload = json.loads(t_payload_s or "{}")
            except Exception:
                t_payload = {}
            lineage = t_payload.get("lineage") if isinstance(t_payload, dict) else {}
            if isinstance(lineage, dict) and lineage.get("relationshipToParent") == "subagent":
                skipped += 1
                continue

            upd_dt = _parse_dt_safe(str(updated_s or ""))
            if upd_dt is not None and upd_dt.timestamp() < cutoff_epoch:
                continue

            wm_key = f"t3-sqlite:{db_path.resolve()}#{tid}"
            prev_wm = watermarks.get(wm_key)
            if isinstance(prev_wm, dict) and str(prev_wm.get("updated_at") or "") == str(updated_s or ""):
                skipped += 1
                continue

            m_rows = conn.execute(
                "SELECT role, payload_json FROM orchestration_v2_projection_messages "
                "WHERE thread_id = ? AND streaming = 0 ORDER BY created_at ASC, rowid ASC",
                (tid,),
            ).fetchall()

            turns: List[Tuple[str, str]] = []
            for role, m_payload_s in m_rows:
                if role not in ("user", "assistant"):
                    continue
                try:
                    mp = json.loads(m_payload_s or "{}")
                except Exception:
                    mp = {}
                if not isinstance(mp, dict):
                    continue
                if role == "user":
                    if str(mp.get("createdBy") or "user") != "user" or mp.get("delegatedCompletion") is not None:
                        continue
                txt = _strip_injected_prompt_wrappers(str(mp.get("text") or ""))
                if txt and txt != "[User attached one or more files without additional text. Respond using the conversation context and the attached files.]":
                    turns.append((role, txt))

            user_turns = [t for r, t in turns if r == "user"]
            asst_turns = [t for r, t in turns if r == "assistant"]
            if not user_turns or not asst_turns:
                if not dry_run:
                    watermarks[wm_key] = {"updated_at": str(updated_s or "")}
                skipped += 1
                continue

            clean_title = re.sub(r"\s+", " ", str(raw_title or "")).strip()
            if not clean_title or clean_title.lower() in ("new thread", "new chat", "untitled"):
                clean_title = re.sub(r"\s+", " ", (user_turns[0].splitlines() or [str(tid)])[0]).strip()[:64]
            last_a = re.sub(r"\s+", " ", asst_turns[-1]).strip()[:140]
            body_txt = "\n\n".join(
                f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns
            )
            start_dt = _parse_dt_safe(str(created_s or "")) or upd_dt or dt.datetime.now(owner_tz)
            sid_stem = str(prov_tid).strip() if prov_tid else str(tid).strip()

            if dry_run:
                print(f"[kkmemo harvest] [DRY-RUN] Would archive t3-code thread: {clean_title} ({sid_stem})")
                harvested += 1
                continue

            log_ns = argparse.Namespace(
                source="t3-code",
                title=clean_title,
                session_id=f"t3-code-{sid_stem}",
                summary=last_a,
                content=body_txt,
                file=None,
                now=start_dt.isoformat(),
                created_at=start_dt.isoformat(),
                skip_recompile=True,
            )
            cmd_log_session(log_ns, repo_root)
            watermarks[wm_key] = {"updated_at": str(updated_s or "")}
            if getattr(log_ns, "_wrote_episode", True):
                harvested += 1
            else:
                skipped += 1
    except sqlite3.Error:
        pass
    finally:
        conn.close()

    return harvested, skipped, seen_provider_sids


def _harvest_opencode_sqlite_sessions(
    db_path: Path,
    cutoff_epoch: float,
    watermarks: Dict[str, Any],
    dry_run: bool,
    owner_tz: dt.tzinfo,
    repo_root: Path,
) -> Tuple[int, int]:
    """Losslessly harvest main OpenCode desktop/CLI sessions from `~/.local/share/opencode/opencode.db` (skipping subagents)."""
    harvested = 0
    skipped = 0
    if not db_path.is_file() or db_path.is_symlink():
        return 0, 0
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=3.0)
    except sqlite3.Error:
        return 0, 0

    def _to_sec(raw_ts: Any) -> Optional[float]:
        if raw_ts is None:
            return None
        try:
            v = float(raw_ts)
            if v <= 0:
                return None
            return v / 1000.0 if v > 1e11 else v
        except (TypeError, ValueError):
            return None

    try:
        tables = {
            r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "session_v2" not in tables or "session_message" not in tables:
            return 0, 0

        rows = conn.execute(
            "SELECT id, title, parent_id, time_created, time_updated "
            "FROM session_v2 ORDER BY COALESCE(time_updated, time_created) ASC"
        ).fetchall()

        for sid, raw_title, parent_id, created_raw, updated_raw in rows:
            if str(parent_id or "").strip():
                skipped += 1
                continue
            upd_sec = _to_sec(updated_raw) or _to_sec(created_raw)
            if upd_sec is not None and upd_sec < cutoff_epoch:
                continue

            wm_key = f"opencode-sqlite:{db_path.resolve()}#{sid}"
            wm_sig = str(updated_raw or created_raw or "")
            prev_wm = watermarks.get(wm_key)
            if isinstance(prev_wm, dict) and str(prev_wm.get("updated_at") or "") == wm_sig:
                skipped += 1
                continue

            m_rows = conn.execute(
                "SELECT type, data FROM session_message "
                "WHERE session_id = ? AND type IN ('user', 'assistant') "
                "ORDER BY seq ASC, time_created ASC, rowid ASC",
                (sid,),
            ).fetchall()

            turns: List[Tuple[str, str]] = []
            for mtype, data_s in m_rows:
                try:
                    payload = json.loads(data_s or "{}")
                except Exception:
                    continue
                if not isinstance(payload, dict):
                    continue
                if mtype == "user":
                    meta = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
                    raw_u = str(payload.get("text") or meta.get("displayText") or "")
                    txt = _strip_injected_prompt_wrappers(raw_u)
                    if txt:
                        turns.append(("user", txt))
                elif mtype == "assistant":
                    blocks = payload.get("content")
                    parts: List[str] = []
                    if isinstance(blocks, list):
                        for blk in blocks:
                            if isinstance(blk, dict) and blk.get("type") == "text":
                                bt = str(blk.get("text") or "").strip()
                                if bt:
                                    parts.append(bt)
                    elif isinstance(payload.get("text"), str) and payload["text"].strip():
                        parts.append(payload["text"].strip())
                    joined = "\n\n".join(parts).strip()
                    if joined:
                        turns.append(("assistant", joined))

            user_turns = [t for r, t in turns if r == "user"]
            asst_turns = [t for r, t in turns if r == "assistant"]
            if not user_turns or not asst_turns:
                if not dry_run:
                    watermarks[wm_key] = {"updated_at": wm_sig}
                skipped += 1
                continue

            clean_title = re.sub(r"\s+", " ", str(raw_title or "")).strip()
            if not clean_title or clean_title.lower() in ("new session", "new chat", "untitled"):
                clean_title = re.sub(r"\s+", " ", (user_turns[0].splitlines() or [str(sid)])[0]).strip()[:64]
            last_a = re.sub(r"\s+", " ", asst_turns[-1]).strip()[:140]
            body_txt = "\n\n".join(
                f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns
            )
            c_sec = _to_sec(created_raw) or upd_sec
            try:
                start_dt = (
                    dt.datetime.fromtimestamp(c_sec, tz=owner_tz)
                    if c_sec is not None
                    else dt.datetime.now(owner_tz)
                )
            except (TypeError, ValueError, OSError):
                start_dt = dt.datetime.now(owner_tz)

            if dry_run:
                print(f"[kkmemo harvest] [DRY-RUN] Would archive opencode session: {clean_title} ({sid})")
                harvested += 1
                continue

            log_ns = argparse.Namespace(
                source="opencode",
                title=clean_title,
                session_id=f"opencode-{sid}",
                summary=last_a,
                content=body_txt,
                file=None,
                now=start_dt.isoformat(),
                created_at=start_dt.isoformat(),
                skip_recompile=True,
            )
            cmd_log_session(log_ns, repo_root)
            watermarks[wm_key] = {"updated_at": wm_sig}
            if getattr(log_ns, "_wrote_episode", True):
                harvested += 1
            else:
                skipped += 1
    except sqlite3.Error:
        pass
    finally:
        conn.close()

    return harvested, skipped


def _extract_antigravity_turns(fpath: Path) -> Tuple[str, List[Tuple[str, str]]]:
    """Extract lossless USER_EXPLICIT + PLANNER_RESPONSE prose from Antigravity / T3 ACP transcript.jsonl."""
    turns: List[Tuple[str, str]] = []
    first_ts = ""
    try:
        for raw_ln in fpath.read_text(encoding="utf-8", errors="replace").splitlines():
            raw_ln = raw_ln.strip()
            if not raw_ln:
                continue
            try:
                obj = json.loads(raw_ln)
            except Exception:
                continue
            if not first_ts and (obj.get("created_at") or obj.get("timestamp")):
                first_ts = str(obj.get("created_at") or obj.get("timestamp"))
            stype = obj.get("type")
            content = obj.get("content") or ""
            if stype == "USER_INPUT" and obj.get("source") == "USER_EXPLICIT":
                txt = _strip_injected_prompt_wrappers(str(content))
                if txt:
                    turns.append(("user", txt))
            elif stype == "PLANNER_RESPONSE" and isinstance(content, str) and content.strip():
                turns.append(("assistant", content.strip()))
    except OSError:
        pass
    return first_ts, turns


MIN_BRANCH_SHARED_TURNS = 4
MIN_BRANCH_SHARED_CHARS = 1200


def _turn_norm_text(text: str) -> str:
    return text.replace("\r\n", "\n").strip()


def _turn_bucket_key(role: str, text: str) -> str:
    return f"{role.lower()}:{_turn_norm_text(text)[:160]}"


def _split_episode_transcript_turns(md_text: str) -> List[Tuple[str, str]]:
    """Parse `(role, text)` turns under `## Session Transcript & Key Notes` of an archived episode."""
    marker = "## Session Transcript & Key Notes"
    idx = md_text.find(marker)
    if idx < 0:
        return []
    body = md_text[idx + len(marker):].lstrip("\r\n")
    # Skip any leading Branched Session pointer blockquote lines
    lines = body.splitlines()
    start_i = 0
    while start_i < len(lines):
        ln_s = lines[start_i].strip()
        if not ln_s or ln_s.startswith("> 🌿 **Branched Session**:"):
            start_i += 1
        else:
            break
    body = "\n".join(lines[start_i:])
    parts = re.split(r"(?m)^### (User|Assistant)\n", body)
    turns: List[Tuple[str, str]] = []
    for i in range(1, len(parts) - 1, 2):
        role = parts[i].strip().lower()
        txt = _turn_norm_text(parts[i + 1])
        if txt:
            turns.append((role, txt))
    return turns


def _build_episode_root_index(
    repo_root: Path, source_slug: str
) -> Tuple[Dict[str, List[Dict[str, Any]]], Set[str]]:
    """Lazily index non-branched root episodes for `source_slug` using only the first 3000 bytes per file."""
    root_index: Dict[str, List[Dict[str, Any]]] = {}
    locked_roots: Set[str] = set()
    src_ep_root = repo_root / "03-episodes" / source_slug
    if not src_ep_root.exists():
        return root_index, locked_roots
    for ep_p in sorted(src_ep_root.rglob("*.md")):
        try:
            with ep_p.open("r", encoding="utf-8", errors="replace") as fh:
                head = fh.read(3000)
        except OSError:
            continue
        meta, _ = parse_frontmatter(head)
        b_from = str(meta.get("branched_from") or "").strip()
        b_from_sid = str(meta.get("branched_from_session") or "").strip()
        if b_from or b_from_sid:
            if b_from:
                locked_roots.add(b_from)
            if b_from_sid:
                locked_roots.add(b_from_sid)
            continue
        sid = str(meta.get("session_id") or "").strip()
        ep_id = str(meta.get("id") or "").strip()
        if not sid:
            continue
        first_turns = _split_episode_transcript_turns(head)
        if not first_turns:
            continue
        bkey = _turn_bucket_key(first_turns[0][0], first_turns[0][1])
        root_index.setdefault(bkey, []).append(
            {
                "path": ep_p,
                "rel_path": ep_p.relative_to(repo_root).as_posix(),
                "id": ep_id,
                "session_id": sid,
                "created_at": str(meta.get("created_at") or ""),
                "turns": None,
            }
        )
    return root_index, locked_roots


def _deduplicate_branched_turns(
    canonical_sid: str,
    turns: List[Tuple[str, str]],
    root_index: Dict[str, List[Dict[str, Any]]],
    locked_roots: Set[str],
) -> Tuple[Optional[Dict[str, Any]], List[Tuple[str, str]]]:
    """Match a session's redacted turn prefix against non-branched root episodes; returns `(branch_info, remaining_turns)`."""
    if len(turns) < MIN_BRANCH_SHARED_TURNS or canonical_sid in locked_roots:
        return None, turns
    safe_t0 = _turn_norm_text(redact.redact_text(turns[0][1])[0])
    bkey = _turn_bucket_key(turns[0][0], safe_t0)
    candidates = [e for e in (root_index.get(bkey) or []) if e["session_id"] != canonical_sid]
    if not candidates:
        return None, turns

    safe_child = [(r, _turn_norm_text(redact.redact_text(t)[0])) for r, t in turns]
    best_entry: Optional[Dict[str, Any]] = None
    best_rank: Optional[Tuple[int, int, str, str]] = None
    best_shared = 0

    for entry in candidates:
        if entry["turns"] is None:
            try:
                raw_txt = entry["path"].read_text(encoding="utf-8", errors="replace")
            except OSError:
                entry["turns"] = []
                continue
            entry["turns"] = _split_episode_transcript_turns(raw_txt)
        cand_turns: List[Tuple[str, str]] = entry["turns"]
        max_n = min(len(safe_child), len(cand_turns))
        shared = 0
        while shared < max_n and safe_child[shared] == cand_turns[shared]:
            shared += 1
        if shared < MIN_BRANCH_SHARED_TURNS:
            continue
        shared_chars = sum(len(safe_child[i][1]) for i in range(shared))
        if shared_chars < MIN_BRANCH_SHARED_CHARS:
            continue
        rank = (-shared, -shared_chars, entry["created_at"] or "9999", entry["session_id"])
        if best_rank is None or rank < best_rank:
            best_rank = rank
            best_entry = entry
            best_shared = shared

    if best_entry is None:
        return None, turns

    locked_roots.add(best_entry["session_id"])
    if best_entry["id"]:
        locked_roots.add(best_entry["id"])
    return (
        {
            "id": best_entry["id"] or best_entry["session_id"],
            "session_id": best_entry["session_id"],
            "rel_path": best_entry["rel_path"],
            "shared_turns": best_shared,
        },
        turns[best_shared:],
    )


def _file_harvest_sort_key(fpath: Path) -> Tuple[float, int, str]:
    """Sort session files so original parent sessions (earliest birth/creation time, larger size) harvest before branches."""
    try:
        st = fpath.stat()
        bt = getattr(st, "st_birthtime", None)
        if bt is None or bt <= 0:
            bt = min(st.st_ctime, st.st_mtime)
        return (float(bt), -int(st.st_size), str(fpath))
    except OSError:
        return (float("inf"), 0, str(fpath))


def cmd_harvest(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Lossless watermark & export harvester (`03-episodes/`):
    - Local session logs: `--codex`, `--dsh`, `--claude`, `--antigravity`, `--t3` (or `--all-local`)
    - Official OpenAI export archive: `--chatgpt <path/to/export.zip_or_conversations.json>`
    Preserves full user+assistant dialogue without arbitrary character truncation while scrubbing secrets.
    """
    import time
    import zipfile

    raw_since = getattr(args, "since_days", 14)
    since_days_val = 14 if raw_since is None else int(raw_since)
    all_time = bool(getattr(args, "all_time", False)) or (since_days_val <= 0)
    dry_run = bool(getattr(args, "dry_run", False))
    quiet = bool(getattr(args, "quiet", False))
    skip_final_compile = bool(getattr(args, "skip_recompile", False))
    cutoff_epoch = 0.0 if all_time else (time.time() - (since_days_val * 86400.0))

    chatgpt_src = getattr(args, "chatgpt", None)
    raw_sources = getattr(args, "sources", None)
    if raw_sources is not None:
        s_mode, parsed_srcs, s_err = _parse_client_spec(raw_sources, allow_same=False, harvest_only=True)
        if s_err or s_mode is None:
            print(s_err or "[kkmemo harvest] Error: invalid --sources value.", file=sys.stderr)
            return 1
        src_set = set(parsed_srcs)
        use_codex = bool(getattr(args, "codex", False)) or ("codex" in src_set)
        use_dsh = bool(getattr(args, "dsh", False)) or ("dsh" in src_set)
        use_claude = bool(getattr(args, "claude", False)) or ("claude" in src_set)
        use_opencode = bool(getattr(args, "opencode", False)) or ("opencode" in src_set)
        use_antigravity = bool(getattr(args, "antigravity", False)) or ("antigravity" in src_set)
        use_t3 = bool(getattr(args, "t3", False)) or ("t3" in src_set)
        if not any([chatgpt_src, use_codex, use_dsh, use_claude, use_opencode, use_antigravity, use_t3]):
            setattr(args, "_harvested_count", 0)
            if not quiet:
                print("[kkmemo harvest] Completed: 0 session(s) archived, 0 unchanged/trivial skipped.")
            return 0
    else:
        all_local = bool(getattr(args, "all_local", False))
        use_codex = bool(getattr(args, "codex", False)) or all_local
        use_dsh = bool(getattr(args, "dsh", False)) or all_local
        use_claude = bool(getattr(args, "claude", False)) or all_local
        use_opencode = bool(getattr(args, "opencode", False)) or all_local
        use_antigravity = bool(getattr(args, "antigravity", False)) or all_local
        use_t3 = bool(getattr(args, "t3", False)) or all_local
        if not any([chatgpt_src, use_codex, use_dsh, use_claude, use_opencode, use_antigravity, use_t3]):
            use_codex = True
            use_dsh = True
            use_claude = True
            use_opencode = True
            use_antigravity = True
            use_t3 = True

    home_dir = Path(getattr(args, "home_dir", None) or Path.home()).expanduser()
    sources_to_scan: List[Tuple[str, Path]] = []
    if use_codex:
        explicit_c_dir = getattr(args, "codex_dir", None)
        if explicit_c_dir:
            sources_to_scan.append(("codex", Path(explicit_c_dir).expanduser()))
        else:
            sources_to_scan.append(("codex", (home_dir / ".codex" / "sessions").expanduser()))
            ob_codex_dir = (home_dir / ".local" / "share" / "openbot-codex" / "home" / "sessions").expanduser()
            if ob_codex_dir.is_dir():
                sources_to_scan.append(("codex", ob_codex_dir))
    if use_dsh:
        d_dir = Path(getattr(args, "dsh_dir", None) or (home_dir / ".dsh" / "sessions")).expanduser()
        sources_to_scan.append(("dsh", d_dir))
    if use_claude:
        cc_dir = Path(getattr(args, "claude_dir", None) or (home_dir / ".claude" / "projects")).expanduser()
        sources_to_scan.append(("claude-code", cc_dir))
    if use_opencode:
        oc_dir = Path(getattr(args, "opencode_dir", None) or (home_dir / ".local" / "share" / "opencode")).expanduser()
        sources_to_scan.append(("opencode", oc_dir))
    if use_antigravity:
        ag_dir = Path(getattr(args, "antigravity_dir", None) or (home_dir / ".gemini" / "antigravity" / "brain")).expanduser()
        sources_to_scan.append(("antigravity", ag_dir))
    if use_t3:
        t3_dir = Path(getattr(args, "t3_dir", None) or (home_dir / ".t3" / "userdata" / "providers")).expanduser()
        sources_to_scan.append(("t3-code", t3_dir))

    state_file = repo_root / "99-system" / ".harvest_state.json"
    state_data: Dict[str, Any] = {"watermarks": {}}
    if state_file.exists():
        try:
            state_data = json.loads(state_file.read_text(encoding="utf-8"))
            if not isinstance(state_data.get("watermarks"), dict):
                state_data["watermarks"] = {}
        except Exception:
            state_data = {"watermarks": {}}
    watermarks: Dict[str, Any] = state_data["watermarks"]

    harvested = 0
    skipped = 0
    owner_tz = _resolve_owner_tz(repo_root)

    # 1. Optional ChatGPT official export (.zip with conversations-*.json or standalone .json)
    if chatgpt_src:
        cg_path = Path(chatgpt_src).expanduser().resolve()
        if not cg_path.exists():
            print(f"[kkmemo harvest] Error: ChatGPT export path not found: {cg_path}", file=sys.stderr)
            return 1
        existing_sids: set = set()
        cg_ep_dir = repo_root / "03-episodes" / "chatgpt"
        if cg_ep_dir.exists():
            for ep_f in cg_ep_dir.rglob("*.md"):
                try:
                    m_s = re.search(r'^session_id:\s*"([^"]+)"', ep_f.read_text(encoding="utf-8", errors="ignore")[:800], re.M)
                    if m_s:
                        existing_sids.add(m_s.group(1))
                except OSError:
                    pass
        convs: List[Dict[str, Any]] = []
        try:
            if zipfile.is_zipfile(cg_path):
                with zipfile.ZipFile(cg_path) as zf:
                    shard_names = sorted(
                        n for n in zf.namelist() if "conversations" in Path(n).name and n.endswith(".json")
                    )
                    for sn in shard_names:
                        if zf.getinfo(sn).file_size > 512 * 1024 * 1024:
                            continue
                        data = json.loads(zf.read(sn).decode("utf-8", errors="replace"))
                        if isinstance(data, list):
                            convs.extend(x for x in data if isinstance(x, dict))
            else:
                data = json.loads(cg_path.read_text(encoding="utf-8", errors="replace"))
                if isinstance(data, list):
                    convs.extend(x for x in data if isinstance(x, dict))
        except Exception as exc:
            print(f"[kkmemo harvest] Error reading ChatGPT export {cg_path}: {exc}", file=sys.stderr)
            return 1

        for conv in convs:
            cid = str(conv.get("id") or conv.get("conversation_id") or "")
            if not cid:
                cid = hashlib.sha256(json.dumps(conv, sort_keys=True)[:500].encode()).hexdigest()[:16]
            sid = f"chatgpt-{cid}"
            if sid in existing_sids:
                skipped += 1
                continue
            turns = _extract_chatgpt_active_turns(conv)
            if not turns:
                skipped += 1
                continue
            c_ts = conv.get("create_time") or conv.get("update_time")
            try:
                c_dt = (
                    dt.datetime.fromtimestamp(float(c_ts), tz=dt.timezone.utc)
                    if c_ts is not None
                    else dt.datetime.now(dt.timezone.utc)
                )
            except (TypeError, ValueError, OSError):
                c_dt = dt.datetime.now(dt.timezone.utc)
            raw_title = re.sub(r"\s+", " ", str(conv.get("title") or "")).strip()
            if not raw_title or raw_title.lower() == "new chat":
                first_u = next((t for r, t in turns if r == "user"), "ChatGPT Session")
                raw_title = (first_u.splitlines() or ["ChatGPT Session"])[0][:64]
            last_a = next((t for r, t in reversed(turns) if r == "assistant"), raw_title)
            summary_s = re.sub(r"\s+", " ", (last_a.splitlines() or [raw_title])[0]).strip()[:140]
            body_txt = "\n\n".join(
                f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns
            )
            if dry_run:
                print(f"[kkmemo harvest] [DRY-RUN] Would archive chatgpt session: {raw_title} ({sid})")
                harvested += 1
                continue
            log_ns = argparse.Namespace(
                source="chatgpt",
                title=raw_title,
                session_id=sid,
                summary=summary_s,
                content=body_txt,
                file=None,
                now=c_dt.isoformat(),
                skip_recompile=True,
            )
            cmd_log_session(log_ns, repo_root)
            existing_sids.add(sid)
            harvested += 1

    # 2. Local CLI / IDE session logs
    for src_name, scan_dir in sources_to_scan:
        seen_provider_sids: set = set()
        if src_name == "opencode":
            cand_oc = scan_dir if scan_dir.is_file() else (scan_dir / "opencode.db")
            if cand_oc.is_file():
                oc_h, oc_sk = _harvest_opencode_sqlite_sessions(
                    cand_oc, cutoff_epoch, watermarks, dry_run, owner_tz, repo_root
                )
                harvested += oc_h
                skipped += oc_sk
            continue
        if src_name == "t3-code":
            for cand_db in (scan_dir / "statev2.sqlite", scan_dir.parent / "statev2.sqlite"):
                if cand_db.is_file():
                    db_h, db_sk, db_seen = _harvest_t3_sqlite_threads(
                        cand_db, cutoff_epoch, watermarks, dry_run, owner_tz, repo_root
                    )
                    harvested += db_h
                    skipped += db_sk
                    seen_provider_sids.update(db_seen)
                    break

        if not scan_dir.exists():
            continue
        if src_name == "antigravity":
            files = sorted(scan_dir.glob("*/.system_generated/logs/transcript.jsonl"))
        elif src_name == "t3-code":
            files = sorted(
                p
                for p in scan_dir.rglob("transcript.jsonl")
                if p.parent.name == "logs" and p.parent.parent.name == ".system_generated"
            )
            for sub_prov in ("codex", "claude", "claudeAgent"):
                prov_root = scan_dir / sub_prov
                if prov_root.exists():
                    files.extend(sorted(prov_root.rglob("*.jsonl")))
        else:
            files = sorted(scan_dir.rglob("*.jsonl"))

        files = sorted(files, key=_file_harvest_sort_key)
        root_index: Optional[Dict[str, List[Dict[str, Any]]]] = None
        locked_roots: Set[str] = set()

        for fpath in files:
            if fpath.is_symlink():
                continue
            try:
                st = fpath.stat()
            except OSError:
                continue
            if st.st_mtime < cutoff_epoch:
                continue
            f_key = str(fpath.resolve())
            prev_wm = watermarks.get(f_key)
            if isinstance(prev_wm, dict) and float(prev_wm.get("mtime") or 0) >= st.st_mtime and int(prev_wm.get("size") or -1) == st.st_size:
                skipped += 1
                continue

            custom_title = ""
            first_ts = ""
            sess_stem = fpath.stem
            rel_parts = fpath.relative_to(scan_dir).parts if fpath.is_relative_to(scan_dir) else ()
            is_t3_claude = src_name == "t3-code" and any(p in ("claude", "claudeAgent") for p in rel_parts)
            if src_name == "claude-code" or is_t3_claude:
                custom_title, first_ts, turns = _extract_claude_code_turns(fpath)
            elif src_name == "antigravity" or (src_name == "t3-code" and fpath.name == "transcript.jsonl"):
                sess_stem = fpath.parent.parent.parent.name
                if sess_stem in seen_provider_sids:
                    skipped += 1
                    continue
                first_ts, turns = _extract_antigravity_turns(fpath)
            else:
                turns = _extract_session_turns_from_jsonl(fpath)
                cleaned_turns: List[Tuple[str, str]] = []
                for r, t in turns:
                    ct = _strip_injected_prompt_wrappers(t, role=r)
                    if ct:
                        cleaned_turns.append((r, ct))
                turns = cleaned_turns
            if sess_stem in seen_provider_sids:
                skipped += 1
                continue

            user_turns = [t for r, t in turns if r == "user"]
            asst_turns = [t for r, t in turns if r == "assistant"]
            total_chars = sum(len(t) for _, t in turns)
            if not user_turns or (src_name in ("codex", "dsh") and (not asst_turns or (len(user_turns) < 2 and total_chars < 200))):
                if not dry_run:
                    watermarks[f_key] = {"mtime": st.st_mtime, "size": st.st_size}
                skipped += 1
                continue

            canonical_sid = f"{src_name}-{sess_stem}"
            first_u = custom_title or re.sub(r"\s+", " ", (user_turns[0].splitlines() or [sess_stem])[0]).strip()[:64]
            last_a = re.sub(r"\s+", " ", (asst_turns[-1] if asst_turns else first_u)).strip()[:140]

            branch_info: Optional[Dict[str, Any]] = None
            turns_to_store = turns
            if len(turns) >= MIN_BRANCH_SHARED_TURNS:
                if root_index is None:
                    root_index, locked_roots = _build_episode_root_index(repo_root, src_name)
                branch_info, remaining_turns = _deduplicate_branched_turns(
                    canonical_sid, turns, root_index, locked_roots
                )
                if branch_info is not None:
                    turns_to_store = remaining_turns
                    if not custom_title:
                        rem_user_turns = [t for r, t in remaining_turns if r == "user"]
                        if rem_user_turns:
                            first_u = re.sub(
                                r"\s+", " ", (rem_user_turns[0].splitlines() or [first_u])[0]
                            ).strip()[:64]

            if branch_info is not None:
                b_rel = branch_info["rel_path"]
                b_sid = branch_info["session_id"]
                b_n = branch_info["shared_turns"]
                branch_notice = (
                    f"> 🌿 **Branched Session**: Inherits the first `{b_n}` turns verbatim from "
                    f"[`{b_rel}`]({b_rel}) (`session_id: {b_sid}`). "
                    "Only turns after the branch point are stored below to avoid duplicate archiving."
                )
                if turns_to_store:
                    tail_body = "\n\n".join(
                        f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns_to_store
                    )
                else:
                    tail_body = "*(No new turns after branch point yet.)*"
                body_txt = f"{branch_notice}\n\n{tail_body}"
            else:
                body_txt = "\n\n".join(
                    f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns_to_store
                )

            file_dt = dt.datetime.fromtimestamp(st.st_mtime, tz=owner_tz)
            start_dt = _parse_dt_safe(first_ts) if first_ts else file_dt
            if start_dt is None:
                start_dt = file_dt

            if dry_run:
                print(f"[kkmemo harvest] [DRY-RUN] Would archive {src_name} session: {first_u} ({sess_stem})")
                harvested += 1
                continue

            log_ns = argparse.Namespace(
                source=src_name,
                title=first_u or f"{src_name}-session",
                session_id=canonical_sid,
                summary=last_a,
                content=body_txt,
                file=None,
                now=start_dt.isoformat(),
                created_at=start_dt.isoformat(),
                skip_recompile=True,
                branched_from=(branch_info["id"] if branch_info else None),
                branched_from_session=(branch_info["session_id"] if branch_info else None),
                shared_prefix_turns=(branch_info["shared_turns"] if branch_info else None),
            )
            cmd_log_session(log_ns, repo_root)
            watermarks[f_key] = {"mtime": st.st_mtime, "size": st.st_size}
            if branch_info is None and root_index is not None and len(turns) >= MIN_BRANCH_SHARED_TURNS:
                ep_p_str = getattr(log_ns, "_episode_path", None)
                ep_id_str = str(getattr(log_ns, "_episode_id", "") or "")
                if ep_p_str:
                    ep_p_obj = Path(ep_p_str)
                    safe_t0 = _turn_norm_text(redact.redact_text(turns[0][1])[0])
                    bkey = _turn_bucket_key(turns[0][0], safe_t0)
                    bucket = root_index.setdefault(bkey, [])
                    existing_e = next((e for e in bucket if e["session_id"] == canonical_sid), None)
                    if existing_e is not None:
                        existing_e["path"] = ep_p_obj
                        existing_e["rel_path"] = ep_p_obj.relative_to(repo_root).as_posix()
                        existing_e["id"] = ep_id_str
                        existing_e["turns"] = None
                    else:
                        bucket.append(
                            {
                                "path": ep_p_obj,
                                "rel_path": ep_p_obj.relative_to(repo_root).as_posix(),
                                "id": ep_id_str,
                                "session_id": canonical_sid,
                                "created_at": start_dt.isoformat(),
                                "turns": None,
                            }
                        )
            if getattr(log_ns, "_wrote_episode", True):
                harvested += 1
            else:
                skipped += 1

    if not dry_run:
        if harvested > 0 and not skip_final_compile:
            idx_data = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_data)
        state_data["last_harvest_at"] = _iso_ts(dt.datetime.now(dt.timezone.utc))
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(state_data, indent=2) + "\n", encoding="utf-8")
        _chmod_private(state_file)

    setattr(args, "_harvested_count", harvested)
    if not quiet or harvested > 0:
        print(f"[kkmemo harvest] Completed: {harvested} session(s) archived, {skipped} unchanged/trivial skipped.")
    return 0


# ---------------------------------------------------------------------------
# Install, Hook-Repo, Upgrade-Engine & Private README Generator
# ---------------------------------------------------------------------------

def _render_private_readme(
    owner_name: str,
    github_repo: str,
    kkmemo_path: str = "~/Documents/kkMemo/kkmemo",
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    display_name = owner_name or "Owner"
    repo_slug = github_repo or "<YOUR_GITHUB_USER>/<YOUR_PRIVATE_REPO>"
    vault_parent = Path(kkmemo_path).parent
    is_legacy_kkai = vault_parent.name == "KKAI" or repo_slug.endswith("/KKAI")
    hub_brand = "KKAI" if is_legacy_kkai else "kkMemo"
    vault_dir_disp = "~/Documents/KKAI" if is_legacy_kkai else "~/Documents/kkMemo"
    cli_rel = "./kkai" if (is_legacy_kkai and (vault_parent / "kkai").exists()) else "./kkmemo"
    onboarding_path = f"{vault_parent}/99-system/ONBOARDING.md"
    lang_directive = _language_directive_line(preferred_lang)
    lang_quote = f"\n> {lang_directive}\n" if lang_directive else ""

    rendered = f"""# {hub_brand} — {display_name}'s Private AI Unified Memory Hub

> 🤖 **AI Agent Startup Routing (Read First)**:
> 1. **Desktop AI & Coding Tools (`interactive`, e.g. Claude Code / Codex / Cursor / WorkBuddy)**: Read [`./CONTEXT.md`](./CONTEXT.md) (`<=90` lines) + [`./AGENTS.md`](./AGENTS.md), and run `./kkmemo context --cwd "$PWD"` (`<=160` lines). **Record key changes in-turn; never scan `03-episodes/`**.
> 2. **24/7 Steward Bot (`autonomous`, e.g. OpenClaw / Bot)**: Read `00-lenses/steward.md` (`<=240` lines steward summary; or [`./CONTEXT.md`](./CONTEXT.md) if empty); scheduled heartbeats run ONLY `./kkmemo context --mode cron --agent <name>` (`<=50` lines).
> 3. **Chat AI Apps (`connector`, e.g. ChatGPT / Claude on web, mobile & desktop)**: Read `00-lenses/advisor.md` (`<=180` lines advisor summary; or [`./CONTEXT.md`](./CONTEXT.md) if empty) + [`./AGENTS.md`](./AGENTS.md). Read target `01-state/` files in full before incremental edits (GitHub Actions scrubs secrets & recompiles views; never edit derived files).
> 4. **Onboarding, Deploy Keys, Chat AI Bridges & MCP Setup**: See [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md).{lang_quote}
---

## {display_name}'s Everyday Quick Reference

### 1. First-Time Memory Import (3 Paths)
Secrets are scrubbed automatically, reruns deduplicate safely, and imported transcripts stay in their original language:
1. **Desktop AI Chats (`Claude Code` / `Codex` / `Antigravity` / `T3 Code` / `DSH`)**: Run `./kkmemo harvest --all-local --since-days 365` (or `./kkmemo harvest --sources claude,codex --all-time`) to archive local sessions into `03-episodes/` (searchable chat archive).
2. **Previous Chat AI Memory (`ChatGPT` / `Claude`)**: Say **"Help me export memory from my old AI"** to any connected client (or copy **Scenario D** below) to populate your live profile, projects, and preferences.
3. **Official `ChatGPT` `.zip` Export**: Run `./kkmemo harvest --chatgpt <export.zip>` to import your full OpenAI conversation archive verbatim.

---

### 2. Everyday Natural Conversation (Intent Examples — NOT Fixed Commands)
Speak naturally in your preferred language — the phrases below are **intent examples** (**not** fixed commands to memorize), and confirmed decisions/parameters save automatically during normal work:
1. **Resume across tools** — e.g., *"Read my memory and pick up where we left off"*
2. **Save preferences or decisions** — e.g., *"Remember this: ..."*
3. **Review staged drafts** — e.g., *"Review inbox"* (merge into playbooks or `drop`)
4. **Search past context** — e.g., *"Search past memory about ..."*
5. **Wrap up & sync** — e.g., *"Wrap up / sync memory"* (archives transcripts to `03-episodes/` and pushes)

---

### 3. Client Onboarding & Legacy Memory Export Prompts (Copy-Paste)

#### Scenario A: Connect Desktop AI & Coding Tools (e.g. Claude Code / Codex / Cursor / WorkBuddy)
```text
Please connect to my personal cross-AI unified memory vault (private GitHub repo: {repo_slug}):
1. If not cloned yet on this machine, run `mkdir -p ~/Documents && gh repo clone {repo_slug} ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install` (pass `--clients claude,cursor` to connect only selected tools on this machine; for cloud containers skipping historical transcripts, use sparse checkout per `99-system/ONBOARDING.md` §2.B).
2. If `~/Documents/kkMemo` already exists, run `cd ~/Documents/kkMemo && ./kkmemo pull --smart && ./kkmemo context --cwd "$PWD"`.
3. Never scan `03-episodes/`; read `CONTEXT.md` and `AGENTS.md`, record parameter or decision changes in-turn via `slot`/`remember`, and run `sync --push` when wrapping up milestones.
```

#### Scenario B: Connect a 24/7 Autonomous Steward Bot (e.g. OpenClaw / Muse)
```text
Please connect to my private unified memory vault `{repo_slug}` as an autonomous steward:
1. Check local path or auth: reuse `~/Documents/kkMemo` if present; otherwise authenticate via GitHub OAuth or generate a dedicated SSH Deploy Key (never ask for an account-wide PAT) for me to add under repository Deploy Keys.
2. Sparse-clone the repository (without `--depth 1`) and read `AGENTS.md` and `99-system/ONBOARDING.md`.
3. Persist the steward snippet alongside your native short-term memory (dual-track coexistence), register your entrypoint and active automations, and run `./kkmemo sync --push`.
```

#### Scenario C: Connect Chat AI Apps — ChatGPT / Claude / Gemini (Official GitHub Connector; Online-Notebook Fallback Only If GitHub Is Unsupported)
1. **Path 1 (Official GitHub Connector — Recommended for ChatGPT, Claude & Gemini)**: Authorize GitHub with `Only select repositories` -> **select ONLY `{repo_slug}`** (**ChatGPT note**: in-app auth only completes OAuth without installing the GitHub App—manually open **`https://github.com/apps/chatgpt-codex-connector`** to install it on `{repo_slug}`), then paste into ChatGPT `Settings -> Behavior` (`How ChatGPT responds` & `How Dot handles tasks`, formerly `Custom Instructions`), Claude `Settings -> Profile` / `Project Instructions`, or Gemini `Settings -> Personal Intelligence -> Instructions for Gemini` (Chinese templates in `99-system/ONBOARDING.md` §4.2):
```text
My unified cross-AI long-term memory lives in the private GitHub repository `{repo_slug}` (connected via GitHub integration).
1. Small-talk & general-knowledge exemption: Reply directly without reading the repository for greetings, translations, or general questions unrelated to my personal context.
2. Tool-aware on-demand loading:
   - **When GitHub tools are available**: On the first turn involving my personal projects, preferences, or "read my memory", read `00-lenses/advisor.md` (or `CONTEXT.md` if empty) and `AGENTS.md` (read `00-lenses/<scope>.md` only when drilling into a domain; never scan `03-episodes/`).
   - **When GitHub tools are unavailable (e.g. standard mobile chat)**: Do NOT complain about missing GitHub access; answer normally and mention switching to Web/Work mode only if I explicitly ask to read or write the `kkMemo` repo.
3. Cloud write-back: When write access is available and I say "Remember this..." or finalize a decision/parameter change, follow `AGENTS.md` — never edit derived files (`CONTEXT.md`/`00-lenses/**`/`99-system/**`); read `01-state/` files in full before making incremental edits, or commit new playbooks to `02-playbooks/<slug>.md` (GitHub Actions scrubs secrets and recompiles views). Never fake writes in read-only sessions.
```
2. **First Check-In Prompt (with GitHub integration enabled)**:
```text
Please read `00-lenses/advisor.md` (or `CONTEXT.md` if empty), `AGENTS.md`, and `01-state/entities.md` in my private repository `{repo_slug}`, incrementally register your entrypoint under `Connected Agents` (preserving existing slots), commit, and summarize my active workstreams.
```
3. **Path 2 (Generic Online-Notebook Bridge, e.g. Notion — ONLY for Chat AI apps that do not support GitHub at all, but support a notes app)**:
   - Create a private Notion page **`kkMemo Exchange`** with child pages **`kkMemo Advisor Summary`** (body of `00-lenses/advisor.md`) and **`kkMemo Inbox`** (staged items);
   - Sync **on demand** via desktop Notion MCP ("Sync Notion Exchange") or **daily** via a 24/7 bot (`99-system/ONBOARDING.md` §4.3);
   - Paste into the app's behavior rules or `Custom Instructions`:
```text
Notion is connected, and "kkMemo Exchange" is my cross-AI long-term memory bridge:
1. Reply directly without calling Notion for small talk, translations, or general knowledge unrelated to me.
2. Whenever a topic involves my personal projects, background, preferences, or "read my memory" (once per session), read "kkMemo Advisor Summary" under "kkMemo Exchange" first so your answer reflects my latest state.
3. When I say "Remember this..." or we finalize a decision, preference update, milestone, or todo, append a dated concise bullet (zero passwords, API keys, or card numbers) to "kkMemo Inbox" under "kkMemo Exchange" without overwriting prior entries or editing "kkMemo Advisor Summary".
```

#### Scenario D: Export Baseline Memory from Legacy Chat AI Apps ("Help me export memory from my old AI")
1. **Step 1 — Send to your previous Chat AI app (e.g. ChatGPT or Claude)**:
```text
I am migrating to a personal cross-AI unified memory hub (kkMemo). Please review everything you know about me from saved memories and past conversations, filter out one-off small talk and outdated trivia (NEVER output plaintext passwords or API keys), and organize a structured Markdown baseline (keeping project names, repository names, entity names, and exact config values in their original spelling) under these 4 sections:
1. [Global Identity & Preferences]: Professional/technical background, hard communication & formatting rules, and long-term goals;
2. [Multi-Month Active Projects]: Ongoing projects, domain scope (dev/ops/work/wealth/creator/learning/health/life), tech stack / key config parameters, and current status;
3. [Devices & Infrastructure Entities]: Primary workstations, servers, or NAS nodes, roles, and operational redlines (use placeholders for credentials);
4. [Task Guides & Decisions (Playbooks/ADRs)]: Troubleshooting root causes, architecture principles, and repeatable workflow SOPs.
```
2. **Step 2 — Paste the exported baseline into a kkMemo-connected Desktop AI**:
```text
Below is the baseline memory exported from my previous AI. Please read `{onboarding_path}` Section 1, present a deduplicated admission checklist for my confirmation, and then ingest via `./kkmemo remember` / `./kkmemo slot` followed by `./kkmemo sync --push`:

<PASTE EXPORTED MEMORY BASELINE HERE>
```

---

### 4. Native Stdio MCP Server (12 Tools)
```json
{json.dumps({"mcpServers": {"kkmemo": _build_mcp_server_entry(vault_parent, Path(kkmemo_path))}}, ensure_ascii=False, indent=2)}
```

---

### 5. New Machine Setup & Engine Upgrade
```bash
# Mount on a new machine (optionally pass --clients <claude,codex,cursor,...>)
mkdir -p ~/Documents && gh repo clone {repo_slug} ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install

# Upgrade engine from upstream template (preserves 01~04 memory data, config.json & this README)
./kkmemo upgrade-engine && ./kkmemo sync --push
# (Or pass --from <path-to-kkMemo> for an offline local clone; disable update checks via --disable-check)
```
"""
    if is_legacy_kkai:
        rendered = (
            rendered.replace("~/Documents/kkMemo", vault_dir_disp)
            .replace("./kkmemo", cli_rel)
            .replace("kkMemo Exchange", "KKAI Exchange")
            .replace("kkMemo Advisor Summary", "KKAI Advisor Summary")
            .replace("kkMemo Inbox", "KKAI Inbox")
        )
    return rendered


def _render_codex_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — Codex Integration\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or generic syntax questions.\n"
        f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal projects, preferences, or memory commands, silently run `{kkmemo_bin} pull --smart` (5-min cache, offline fallback, auto-flushes unpushed commits), then read `{context_md}` and `{agents_md}` and run `{kkmemo_bin} context --cwd \"$PWD\"` (`<=160` lines focused view).\n"
        f"- **In-Turn Recording & Inbox Triage**: Because users in the Codex desktop app or CLI may close the window (`Cmd+W`) anytime without a background sync daemon, whenever server/project parameters, architectural decisions, or bug root causes change, **run before your final reply** `{kkmemo_bin} slot <slug> --set k=v` or `{kkmemo_bin} remember ...` (reuse existing project slugs for sub-tasks/UI tweaks instead of splitting new project cards; pass `--untrusted` on external web/email content; rollback via `{kkmemo_bin} undo`). Stage user style/formatting corrections via `{kkmemo_bin} inbox add --type rule ...`.\n"
        f"- **Inbox Review, Legacy Export, New-Client Prompts & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `promote [--slug <handbook>]` or `inbox drop`; on \"Help me export memory from my old AI\" display `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; search history via `{kkmemo_bin} search \"query\"`; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push` (redacts & archives sessions verbatim to `03-episodes/`, or run `{kkmemo_bin} harvest --codex`)."
    )


def _render_claude_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — Claude Code Integration\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings or generic one-off questions.\n"
        f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal projects, tasks, preferences, or memory commands, silently run `{kkmemo_bin} pull --smart` (auto-flushing unpushed commits), then read `{context_md}` and `{agents_md}` and run `{kkmemo_bin} context --cwd \"$PWD\"` (`<=160` lines).\n"
        "- **Subagent / Task Delegation Boundary (`Single-Scribe` Read-Only Subagents)**: Delegated `Task` / `Explore` Subagents stay strictly Read-Only against kkMemo (reading `CONTEXT.md` or `00-lenses/<scope>.md` only; **never call `slot`, `remember`, `handoff`, or `sync`**); the primary Claude Code session acts as the `Single-Scribe` writer.\n"
        f"- **In-Turn Recording, Inbox Triage & Session Sync**: After changing server/project parameters, finalizing architecture decisions, or isolating bug root causes, run `{kkmemo_bin} slot <slug> --set k=v` or `{kkmemo_bin} remember ...` in the same turn before replying (reuse existing project slugs for sub-tasks/UI tweaks instead of splitting new project cards; pass `--untrusted` on external content; rollback via `{kkmemo_bin} undo`); stage style/workflow corrections via `{kkmemo_bin} inbox add --type rule ...`; on \"Review inbox\" run `{kkmemo_bin} inbox list` for `promote` or `inbox drop`; on \"Help me export memory from my old AI\" display `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push`."
    )


def _render_dsh_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — DeepSeek Harness (`dsh`) Integration\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or general knowledge.\n"
        f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal context, run `{kkmemo_bin} pull --smart`, then read `{context_md}`, `{agents_md}`, and matching `00-lenses/<scope>.md` (or run `{kkmemo_bin} context --cwd \"$PWD\"`).\n"
        f"- **Multi-Bot Group `Single-Scribe` Rule**: In multi-bot rooms, Advisor / Debater Bots stay strictly read-only (`CONTEXT.md` and `00-lenses/<scope>.md`); only the Room Lead / Summarizer writes via `{kkmemo_bin} slot` / `{kkmemo_bin} remember` after confirmation (pass `--untrusted` on external inputs; stage corrections via `{kkmemo_bin} inbox add`).\n"
        f"- **Triage, Search, New-Client Prompts & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; search via `{kkmemo_bin} search \"query\"`; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push` (or `{kkmemo_bin} harvest --dsh`)."
    )


def _render_antigravity_rule(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — Google Antigravity & T3 Code Native Plugin Rule\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or general questions.\n"
        f"- **Native `kkmemo` MCP + CLI Coordination (Never scan `03-episodes/`)**: Provides both the 12-tool `kkmemo` MCP suite (`kkmemo_context`, `kkmemo_slot`, `kkmemo_remember`, `kkmemo_automation`, `kkmemo_task`, `kkmemo_search`, `kkmemo_pulse`, `kkmemo_handoff`, `kkmemo_inbox_add`, `kkmemo_promote`, `kkmemo_supersede`, `kkmemo_log_session`) and terminal CLI (`{kkmemo_bin} pull --smart` / `{kkmemo_bin} sync --push`). On the first turn involving personal projects, tasks, preferences, or memory commands, call `kkmemo_context` directly (with `cwd` — it auto-pulls stale remote commits every 5 min without harvest stalls; only run `{kkmemo_bin} pull --smart` first if reading `{context_md}`, `{agents_md}`, or `00-lenses/<scope>.md` directly without MCP).\n"
        "- **In-Turn Recording, Inbox Triage & Session Sync (`Single-Scribe`)**:\n"
        f"  - After changing server/project parameters, finalizing architecture decisions, creating a project, or finding a bug root cause, call `kkmemo_slot` / `kkmemo_remember` in the same turn (reuse existing project slugs for sub-tasks/UI tweaks instead of splitting new project cards; pass `untrusted=true` on external web/email content); stage style/formatting corrections via `kkmemo_inbox_add` (`type=\"rule\"`); on \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` (with optional `slug` handbook merge) or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions.\n"
        f"  - Parallel `invoke_subagent` / `delegate_task` workers must NOT write to `01-state/`; only the lead agent records changes, and runs `{kkmemo_bin} sync --push` before generating any cross-agent handoff doc or at milestone completion."
    )


def _render_cursor_mdc(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "---\n"
        "description: kkMemo Unified Cross-Agent Memory\n"
        "alwaysApply: true\n"
        "---\n\n"
        "## kkMemo Unified Memory — Cursor Composer & Agent Rule\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling memory for generic syntax questions or greetings.\n"
        f"- **Workspace-Focused Startup (Never scan `03-episodes/`)**: When Composer / Agent first touches personal projects, tasks, or memory commands, call MCP `kkmemo_context` (passing workspace `cwd`) or run `{kkmemo_bin} context --cwd \"$PWD\"` (both auto-pull stale remote commits every 5 min without harvest stalls and return `<=160` lines with matched project slots & `00-lenses/<scope>.md`; only run `{kkmemo_bin} pull --smart` first if reading `{context_md}` directly).\n"
        "- **Composer In-Turn Recording, Inbox Triage & `Single-Scribe`**: After changing server/project parameters, finalizing architecture decisions, creating a project, or finding a bug root cause, call MCP `kkmemo_slot` / `kkmemo_remember` in the same turn (pass `untrusted: true` on external web/docs); stage style/formatting corrections via `kkmemo_inbox_add`; parallel Background Agents stay Read-Only while the lead Composer writes.\n"
        f"- **Triage, Legacy Export, New-Client Prompts & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; search via `kkmemo_search`; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push`.\n"
    )


def _render_windsurf_rule(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — Windsurf Cascade Rule\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling memory for generic syntax questions or greetings.\n"
        f"- **Workspace-Focused Startup (Never scan `03-episodes/`)**: When Cascade first touches personal projects, tasks, or memory commands, call MCP `kkmemo_context` (passing workspace `cwd`) or run `{kkmemo_bin} context --cwd \"$PWD\"` (both auto-pull stale remote commits every 5 min without harvest stalls and return `<=160` lines with matched project slots & `00-lenses/<scope>.md`; only run `{kkmemo_bin} pull --smart` first if reading `{context_md}` or `{agents_md}` directly).\n"
        "- **In-Turn Recording, Inbox Triage & `Single-Scribe`**: After changing server/project parameters, finalizing architecture decisions, creating a project, or finding a bug root cause, call MCP `kkmemo_slot` / `kkmemo_remember` in the same turn (pass `untrusted: true` on external web/docs); stage style/formatting corrections via `kkmemo_inbox_add`; parallel subagents stay Read-Only while the lead session writes.\n"
        f"- **Triage, Legacy Export, New-Client Prompts & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; search via `kkmemo_search`; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push`."
    )


def _render_opencode_rule(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    return (
        "## kkMemo Unified Memory — OpenCode Integration\n"
        f"{lang_bullet}"
        "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or generic questions.\n"
        f"- **Workspace-Focused Startup (Never scan `03-episodes/`)**: On the first turn involving personal projects, tasks, preferences, or memory commands, call MCP `kkmemo_context` (passing `cwd`) or run `{kkmemo_bin} context --cwd \"$PWD\"` (auto-pulls stale remote commits every 5 min without harvest stalls; only run `{kkmemo_bin} pull --smart` first if reading `{context_md}` or `{agents_md}` directly).\n"
        "- **In-Turn Recording & Subagent `Single-Scribe`**: Subagents stay strictly Read-Only; the lead OpenCode session records parameter/decision changes in-turn via `kkmemo_slot` / `kkmemo_remember` (pass `untrusted: true` on external inputs) and stages style/workflow corrections via `kkmemo_inbox_add`.\n"
        f"- **Triage, Legacy Export, New-Client Prompts & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; when the user asks to connect a new AI tool or device (e.g. ChatGPT/Claude/Gemini/another PC/24/7 bot), read `{onboarding_md}` (§2–§4) & private README and output ready-to-paste repo-filled setup instructions; search via `kkmemo_search`; before generating any cross-agent handoff doc or at milestone completion, run `{kkmemo_bin} sync --push` (or `{kkmemo_bin} harvest --opencode`)."
    )


def _build_opencode_mcp_entry(
    repo_root: Path, kkmemo_bin: Path, is_windows: Optional[bool] = None
) -> Dict[str, Any]:
    """Build native OpenCode `opencode.json` local MCP server entry (`type: local`, `command: [...]`)."""
    win = (os.name == "nt") if is_windows is None else bool(is_windows)
    if win:
        return {
            "type": "local",
            "command": [
                sys.executable,
                str((repo_root / "99-system" / "scripts" / "kkmemo_cli.py").resolve()),
                "--repo-root",
                str(repo_root),
                "mcp",
            ],
            "environment": {
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
            },
            "enabled": True,
        }
    return {
        "type": "local",
        "command": [str(kkmemo_bin), "mcp"],
        "enabled": True,
    }


def _merge_opencode_mcp_config(
    cfg_path: Path,
    kkmemo_bin: Path,
    repo_root: Optional[Path] = None,
    is_windows: Optional[bool] = None,
) -> None:
    """Non-destructively merge `kkmemo` into `~/.config/opencode/opencode.json` `mcp` map, preserving providers & other servers."""
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {}
    if cfg_path.exists():
        raw_txt = cfg_path.read_text(encoding="utf-8", errors="replace").strip()
        if raw_txt:
            try:
                parsed = json.loads(raw_txt)
                if isinstance(parsed, dict):
                    data = parsed
                else:
                    cfg_path.with_suffix(".json.bak").write_text(raw_txt + "\n", encoding="utf-8")
            except Exception:
                cfg_path.with_suffix(".json.bak").write_text(raw_txt + "\n", encoding="utf-8")

    mcp_map = data.get("mcp")
    if not isinstance(mcp_map, dict):
        mcp_map = {}
        data["mcp"] = mcp_map
    eff_root = repo_root if repo_root is not None else kkmemo_bin.parent
    mcp_map.pop("kkai-memory", None)
    mcp_map["kkmemo"] = _build_opencode_mcp_entry(eff_root, kkmemo_bin, is_windows=is_windows)
    cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _build_mcp_server_entry(
    repo_root: Path, kkmemo_bin: Path, is_windows: Optional[bool] = None
) -> Dict[str, Any]:
    """Build OS-native MCP server entry (`python.exe` directly on Windows to avoid WinError 193; `kkmemo` wrapper on POSIX)."""
    win = (os.name == "nt") if is_windows is None else bool(is_windows)
    if win:
        return {
            "command": sys.executable,
            "args": [
                str((repo_root / "99-system" / "scripts" / "kkmemo_cli.py").resolve()),
                "--repo-root",
                str(repo_root),
                "mcp",
            ],
            "env": {
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
            },
        }
    return {
        "command": str(kkmemo_bin),
        "args": ["mcp"],
    }


def _merge_cursor_mcp_config(
    mcp_json_path: Path,
    kkmemo_bin: Path,
    repo_root: Optional[Path] = None,
    is_windows: Optional[bool] = None,
) -> None:
    """Non-destructively merge `kkmemo` into `~/.cursor/mcp.json`, preserving existing servers."""
    mcp_json_path.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {}
    if mcp_json_path.exists():
        raw_txt = mcp_json_path.read_text(encoding="utf-8", errors="replace").strip()
        if raw_txt:
            try:
                parsed = json.loads(raw_txt)
                if isinstance(parsed, dict):
                    data = parsed
                else:
                    mcp_json_path.with_suffix(".json.bak").write_text(raw_txt + "\n", encoding="utf-8")
            except Exception:
                mcp_json_path.with_suffix(".json.bak").write_text(raw_txt + "\n", encoding="utf-8")

    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers

    eff_root = repo_root if repo_root is not None else kkmemo_bin.parent
    servers.pop("kkai-memory", None)
    servers["kkmemo"] = _build_mcp_server_entry(eff_root, kkmemo_bin, is_windows=is_windows)
    mcp_json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _render_autonomous_steward_snippet(
    eff_agent: str,
    kkmemo_bin: Path,
    steward_md: Path,
    ui_skeleton: str = "en",
    preferred_lang: str = "en",
) -> str:
    _ = ui_skeleton
    agent_lower = eff_agent.lower()
    base_agent = agent_lower.split("/", 1)[0].strip()
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""

    if base_agent == "muse" or "muse" in agent_lower:
        tailored_line = (
            '- **Muse Dual-Track & Sandbox SSH Adapter**: Keep native Muse memory and Space boards active; configure repo-scoped '
            '`git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"` against `github.com` '
            '(avoiding custom SSH Host aliases reset by container gateways); prefix sandbox-local paths/keys with `muse-internal:`.'
        )
    elif base_agent == "openclaw" or "openclaw" in agent_lower or "/" in agent_lower or "bot" in agent_lower:
        tailored_line = (
            "- **OpenClaw & Group Bot Adapter**: Keep native `SOUL.md`, `USER.md`, and daily `memory/YYYY-MM-DD.md` for short-term continuity; "
            f"read `{steward_md}` (`00-lenses/steward.md`) on wake, register background timers in `01-state/automations.md` using `<team>/<role>` identifiers (e.g. `steward-bot/ops`) to enforce exclusive locks, "
            "and follow `Single-Scribe` in multi-bot chats (only the Lead Bot writes; advisor bots stay Read-Only)."
        )
    else:
        safe_prefix = slugify(base_agent or "steward", max_len=20)
        tailored_line = (
            f"- **Container Scope & Role Lock Policy**: Prefix container-local paths or secret refs with `{safe_prefix}-internal:`; "
            "use `<team>/<role>` granularity when claiming exclusive locks in `01-state/automations.md`."
        )
    return (
        f"## kkMemo Autonomous Steward Integration (Agent: `{eff_agent}`)\n"
        f"{lang_bullet}"
        "- **Native Short-Term Memory Coexistence**: Keep existing local working memory (`MEMORY.md`, `SOUL.md`, daily logs) alongside kkMemo for shared cross-tool long-term state (follow `AGENTS.md`).\n"
        f"{tailored_line}\n"
        f"- **Summary Wake & Lean Cron Heartbeat**: On main session wake run `{kkmemo_bin} pull --smart` and read `{steward_md}` (or `{kkmemo_bin} context --mode autonomous --agent {eff_agent}`, never scan `03-episodes/`); on scheduled timers run ONLY `{kkmemo_bin} context --mode cron --agent {eff_agent}` (`<=50` lines).\n"
        f"- **Exclusive Timer Lock, 2-Strike Cap & `[AWAY]` Silence**: Before creating timers run `{kkmemo_bin} automation set --id <id> --runner {eff_agent} ...` (never duplicate on `BLOCKED`); before reminding tasks run `{kkmemo_bin} task nudge <id> --source {eff_agent}` (stay silent on `SUPPRESSED` or `[AWAY]`).\n"
        "- **Multi-Bot `Single-Scribe` & External Quarantine**: Only the lead bot writes in group chats; pass `--untrusted` on external web/email inputs to quarantine into `04-inbox/`.\n"
        f"- **Push Real Changes & Silent Green Patrols**: Run `{kkmemo_bin} sync --push` when real state changes; routine healthy patrols perform **0 writes, 0 commits, 0 pushes**."
    )


def _upsert_marked_block(file_path: Path, block_body: str) -> None:
    start_marker = "# >>> kkMemo Unified Memory >>>"
    end_marker = "# <<< kkMemo Unified Memory <<<"
    full_block = f"{start_marker}\n{block_body.rstrip()}\n{end_marker}\n"
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if file_path.exists():
        existing = file_path.read_text(encoding="utf-8", errors="replace")
        pattern = re.compile(
            r"# >>> (?:kkMemo|KKAI) Unified Memory >>>[\s\S]*?# <<< (?:kkMemo|KKAI) Unified Memory <<<\n?"
        )
        if pattern.search(existing):
            updated = pattern.sub(lambda _: full_block, existing)
        else:
            sep = "" if (not existing or existing.endswith("\n")) else "\n"
            updated = existing + sep + "\n" + full_block
    else:
        updated = full_block
    file_path.write_text(updated, encoding="utf-8")


def _remove_marked_block(file_path: Path) -> bool:
    """Cleanly remove any installed `kkMemo` / `KKAI` marked block while preserving user-authored content."""
    if not file_path.is_file() or file_path.is_symlink():
        return False
    try:
        existing = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    pattern = re.compile(r"\n?# >>> (?:kkMemo|KKAI)[\s\S]*?# <<< (?:kkMemo|KKAI)[^\n]*\n?")
    if not pattern.search(existing):
        return False
    cleaned = pattern.sub("\n", existing).strip()
    try:
        if cleaned:
            file_path.write_text(cleaned + "\n", encoding="utf-8")
        else:
            file_path.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _unwire_cursor_client(home_dir: Path) -> None:
    """Remove `~/.cursor/rules/kkmemo.mdc` and pop `kkmemo` from `~/.cursor/mcp.json` while preserving other servers."""
    rules_dir = home_dir / ".cursor" / "rules"
    for rname in ("kkmemo.mdc", "kkai-memory.mdc"):
        rp = rules_dir / rname
        if rp.exists() and not rp.is_symlink():
            rp.unlink(missing_ok=True)
    mcp_json_path = home_dir / ".cursor" / "mcp.json"
    if mcp_json_path.is_file() and not mcp_json_path.is_symlink():
        try:
            parsed = json.loads(mcp_json_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(parsed, dict) and isinstance(parsed.get("mcpServers"), dict):
                servers = parsed["mcpServers"]
                changed = False
                for k_rm in ("kkmemo", "kkai-memory"):
                    if k_rm in servers:
                        servers.pop(k_rm, None)
                        changed = True
                if changed:
                    mcp_json_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass


def _unwire_windsurf_client(home_dir: Path) -> None:
    """Remove kkMemo marked block from `~/.codeium/windsurf/memories/global_rules.md` and pop `kkmemo` from `mcp_config.json` (strict no-op if absent)."""
    _remove_marked_block(home_dir / ".codeium" / "windsurf" / "memories" / "global_rules.md")
    mcp_json_path = home_dir / ".codeium" / "windsurf" / "mcp_config.json"
    if mcp_json_path.is_file() and not mcp_json_path.is_symlink():
        try:
            parsed = json.loads(mcp_json_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(parsed, dict) and isinstance(parsed.get("mcpServers"), dict):
                servers = parsed["mcpServers"]
                changed = False
                for k_rm in ("kkmemo", "kkai-memory"):
                    if k_rm in servers:
                        servers.pop(k_rm, None)
                        changed = True
                if changed:
                    mcp_json_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass


def _unwire_opencode_client(home_dir: Path) -> None:
    """Remove kkMemo marked block from `~/.config/opencode/AGENTS.md` and pop `kkmemo` from `opencode.json` (strict no-op if absent)."""
    _remove_marked_block(home_dir / ".config" / "opencode" / "AGENTS.md")
    cfg_path = home_dir / ".config" / "opencode" / "opencode.json"
    if cfg_path.is_file() and not cfg_path.is_symlink():
        try:
            parsed = json.loads(cfg_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(parsed, dict) and isinstance(parsed.get("mcp"), dict):
                mcp_map = parsed["mcp"]
                changed = False
                for k_rm in ("kkmemo", "kkai-memory"):
                    if k_rm in mcp_map:
                        mcp_map.pop(k_rm, None)
                        changed = True
                if changed:
                    cfg_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass


def _unwire_agy_plugin_bundle(target_plugin_dir: Path) -> None:
    """Remove `plugins/kkmemo` directory and pop `kkmemo` from Antigravity / T3 `config.json` `plugins`."""
    for p_dir in (target_plugin_dir, target_plugin_dir.parent / "kkai-memory"):
        if p_dir.exists() and not p_dir.is_symlink():
            shutil.rmtree(p_dir, ignore_errors=True)
    host_cfg_path = target_plugin_dir.parent.parent / "config.json"
    if host_cfg_path.is_file() and not host_cfg_path.is_symlink():
        try:
            host_cfg = json.loads(host_cfg_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(host_cfg, dict) and isinstance(host_cfg.get("plugins"), dict):
                plugins_map = host_cfg["plugins"]
                changed = False
                for k_rm in ("kkmemo", "kkai-memory"):
                    if k_rm in plugins_map:
                        plugins_map.pop(k_rm, None)
                        changed = True
                if changed:
                    host_cfg_path.write_text(json.dumps(host_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass


def _normalize_lf_script(script_path: Path) -> None:
    """Normalize a POSIX shell wrapper to LF (`\\n`) bytes and `0o755` mode so `core.autocrlf=true` checkouts never fail with `bash\\r`."""
    if script_path.is_file() and not script_path.is_symlink():
        try:
            raw_b = script_path.read_bytes()
            lf_b = raw_b.replace(b"\r\n", b"\n")
            if lf_b != raw_b:
                script_path.write_bytes(lf_b)
            script_path.chmod(0o755)
        except OSError:
            pass


def _install_pre_commit_hook(repo_root: Path) -> Optional[Path]:
    git_dir = repo_root / ".git"
    if not git_dir.is_dir():
        return None
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_path = hooks_dir / "pre-commit"
    hook_script = (
        "#!/usr/bin/env bash\n"
        "# kkMemo Zero-Secret Pre-Commit Hook (auto-installed by ./kkmemo install)\n"
        "set -euo pipefail\n"
        'REPO_ROOT="$(git rev-parse --show-toplevel)"\n'
        'CLI_PY="${REPO_ROOT}/99-system/scripts/kkmemo_cli.py"\n'
        'if [ -f "${CLI_PY}" ]; then\n'
        '  for py_cand in python3 python; do\n'
        '    if command -v "$py_cand" >/dev/null 2>&1 && "$py_cand" -c "import sys" >/dev/null 2>&1; then\n'
        '      exec "$py_cand" "${CLI_PY}" --repo-root "${REPO_ROOT}" redact --check "${REPO_ROOT}"\n'
        '    fi\n'
        '  done\n'
        '  if command -v py >/dev/null 2>&1 && py -3 -c "import sys" >/dev/null 2>&1; then\n'
        '    exec py -3 "${CLI_PY}" --repo-root "${REPO_ROOT}" redact --check "${REPO_ROOT}"\n'
        '  fi\n'
        'fi\n'
        'CLI_BIN="${REPO_ROOT}/kkmemo"\n'
        '[ -f "${CLI_BIN}" ] || CLI_BIN="${REPO_ROOT}/kkai"\n'
        '[ -f "${CLI_BIN}" ] || exit 0\n'
        'exec bash "${CLI_BIN}" redact --check "${REPO_ROOT}"\n'
    )
    if hook_path.exists() and not hook_path.is_symlink():
        try:
            old_h = hook_path.read_text(encoding="utf-8", errors="replace")
            if "Zero-Secret Pre-Commit Hook" not in old_h:
                (hooks_dir / "pre-commit.user.bak").write_text(old_h, encoding="utf-8")
        except OSError:
            pass
    hook_path.write_bytes(hook_script.encode("utf-8"))
    hook_path.chmod(0o755)
    return hook_path


def cmd_hook_repo(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Install a lightweight non-blocking `.git/hooks/post-commit` hook inside any target code
    repository so commits silently emit objective `./kkmemo pulse` progress into kkMemo.
    """
    target_repo = Path(args.target_repo).expanduser().resolve()
    if not target_repo.exists():
        print(f"[kkmemo hook-repo] Error: target directory not found: {target_repo}", file=sys.stderr)
        return 1
    git_dir_res = subprocess.run(
        ["git", "rev-parse", "--git-dir"],
        cwd=target_repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if git_dir_res.returncode != 0:
        print(f"[kkmemo hook-repo] Error: not a git repository: {target_repo}", file=sys.stderr)
        return 1
    git_dir = Path(git_dir_res.stdout.strip())
    if not git_dir.is_absolute():
        git_dir = (target_repo / git_dir).resolve()
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_path = hooks_dir / "post-commit"

    _normalize_lf_script(repo_root / "kkmemo")
    kkmemo_bin = (repo_root / "kkmemo").resolve()
    source_name = getattr(args, "source", None) or "git-hook"
    q_bin = shlex.quote(kkmemo_bin.as_posix() if os.name == "nt" else str(kkmemo_bin))
    q_cwd = shlex.quote(target_repo.as_posix() if os.name == "nt" else str(target_repo))
    q_src = shlex.quote(str(source_name))
    snippet = (
        "# >>> kkMemo Passive Pulse >>>\n"
        f"({q_bin} pulse --cwd {q_cwd} --source {q_src} >/dev/null 2>&1 &) || true\n"
        "# <<< kkMemo Passive Pulse <<<\n"
    )
    if hook_path.exists():
        existing = hook_path.read_text(encoding="utf-8", errors="replace")
        pat = re.compile(r"# >>> (?:kkMemo|KKAI) Passive Pulse >>>[\s\S]*?# <<< (?:kkMemo|KKAI) Passive Pulse <<<\n?")
        if pat.search(existing):
            updated = pat.sub(lambda _: snippet, existing)
        else:
            sep = "" if (not existing or existing.endswith("\n")) else "\n"
            updated = existing + sep + "\n" + snippet
    else:
        updated = "#!/usr/bin/env bash\n" + snippet

    hook_path.write_bytes(updated.replace("\r\n", "\n").encode("utf-8"))
    hook_path.chmod(0o755)
    print(f"[kkmemo hook-repo] Installed non-blocking post-commit pulse hook at: {hook_path}")
    return 0


def _resolve_install_cli_bin(actual_root: Path, is_windows: Optional[bool] = None) -> Path:
    win = (os.name == "nt") if is_windows is None else bool(is_windows)
    if win and (actual_root / "kkmemo.cmd").exists():
        return actual_root / "kkmemo.cmd"
    kkmemo_bin = actual_root / "kkmemo"
    if not kkmemo_bin.exists() and (actual_root / "kkai").exists():
        return actual_root / "kkai"
    return kkmemo_bin


def _resolve_shell_rc_target(home_dir: Path, is_windows: Optional[bool] = None) -> Optional[Path]:
    win = (os.name == "nt") if is_windows is None else bool(is_windows)
    if win:
        if (home_dir / ".bashrc").exists():
            return home_dir / ".bashrc"
        return None
    if sys.platform == "darwin" or (home_dir / ".zshrc").exists():
        return home_dir / ".zshrc"
    return home_dir / ".bashrc"


def cmd_install(args: argparse.Namespace, repo_root: Path) -> int:
    raw_home_arg = getattr(args, "home_dir", None)
    explicit_home = bool(raw_home_arg)
    home_dir = Path(raw_home_arg or Path.home()).expanduser().resolve()
    actual_root = repo_root.resolve()
    is_probe = bool(getattr(args, "probe", False))

    sys_dir = actual_root / "99-system"
    config_path = sys_dir / "config.json"
    cfg: Dict[str, Any] = {}
    had_owner = False
    if config_path.is_file() and not config_path.is_symlink():
        try:
            cfg = json.loads(config_path.read_text(encoding="utf-8"))
            if not isinstance(cfg, dict):
                cfg = {}
            had_owner = bool(cfg.get("owner_name") or cfg.get("github_repo"))
        except Exception:
            cfg = {}

    if is_probe:
        detected_clients, harvestable_clients = _detect_installed_clients(home_dir, explicit_home=explicit_home)
        existing_owner = str(cfg.get("owner_name") or "").strip()
        existing_github_repo = str(cfg.get("github_repo") or "").strip()
        raw_ex_lang = str(cfg.get("language") or "").strip()
        existing_language = raw_ex_lang if (raw_ex_lang and raw_ex_lang.lower() != "auto") else ""
        if existing_language:
            san_ex_p, err_ex_p = _sanitize_language_arg(existing_language)
            inferred_lang = san_ex_p if (san_ex_p and not err_ex_p) else "en"
            lang_source = "existing_config"
        else:
            inferred_lang, lang_source = _infer_preferred_language(
                home_dir, allow_system_locale=(not explicit_home)
            )
        probe_out = {
            "version": VERSION,
            "os_platform": sys.platform,
            "detected_clients": detected_clients,
            "harvestable_clients": harvestable_clients,
            "inferred_language": inferred_lang,
            "language_source": lang_source,
            "existing_owner": existing_owner,
            "existing_github_repo": existing_github_repo,
            "existing_language": existing_language,
        }
        print(json.dumps(probe_out, ensure_ascii=False, indent=2))
        return 0

    kkmemo_bin = _resolve_install_cli_bin(actual_root)
    context_md = actual_root / "CONTEXT.md"
    agents_md = actual_root / "AGENTS.md"
    steward_md = actual_root / "00-lenses" / "steward.md"
    install_mode = (getattr(args, "mode", None) or "interactive").strip().lower()
    agent_name = (getattr(args, "agent", None) or "").strip()
    tz_arg = (getattr(args, "timezone", None) or "").strip()
    raw_lang_arg = getattr(args, "lang", None)
    raw_clients_arg = getattr(args, "clients", None)
    raw_harvest_arg = getattr(args, "harvest_sources", None)

    san_lang_arg: Optional[str] = None
    if raw_lang_arg is not None:
        san_lang_arg, lang_err = _sanitize_language_arg(raw_lang_arg)
        if lang_err or not san_lang_arg:
            print(lang_err or "[kkmemo install] Error: invalid --lang value.", file=sys.stderr)
            return 1

    clients_mode: Optional[str] = None
    parsed_clients: List[str] = []
    if raw_clients_arg is not None:
        clients_mode, parsed_clients, c_err = _parse_client_spec(
            raw_clients_arg, allow_same=False, harvest_only=False
        )
        if c_err or clients_mode is None:
            print(c_err or "[kkmemo install] Error: invalid --clients value.", file=sys.stderr)
            return 1

    harvest_mode: Optional[str] = None
    parsed_harvest: List[str] = []
    if raw_harvest_arg is not None:
        harvest_mode, parsed_harvest, h_err = _parse_client_spec(
            raw_harvest_arg, allow_same=True, harvest_only=True
        )
        if h_err or harvest_mode is None:
            print(h_err or "[kkmemo install] Error: invalid --harvest-sources value.", file=sys.stderr)
            return 1

    sys_dir.mkdir(parents=True, exist_ok=True)
    user_name = getattr(args, "name", None)
    github_repo = getattr(args, "github", None)
    is_legacy_pre = _is_legacy_zh_vault(actual_root, cfg) or bool(
        github_repo and str(github_repo).endswith("/KKAI")
    )
    detected_clients, _ = _detect_installed_clients(home_dir, explicit_home=explicit_home)

    is_interactive_tty = (
        install_mode == "interactive"
        and not had_owner
        and not explicit_home
        and not user_name
        and not github_repo
        and raw_clients_arg is None
        and raw_harvest_arg is None
        and not os.environ.get("CI")
        and sys.stdin.isatty()
        and sys.stdout.isatty()
    )

    if san_lang_arg:
        cfg["language"] = san_lang_arg
    else:
        existing_lang = str(cfg.get("language") or "").strip()
        if existing_lang and existing_lang.lower() != "auto":
            san_ex, err_ex = _sanitize_language_arg(existing_lang)
            cfg["language"] = san_ex if (san_ex and not err_ex) else "en"
        elif is_legacy_pre:
            cfg["language"] = "zh-CN"
        elif is_interactive_tty:
            inferred_tty_lang, _ = _infer_preferred_language(home_dir, allow_system_locale=True)
            cfg["language"] = _prompt_interactive_language(default_lang=inferred_tty_lang)
        else:
            inferred_auto_lang, _ = _infer_preferred_language(
                home_dir, allow_system_locale=(not explicit_home)
            )
            cfg["language"] = inferred_auto_lang

    tty_selected_clients: Optional[List[str]] = None
    tty_harvest_choice: Optional[str] = None
    if is_interactive_tty:
        tty_selected_clients, tty_harvest_choice = _prompt_interactive_clients_and_harvest(detected_clients)

    preferred_lang = str(cfg["language"])
    ui_skeleton = _ui_skeleton_from_lang(preferred_lang)
    is_en = ui_skeleton == "en"

    if user_name:
        cfg["owner_name"] = user_name
    if github_repo:
        cfg["github_repo"] = github_repo

    if tz_arg and tz_arg.lower() != "auto":
        if tz_arg.upper() == "UTC":
            cfg["timezone"] = "UTC"
        elif _resolve_iana_tz(tz_arg) is not None:
            cfg["timezone"] = tz_arg
        else:
            print(
                f"[kkmemo install] Warning: unrecognized timezone {tz_arg!r}; falling back to auto-detected timezone.",
                file=sys.stderr,
            )
            cfg["timezone"] = _detect_system_timezone()
    elif (
        str(cfg.get("timezone") or "").strip().lower() in ("", "auto")
        or not had_owner
    ):
        cfg["timezone"] = _detect_system_timezone()

    cfg["schema_version"] = SCHEMA_VERSION
    cfg.setdefault("language", preferred_lang)
    cfg.setdefault("timezone", _detect_system_timezone())
    cfg.setdefault("handoff_ttl_days", DEFAULT_HANDOFF_TTL_DAYS)
    cfg.setdefault("project_ttl_days", DEFAULT_PROJECT_TTL_DAYS)
    cfg.setdefault("inbox_ttl_days", DEFAULT_INBOX_TTL_DAYS)
    cfg.setdefault("handoff_immunity_floor", DEFAULT_HANDOFF_IMMUNITY_FLOOR)
    cfg.setdefault("project_immunity_floor", DEFAULT_PROJECT_IMMUNITY_FLOOR)
    cfg.setdefault("custom_scopes", [])
    cfg.setdefault("auto_harvest_on_sync", True)
    cfg.setdefault("auto_check_updates", True)
    cfg.setdefault("update_check_interval_days", DEFAULT_UPDATE_CHECK_INTERVAL_DAYS)
    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sub_name = str(user_name or cfg.get("owner_name") or "").strip()
    sub_repo = str(github_repo or cfg.get("github_repo") or "").strip()
    if sub_name in ("", "<YOUR_NAME>"):
        sub_name = ""
    if sub_repo in ("", "<YOUR_GITHUB_USER>/<YOUR_PRIVATE_REPO>", "<owner>/<repo>"):
        sub_repo = ""
    if sub_name or sub_repo:
        template_docs = [
            actual_root / "README.md",
            actual_root / "99-system" / "ONBOARDING.md",
            *sorted((actual_root / "01-state").glob("*.md")),
        ]
        for md_p in template_docs:
            if not md_p.is_file() or md_p.is_symlink():
                continue
            try:
                t = md_p.read_text(encoding="utf-8")
                new_t = t
                if sub_name:
                    new_t = new_t.replace("<YOUR_NAME>", sub_name)
                if sub_repo:
                    new_t = new_t.replace("<YOUR_GITHUB_USER>/<YOUR_PRIVATE_REPO>", sub_repo)
                    if md_p.name == "ONBOARDING.md":
                        new_t = new_t.replace("<owner>/<repo>", sub_repo)
                if new_t != t:
                    md_p.write_text(new_t, encoding="utf-8")
            except OSError:
                continue

    if getattr(args, "private_readme", False) or github_repo:
        eff_name = str(cfg.get("owner_name") or user_name or "Owner")
        eff_repo = str(cfg.get("github_repo") or github_repo or "<YOUR_GITHUB_USER>/<YOUR_PRIVATE_REPO>")
        (actual_root / "README.md").write_text(
            _render_private_readme(
                eff_name,
                eff_repo,
                kkmemo_path=str(kkmemo_bin),
                ui_skeleton=ui_skeleton,
                preferred_lang=preferred_lang,
            ),
            encoding="utf-8",
        )

    _cleanup_obsolete_templates_dir(actual_root)
    _normalize_lf_script(actual_root / "kkmemo")
    _normalize_lf_script(actual_root / "kkai")
    hook_path = _install_pre_commit_hook(actual_root)

    if (actual_root / ".git").exists():
        try:
            subprocess.run(["git", "config", "http.version", "HTTP/1.1"], cwd=actual_root, check=False)
            u_name = subprocess.run(
                ["git", "config", "user.name"],
                cwd=actual_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            ).stdout.strip()
            if not u_name:
                subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=actual_root, check=False)
                subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=actual_root, check=False)
        except Exception:
            pass

    if shutil.which("gh"):
        try:
            gh_env = {
                **os.environ,
                "HOME": str(home_dir),
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
            }
            st_res = subprocess.run(
                ["gh", "auth", "status"],
                cwd=actual_root,
                env=gh_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if st_res.returncode == 0:
                subprocess.run(
                    ["gh", "auth", "setup-git"],
                    cwd=actual_root,
                    env=gh_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=5,
                    check=False,
                )
        except Exception:
            pass

    if install_mode == "autonomous":
        eff_agent = agent_name or "steward-bot"
        steward_snippet = _render_autonomous_steward_snippet(
            eff_agent, kkmemo_bin, steward_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang
        )
        if agent_name and (cfg.get("owner_name") or user_name or github_repo):
            import socket
            h_slug = slugify(socket.gethostname().split(".")[0] or "server-host", max_len=24)
            cmd_remember(
                argparse.Namespace(
                    title="Connected Agents",
                    type="entity",
                    slug="connected-agents",
                    mode="upsert",
                    source="kkmemo-install",
                    tags="agents,roster",
                    content="",
                    file=None,
                    scope="general",
                    slot=[f"{h_slug}::{slugify(agent_name)}=autonomous-steward ({actual_root})"],
                    del_slot=[],
                    confirmed_by_user=True,
                    done=False,
                    untrusted=False,
                    new_scope=False,
                    now=None,
                ),
                actual_root,
            )
        idx_data = build_catalog_and_stats(actual_root)
        compile_hot_context(actual_root, idx_data)
        print("============================================================")
        print(f"  kkMemo Autonomous Steward Snippet (`--agent {eff_agent}`)")
        print("============================================================")
        print(steward_snippet)
        print("============================================================")
        print("  📌 Next: Persist the snippet above into your permanent agent instructions and run `./kkmemo sync --push`.")
        return 0

    shell_rc = _resolve_shell_rc_target(home_dir)
    kkmemo_bin = _resolve_install_cli_bin(actual_root)
    if shell_rc is not None:
        posix_bin = actual_root / "kkmemo"
        if not posix_bin.exists() and (actual_root / "kkai").exists():
            posix_bin = actual_root / "kkai"
        q_root = shlex.quote(actual_root.as_posix() if os.name == "nt" else str(actual_root))
        q_bin = shlex.quote(posix_bin.as_posix() if os.name == "nt" else str(kkmemo_bin))
        shell_lines = [
            f"export KKMEMO_HOME={q_root}",
            f"alias kkmemo={q_bin}",
            f'kkmemo-hook-repo() {{ {q_bin} hook-repo "${{1:-.}}"; }}',
        ]
        if (actual_root / "kkai").exists():
            leg_p = (actual_root / "kkai").resolve()
            q_legacy = shlex.quote(leg_p.as_posix() if os.name == "nt" else str(leg_p))
            shell_lines.extend([
                f"export KKAI_HOME={q_root}",
                f"alias kkai={q_legacy}",
                f'kkai-hook-repo() {{ {q_legacy} hook-repo "${{1:-.}}"; }}',
            ])
        shell_block = "\n".join(shell_lines)
        _upsert_marked_block(shell_rc, shell_block)

    codex_detected = "codex" in detected_clients
    claude_detected = "claude" in detected_clients
    cursor_detected = "cursor" in detected_clients
    windsurf_detected = "windsurf" in detected_clients
    opencode_detected = "opencode" in detected_clients
    dsh_detected = "dsh" in detected_clients
    agy_detected = "antigravity" in detected_clients
    t3_detected = "t3" in detected_clients

    saved_local_state = _load_local_state(actual_root)
    selective_mode = False
    selected_clients: List[str] = list(CANONICAL_CLIENTS)
    if raw_clients_arg is not None:
        if clients_mode == "all":
            selective_mode = False
            selected_clients = list(detected_clients)
        else:
            selective_mode = True
            selected_clients = list(parsed_clients)
    elif tty_selected_clients is not None:
        selective_mode = True
        selected_clients = list(tty_selected_clients)
    elif not explicit_home and isinstance(saved_local_state.get("connected_clients"), list):
        raw_reused = ",".join(str(x) for x in saved_local_state["connected_clients"]) or "none"
        r_mode, reused_c, r_err = _parse_client_spec(raw_reused, allow_same=False, harvest_only=False)
        if not r_err and r_mode is not None:
            selective_mode = True
            selected_clients = list(detected_clients) if r_mode == "all" else list(reused_c)

    selected_set: Set[str] = set(selected_clients)

    codex_agents: Optional[Path] = None
    if (not selective_mode and (codex_detected or bool(shutil.which("codex")) or explicit_home)) or (
        selective_mode and "codex" in selected_set
    ):
        codex_agents = home_dir / ".codex" / "AGENTS.md"
        _upsert_marked_block(
            codex_agents,
            _render_codex_hook(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
        )
    elif selective_mode:
        _remove_marked_block(home_dir / ".codex" / "AGENTS.md")

    claude_md: Optional[Path] = None
    if (not selective_mode and (claude_detected or bool(shutil.which("claude")) or explicit_home)) or (
        selective_mode and "claude" in selected_set
    ):
        claude_md = home_dir / ".claude" / "CLAUDE.md"
        _upsert_marked_block(
            claude_md,
            _render_claude_hook(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
        )
    elif selective_mode:
        _remove_marked_block(home_dir / ".claude" / "CLAUDE.md")

    dsh_agents: Optional[Path] = None
    if (not selective_mode and dsh_detected) or (selective_mode and "dsh" in selected_set):
        dsh_agents = home_dir / ".dsh" / "AGENTS.md"
        _upsert_marked_block(
            dsh_agents,
            _render_dsh_hook(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
        )
    elif selective_mode:
        _remove_marked_block(home_dir / ".dsh" / "AGENTS.md")

    cursor_mdc: Optional[Path] = None
    cursor_mcp: Optional[Path] = None
    if (not selective_mode and cursor_detected) or (selective_mode and "cursor" in selected_set):
        (home_dir / ".cursor" / "rules" / "kkai-memory.mdc").unlink(missing_ok=True)
        cursor_mdc = home_dir / ".cursor" / "rules" / "kkmemo.mdc"
        cursor_mdc.parent.mkdir(parents=True, exist_ok=True)
        cursor_mdc.write_text(
            _render_cursor_mdc(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
            encoding="utf-8",
        )
        cursor_mcp = home_dir / ".cursor" / "mcp.json"
        _merge_cursor_mcp_config(cursor_mcp, kkmemo_bin, repo_root=actual_root)
    elif selective_mode:
        _unwire_cursor_client(home_dir)

    windsurf_rules: Optional[Path] = None
    windsurf_mcp: Optional[Path] = None
    if (not selective_mode and windsurf_detected) or (selective_mode and "windsurf" in selected_set):
        windsurf_rules = home_dir / ".codeium" / "windsurf" / "memories" / "global_rules.md"
        _upsert_marked_block(
            windsurf_rules,
            _render_windsurf_rule(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
        )
        windsurf_mcp = home_dir / ".codeium" / "windsurf" / "mcp_config.json"
        _merge_cursor_mcp_config(windsurf_mcp, kkmemo_bin, repo_root=actual_root)
    elif selective_mode:
        _unwire_windsurf_client(home_dir)

    opencode_agents: Optional[Path] = None
    opencode_cfg: Optional[Path] = None
    if (not selective_mode and opencode_detected) or (selective_mode and "opencode" in selected_set):
        opencode_agents = home_dir / ".config" / "opencode" / "AGENTS.md"
        _upsert_marked_block(
            opencode_agents,
            _render_opencode_rule(kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang),
        )
        opencode_cfg = home_dir / ".config" / "opencode" / "opencode.json"
        _merge_opencode_mcp_config(opencode_cfg, kkmemo_bin, repo_root=actual_root)
    elif selective_mode:
        _unwire_opencode_client(home_dir)

    def _write_agy_plugin_bundle(target_plugin_dir: Path) -> None:
        (target_plugin_dir / "rules").mkdir(parents=True, exist_ok=True)
        plug_desc = "kkMemo — Unified Cross-AI Memory Hub: role-adaptive views, playbooks & task guides, automation locks, and 12 native MCP tools."
        plug_prompts = [
            "Read my memory and summarize active projects",
            "Review inbox candidate rules",
            "Search past memory about a project",
        ]
        (target_plugin_dir / "plugin.json").write_text(
            json.dumps(
                {
                    "name": "kkmemo",
                    "displayName": "kkMemo Unified Memory",
                    "description": plug_desc,
                    "version": VERSION,
                    "suggestedPrompts": plug_prompts,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (target_plugin_dir / "rules" / "AGENTS.md").write_text(
            _render_antigravity_rule(
                kkmemo_bin, context_md, agents_md, ui_skeleton=ui_skeleton, preferred_lang=preferred_lang
            )
            + "\n",
            encoding="utf-8",
        )
        (target_plugin_dir / "mcp_config.json").write_text(
            json.dumps(
                {
                    "mcpServers": {
                        "kkmemo": _build_mcp_server_entry(actual_root, kkmemo_bin),
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (target_plugin_dir / "README.md").write_text(
            f"# kkMemo Unified Memory Plugin\n\n"
            f"Automatically connects Google Antigravity / T3 Code to your unified kkMemo memory repository at `{actual_root}`.\n"
            f"- **Always-on Smart Rule**: `rules/AGENTS.md`\n"
            f"- **Bundled MCP Server**: `kkmemo` (`{kkmemo_bin} mcp`, 12 tools)\n",
            encoding="utf-8",
        )
        host_cfg_path = target_plugin_dir.parent.parent / "config.json"
        host_cfg: Dict[str, Any] = {}
        if host_cfg_path.exists():
            try:
                loaded_hc = json.loads(host_cfg_path.read_text(encoding="utf-8"))
                if isinstance(loaded_hc, dict):
                    host_cfg = loaded_hc
            except Exception:
                host_cfg = {}
        legacy_plug_dir = target_plugin_dir.parent / "kkai-memory"
        if legacy_plug_dir.exists() and not legacy_plug_dir.is_symlink():
            shutil.rmtree(legacy_plug_dir, ignore_errors=True)
        plugins_map = host_cfg.get("plugins")
        if not isinstance(plugins_map, dict):
            plugins_map = {}
            host_cfg["plugins"] = plugins_map
        plugins_map.pop("kkai-memory", None)
        existing_entry = plugins_map.get("kkmemo")
        if not isinstance(existing_entry, dict):
            existing_entry = {}
        existing_entry["enabled"] = True
        plugins_map["kkmemo"] = existing_entry
        host_cfg_path.parent.mkdir(parents=True, exist_ok=True)
        host_cfg_path.write_text(json.dumps(host_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    agy_plugin_dir: Optional[Path] = None
    if (not selective_mode and agy_detected) or (selective_mode and "antigravity" in selected_set):
        agy_plugin_dir = home_dir / ".gemini" / "config" / "plugins" / "kkmemo"
        _write_agy_plugin_bundle(agy_plugin_dir)
    elif selective_mode:
        _unwire_agy_plugin_bundle(home_dir / ".gemini" / "config" / "plugins" / "kkmemo")

    t3_plugin_count = 0
    t3_agy_root = home_dir / ".t3" / "userdata" / "providers" / "antigravity"
    t3_wired = False
    if (not selective_mode) or ("t3" in selected_set):
        if t3_agy_root.exists():
            for prov_inst in sorted(t3_agy_root.iterdir()):
                if prov_inst.is_dir() and not prov_inst.is_symlink():
                    _write_agy_plugin_bundle(prov_inst / "config" / "plugins" / "kkmemo")
                    t3_plugin_count += 1
        t3_wired = t3_detected if (not selective_mode) else True
    else:
        if t3_agy_root.exists():
            for prov_inst in sorted(t3_agy_root.iterdir()):
                if prov_inst.is_dir() and not prov_inst.is_symlink():
                    _unwire_agy_plugin_bundle(prov_inst / "config" / "plugins" / "kkmemo")

    local_state_updates: Dict[str, Any] = {}
    if raw_clients_arg is not None or tty_selected_clients is not None:
        eff_conn_list = list(detected_clients) if (raw_clients_arg is not None and clients_mode == "all") else list(selected_clients)
        local_state_updates["connected_clients"] = eff_conn_list
    else:
        eff_conn_list = list(selected_clients) if selective_mode else list(detected_clients)

    if raw_harvest_arg is not None:
        if harvest_mode == "none":
            local_state_updates["harvest_sources"] = []
        elif harvest_mode == "all":
            local_state_updates["harvest_sources"] = list(HARVESTABLE_CLIENTS)
        elif harvest_mode == "same":
            local_state_updates["harvest_sources"] = [c for c in eff_conn_list if c in HARVESTABLE_CLIENTS]
        else:
            local_state_updates["harvest_sources"] = list(parsed_harvest)
    elif raw_clients_arg is not None:
        if clients_mode == "all":
            local_state_updates["harvest_sources"] = list(HARVESTABLE_CLIENTS)
        else:
            local_state_updates["harvest_sources"] = [c for c in eff_conn_list if c in HARVESTABLE_CLIENTS]
    elif tty_harvest_choice is not None:
        if tty_harvest_choice == "skip":
            local_state_updates["harvest_sources"] = []
        else:
            local_state_updates["harvest_sources"] = [c for c in eff_conn_list if c in HARVESTABLE_CLIENTS]

    if local_state_updates:
        _save_local_state_updates(actual_root, local_state_updates)

    active_client_flags: Dict[str, bool] = (
        {
            "codex": bool(codex_agents),
            "claude": bool(claude_md),
            "cursor": bool(cursor_mdc),
            "windsurf": bool(windsurf_rules),
            "opencode": bool(opencode_agents),
            "antigravity": bool(agy_plugin_dir),
            "t3": t3_wired,
            "dsh": bool(dsh_agents),
        }
        if selective_mode
        else {
            "codex": codex_detected,
            "claude": claude_detected,
            "cursor": cursor_detected,
            "windsurf": windsurf_detected,
            "opencode": opencode_detected,
            "antigravity": agy_detected,
            "t3": t3_detected,
            "dsh": dsh_detected,
        }
    )

    detected_labels = [label for cid, label in CLIENT_DISPLAY_ORDER if active_client_flags.get(cid)]
    detected_summary = (
        " / ".join(detected_labels)
        if detected_labels
        else "Standalone CLI (re-run ./kkmemo install after installing Desktop AI tools)"
    )

    # Auto-register connected local agents into `Connected Agents` entity roster (and prune unwired slots)
    if ((cfg.get("owner_name") or user_name or github_repo) and not explicit_home) or (
        raw_clients_arg is not None
    ) or is_interactive_tty:
        cfg["auto_harvest_on_sync"] = True
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        host_slug = _get_local_host_slug()

        slot_defs: Tuple[Tuple[str, str, str], ...] = (
            ("codex", "codex", "~/.codex/AGENTS.md (Desktop & CLI Hook)"),
            ("claude", "claude-code", "~/.claude/CLAUDE.md (Single-Scribe Hook)"),
            ("cursor", "cursor", "~/.cursor/rules/kkmemo.mdc + mcp.json (Rule + MCP)"),
            ("windsurf", "windsurf", "~/.codeium/windsurf/memories/global_rules.md + mcp_config.json (Rule + MCP)"),
            ("opencode", "opencode", "~/.config/opencode/AGENTS.md + opencode.json (Rule + MCP + SQLite Harvest)"),
            ("dsh", "deepseek-harness", "~/.dsh/AGENTS.md (Multi-Bot Single-Scribe)"),
            ("antigravity", "antigravity", "~/.gemini/config/plugins/kkmemo (Plugin + MCP)"),
            ("t3", "t3-code", "~/.t3/userdata/providers (Plugin + Auto-Harvest)"),
        )
        auto_slots: List[str] = []
        stale_slots: List[str] = []
        for cid, slot_suffix, slot_desc in slot_defs:
            if active_client_flags.get(cid):
                auto_slots.append(f"{host_slug}::{slot_suffix}={slot_desc}")
            elif selective_mode:
                stale_slots.append(f"{host_slug}::{slot_suffix}")

        if auto_slots:
            roster_content = (
                "Registry of AI agents and client entrypoints connected to this kkMemo vault across devices."
            )
            roster_ns = argparse.Namespace(
                title="Connected Agents",
                type="entity",
                slug="connected-agents",
                mode="upsert",
                source="kkmemo-install",
                tags="agents,roster",
                content=roster_content,
                file=None,
                scope="general",
                slot=auto_slots,
                del_slot=stale_slots,
                confirmed_by_user=True,
                done=False,
                untrusted=False,
                new_scope=False,
                now=None,
            )
            cmd_remember(roster_ns, actual_root)
        elif stale_slots:
            ent_file = actual_root / "01-state" / "entities.md"
            if ent_file.is_file() and "Connected Agents" in ent_file.read_text(encoding="utf-8", errors="ignore"):
                cmd_slot(
                    argparse.Namespace(
                        target="connected-agents",
                        set_slot=[],
                        del_slot=stale_slots,
                        type="entity",
                        scope="general",
                        source="kkmemo-install",
                        now=None,
                    ),
                    actual_root,
                )

    if tty_harvest_choice in ("14d", "all"):
        tty_srcs = local_state_updates.get("harvest_sources") or []
        if tty_srcs:
            cmd_harvest(
                argparse.Namespace(
                    codex=False,
                    dsh=False,
                    claude=False,
                    opencode=False,
                    antigravity=False,
                    t3=False,
                    all_local=False,
                    sources=",".join(tty_srcs),
                    all_time=(tty_harvest_choice == "all"),
                    chatgpt=None,
                    codex_dir=None,
                    dsh_dir=None,
                    claude_dir=None,
                    opencode_dir=None,
                    antigravity_dir=None,
                    t3_dir=None,
                    home_dir=str(home_dir),
                    since_days=14,
                    dry_run=False,
                    quiet=False,
                    skip_recompile=True,
                ),
                actual_root,
            )

    idx_data = build_catalog_and_stats(actual_root)
    compile_hot_context(actual_root, idx_data)

    print("============================================================")
    print(f"  kkMemo v{VERSION} Setup Complete! (./kkmemo install)")
    print("============================================================")
    print(f"  Active kkMemo Path : {actual_root}")
    print(f"  Owner Language   : {preferred_lang}")
    print(f"  Owner Timezone   : {cfg.get('timezone', DEFAULT_TIMEZONE)}")
    if shell_rc is not None:
        print(f"  Shell Config     : {shell_rc} (KKMEMO_HOME, alias kkmemo, kkmemo-hook-repo)")
    else:
        print(f"  Shell Config     : Windows native CLI ({kkmemo_bin}; skipped ~/.bashrc — PowerShell/CMD ready)")
    if codex_agents:
        print(f"  Codex Hook       : {codex_agents}")
    if claude_md:
        print(f"  Claude Code Hook : {claude_md}")
    if cursor_mdc and cursor_mcp:
        print(f"  Cursor IDE       : {cursor_mdc} + {cursor_mcp} (Rule + MCP)")
    if windsurf_rules and windsurf_mcp:
        print(f"  Windsurf IDE     : {windsurf_rules} + {windsurf_mcp} (Rule + MCP)")
    if opencode_agents and opencode_cfg:
        print(f"  OpenCode         : {opencode_agents} + {opencode_cfg} (Rule + MCP + SQLite Harvest)")
    if dsh_agents:
        print(f"  DeepSeek Hook    : {dsh_agents}")
    if agy_plugin_dir:
        print(f"  Antigravity Plug : {agy_plugin_dir} (rules/AGENTS.md + MCP)")
    if t3_wired and t3_detected:
        print(f"  T3 Code          : {home_dir / '.t3' / 'userdata'} ({t3_plugin_count} ACP plugin bundle(s) + Auto-Harvest)")
    if hook_path:
        print(f"  Git Pre-Commit   : {hook_path} (Zero-Secret Guardrail)")
    print(f"  Global Summary   : {context_md}")
    print("------------------------------------------------------------")
    eff_repo_val = str(cfg.get("github_repo") or github_repo or "").strip()
    print("  💡 Next Steps & Optional Features (see 99-system/ONBOARDING.md):")
    print("     - Import Local AI Chats : ./kkmemo harvest --all-local --since-days 365 (or --sources <csv> --all-time)")
    print("     - Import ChatGPT Export : ./kkmemo harvest --chatgpt <export.zip>")
    print("     - Selective Client Wire : ./kkmemo install --clients <claude,codex,cursor,windsurf,opencode,antigravity,t3,dsh|none>")
    print("     - 24/7 Autonomous Agent : ./kkmemo install --mode autonomous --agent <name>")
    print("     - Repo Post-Commit Hook : kkmemo-hook-repo /path/to/project")
    repo_url_hint = (
        f" (GitHub private vault: https://github.com/{eff_repo_val})"
        if (eff_repo_val and "<" not in eff_repo_val)
        else ""
    )
    print("------------------------------------------------------------")
    print("[AI Assistant Relay Guide — present these 4 points concisely in the user's conversation language]:")
    print(f"  1. Ready: Private memory vault deployed at {actual_root}{repo_url_hint} (Preferred Language: {preferred_lang}) and connected to Desktop AI & coding tools ({detected_summary}).")
    print("  2. Send Ready-to-Copy Setup Prompts Directly in Chat (with the user's repo pre-filled — do NOT just point to file paths):")
    print("     - Chat AI Apps (ChatGPT / Claude / Gemini): paste the GitHub Connector snippet from 99-system/ONBOARDING.md §4.2 (with exact settings paths: ChatGPT Settings -> Behavior + manual https://github.com/apps/chatgpt-codex-connector install; Claude Project Instructions; Gemini Settings -> Personal Intelligence -> Instructions for Gemini; plus §4.3 online-notebook fallback only if GitHub is unsupported);")
    print("     - Another PC / Desktop AI & 24/7 Bots (OpenClaw / Muse): paste the concise Scenario A / B prompt from the private README.md.")
    print("  3. First-Time Memory Import (imported transcripts stay intact in their original language — pick any that apply):")
    print("     - 1) Desktop AI chats: run ./kkmemo harvest --all-local --since-days 365 (or --sources <csv> --all-time) to auto-import past sessions;")
    print('     - 2) Previous Chat AI memory (ChatGPT / Claude / Gemini): say "Help me export memory from my old AI" to get the copy-paste extraction prompt;')
    print("     - 3) Official ChatGPT archive: run ./kkmemo harvest --chatgpt <export.zip> to import your full history.")
    print("  4. Everyday Natural Usage & On-Demand New-Client Prompts (intent examples, NOT fixed commands):")
    print("     - Work normally; confirmed decisions and parameter changes are saved automatically in-turn;")
    print('     - Ask naturally anytime — e.g., "Remember this: ...", "Read my memory and pick up where we left off", "Search past memory about ...", "Review inbox", or "Give me the memory setup prompt for Gemini / ChatGPT / a new PC / Muse" (any connected AI reads 99-system/ONBOARDING.md & private README to output ready-to-paste instructions).')
    print("============================================================")
    return 0


def cmd_upgrade_engine(args: argparse.Namespace, repo_root: Path) -> int:
    import tempfile
    import time

    if getattr(args, "disable_check", False):
        return _set_update_check_enabled(repo_root, False)
    if getattr(args, "enable_check", False):
        return _set_update_check_enabled(repo_root, True)

    cfg_cur = _load_repo_config(repo_root)
    explicit_repo = (getattr(args, "repo_url", None) or "").strip()
    cfg_upstream = str(cfg_cur.get("upstream_repo") or "").strip()
    upstream_url = explicit_repo or cfg_upstream or DEFAULT_UPSTREAM_REPO

    if getattr(args, "check", False):
        latest_tag = _fetch_latest_upstream_tag(repo_root, upstream_url, timeout_sec=10)
        if not latest_tag:
            print(
                f"[kkmemo upgrade-engine] Error: unable to reach upstream repository: {upstream_url}",
                file=sys.stderr,
            )
            return 1
        latest_ver = latest_tag.lstrip("vV")
        _save_local_state_updates(
            repo_root,
            {
                "last_update_check_epoch": time.time(),
                "last_update_check_fail_epoch": 0,
                "latest_upstream_version": latest_ver,
            },
        )
        cur_t = _parse_semver_tuple(VERSION)
        lat_t = _parse_semver_tuple(latest_ver)
        if cur_t and lat_t and lat_t > cur_t:
            print(
                f"[kkmemo upgrade-engine] Update available: v{VERSION} -> {latest_tag} "
                f"(https://github.com/intelKANG/kkMemo/releases/tag/{latest_tag}). "
                "Run './kkmemo upgrade-engine && ./kkmemo sync --push' to upgrade."
            )
        else:
            print(
                f"[kkmemo upgrade-engine] Already up to date (current: v{VERSION}, latest upstream: {latest_tag})."
            )
        return 0

    raw_src = getattr(args, "source_dir", None)
    tmp_dir: Optional[Path] = None
    target_tag = (getattr(args, "tag", None) or "").strip()
    source_label = ""
    try:
        if raw_src:
            src_root = Path(raw_src).expanduser().resolve()
            source_label = str(src_root)
        else:
            if not explicit_repo and not cfg_upstream and _is_upstream_template_repo(_get_origin_url(repo_root)):
                print("[kkmemo upgrade-engine] This repository is the upstream kkMemo template itself; nothing to upgrade.")
                return 0
            if not target_tag:
                latest_tag = _fetch_latest_upstream_tag(repo_root, upstream_url, timeout_sec=15)
                if latest_tag:
                    lat_t = _parse_semver_tuple(latest_tag)
                    cur_t = _parse_semver_tuple(VERSION)
                    if lat_t and cur_t and lat_t <= cur_t and not getattr(args, "force", False):
                        _save_local_state_updates(
                            repo_root,
                            {
                                "last_update_check_epoch": time.time(),
                                "last_update_check_fail_epoch": 0,
                                "latest_upstream_version": latest_tag.lstrip("vV"),
                            },
                        )
                        print(
                            f"[kkmemo upgrade-engine] Already up to date (current: v{VERSION}, latest upstream: {latest_tag}). "
                            "Pass --force to reinstall."
                        )
                        return 0
                    target_tag = latest_tag

            tmp_dir = Path(tempfile.mkdtemp(prefix="kkmemo_upgrade_"))
            src_root = tmp_dir / "src"
            clone_cmd = ["git", "clone", "--depth", "1"]
            if target_tag:
                clone_cmd.extend(["--branch", target_tag, "--single-branch"])
            clone_cmd.extend([upstream_url, str(src_root)])
            git_env = _get_git_env(repo_root)
            git_env["GIT_TERMINAL_PROMPT"] = "0"
            try:
                c_res = subprocess.run(
                    clone_cmd,
                    cwd=repo_root,
                    env=git_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                    check=False,
                )
            except Exception as exc:
                print(
                    f"[kkmemo upgrade-engine] Error: failed to clone upstream {upstream_url}: {exc}",
                    file=sys.stderr,
                )
                return 1
            if c_res.returncode != 0:
                err_msg = (c_res.stderr or c_res.stdout or "").strip()
                print(
                    f"[kkmemo upgrade-engine] Error: failed to clone upstream {upstream_url}: {err_msg}",
                    file=sys.stderr,
                )
                return 1
            source_label = f"{upstream_url}@{target_tag}" if target_tag else upstream_url

        if not src_root.exists() or not (src_root / "99-system" / "scripts" / "kkmemo_cli.py").exists():
            print(
                f"[kkmemo upgrade-engine] Error: invalid upstream kkMemo directory: {src_root}",
                file=sys.stderr,
            )
            return 1
        if src_root == repo_root.resolve():
            print("[kkmemo upgrade-engine] Source and target are identical; nothing to copy.")
            return 0

        copied: List[str] = []
        file_whitelist = [
            "kkmemo",
            "kkmemo.cmd",
            "99-system/INSTALL.md",
            "99-system/ONBOARDING.md",
            "AGENTS.md",
            "CLAUDE.md",
            ".cursorrules",
            ".gitignore",
        ]
        for rel in file_whitelist:
            s_file = src_root / rel
            if s_file.is_file() and not s_file.is_symlink():
                d_file = repo_root / rel
                d_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_file, d_file, follow_symlinks=False)
                if rel == "kkmemo":
                    _normalize_lf_script(d_file)
                copied.append(rel)

        # Remove obsolete pre-v1.4 duplicate template directory on upgraded vaults
        _cleanup_obsolete_templates_dir(repo_root, require_install_md=False)

        wf_src = src_root / ".github" / "workflows"
        if wf_src.is_dir() and not wf_src.is_symlink():
            wf_dst = repo_root / ".github" / "workflows"
            wf_dst.mkdir(parents=True, exist_ok=True)
            for wf_f in sorted(wf_src.glob("*.yml")):
                if wf_f.name == "ci.yml":
                    continue
                if wf_f.is_file() and not wf_f.is_symlink():
                    shutil.copy2(wf_f, wf_dst / wf_f.name, follow_symlinks=False)
                    copied.append(f".github/workflows/{wf_f.name}")

        docs_src = src_root / "docs"
        if docs_src.is_dir() and not docs_src.is_symlink():
            docs_dst = repo_root / "docs"
            if not docs_dst.is_symlink():
                for root_dir, dirs, files in os.walk(docs_src, followlinks=False):
                    dirs[:] = [d for d in dirs if not (Path(root_dir) / d).is_symlink()]
                    rel_sub = Path(root_dir).relative_to(docs_src)
                    for fname in sorted(files):
                        if not fname.endswith(".md"):
                            continue
                        s_doc = Path(root_dir) / fname
                        if s_doc.is_symlink():
                            continue
                        d_doc = docs_dst / rel_sub / fname
                        d_doc.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(s_doc, d_doc, follow_symlinks=False)
                        copied.append((Path("docs") / rel_sub / fname).as_posix())

        scripts_src = src_root / "99-system" / "scripts"
        scripts_dst = repo_root / "99-system" / "scripts"
        if scripts_src.is_dir() and not scripts_src.is_symlink():
            for root_dir, dirs, files in os.walk(scripts_src, followlinks=False):
                dirs[:] = [d for d in dirs if d != "__pycache__" and not (Path(root_dir) / d).is_symlink()]
                rel_sub = Path(root_dir).relative_to(scripts_src)
                for fname in files:
                    if fname.endswith((".pyc", ".pyo")):
                        continue
                    s_p = Path(root_dir) / fname
                    if s_p.is_symlink():
                        continue
                    d_p = scripts_dst / rel_sub / fname
                    d_p.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(s_p, d_p, follow_symlinks=False)
                    copied.append((Path("99-system/scripts") / rel_sub / fname).as_posix())

        # Clean legacy workflow & ephemeral cache files when upgrading older KKAI private vaults
        old_wf = repo_root / ".github" / "workflows" / "kkai-auto-compile.yml"
        if old_wf.exists():
            old_wf.unlink(missing_ok=True)
        sys_dst = repo_root / "99-system"
        if sys_dst.exists():
            for stale_p in list(sys_dst.glob(".kkai_fts.db*")) + [
                sys_dst / ".kkai_local_state.json",
                sys_dst / ".kkai.lock",
            ]:
                if stale_p.exists() and not stale_p.is_symlink():
                    stale_p.unlink(missing_ok=True)

        # Preserve `./kkai` executable & `kkai_cli.py` hot-reload shim ONLY if target vault already used `./kkai`
        legacy_bin = repo_root / "kkai"
        if legacy_bin.exists() and not legacy_bin.is_symlink():
            shutil.copy2(repo_root / "kkmemo", legacy_bin, follow_symlinks=False)
            _normalize_lf_script(legacy_bin)
            copied.append("kkai (legacy compatibility alias)")
            legacy_py = scripts_dst / "kkai_cli.py"
            if legacy_py.exists() and not legacy_py.is_symlink():
                legacy_py.write_text(
                    "#!/usr/bin/env python3\n"
                    "# Auto-generated legacy import shim -> kkmemo_cli.py\n"
                    "from kkmemo_cli import *  # noqa: F401,F403\n"
                    "import kkmemo_cli as _m\n"
                    "if __name__ == '__main__':\n"
                    "    raise SystemExit(_m.main())\n",
                    encoding="utf-8",
                )

        # Ensure 4-folder directories & `01-state/automations.md` exist WITHOUT overwriting user data!
        for d in ("00-lenses", "01-state/projects", "02-playbooks", "03-episodes", "04-inbox"):
            d_path = repo_root / d
            d_path.mkdir(parents=True, exist_ok=True)
            keep = d_path / ".gitkeep"
            if d != "01-state/projects" or not any(d_path.glob("*.md")):
                if not keep.exists() and not any(d_path.iterdir()):
                    keep.touch()

        dst_auto = repo_root / "01-state" / "automations.md"
        src_auto = src_root / "01-state" / "automations.md"
        if not dst_auto.exists():
            if src_auto.is_file() and not src_auto.is_symlink():
                dst_auto.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_auto, dst_auto, follow_symlinks=False)
            else:
                now_dt = _effective_now(None, repo_root)
                _ensure_automations_file(dst_auto, now_dt.strftime("%Y-%m-%d"), _iso_ts(now_dt))
            copied.append("01-state/automations.md (initialized)")

        dst_cfg = repo_root / "99-system" / "config.json"
        if dst_cfg.exists() and not dst_cfg.is_symlink():
            try:
                c_obj = json.loads(dst_cfg.read_text(encoding="utf-8"))
                if isinstance(c_obj, dict):
                    c_obj["schema_version"] = SCHEMA_VERSION
                    c_obj.setdefault("language", "zh-CN" if _is_legacy_zh_vault(repo_root, c_obj) else "en")
                    c_obj.setdefault("timezone", "auto")
                    c_obj.setdefault("auto_harvest_on_sync", True)
                    c_obj.setdefault("auto_check_updates", True)
                    c_obj.setdefault("update_check_interval_days", DEFAULT_UPDATE_CHECK_INTERVAL_DAYS)
                    c_obj.setdefault("handoff_ttl_days", DEFAULT_HANDOFF_TTL_DAYS)
                    c_obj.setdefault("project_ttl_days", DEFAULT_PROJECT_TTL_DAYS)
                    c_obj.setdefault("inbox_ttl_days", DEFAULT_INBOX_TTL_DAYS)
                    c_obj.setdefault("handoff_immunity_floor", DEFAULT_HANDOFF_IMMUNITY_FLOOR)
                    c_obj.setdefault("project_immunity_floor", DEFAULT_PROJECT_IMMUNITY_FLOOR)
                    c_obj.setdefault("custom_scopes", [])
                    dst_cfg.write_text(json.dumps(c_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except Exception:
                pass

        upgraded_cli = repo_root / "99-system" / "scripts" / "kkmemo_cli.py"
        if upgraded_cli.is_file() and not upgraded_cli.is_symlink():
            subprocess.run(
                [sys.executable, str(upgraded_cli), "--repo-root", str(repo_root), "compile"],
                cwd=repo_root,
                check=True,
            )
        elif (repo_root / "kkmemo").exists() and os.name != "nt":
            subprocess.run([str(repo_root / "kkmemo"), "compile"], cwd=repo_root, check=True)
        else:
            idx_data = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_data)

        st_updates: Dict[str, Any] = {
            "last_update_check_epoch": time.time(),
            "last_update_check_fail_epoch": 0,
        }
        if target_tag and _parse_semver_tuple(target_tag):
            clean_v = target_tag.lstrip("vV")
            st_updates["latest_upstream_version"] = clean_v
            st_updates["notified_update_version"] = clean_v
        _save_local_state_updates(repo_root, st_updates)

        print(
            f"[kkmemo upgrade-engine] Upgraded {len(copied)} engine file(s) from {source_label} "
            "(user data 01~04, config.json & README untouched)."
        )
        return 0
    finally:
        if tmp_dir is not None:
            _rmtree_force(tmp_dir)


# ---------------------------------------------------------------------------
# Zero-Data-Loss 3-Way Git Merge & CRDT Conflict Resolution
# ---------------------------------------------------------------------------

def _git_show_stage(repo_root: Path, stage: int, rel_path: str) -> str:
    res = subprocess.run(
        ["git", "show", f":{stage}:{rel_path}"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    return res.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n") if res.returncode == 0 else ""


def _parse_handoff_parts(text: str) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]], List[str]]:
    ws_rows: List[Tuple[str, str]] = []
    task_rows: List[Tuple[str, str]] = []

    m_sec1 = re.search(
        rf"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+{HISTORY_HEADING_ALT}|\Z)",
        text,
    )
    if m_sec1:
        for ln in m_sec1.group(1).splitlines():
            s = ln.strip()
            if _is_workstream_header_or_empty(s):
                continue
            cols = _split_md_table_row(s)
            if cols:
                key = re.sub(r"[*`]", "", cols[0]).strip().lower()
                if key:
                    ws_rows.append((key, s))

    m_sec2 = re.search(r"##\s+2\.[^\n]*\n+([\s\S]*?)(?=\n##\s+(?!2\.)|\Z)", text)
    if m_sec2:
        for ln in m_sec2.group(1).splitlines():
            pt = _parse_task_row(ln)
            if pt and pt["id"]:
                task_rows.append((pt["id"].lower(), _format_task_row(pt)))

    _, hist_rows = _split_history_table(text)
    return ws_rows, task_rows, hist_rows


def _three_way_dict_merge(
    base_items: List[Tuple[str, str]],
    upstream_items: List[Tuple[str, str]],
    local_items: List[Tuple[str, str]],
) -> Tuple[List[str], bool]:
    base_map = dict(base_items)
    up_map = dict(upstream_items)
    loc_map = dict(local_items)
    merged: Dict[str, str] = {}
    order: List[str] = []
    had_conflict = False

    for k, v in upstream_items:
        if k in base_map and k not in loc_map and v == base_map[k]:
            # Deleted cleanly on local while untouched on upstream
            continue
        merged[k] = v
        order.append(k)

    for k, loc_v in local_items:
        if k not in up_map:
            if k in base_map and loc_v == base_map[k]:
                # Deleted cleanly on upstream while untouched on local
                continue
            merged[k] = loc_v
            order.insert(0, k)
        else:
            b_v = base_map.get(k)
            u_v = up_map.get(k)
            if loc_v == u_v or loc_v == b_v:
                continue
            if u_v == b_v:
                merged[k] = loc_v
            else:
                had_conflict = True
    return [merged[k] for k in order if k in merged], had_conflict


def _nudge_monotonic_rank(nudge_state: str) -> Tuple[int, str, int]:
    ns = (nudge_state or "nudges:0/2").strip()
    ns_l = ns.lower()
    if ns_l == "muted":
        return (3, "9999-99-99", 99)
    if ns_l.startswith("snooze:"):
        return (2, ns.split(":", 1)[1].strip(), 0)
    return (1, "", _nudge_count_from_state(ns))


def _merge_tasks_crdt(
    base_tasks: List[Tuple[str, str]],
    u_tasks: List[Tuple[str, str]],
    l_tasks: List[Tuple[str, str]],
    combined_hist: List[str],
) -> Tuple[List[str], bool]:
    """
    CRDT Monotonic Merge for Section 2 Schedule & Tasks Queue:
    - Respects `[待办完结]` / `[到期自动归档]` / `[Task Completed]` / `[Auto-Expired]` deletions in history even if concurrently nudged.
    - Merges `nudge_state` monotonically (`muted` > `snooze:latest` > `nudges:max(N)/2`), never un-muting!
    """
    base_map = dict(base_tasks)
    up_map = dict(u_tasks)
    loc_map = dict(l_tasks)
    had_conflict = False

    def _is_completed_in_hist(task_key: str) -> bool:
        for hr in combined_hist:
            hr_l = hr.lower()
            if task_key in hr_l and any(
                tag in hr
                for tag in ("[待办完结]", "[到期自动归档]", "[Task Completed]", "[Auto-Expired]")
            ):
                return True
        return False

    order: List[str] = []
    for k, _ in l_tasks:
        if k not in up_map and k not in order:
            order.append(k)
    for k, _ in u_tasks:
        if k not in order:
            order.append(k)

    merged_rows: List[str] = []
    for k in order:
        in_b = k in base_map
        in_u = k in up_map
        in_l = k in loc_map

        if (not in_u or not in_l) and _is_completed_in_hist(k):
            continue
        if in_b and not in_u and in_l and loc_map[k] == base_map[k]:
            continue
        if in_b and not in_l and in_u and up_map[k] == base_map[k]:
            continue

        if in_u and not in_l:
            merged_rows.append(up_map[k])
            continue
        if in_l and not in_u:
            merged_rows.append(loc_map[k])
            continue

        u_t = _parse_task_row(up_map[k])
        l_t = _parse_task_row(loc_map[k])
        b_t = _parse_task_row(base_map[k]) if in_b else None
        if not u_t or not l_t:
            merged_rows.append(up_map[k])
            continue

        best_nudge = max([u_t["nudge_state"], l_t["nudge_state"]], key=_nudge_monotonic_rank)
        merged_t: Dict[str, str] = {"id": u_t["id"], "nudge_state": best_nudge}
        for fld in ("title", "kind", "steward", "expires", "content"):
            u_val = u_t[fld]
            l_val = l_t[fld]
            b_val = b_t[fld] if b_t else None
            if u_val == l_val:
                merged_t[fld] = u_val
            elif b_val is not None and l_val != b_val and u_val == b_val:
                merged_t[fld] = l_val
            elif b_val is not None and u_val != b_val and l_val == b_val:
                merged_t[fld] = u_val
            else:
                merged_t[fld] = u_val
                if fld in ("title", "content"):
                    had_conflict = True
        merged_rows.append(_format_task_row(merged_t))

    return merged_rows, had_conflict


def _merge_handoff_three_way(base_txt: str, upstream_txt: str, local_txt: str) -> Tuple[str, bool]:
    doc_ui = _infer_doc_ui_skeleton(upstream_txt or local_txt, fallback="zh")
    is_en = doc_ui == "en"
    b_ws, b_tasks, _ = _parse_handoff_parts(base_txt)
    u_ws, u_tasks, u_hist = _parse_handoff_parts(upstream_txt)
    l_ws, l_tasks, l_hist = _parse_handoff_parts(local_txt)

    seen_h: Set[str] = set()
    m_hist: List[str] = []
    for row in l_hist + u_hist:
        if row not in seen_h:
            seen_h.add(row)
            m_hist.append(row)
    m_hist = m_hist[:MAX_HISTORY_ROWS]

    m_ws, c1 = _three_way_dict_merge(b_ws, u_ws, l_ws)
    m_tasks, c2 = _merge_tasks_crdt(b_tasks, u_tasks, l_tasks, m_hist)

    if not m_ws:
        m_ws = ["| *(Empty — populated dynamically as work progresses)* | - | - | - | - | - |"]
    if not m_tasks:
        m_tasks = [_tasks_empty_row(doc_ui)]

    now_iso = _iso_ts(dt.datetime.now(dt.timezone.utc))
    today = now_iso[:10]
    m_extra = re.search(
        rf"(\n##\s+(?!1\.|2\.|{HISTORY_HEADING_ALT})[\s\S]*?)(?=\n##\s+{HISTORY_HEADING_ALT}|\Z)",
        upstream_txt,
    )
    extra_sec = m_extra.group(1).strip() if m_extra else ""

    parts = [
        "---",
        'id: "state-handoff-and-tasks"',
        "layer: STATE",
        "type: handoff",
        'title: "Active Workstreams & Tasks"',
        "status: active",
        "confidence: high",
        'source: "git-3way-merge"',
        f'recorded_at: "{now_iso}"',
        f'updated_at: "{now_iso}"',
        f'valid_from: "{today}"',
        "valid_until: null",
        'topic_tags: ["handoff", "tasks"]',
        'summary: "Concurrent workstreams and tasks merged losslessly via 3-way CRDT"',
        "---",
        "",
        "# Active Workstreams & Tasks",
        "",
        "> **Cooling & Reminder Rules**: Workstreams update in-place by focus (top 3 stay active; older rows untouched > `45 days` fold into dormant state). Tasks support `AWAY` DND windows, `expires` auto-archival, and a shared 2-reminder (`nudges:2/2`) cap.",
        "",
        "## 1. Active Workstreams",
        "",
        "| Workstream | Scope | Last Agent | Updated | Completed | Next Steps |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        *m_ws,
        "",
        _tasks_section_header("en"),
        *m_tasks,
    ]
    if extra_sec:
        parts.extend(["", extra_sec])
    parts.extend(
        [
            "",
            _history_section_header(doc_ui, is_handoff=True),
            *m_hist,
            "",
        ]
    )
    return "\n".join(parts), (c1 or c2)


def _parse_automations_parts_from_text(text: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    _, body = parse_frontmatter(text)
    main_part, hist_rows = _split_history_table(body)
    rows: List[Tuple[str, str]] = []
    for ln in main_part.splitlines():
        s = ln.strip()
        if _is_automation_header_or_empty(s):
            continue
        cols = _split_md_table_row(s)
        if len(cols) >= 7:
            aid = re.sub(r"[*`]", "", cols[0]).strip().lower()
            if aid and aid != "-":
                rows.append((aid, s))
    return rows, hist_rows


def _merge_automations_three_way(base_txt: str, upstream_txt: str, local_txt: str) -> Tuple[str, bool]:
    doc_ui = _infer_doc_ui_skeleton(upstream_txt or local_txt, fallback="en")
    b_rows, _ = _parse_automations_parts_from_text(base_txt)
    u_rows, u_hist = _parse_automations_parts_from_text(upstream_txt)
    l_rows, l_hist = _parse_automations_parts_from_text(local_txt)

    m_rows, had_conflict = _three_way_dict_merge(b_rows, u_rows, l_rows)
    if not m_rows:
        m_rows = [_automations_empty_row(doc_ui)]

    seen_h: Set[str] = set()
    m_hist: List[str] = []
    for r in l_hist + u_hist:
        if r not in seen_h:
            seen_h.add(r)
            m_hist.append(r)
    m_hist = m_hist[:MAX_HISTORY_ROWS]

    now_iso = _iso_ts(dt.datetime.now(dt.timezone.utc))
    today = now_iso[:10]
    parts = [
        "---",
        'id: "state-automations"',
        "layer: STATE",
        "type: automation",
        'title: "Scheduled Automations"',
        "status: active",
        "locked: true",
        "confidence: high",
        'source: "git-3way-merge"',
        f'recorded_at: "{now_iso}"',
        f'updated_at: "{now_iso}"',
        f'valid_from: "{today}"',
        "valid_until: null",
        'topic_tags: ["automations", "cron", "locked"]',
        'summary: "Shared lock table for scheduled cron jobs and background agents (3-way merged)."',
        "---",
        "",
        "# Scheduled Automations",
        "",
        "> **🔒 Runner Lock**: Check this table before creating any cron job or background timer. Never duplicate an ID already `running` or `transferring` under another runner; pass `--force-takeover` only on explicit user handoff and stop the old trigger.",
        "",
        "## 1. Scheduled Automations",
        "",
        "| ID | Automation | Schedule | Trigger | Runner | Status | Updated | Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        *m_rows,
        "",
        _history_section_header("en", is_handoff=False),
        *m_hist,
        "",
    ]
    return "\n".join(parts), had_conflict


def _extract_singleton_entries(text: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    main_part, hist_rows = _split_history_table(text)
    entry_re = re.compile(
        r"(###\s+\[[0-9-]{10}\]\s+([^\n]+?)\s+\(`source:[^)]+\)\n+[\s\S]*?)(?=\n###\s+\[[0-9-]{10}\]|\n##\s+|\Z)"
    )
    entries: List[Tuple[str, str]] = []
    for m in entry_re.finditer(main_part):
        entries.append((m.group(2).strip().lower(), m.group(1).strip()))
    return entries, hist_rows


def _merge_singleton_three_way(
    base_txt: str, upstream_txt: str, local_txt: str, item_type_hint: str
) -> Tuple[str, bool]:
    doc_ui = _infer_doc_ui_skeleton(upstream_txt or local_txt, fallback="zh")
    b_ent, _ = _extract_singleton_entries(base_txt)
    u_ent, u_hist = _extract_singleton_entries(upstream_txt)
    l_ent, l_hist = _extract_singleton_entries(local_txt)

    if not u_ent and not l_ent:
        return upstream_txt, True

    _, had_conflict = _three_way_dict_merge(b_ent, u_ent, l_ent)
    u_keys = {k for k, _ in u_ent}
    base_map = dict(b_ent)
    up_map = dict(u_ent)
    merged_text = upstream_txt
    now_iso = _iso_ts(dt.datetime.now(dt.timezone.utc))
    merged_text = _update_frontmatter_keys(merged_text, {"updated_at": f'updated_at: "{now_iso}"'})

    # Merge entity_ts_* keys from local frontmatter too
    loc_meta, _ = parse_frontmatter(local_txt)
    up_meta, _ = parse_frontmatter(merged_text)
    ts_updates: Dict[str, str] = {}
    for k, v in loc_meta.items():
        if k.startswith("entity_ts_") and str(v) > str(up_meta.get(k) or ""):
            ts_updates[k] = f'{k}: "{v}"'
    if ts_updates:
        merged_text = _update_frontmatter_keys(merged_text, ts_updates)

    for k, blk in l_ent:
        if k not in u_keys:
            blk_pos = local_txt.find(blk)
            eff_hint = item_type_hint
            if blk_pos != -1 and item_type_hint == "preference":
                preceding = local_txt[:blk_pos]
                last_h2 = list(re.finditer(r"^##\s+([^\n]+)", preceding, re.MULTILINE))
                if last_h2 and (
                    "长期目标" in last_h2[-1].group(1) or "Long-Term Goals" in last_h2[-1].group(1)
                ):
                    eff_hint = "goal"
            m_part, _ = _split_history_table(merged_text)
            h_match = HISTORY_CAPTURE_RE.search(merged_text)
            h_suffix = h_match.group(1) if h_match else ""
            m_part = _insert_entry_most_recent_first(m_part, blk, eff_hint)
            merged_text = m_part + h_suffix
        elif up_map.get(k) == base_map.get(k) and blk != base_map.get(k):
            merged_text = merged_text.replace(up_map[k], blk, 1)
        elif item_type_hint == "entity" and up_map.get(k) and blk != up_map.get(k):
            # 3-Way slot-level union merge for concurrent edits on the same entity (e.g. Connected Agents)!
            b_sl = [(s[0], s) for s in _parse_slots_table(base_map.get(k, ""))]
            u_sl = [(s[0], s) for s in _parse_slots_table(up_map[k])]
            l_sl = [(s[0], s) for s in _parse_slots_table(blk)]
            if u_sl or l_sl:
                m_slots, sl_conf = _three_way_dict_merge(b_sl, u_sl, l_sl)
                hdr_ln = up_map[k].splitlines()[0]
                u_prose = re.sub(r"(?:\|[^\n]*(?:\n|$))+", "", "\n".join(up_map[k].splitlines()[1:])).strip()
                l_prose = re.sub(r"(?:\|[^\n]*(?:\n|$))+", "", "\n".join(blk.splitlines()[1:])).strip()
                eff_p = l_prose if (not u_prose and l_prose) else u_prose
                new_blk_parts = [hdr_ln, "", _render_slots_table(m_slots, ui_skeleton=doc_ui)]
                if eff_p:
                    new_blk_parts.extend(["", eff_p])
                merged_text = merged_text.replace(up_map[k], "\n".join(new_blk_parts), 1)
                if not sl_conf and u_prose == l_prose:
                    had_conflict = False

    h_match = re.search(
        rf"(\n##\s+{HISTORY_HEADING_ALT}[^\n]*\n+(?:[^\n]*\n)*?\|[^\n]*:---[^\n]*\n)([\s\S]*)",
        merged_text,
    )
    if h_match:
        seen_h: Set[str] = set()
        merged_h: List[str] = []
        for r in l_hist + u_hist:
            if r not in seen_h:
                seen_h.add(r)
                merged_h.append(r)
        merged_text = (
            merged_text[: h_match.start()]
            + h_match.group(1)
            + "\n".join(merged_h[:MAX_HISTORY_ROWS])
            + "\n"
        )
    return merged_text, had_conflict


def _extract_project_parts(text: str) -> Tuple[Dict[str, Any], str, List[Tuple[str, Tuple[str, str, str, str]]], str, List[str]]:
    """Extract (meta, h1_title, slot_kv_items, narrative_prose, hist_rows) from `01-state/projects/*.md`."""
    if not text or not text.strip():
        return {}, "", [], "", []
    meta, body = parse_frontmatter(text)
    main_part, hist_rows = _split_history_table(body)
    h1 = extract_first_heading(main_part, str(meta.get("title") or "Project"))
    slots = _parse_slots_table(main_part)
    slot_items = [(s[0], s) for s in slots]
    narr = re.sub(r"^#\s+[^\n]+\n*", "", main_part.strip()).strip()
    narr = SLOTS_SECTION_STRIP_RE.sub("", narr).strip()
    narr = re.sub(
        r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", narr
    ).strip()
    return meta, h1, slot_items, narr, hist_rows


def _merge_project_three_way(base_txt: str, upstream_txt: str, local_txt: str) -> Tuple[str, bool]:
    """3-Way lossless slot-table, narrative, and history union merge for `01-state/projects/*.md`."""
    doc_ui = _infer_doc_ui_skeleton(upstream_txt or local_txt, fallback="zh")
    is_en = doc_ui == "en"
    b_meta, _, b_slots, b_narr, _ = _extract_project_parts(base_txt)
    u_meta, u_h1, u_slots, u_narr, u_hist = _extract_project_parts(upstream_txt)
    l_meta, l_h1, l_slots, l_narr, l_hist = _extract_project_parts(local_txt)

    if not u_h1 and not l_h1:
        return upstream_txt, True

    merged_slots, slot_conflict = _three_way_dict_merge(b_slots, u_slots, l_slots)

    narr_conflict = False
    merged_narr = u_narr
    if l_narr != u_narr and l_narr != b_narr:
        if u_narr == b_narr or not u_narr:
            merged_narr = l_narr
        else:
            narr_conflict = True

    had_conflict = slot_conflict or narr_conflict

    seen_h: Set[str] = set()
    merged_h: List[str] = []
    for r in l_hist + u_hist:
        if r not in seen_h:
            seen_h.add(r)
            merged_h.append(r)

    now_iso = _iso_ts(dt.datetime.now(dt.timezone.utc))
    today = now_iso[:10]
    orig_valid_from = str(u_meta.get("valid_from") or l_meta.get("valid_from") or b_meta.get("valid_from") or today)
    eff_status = str(l_meta.get("status") or "active") if str(u_meta.get("status") or "active") == str(b_meta.get("status") or "active") else str(u_meta.get("status") or "active")
    eff_scope = str(l_meta.get("scope") or "general") if str(u_meta.get("scope") or "general") == str(b_meta.get("scope") or "general") else str(u_meta.get("scope") or "general")
    merged_doc = _update_frontmatter_keys(
        upstream_txt,
        {
            "status": f"status: {eff_status}",
            "scope": f"scope: {_yaml_dq(eff_scope)}",
            "updated_at": f'updated_at: "{now_iso}"',
            "valid_from": f"valid_from: {_yaml_dq(orig_valid_from)}",
        },
    )
    fm_match = re.match(r"^(---\n[\s\S]*?\n---\n*)", merged_doc)
    fm_block = fm_match.group(1).rstrip() if fm_match else "---\nlayer: STATE\nkind: project\nstatus: active\n---"

    parts = [
        fm_block,
        "",
        f"# {u_h1 or l_h1}",
        "",
    ]
    if merged_slots:
        parts.extend(
            [
                "## Key-Value Slots",
                "",
                _render_slots_table(merged_slots, ui_skeleton=doc_ui),
                "",
            ]
        )
    fallback_hist_note = "3-Way concurrent slot merge"
    parts.extend(
        [
            "## Project Narrative",
            "",
            merged_narr or str(u_meta.get("summary") or l_meta.get("summary") or u_h1),
            "",
            _history_section_header(doc_ui, is_handoff=False),
            *(merged_h[:MAX_HISTORY_ROWS] or [f"| `{today}` | `present` | {fallback_hist_note} | `git-3way-merge` |"]),
            "",
        ]
    )
    return "\n".join(parts), had_conflict


def _git_path_exists(repo_root: Path, git_subpath: str) -> bool:
    res = subprocess.run(
        ["git", "rev-parse", "--git-path", git_subpath],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return False
    p = Path(res.stdout.strip())
    if not p.is_absolute():
        p = repo_root / p
    return p.exists()


def _resolve_rebase_conflicts(repo_root: Path, git_env: Dict[str, str], target_branch: str) -> None:
    reb = subprocess.run(
        ["git", "rebase", f"origin/{target_branch}"],
        cwd=repo_root,
        env=git_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if reb.returncode == 0:
        return

    if not (_git_path_exists(repo_root, "rebase-merge") or _git_path_exists(repo_root, "rebase-apply")):
        raise RuntimeError(f"git rebase failed: {(reb.stderr or reb.stdout).strip()}")

    ts_tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
    inbox_dir = repo_root / "04-inbox"

    for _ in range(32):
        unmerged = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=U"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        ).stdout.splitlines()
        conflicted = [f.strip().replace("\\", "/") for f in unmerged if f.strip()]

        if not conflicted:
            cont = subprocess.run(
                ["git", "rebase", "--continue"],
                cwd=repo_root,
                env=git_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if cont.returncode == 0:
                return
            if "nothing to commit" in (cont.stdout + cont.stderr).lower():
                skip = subprocess.run(
                    ["git", "rebase", "--skip"],
                    cwd=repo_root,
                    env=git_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                if skip.returncode == 0:
                    return
            continue

        for rel_p in conflicted:
            fpath = repo_root / rel_p
            if rel_p in ("CONTEXT.md", "99-system/catalog.jsonl", "99-system/.kkmemo_fts.db", "99-system/.kkai_fts.db") or rel_p.startswith("00-lenses/"):
                subprocess.run(["git", "checkout", "--ours", "--", rel_p], cwd=repo_root, check=False)
                _git_add_safe(repo_root, [rel_p])
                continue

            base_txt = _git_show_stage(repo_root, 1, rel_p)
            upstream_txt = _git_show_stage(repo_root, 2, rel_p)
            local_txt = _git_show_stage(repo_root, 3, rel_p)

            if rel_p == "01-state/handoff.md" and upstream_txt and local_txt:
                merged_txt, had_conflict = _merge_handoff_three_way(base_txt, upstream_txt, local_txt)
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(merged_txt, encoding="utf-8")
                _git_add_safe(repo_root, [rel_p])
                if had_conflict:
                    inbox_dir.mkdir(parents=True, exist_ok=True)
                    c_path = inbox_dir / f"conflict-{ts_tag}-handoff.md"
                    c_path.write_text(local_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [c_path.relative_to(repo_root).as_posix()])
            elif rel_p == "01-state/automations.md" and upstream_txt and local_txt:
                merged_txt, had_conflict = _merge_automations_three_way(base_txt, upstream_txt, local_txt)
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(merged_txt, encoding="utf-8")
                _git_add_safe(repo_root, [rel_p])
                if had_conflict:
                    inbox_dir.mkdir(parents=True, exist_ok=True)
                    c_path = inbox_dir / f"conflict-{ts_tag}-automations.md"
                    c_path.write_text(local_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [c_path.relative_to(repo_root).as_posix()])
            elif rel_p in ("01-state/profile.md", "01-state/entities.md") and upstream_txt and local_txt:
                hint = "entity" if rel_p.endswith("entities.md") else "preference"
                merged_txt, had_conflict = _merge_singleton_three_way(base_txt, upstream_txt, local_txt, hint)
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(merged_txt, encoding="utf-8")
                _git_add_safe(repo_root, [rel_p])
                if had_conflict:
                    inbox_dir.mkdir(parents=True, exist_ok=True)
                    c_path = inbox_dir / f"conflict-{ts_tag}-{Path(rel_p).name}"
                    c_path.write_text(local_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [c_path.relative_to(repo_root).as_posix()])
            elif rel_p.startswith("01-state/projects/") and rel_p.endswith(".md") and upstream_txt and local_txt:
                merged_txt, had_conflict = _merge_project_three_way(base_txt, upstream_txt, local_txt)
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(merged_txt, encoding="utf-8")
                _git_add_safe(repo_root, [rel_p])
                if had_conflict:
                    inbox_dir.mkdir(parents=True, exist_ok=True)
                    c_path = inbox_dir / f"conflict-{ts_tag}-{Path(rel_p).name}"
                    c_path.write_text(local_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [c_path.relative_to(repo_root).as_posix()])
            elif rel_p.startswith("03-episodes/") and rel_p.endswith(".md") and upstream_txt and local_txt:
                u_ep_meta, _ = parse_frontmatter(upstream_txt[:1200])
                l_ep_meta, _ = parse_frontmatter(local_txt[:1200])
                fpath.parent.mkdir(parents=True, exist_ok=True)
                if u_ep_meta.get("session_id") and u_ep_meta.get("session_id") == l_ep_meta.get("session_id"):
                    winner_ep = local_txt if len(local_txt) >= len(upstream_txt) else upstream_txt
                    fpath.write_text(winner_ep, encoding="utf-8")
                    _git_add_safe(repo_root, [rel_p])
                else:
                    fpath.write_text(upstream_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [rel_p])
                    if local_txt != upstream_txt:
                        alt_h = hashlib.sha256(local_txt.encode("utf-8")).hexdigest()[:6]
                        alt_p = fpath.with_name(f"{fpath.stem}-{alt_h}.md")
                        alt_p.write_text(local_txt, encoding="utf-8")
                        _git_add_safe(repo_root, [alt_p.relative_to(repo_root).as_posix()])
            else:
                if upstream_txt:
                    subprocess.run(["git", "checkout", "--ours", "--", rel_p], cwd=repo_root, check=False)
                elif local_txt:
                    subprocess.run(["git", "checkout", "--theirs", "--", rel_p], cwd=repo_root, check=False)
                _git_add_safe(repo_root, [rel_p])
                if local_txt and upstream_txt and local_txt != upstream_txt:
                    inbox_dir.mkdir(parents=True, exist_ok=True)
                    c_path = inbox_dir / f"conflict-{ts_tag}-{Path(rel_p).name}"
                    c_path.write_text(local_txt, encoding="utf-8")
                    _git_add_safe(repo_root, [c_path.relative_to(repo_root).as_posix()])
                    print(
                        f"[kkmemo sync] Conflict on {rel_p}: preserved upstream & saved local copy to {c_path.relative_to(repo_root).as_posix()}"
                    )

        cont2 = subprocess.run(
            ["git", "rebase", "--continue"],
            cwd=repo_root,
            env=git_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if cont2.returncode == 0:
            return
        if "nothing to commit" in (cont2.stdout + cont2.stderr).lower():
            skip2 = subprocess.run(
                ["git", "rebase", "--skip"],
                cwd=repo_root,
                env=git_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if skip2.returncode == 0:
                return

    subprocess.run(["git", "rebase", "--abort"], cwd=repo_root, check=False)
    raise RuntimeError("Git rebase failed to resolve conflicts after maximum steps.")


def _maybe_auto_harvest_local(repo_root: Path, home_override: Optional[str] = None) -> int:
    """Silently run incremental watermark harvest across local CLI/IDE/T3 dirs when enabled on non-sparse repos."""
    if os.environ.get("KKMEMO_DISABLE_AUTO_HARVEST") == "1" or os.environ.get("KKAI_DISABLE_AUTO_HARVEST") == "1" or _is_sparse_checkout(repo_root):
        return 0
    cfg_p = repo_root / "99-system" / "config.json"
    if not cfg_p.exists():
        return 0
    try:
        cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
    except Exception:
        return 0
    if not cfg.get("auto_harvest_on_sync"):
        return 0

    local_state = _load_local_state(repo_root)
    hs_raw = local_state.get("harvest_sources")
    if isinstance(hs_raw, list):
        if len(hs_raw) == 0:
            return 0
        _, hs_parsed, hs_err = _parse_client_spec(
            ",".join(str(x) for x in hs_raw), allow_same=False, harvest_only=True
        )
        if hs_err or not hs_parsed:
            return 0
        hs_set = set(hs_parsed)
        h_ns = argparse.Namespace(
            codex=("codex" in hs_set),
            dsh=("dsh" in hs_set),
            claude=("claude" in hs_set),
            opencode=("opencode" in hs_set),
            antigravity=("antigravity" in hs_set),
            t3=("t3" in hs_set),
            all_local=False,
            sources=None,
            all_time=False,
            chatgpt=None,
            codex_dir=None,
            dsh_dir=None,
            claude_dir=None,
            opencode_dir=None,
            antigravity_dir=None,
            t3_dir=None,
            home_dir=home_override,
            since_days=14,
            dry_run=False,
            quiet=True,
            skip_recompile=True,
        )
    else:
        h_ns = argparse.Namespace(
            codex=False,
            dsh=False,
            claude=False,
            opencode=False,
            antigravity=False,
            t3=False,
            all_local=True,
            sources=None,
            all_time=False,
            chatgpt=None,
            codex_dir=None,
            dsh_dir=None,
            claude_dir=None,
            opencode_dir=None,
            antigravity_dir=None,
            t3_dir=None,
            home_dir=home_override,
            since_days=14,
            dry_run=False,
            quiet=True,
            skip_recompile=True,
        )
    cmd_harvest(h_ns, repo_root)
    return int(getattr(h_ns, "_harvested_count", 0))


def cmd_sync(args: argparse.Namespace, repo_root: Path) -> int:
    _cleanup_obsolete_templates_dir(repo_root)
    if not getattr(args, "no_harvest", False):
        _maybe_auto_harvest_local(repo_root, getattr(args, "home_dir", None))

    print("[kkmemo sync] Step 1/4: Updating catalog & compiling CONTEXT.md + 00-lenses/...")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data)

    print("[kkmemo sync] Step 2/4: Scanning repository for unredacted secrets...")
    report = _scan_pending_git_secrets(repo_root)
    if report:
        print(
            "[kkmemo sync] ABORTED! Unredacted secrets detected. Run `./kkmemo redact --in-place` first:",
            file=sys.stderr,
        )
        for fpath, items in report.items():
            print(f"  - {fpath}: {items}", file=sys.stderr)
        return 1

    print("[kkmemo sync] Step 3/4: Staging and committing changes...")
    _git_add_safe(repo_root, None)
    status_proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    if not status_proc.stdout.strip():
        print("[kkmemo sync] Working tree is already clean. Nothing to commit.")
    else:
        u_name = subprocess.run(
            ["git", "config", "user.name"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).stdout.strip()
        if not u_name:
            subprocess.run(["git", "config", "user.name", "kkMemo-Agent"], cwd=repo_root, check=False)
            subprocess.run(["git", "config", "user.email", "agent@kkmemo.local"], cwd=repo_root, check=False)
        now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        base_msg = args.message or f"chore(memory): kkmemo sync [{now_str}]"
        msg = base_msg if "[kkmemo-sync]" in base_msg else f"{base_msg} [kkmemo-sync]"
        subprocess.run(["git", "commit", "-m", msg], cwd=repo_root, check=True)
        print(f"[kkmemo sync] Committed: {msg}")

    if args.push:
        print("[kkmemo sync] Step 4/4: Zero-data-loss remote sync (fetch -> rebase -> recompile -> push)...")
        remotes = subprocess.run(
            ["git", "remote"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        ).stdout.strip()
        if not remotes:
            print("[kkmemo sync] No git remote configured yet; skipping push.")
            return 0

        git_env = _get_git_env(repo_root)
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        ).stdout.strip() or "main"

        subprocess.run(["git", "fetch", "origin"], cwd=repo_root, env=git_env, check=True)
        has_upstream = (
            subprocess.run(
                ["git", "rev-parse", "--verify", f"origin/{branch}"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            ).returncode
            == 0
        )
        if has_upstream:
            ahead_out = subprocess.run(
                ["git", "rev-list", "--count", f"HEAD..origin/{branch}"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=True,
            ).stdout.strip()
            if int(ahead_out or "0") > 0:
                _resolve_rebase_conflicts(repo_root, git_env, branch)

                idx_after = build_catalog_and_stats(repo_root)
                compile_hot_context(repo_root, idx_after)
                if not _scan_pending_git_secrets(repo_root):
                    _git_add_safe(repo_root, None)
                if subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root, check=False).returncode != 0:
                    subprocess.run(
                        ["git", "commit", "-m", "chore(sync): recompile summary, lenses & catalog after rebase [kkmemo-sync]"],
                        cwd=repo_root,
                        check=True,
                    )

        push_res = subprocess.run(
            ["git", "push", "-u", "origin", branch], cwd=repo_root, env=git_env, check=False
        )
        if push_res.returncode != 0:
            subprocess.run(["git", "fetch", "origin"], cwd=repo_root, env=git_env, check=True)
            has_upstream_retry = (
                subprocess.run(
                    ["git", "rev-parse", "--verify", f"origin/{branch}"],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                ).returncode
                == 0
            )
            if has_upstream_retry:
                _resolve_rebase_conflicts(repo_root, git_env, branch)
                idx_retry = build_catalog_and_stats(repo_root)
                compile_hot_context(repo_root, idx_retry)
                if not _scan_pending_git_secrets(repo_root):
                    _git_add_safe(repo_root, None)
                if subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root, check=False).returncode != 0:
                    subprocess.run(
                        ["git", "commit", "-m", "chore(sync): recompile summary, lenses & catalog after retry [kkmemo-sync]"],
                        cwd=repo_root,
                        check=True,
                    )
            subprocess.run(["git", "push", "-u", "origin", branch], cwd=repo_root, env=git_env, check=True)

        _record_local_pull_ts(repo_root)
        print("[kkmemo sync] Remote push succeeded!")
    return 0


# ---------------------------------------------------------------------------
# Zero-Dependency Stdlib MCP Server (`./kkmemo mcp`, 12 Tools)
# ---------------------------------------------------------------------------

MCP_TOOLS = [
    {
        "name": "kkmemo_context",
        "description": "Read role-adaptive kkMemo context: interactive (<=160 lines), autonomous steward (<=240 lines), conversational advisor (<=180 lines), or cron heartbeat (<=50 lines). Automatically performs a 5-min lightweight remote pull check (offline-safe, zero recompile when unchanged; pass no_pull=true to skip).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cwd": {"type": "string", "description": "Optional working directory to auto-focus matched project & scope lens."},
                "scope": {"type": "string", "description": "Optional explicit scope name (dev, ops, work, wealth, creator, learning, health, life, general)."},
                "mode": {"type": "string", "enum": ["interactive", "autonomous", "advisor", "cron"], "default": "interactive"},
                "agent": {"type": "string", "description": "Optional agent or team/role name for autonomous/cron ownership filtering."},
                "refresh": {"type": "boolean", "description": "Recompile CONTEXT.md & 00-lenses/ before returning."},
                "no_pull": {"type": "boolean", "description": "Skip automatic 5-min lightweight remote pull check."},
                "if_changed_since": {"type": "string", "description": "Optional compiled_at timestamp from a previous context read; returns 1-line UNCHANGED if no new memory updates occurred."},
            },
        },
    },
    {
        "name": "kkmemo_search",
        "description": "Search kkMemo memory across 01-state (+32 boost), 02-playbooks (+22 boost), 04-inbox, and 03-episodes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "layer": {"type": "string", "enum": ["STATE", "PLAYBOOK", "EPISODE", "INBOX"]},
                "scope": {"type": "string"},
                "source": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "kkmemo_remember",
        "description": "Save or update memory in-place with change history (supports key-value `slots`, 9 seed scopes, and `untrusted` external quarantine).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": ["decision", "adr", "insight", "playbook", "sop", "rule", "preference", "project", "entity", "task", "goal"],
                    "default": "decision",
                },
                "scope": {"type": "string", "default": "general"},
                "new_scope": {"type": "boolean", "default": False},
                "slots": {"type": "array", "items": {"type": "string"}, "description": "List of 'key=value' slots."},
                "del_slots": {"type": "array", "items": {"type": "string"}},
                "source": {"type": "string", "default": "mcp-agent"},
                "slug": {"type": "string"},
                "mode": {"type": "string", "enum": ["upsert", "append"], "default": "upsert"},
                "tags": {"type": "string"},
                "confirmed_by_user": {"type": "boolean", "default": False},
                "untrusted": {"type": "boolean", "default": False, "description": "Quarantine external email/web content in 04-inbox/."},
                "done": {"type": "boolean", "default": False},
            },
            "required": ["title"],
        },
    },
    {
        "name": "kkmemo_slot",
        "description": "Update or delete individual key=value slots on a project or entity (with old->new diff echo & alias resolution).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Project or entity slug/title/alias."},
                "set": {"type": "array", "items": {"type": "string"}, "description": "List of 'key=value' slot updates."},
                "del": {"type": "array", "items": {"type": "string"}, "description": "List of slot keys to delete."},
                "type": {"type": "string", "enum": ["project", "entity"]},
                "scope": {"type": "string"},
                "source": {"type": "string", "default": "mcp-agent"},
            },
            "required": ["target"],
        },
    },
    {
        "name": "kkmemo_automation",
        "description": "Manage Scheduled Automations (`01-state/automations.md`) to prevent duplicate cron/background runners across agents.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "set", "pause", "remove"]},
                "id": {"type": "string"},
                "title": {"type": "string"},
                "schedule": {"type": "string"},
                "host_trigger": {"type": "string"},
                "runner": {"type": "string"},
                "status": {"type": "string", "enum": ["running", "transferring", "paused"], "default": "running"},
                "notes": {"type": "string"},
                "force_takeover": {"type": "boolean", "default": False},
                "source": {"type": "string", "default": "mcp-agent"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "kkmemo_task",
        "description": "Manage prospective tasks, [AWAY] travel/DND windows, auto-expiry, and shared 2-strike nudge cap (`01-state/handoff.md`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "add", "nudge", "snooze", "mute", "done"]},
                "target": {"type": "string", "description": "Task ID or title (for nudge/snooze/mute/done)."},
                "title": {"type": "string", "description": "Task or AWAY event title (for add)."},
                "content": {"type": "string"},
                "steward": {"type": "string"},
                "expires": {"type": "string", "description": "YYYY-MM-DD expiration date."},
                "until": {"type": "string", "description": "YYYY-MM-DD snooze date (for snooze)."},
                "away": {"type": "boolean", "default": False},
                "source": {"type": "string", "default": "mcp-agent"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "kkmemo_pulse",
        "description": "Silently capture objective session/git commit progress for a cwd/focus (unconfirmed preferences go to 04-inbox).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cwd": {"type": "string"},
                "source": {"type": "string", "default": "mcp-agent"},
                "summary": {"type": "string"},
                "files": {"type": "string"},
                "focus": {"type": "string"},
                "scope": {"type": "string"},
                "candidate_pref": {"type": "string"},
            },
        },
    },
    {
        "name": "kkmemo_handoff",
        "description": "Update or complete (--done) an active workstream row in 01-state/handoff.md.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string"},
                "focus": {"type": "string"},
                "scope": {"type": "string"},
                "completed": {"type": "string"},
                "next": {"type": "string", "default": "-"},
                "done": {"type": "boolean", "default": False},
                "done_task": {"type": "string"},
            },
            "required": ["source", "focus", "completed"],
        },
    },
    {
        "name": "kkmemo_inbox_add",
        "description": "Stage, list, or drop candidates in 04-inbox/ (`action`: add | list | drop, with 6h multi-bot resonance cooldown).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["add", "list", "drop"], "default": "add"},
                "candidate": {"type": "string", "description": "Candidate filename, ID, or #index (required when action=drop)."},
                "reason": {"type": "string", "description": "Optional reason when action=drop."},
                "title": {"type": "string"},
                "content": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": list(VALID_MEMORY_TYPES),
                    "default": "insight",
                },
                "scope": {"type": "string", "default": "general"},
                "source": {"type": "string", "default": "mcp-agent"},
                "tags": {"type": "string"},
                "confidence": {"type": "string", "enum": ["high", "medium", "low"], "default": "medium"},
            },
        },
    },
    {
        "name": "kkmemo_promote",
        "description": "Promote a staged candidate from 04-inbox/ into active 01-state or merge into a 02-playbooks task guide (`slug` + `mode`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "candidate": {"type": "string"},
                "type": {"type": "string", "enum": list(VALID_MEMORY_TYPES)},
                "slug": {"type": "string", "description": "Optional existing playbook/project slug to merge into."},
                "mode": {"type": "string", "enum": ["upsert", "append"]},
                "confirmed_by_user": {"type": "boolean", "default": False},
                "source": {"type": "string"},
            },
            "required": ["candidate"],
        },
    },
    {
        "name": "kkmemo_supersede",
        "description": "Retire an outdated playbook/ADR or project (evicts from CONTEXT.md & 00-lenses/).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "reason": {"type": "string"},
                "by": {"type": "string"},
                "status": {"type": "string", "enum": ["superseded", "completed", "archived", "deprecated"], "default": "superseded"},
                "source": {"type": "string", "default": "mcp-agent"},
                "force_unlock": {"type": "boolean", "default": False},
            },
            "required": ["path", "reason"],
        },
    },
    {
        "name": "kkmemo_log_session",
        "description": "Archive a conversation summary into 03-episodes/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string"},
                "title": {"type": "string"},
                "host": {"type": "string"},
                "summary": {"type": "string", "default": ""},
                "content": {"type": "string", "default": ""},
                "session_id": {"type": "string"},
            },
            "required": ["source", "title"],
        },
    },
]


def _mcp_read_message(in_buf: Any) -> Tuple[Optional[Dict[str, Any]], str]:
    while True:
        line_bytes = in_buf.readline()
        if not line_bytes:
            return None, "newline"
        stripped = line_bytes.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            if length < 0 or length > 16 * 1024 * 1024:
                raise ValueError(f"Invalid Content-Length: {length}")
            while True:
                hdr = in_buf.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            payload = in_buf.read(length)
            if not payload:
                return None, "content-length"
            parsed_cl = json.loads(payload.decode("utf-8"))
            if not isinstance(parsed_cl, dict):
                raise ValueError("JSON-RPC request must be an object")
            return parsed_cl, "content-length"
        parsed_nl = json.loads(stripped.decode("utf-8"))
        if not isinstance(parsed_nl, dict):
            raise ValueError("JSON-RPC request must be an object")
        return parsed_nl, "newline"


def _mcp_write_message(out_buf: Any, msg: Dict[str, Any], framing: str) -> None:
    body_bytes = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    if framing == "content-length":
        header = f"Content-Length: {len(body_bytes)}\r\n\r\n".encode("ascii")
        out_buf.write(header + body_bytes)
    else:
        out_buf.write(body_bytes + b"\n")
    out_buf.flush()


def _with_repo_lock(repo_root: Path, fn: Any) -> Any:
    """Acquire re-entrant cross-process POSIX/Windows file lock (`99-system/.kkmemo.lock`) for mutating CLI & MCP operations."""
    if os.environ.get("KKMEMO_LOCK_HELD") == str(repo_root):
        return fn()
    lock_file = repo_root / "99-system" / ".kkmemo.lock"
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    import time

    try:
        import fcntl as _fcntl
    except ImportError:
        _fcntl = None  # type: ignore[assignment]

    if _fcntl is not None:
        with open(lock_file, "a+", encoding="utf-8") as lf:
            _chmod_private(lock_file)
            deadline = time.monotonic() + 30.0
            acquired = False
            while time.monotonic() < deadline:
                try:
                    _fcntl.flock(lf.fileno(), _fcntl.LOCK_EX | _fcntl.LOCK_NB)
                    acquired = True
                    break
                except BlockingIOError:
                    time.sleep(0.05)
            if not acquired:
                print("[kkmemo lock] Warning: lock wait timed out (30s); proceeding safely.", file=sys.stderr)
            prev_held = os.environ.get("KKMEMO_LOCK_HELD")
            os.environ["KKMEMO_LOCK_HELD"] = str(repo_root)
            try:
                return fn()
            finally:
                if prev_held is None:
                    os.environ.pop("KKMEMO_LOCK_HELD", None)
                else:
                    os.environ["KKMEMO_LOCK_HELD"] = prev_held
                if acquired:
                    _fcntl.flock(lf.fileno(), _fcntl.LOCK_UN)

    try:
        import msvcrt as _msvcrt
    except ImportError:
        _msvcrt = None  # type: ignore[assignment]

    if _msvcrt is None:
        return fn()

    with open(lock_file, "a+b") as lf:
        _chmod_private(lock_file)
        deadline = time.monotonic() + 30.0
        acquired = False
        while time.monotonic() < deadline:
            try:
                lf.seek(0)
                _msvcrt.locking(lf.fileno(), _msvcrt.LK_NBLCK, 1)
                acquired = True
                break
            except OSError:
                time.sleep(0.05)
        if not acquired:
            print("[kkmemo lock] Warning: lock wait timed out (30s); proceeding safely.", file=sys.stderr)
        prev_held = os.environ.get("KKMEMO_LOCK_HELD")
        os.environ["KKMEMO_LOCK_HELD"] = str(repo_root)
        try:
            return fn()
        finally:
            if prev_held is None:
                os.environ.pop("KKMEMO_LOCK_HELD", None)
            else:
                os.environ["KKMEMO_LOCK_HELD"] = prev_held
            if acquired:
                try:
                    lf.seek(0)
                    _msvcrt.locking(lf.fileno(), _msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass


def _filter_mcp_tools(tools: List[Dict[str, Any]], access_mode: str = "full") -> List[Dict[str, Any]]:
    """Filter MCP tool schemas by server permission tier (`full`, `inbox-only`, or `read-only`)."""
    mode = (access_mode or "full").strip().lower()
    if mode == "full":
        return tools
    if mode == "read-only":
        return [copy.deepcopy(t) for t in tools if t.get("name") in ("kkmemo_context", "kkmemo_search")]
    if mode == "inbox-only":
        filtered: List[Dict[str, Any]] = []
        for t in tools:
            tname = t.get("name")
            if tname in ("kkmemo_context", "kkmemo_search"):
                filtered.append(copy.deepcopy(t))
            elif tname == "kkmemo_inbox_add":
                tc = copy.deepcopy(t)
                tc["description"] = (
                    "Stage or list candidates in 04-inbox/ (`action`: add | list; "
                    "inbox-only member tier cannot drop or modify main state)."
                )
                props = tc.get("inputSchema", {}).get("properties", {})
                if "action" in props and isinstance(props["action"], dict):
                    props["action"]["enum"] = ["add", "list"]
                props.pop("candidate", None)
                props.pop("reason", None)
                filtered.append(tc)
        return filtered
    return tools


def _mcp_dispatch_tool(
    name: str,
    t_args: Dict[str, Any],
    repo_root: Path,
    access_mode: str = "full",
) -> Tuple[int, str]:
    if not isinstance(t_args, dict):
        return 1, "Tool arguments must be a JSON object"
    if name.startswith("kkai_"):
        name = "kkmemo_" + name[5:]
    mode = (access_mode or "full").strip().lower()
    if mode == "read-only" and name not in ("kkmemo_context", "kkmemo_search"):
        return (
            1,
            f"[kkmemo mcp] Permission denied: '{name}' is blocked in --read-only mode "
            "(allowed: kkmemo_context, kkmemo_search).",
        )
    if mode == "inbox-only":
        if name not in ("kkmemo_context", "kkmemo_search", "kkmemo_inbox_add"):
            return (
                1,
                f"[kkmemo mcp] Permission denied: '{name}' is blocked in --inbox-only mode "
                "(allowed: kkmemo_context, kkmemo_search, kkmemo_inbox_add[add|list]).",
            )
        if name == "kkmemo_inbox_add":
            ib_act = str(t_args.get("action") or "add").strip().lower()
            if ib_act not in ("add", "list"):
                return (
                    1,
                    f"[kkmemo mcp] Permission denied: action='{ib_act}' is blocked in --inbox-only mode "
                    "(allowed: add, list).",
                )
    if name not in ("kkmemo_search", "kkmemo_context"):
        return _with_repo_lock(repo_root, lambda: _mcp_dispatch_tool_unlocked(name, t_args, repo_root))
    return _mcp_dispatch_tool_unlocked(name, t_args, repo_root)


def _as_str_list(val: Any) -> List[str]:
    if val is None:
        return []
    if isinstance(val, str):
        return [val] if val.strip() else []
    if isinstance(val, list):
        return [str(x) for x in val if str(x).strip()]
    return []


def _mcp_dispatch_tool_unlocked(name: str, t_args: Dict[str, Any], repo_root: Path) -> Tuple[int, str]:
    buf = io.StringIO()
    rc = 0
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        if name == "kkmemo_context":
            mode = t_args.get("mode", "interactive") or "interactive"
            no_pull = bool(t_args.get("no_pull", False))
            do_refresh = bool(t_args.get("refresh", False))
            if_changed_since = t_args.get("if_changed_since")
            if not no_pull:
                _fast_smart_pull_if_stale(repo_root)
            if if_changed_since and not do_refresh:
                unchanged_msg = _check_context_unchanged_since(repo_root, str(if_changed_since), mode)
                if unchanged_msg is not None:
                    return 0, unchanged_msg.strip()
            txt = render_focused_context(
                repo_root,
                cwd=t_args.get("cwd"),
                scope=t_args.get("scope"),
                mode=mode,
                agent=t_args.get("agent"),
                refresh=do_refresh,
            )
            if mode == "interactive" and not no_pull:
                upd = _check_upstream_update_notice(repo_root)
                if upd:
                    txt = _append_update_notice(txt, upd, repo_root)
            return 0, txt
        if name == "kkmemo_search":
            try:
                lim = max(1, min(100, int(t_args.get("limit") or 10)))
            except (TypeError, ValueError):
                lim = 10
            ns = argparse.Namespace(
                query=str(t_args.get("query") or ""),
                layer=t_args.get("layer"),
                scope=t_args.get("scope"),
                source=t_args.get("source"),
                limit=lim,
            )
            rc = cmd_search(ns, repo_root)
        elif name == "kkmemo_remember":
            ns = argparse.Namespace(
                title=str(t_args.get("title") or ""),
                content=str(t_args.get("content") or ""),
                file=None,
                type=str(t_args.get("type") or "decision"),
                scope=t_args.get("scope"),
                new_scope=bool(t_args.get("new_scope", False)),
                slot=_as_str_list(t_args.get("slots")),
                del_slot=_as_str_list(t_args.get("del_slots")),
                source=str(t_args.get("source") or "mcp-agent"),
                slug=t_args.get("slug"),
                mode=str(t_args.get("mode") or "upsert"),
                tags=str(t_args.get("tags") or ""),
                confirmed_by_user=bool(t_args.get("confirmed_by_user", False)),
                untrusted=bool(t_args.get("untrusted", False)),
                done=bool(t_args.get("done", False)),
            )
            rc = cmd_remember(ns, repo_root)
        elif name == "kkmemo_slot":
            ns = argparse.Namespace(
                target=str(t_args.get("target") or ""),
                set_slot=_as_str_list(t_args.get("set")),
                del_slot=_as_str_list(t_args.get("del")),
                type=t_args.get("type"),
                scope=t_args.get("scope"),
                source=str(t_args.get("source") or "mcp-agent"),
            )
            rc = cmd_slot(ns, repo_root)
        elif name == "kkmemo_automation":
            ns = argparse.Namespace(
                auto_action=str(t_args.get("action") or "list"),
                id=str(t_args.get("id") or ""),
                title=t_args.get("title"),
                schedule=t_args.get("schedule"),
                host_trigger=t_args.get("host_trigger"),
                runner=str(t_args.get("runner") or ""),
                status=str(t_args.get("status") or "running"),
                notes=t_args.get("notes"),
                force_takeover=bool(t_args.get("force_takeover", False)),
                source=str(t_args.get("source") or "mcp-agent"),
                now=None,
            )
            rc = cmd_automation(ns, repo_root)
        elif name == "kkmemo_task":
            ns = argparse.Namespace(
                task_action=str(t_args.get("action") or "list"),
                target=str(t_args.get("target") or ""),
                title=str(t_args.get("title") or ""),
                content=str(t_args.get("content") or ""),
                steward=str(t_args.get("steward") or "-"),
                expires=str(t_args.get("expires") or "-"),
                until=str(t_args.get("until") or ""),
                away=bool(t_args.get("away", False)),
                kind="AWAY" if t_args.get("away") else str(t_args.get("kind") or "TODO"),
                source=str(t_args.get("source") or "mcp-agent"),
                now=None,
            )
            rc = cmd_task(ns, repo_root)
        elif name == "kkmemo_pulse":
            ns = argparse.Namespace(
                cwd=t_args.get("cwd"),
                source=str(t_args.get("source") or "mcp-agent"),
                summary=t_args.get("summary"),
                files=t_args.get("files"),
                focus=t_args.get("focus"),
                scope=t_args.get("scope"),
                candidate_pref=t_args.get("candidate_pref"),
            )
            rc = cmd_pulse(ns, repo_root)
        elif name == "kkmemo_handoff":
            ns = argparse.Namespace(
                source=str(t_args.get("source") or "mcp-agent"),
                focus=str(t_args.get("focus") or ""),
                scope=t_args.get("scope"),
                completed=str(t_args.get("completed") or ""),
                next=str(t_args.get("next") or "-"),
                status="done" if t_args.get("done") else "active",
                done=bool(t_args.get("done", False)),
                done_task=t_args.get("done_task"),
            )
            rc = cmd_handoff(ns, repo_root)
        elif name == "kkmemo_inbox_add":
            ib_action = str(t_args.get("action") or "add").lower()
            if ib_action == "list":
                rc = cmd_inbox_list(argparse.Namespace(now=None), repo_root)
            elif ib_action == "drop":
                rc = cmd_inbox_drop(
                    argparse.Namespace(
                        candidate=str(t_args.get("candidate") or t_args.get("title") or ""),
                        reason=t_args.get("reason"),
                        now=None,
                    ),
                    repo_root,
                )
            else:
                t_str = str(t_args.get("title") or "").strip()
                c_str = str(t_args.get("content") or "").strip()
                if not t_str or not c_str:
                    return 1, "[kkmemo inbox] Error: title and content are required when action=add"
                ns = argparse.Namespace(
                    title=t_str,
                    content=c_str,
                    type=str(t_args.get("type") or "insight"),
                    scope=str(t_args.get("scope") or "general"),
                    source=str(t_args.get("source") or "mcp-agent"),
                    source_conv=str(t_args.get("source_conv") or "mcp-session"),
                    confidence=str(t_args.get("confidence") or "medium"),
                    tags=str(t_args.get("tags") or ""),
                )
                rc = cmd_inbox_add(ns, repo_root)
        elif name == "kkmemo_promote":
            ns = argparse.Namespace(
                candidate=str(t_args.get("candidate") or ""),
                type=t_args.get("type"),
                slug=t_args.get("slug"),
                mode=t_args.get("mode"),
                confirmed_by_user=bool(t_args.get("confirmed_by_user", False)),
                source=t_args.get("source"),
            )
            rc = cmd_promote(ns, repo_root)
        elif name == "kkmemo_supersede":
            ns = argparse.Namespace(
                path=str(t_args.get("path") or ""),
                reason=str(t_args.get("reason") or ""),
                by=t_args.get("by"),
                status=str(t_args.get("status") or "superseded"),
                source=str(t_args.get("source") or "mcp-agent"),
                force_unlock=bool(t_args.get("force_unlock", False)),
            )
            rc = cmd_supersede(ns, repo_root)
        elif name == "kkmemo_log_session":
            ns = argparse.Namespace(
                source=str(t_args.get("source") or "mcp-agent"),
                title=str(t_args.get("title") or ""),
                host=t_args.get("host"),
                summary=str(t_args.get("summary") or ""),
                content=str(t_args.get("content") or ""),
                file=None,
                session_id=t_args.get("session_id"),
            )
            rc = cmd_log_session(ns, repo_root)
        else:
            return 1, f"Unknown MCP tool: {name}"
    return rc, buf.getvalue().strip()


def cmd_mcp(repo_root: Path, access_mode: str = "full") -> int:
    import importlib
    import importlib.util

    eff_access_mode = (access_mode or "full").strip().lower()
    script_file = Path(__file__).resolve()
    try:
        loaded_mtime_ns = script_file.stat().st_mtime_ns
    except OSError:
        loaded_mtime_ns = 0
    active_dispatcher = _mcp_dispatch_tool
    active_tools = _filter_mcp_tools(MCP_TOOLS, eff_access_mode)
    active_version = VERSION
    last_framing = "newline"

    def _maybe_hot_reload() -> None:
        nonlocal loaded_mtime_ns, active_dispatcher, active_tools, active_version
        try:
            cur_mtime_ns = script_file.stat().st_mtime_ns
            if cur_mtime_ns != loaded_mtime_ns:
                if "redact" in sys.modules:
                    importlib.reload(sys.modules["redact"])
                spec = importlib.util.spec_from_file_location("kkmemo_cli_hot", script_file)
                if spec and spec.loader:
                    hot_mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(hot_mod)
                    active_dispatcher = hot_mod._mcp_dispatch_tool
                    active_tools = hot_mod._filter_mcp_tools(hot_mod.MCP_TOOLS, eff_access_mode)
                    active_version = hot_mod.VERSION
                    loaded_mtime_ns = cur_mtime_ns
        except Exception:
            pass

    in_buf = sys.stdin.buffer
    out_buf = sys.stdout.buffer
    while True:
        try:
            req, framing = _mcp_read_message(in_buf)
            last_framing = framing
        except Exception as exc:
            _mcp_write_message(
                out_buf,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}},
                last_framing,
            )
            continue
        if req is None:
            return 0
        req_id = req.get("id")
        method = str(req.get("method") or "")
        params = req.get("params")
        if not isinstance(params, dict):
            params = {}

        if req_id is None:
            continue

        _maybe_hot_reload()
        if method == "initialize":
            res = {
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "kkmemo", "version": active_version},
            }
            _mcp_write_message(out_buf, {"jsonrpc": "2.0", "id": req_id, "result": res}, framing)
        elif method == "ping":
            _mcp_write_message(out_buf, {"jsonrpc": "2.0", "id": req_id, "result": {}}, framing)
        elif method == "tools/list":
            _mcp_write_message(
                out_buf, {"jsonrpc": "2.0", "id": req_id, "result": {"tools": active_tools}}, framing
            )
        elif method == "tools/call":
            t_name = str(params.get("name") or "")
            t_args = params.get("arguments")
            if t_args is None:
                t_args = {}
            try:
                rc, out_txt = active_dispatcher(t_name, t_args, repo_root, access_mode=eff_access_mode)
            except Exception as exc:
                rc, out_txt = 1, f"[kkmemo mcp] Internal error in {t_name}: {exc}"
            _mcp_write_message(
                out_buf,
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": out_txt or ("OK" if rc == 0 else "Failed")}],
                        "isError": rc != 0,
                    },
                },
                framing,
            )
        else:
            _mcp_write_message(
                out_buf,
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                },
                framing,
            )


# ---------------------------------------------------------------------------

def cmd_bump(args: argparse.Namespace, repo_root: Path) -> int:
    """Deterministic SemVer bumper for maintainers (`./kkmemo bump [patch|minor|major] [--set X.Y.Z]`)."""
    script_target = repo_root / "99-system" / "scripts" / "kkmemo_cli.py"
    if not script_target.is_file() or script_target.is_symlink():
        print(f"[kkmemo bump] Error: engine script not found at {script_target}", file=sys.stderr)
        return 1
    src_txt = script_target.read_text(encoding="utf-8")
    m_ver = re.search(r'^VERSION\s*=\s*"(\d+)\.(\d+)\.(\d+)"', src_txt, flags=re.MULTILINE)
    m_sch = re.search(r'^SCHEMA_VERSION\s*=\s*"([^"]+)"', src_txt, flags=re.MULTILINE)
    if not m_ver:
        print("[kkmemo bump] Error: could not locate VERSION = \"X.Y.Z\" in kkmemo_cli.py", file=sys.stderr)
        return 1
    old_ver = f"{m_ver.group(1)}.{m_ver.group(2)}.{m_ver.group(3)}"
    maj, min_v, pat = int(m_ver.group(1)), int(m_ver.group(2)), int(m_ver.group(3))
    explicit_ver = (getattr(args, "set_version", None) or "").strip().lstrip("v")
    new_schema = m_sch.group(1) if m_sch else SCHEMA_VERSION
    if explicit_ver:
        if not re.fullmatch(r"\d+\.\d+\.\d+", explicit_ver):
            print(f"[kkmemo bump] Error: invalid SemVer {explicit_ver!r} (expected X.Y.Z)", file=sys.stderr)
            return 1
        new_ver = explicit_ver
        new_maj = int(new_ver.split(".")[0])
        if new_maj != maj:
            new_schema = f"{new_maj}.0"
    else:
        part = (getattr(args, "part", None) or "patch").lower()
        if part == "major":
            maj += 1
            min_v = 0
            pat = 0
            new_schema = f"{maj}.0"
        elif part == "minor":
            min_v += 1
            pat = 0
        else:
            pat += 1
        new_ver = f"{maj}.{min_v}.{pat}"

    updated_txt = re.sub(
        r'^VERSION\s*=\s*"\d+\.\d+\.\d+"',
        lambda _: f'VERSION = "{new_ver}"',
        src_txt,
        count=1,
        flags=re.MULTILINE,
    )
    if m_sch and new_schema != m_sch.group(1):
        updated_txt = re.sub(
            r'^SCHEMA_VERSION\s*=\s*"[^"]+"',
            lambda _: f'SCHEMA_VERSION = "{new_schema}"',
            updated_txt,
            count=1,
            flags=re.MULTILINE,
        )
        cfg_p = repo_root / "99-system" / "config.json"
        if cfg_p.is_file() and not cfg_p.is_symlink():
            try:
                c_obj = json.loads(cfg_p.read_text(encoding="utf-8"))
                if isinstance(c_obj, dict):
                    c_obj["schema_version"] = new_schema
                    cfg_p.write_text(json.dumps(c_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except Exception:
                pass

    script_target.write_text(updated_txt, encoding="utf-8")
    badge_re = re.compile(r"(https://img\.shields\.io/badge/release-v)\d+\.\d+\.\d+(-blue)")
    for rname in ("README.md", "README.zh-CN.md"):
        rpath = repo_root / rname
        if rpath.is_file() and not rpath.is_symlink():
            try:
                rtxt = rpath.read_text(encoding="utf-8")
                new_rtxt = badge_re.sub(lambda m: f"{m.group(1)}{new_ver}{m.group(2)}", rtxt)
                if new_rtxt != rtxt:
                    rpath.write_text(new_rtxt, encoding="utf-8")
            except OSError:
                pass
    print(f"[kkmemo bump] Version bumped: {old_ver} -> {new_ver} (schema={new_schema}, git tag: v{new_ver})")
    return 0

# CLI Argument Parser & Entrypoint
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kkmemo",
        description=f"kkMemo v{VERSION} — Unified Cross-AI Memory Hub CLI & MCP Engine",
    )
    parser.add_argument("--repo-root", default=str(REPO_ROOT), help="Path to kkMemo repository root")
    parser.add_argument("-V", "--version", action="version", version=f"kkmemo {VERSION} (schema {SCHEMA_VERSION})")
    sub = parser.add_subparsers(dest="command", required=True)

    all_types = [
        "decision", "adr", "insight", "playbook", "sop", "rule",
        "preference", "project", "entity", "task", "goal",
    ]

    # 1. context (Role-Adaptive --mode interactive|autonomous|advisor|cron + --cwd / --scope / --agent)
    p_ctx = sub.add_parser("context", help="Output role-adaptive context (interactive <=160, autonomous <=240, advisor <=180, cron <=50)")
    p_ctx.add_argument("--cwd", default=None, help="Working directory to match project/entity slots")
    p_ctx.add_argument("--scope", default=None, help="Explicit scope lens name (e.g. dev, ops, work, life)")
    p_ctx.add_argument("--mode", choices=["interactive", "autonomous", "advisor", "cron"], default="interactive")
    p_ctx.add_argument("--agent", default=None, help="Agent or team/role name (e.g. muse, openclaw, steward-bot/ops)")
    p_ctx.add_argument("--refresh", action="store_true", help="Recompile before returning")
    p_ctx.add_argument("--no-pull", action="store_true", help="Skip automatic 5-min lightweight remote pull check")
    p_ctx.add_argument("--if-changed-since", dest="if_changed_since", default=None, help="Return 1-line UNCHANGED if vault compiled_at & hot state have not changed since this timestamp")
    p_ctx.add_argument("--now", default=None, help="ISO date/datetime override (testing)")

    # 2. inbox
    p_inbox = sub.add_parser("inbox", help="Manage 04-inbox/ quarantine & triage buffer (list | add | drop)")
    inbox_sub = p_inbox.add_subparsers(dest="inbox_action", required=True)
    p_inbox_list = inbox_sub.add_parser("list", help="List pending candidates in 04-inbox/ with #index & target")
    p_inbox_list.add_argument("--now", default=None)

    p_inbox_add = inbox_sub.add_parser("add", help="Add candidate (with 6h multi-bot resonance cooldown)")
    p_inbox_add.add_argument("--title", required=True)
    p_inbox_add.add_argument("--type", choices=all_types, default="insight")
    p_inbox_add.add_argument("--scope", default="general")
    p_inbox_add.add_argument("--source", default="cli-agent")
    p_inbox_add.add_argument("--source-conv", default="")
    p_inbox_add.add_argument("--confidence", choices=["high", "medium", "low"], default="medium")
    p_inbox_add.add_argument("--tags", default="")
    p_inbox_add.add_argument("--content", required=True)
    p_inbox_add.add_argument("--now", default=None)

    p_inbox_drop = inbox_sub.add_parser("drop", help="Dismiss/drop an unwanted candidate from 04-inbox/")
    p_inbox_drop.add_argument("candidate", help="Candidate filename, ID, substring, or 1-based #index from `inbox list`")
    p_inbox_drop.add_argument("--reason", default="dropped-during-triage")
    p_inbox_drop.add_argument("--now", default=None)

    # 3. remember
    p_rem = sub.add_parser("remember", help="Save or update memory in 01-state / 02-playbooks with change history")
    p_rem.add_argument("--title", required=True)
    p_rem.add_argument("--type", choices=all_types, default="decision")
    p_rem.add_argument("--scope", default=None, help="Domain scope (9 seed domains or synonym)")
    p_rem.add_argument("--new-scope", action="store_true", help="Explicitly register a custom scope in config.json")
    p_rem.add_argument("--slug", default=None)
    p_rem.add_argument("--mode", choices=["upsert", "append"], default="upsert")
    p_rem.add_argument("--source", default="cli-agent")
    p_rem.add_argument("--tags", default="")
    p_rem.add_argument("--content", default="")
    p_rem.add_argument("--file", default=None)
    p_rem.add_argument("--slot", action="append", default=[], help="Key-value slot assignment key=value (repeatable)")
    p_rem.add_argument("--del-slot", action="append", default=[], help="Delete slot key (repeatable)")
    p_rem.add_argument("--confirmed-by-user", action="store_true")
    p_rem.add_argument("--untrusted", action="store_true", help="Quarantine external email/web content in 04-inbox/")
    p_rem.add_argument("--steward", default="-", help="Task steward agent/team (when --type task)")
    p_rem.add_argument("--expires", default="-", help="Task YYYY-MM-DD expiry (when --type task)")
    p_rem.add_argument("--away", action="store_true", help="Mark task as [AWAY] travel/DND window")
    p_rem.add_argument("--done", action="store_true")
    p_rem.add_argument("--now", default=None)

    # 4. slot
    p_slot = sub.add_parser("slot", help="Update or delete key=value slots on a project or entity")
    p_slot.add_argument("target", help="Project or entity slug/title/alias")
    p_slot.add_argument("--set", dest="set_slot", action="append", default=[], help="key=value (repeatable)")
    p_slot.add_argument("--del", dest="del_slot", action="append", default=[], help="key to delete (repeatable)")
    p_slot.add_argument("--type", choices=["project", "entity"], default=None)
    p_slot.add_argument("--scope", default=None)
    p_slot.add_argument("--source", default="cli-agent")
    p_slot.add_argument("--now", default=None)

    # 5. automation (Scheduled Automations)
    p_auto = sub.add_parser("automation", help="Manage Scheduled Automations (01-state/automations.md)")
    auto_sub = p_auto.add_subparsers(dest="auto_action", required=True)
    p_auto_list = auto_sub.add_parser("list", help="List registered automations")
    p_auto_list.add_argument("--now", default=None)

    p_auto_set = auto_sub.add_parser("set", help="Register or update an exclusive automation runner lock")
    p_auto_set.add_argument("--id", required=True)
    p_auto_set.add_argument("--title", default=None)
    p_auto_set.add_argument("--schedule", default=None)
    p_auto_set.add_argument("--host-trigger", default=None)
    p_auto_set.add_argument("--runner", required=True, help="Exclusive runner agent or <team>/<role>")
    p_auto_set.add_argument("--status", choices=["running", "transferring", "paused"], default="running")
    p_auto_set.add_argument("--notes", default=None)
    p_auto_set.add_argument("--force-takeover", action="store_true")
    p_auto_set.add_argument("--now", default=None)

    p_auto_pause = auto_sub.add_parser("pause", help="Pause a registered automation")
    p_auto_pause.add_argument("--id", required=True)
    p_auto_pause.add_argument("--source", default="cli-agent")
    p_auto_pause.add_argument("--now", default=None)

    p_auto_rm = auto_sub.add_parser("remove", help="Remove a registered automation")
    p_auto_rm.add_argument("--id", required=True)
    p_auto_rm.add_argument("--source", default="cli-agent")
    p_auto_rm.add_argument("--now", default=None)

    # 6. task (Prospective Schedule, [AWAY] Window & 2-Strike Nudge Cap)
    p_task = sub.add_parser("task", help="Manage prospective schedule, [AWAY] window & 2-strike nudge cap")
    task_sub = p_task.add_subparsers(dest="task_action", required=True)
    p_task_list = task_sub.add_parser("list", help="List active schedule & tasks")
    p_task_list.add_argument("--now", default=None)

    p_task_add = task_sub.add_parser("add", help="Add prospective task or [AWAY] travel/DND window")
    p_task_add.add_argument("--title", required=True)
    p_task_add.add_argument("--content", default="")
    p_task_add.add_argument("--steward", default="-")
    p_task_add.add_argument("--expires", default="-", help="YYYY-MM-DD expiration date")
    p_task_add.add_argument("--away", action="store_true", help="Create [AWAY] travel/DND window")
    p_task_add.add_argument("--kind", choices=["TODO", "AWAY", "P0", "P1"], default="TODO")
    p_task_add.add_argument("--source", default="cli-agent")
    p_task_add.add_argument("--now", default=None)

    p_task_nudge = task_sub.add_parser("nudge", help="Record a nudge attempt (enforces shared 2-strike cap & snooze/mute)")
    p_task_nudge.add_argument("target", help="Task ID or title")
    p_task_nudge.add_argument("--source", default="cli-agent")
    p_task_nudge.add_argument("--now", default=None)

    p_task_snooze = task_sub.add_parser("snooze", help="Snooze task nudges until YYYY-MM-DD")
    p_task_snooze.add_argument("target", help="Task ID or title")
    p_task_snooze.add_argument("--until", required=True, help="YYYY-MM-DD")
    p_task_snooze.add_argument("--source", default="cli-agent")
    p_task_snooze.add_argument("--now", default=None)

    p_task_mute = task_sub.add_parser("mute", help="Mute task nudges permanently")
    p_task_mute.add_argument("target", help="Task ID or title")
    p_task_mute.add_argument("--source", default="cli-agent")
    p_task_mute.add_argument("--now", default=None)

    p_task_done = task_sub.add_parser("done", help="Complete and archive task")
    p_task_done.add_argument("target", help="Task ID or title")
    p_task_done.add_argument("--source", default="cli-agent")
    p_task_done.add_argument("--now", default=None)

    # 7. touch
    p_touch = sub.add_parser("touch", help="Refresh doc timestamp & clear STALE_REF warning after review")
    p_touch.add_argument("path", help="Relative or absolute path to project/playbook")
    p_touch.add_argument("--source", default="cli-agent")
    p_touch.add_argument("--now", default=None)

    # 8. promote
    p_prom = sub.add_parser("promote", help="Promote candidate from 04-inbox/ into 01-state/ or merge into 02-playbooks/")
    p_prom.add_argument("candidate")
    p_prom.add_argument("--type", choices=all_types, default=None)
    p_prom.add_argument("--slug", default=None, help="Existing playbook/project slug to merge into")
    p_prom.add_argument("--mode", choices=["upsert", "append"], default=None)
    p_prom.add_argument("--confirmed-by-user", action="store_true", help="Required when promoting untrusted-external candidates")
    p_prom.add_argument("--source", default=None)
    p_prom.add_argument("--now", default=None)

    # 9. supersede
    p_sup = sub.add_parser("supersede", help="Retire outdated doc out of CONTEXT.md & 00-lenses/")
    p_sup.add_argument("path")
    p_sup.add_argument("--reason", required=True)
    p_sup.add_argument("--by", default=None)
    p_sup.add_argument("--status", choices=["superseded", "completed", "archived", "deprecated"], default="superseded")
    p_sup.add_argument("--source", default="cli-agent")
    p_sup.add_argument("--force-unlock", action="store_true")
    p_sup.add_argument("--now", default=None)

    # 10. pulse
    p_pulse = sub.add_parser("pulse", help="Zero-friction passive capture of objective commit/session progress")
    p_pulse.add_argument("--cwd", default=None)
    p_pulse.add_argument("--source", default="pulse-hook")
    p_pulse.add_argument("--summary", default=None)
    p_pulse.add_argument("--files", default=None)
    p_pulse.add_argument("--focus", default=None)
    p_pulse.add_argument("--scope", default=None)
    p_pulse.add_argument("--candidate-pref", default=None, help="Subjective observation -> always routed to 04-inbox/")
    p_pulse.add_argument("--now", default=None)

    # 11. consolidate / evolve / status / compile / reindex
    for c_name in ("consolidate", "evolve"):
        p_cons = sub.add_parser(c_name, help="Memory maintenance: TTL expiry, auto-dormancy, stale_refs & compile")
        p_cons.add_argument("--now", default=None, help="ISO date/datetime override for deterministic TTL testing")
        p_cons.add_argument("--handoff-ttl-days", type=int, default=None)
        p_cons.add_argument("--project-ttl-days", type=int, default=None)
        p_cons.add_argument("--inbox-ttl-days", type=int, default=None)

    for s_name in ("status", "reindex", "compile"):
        p_st = sub.add_parser(s_name, help="Rebuild catalog, FTS5, CONTEXT.md & 00-lenses/")
        p_st.add_argument("--now", default=None)

    # 12. search
    p_search = sub.add_parser("search", help="Sub-20ms CJK 2-Gram FTS5 search across 4 folders")
    p_search.add_argument("query")
    p_search.add_argument(
        "--layer",
        choices=["STATE", "PLAYBOOK", "EPISODE", "INBOX", "state", "playbook", "episode", "inbox"],
        default=None,
    )
    p_search.add_argument("--scope", default=None)
    p_search.add_argument("--source", default=None)
    p_search.add_argument("--limit", type=int, default=10)

    # 13. redact
    p_redact = sub.add_parser("redact", help="Scan or scrub sensitive credentials across files")
    p_redact.add_argument("path", nargs="?", default=None)
    p_redact.add_argument("--check", action="store_true")
    p_redact.add_argument("--in-place", action="store_true")

    # 14. sync, pull & undo
    p_sync = sub.add_parser("sync", help="Auto-harvest + secret check + compile + commit (+ zero-data-loss 3-way rebase push)")
    p_sync.add_argument("-m", "--message", default=None)
    p_sync.add_argument("--push", action="store_true")
    p_sync.add_argument("--no-harvest", action="store_true", help="Skip automatic local session harvest during sync")
    p_sync.add_argument("--home-dir", default=None, help=argparse.SUPPRESS)
    p_pull = sub.add_parser("pull", help="Pull latest remote changes and recompile summary + lenses")
    p_pull.add_argument("--smart", action="store_true", help="Skip network pull if pulled within --max-age seconds")
    p_pull.add_argument("--force", action="store_true", help="Force network pull even with --smart")
    p_pull.add_argument("--max-age", type=int, default=300, help="Freshness window in seconds for --smart (default: 300)")

    p_undo = sub.add_parser("undo", help="Safely revert last commit (git revert --no-edit HEAD) and recompile")
    p_undo.add_argument("--push", action="store_true")

    # 15. handoff
    p_ho = sub.add_parser("handoff", help="Update active workstreams table (01-state/handoff.md)")
    p_ho.add_argument("--source", required=True)
    p_ho.add_argument("--focus", required=True)
    p_ho.add_argument("--scope", default=None)
    p_ho.add_argument("--completed", required=True)
    p_ho.add_argument("--next", default="-")
    p_ho.add_argument("--status", choices=["active", "done"], default="active")
    p_ho.add_argument("--done", action="store_true")
    p_ho.add_argument("--done-task", default=None)
    p_ho.add_argument("--now", default=None)

    # 16. log-session & harvest
    p_log = sub.add_parser("log-session", help="Archive conversation/session into 03-episodes/<source>/YYYY/MM/")
    p_log.add_argument("--source", required=True)
    p_log.add_argument("--title", required=True)
    p_log.add_argument("--session-id", default=None)
    p_log.add_argument("--host", default=None, help="Device hostname override (auto-detected if omitted)")
    p_log.add_argument("--summary", default="")
    p_log.add_argument("--content", default="")
    p_log.add_argument("--file", default=None)
    p_log.add_argument("--now", default=None)

    p_harv = sub.add_parser("harvest", help="Losslessly harvest local CLI/IDE/T3 & ChatGPT export sessions into 03-episodes/")
    p_harv.add_argument("--codex", action="store_true", help="Scan ~/.codex/sessions")
    p_harv.add_argument("--dsh", action="store_true", help="Scan ~/.dsh/sessions")
    p_harv.add_argument("--claude", action="store_true", help="Scan ~/.claude/projects")
    p_harv.add_argument("--opencode", action="store_true", help="Scan ~/.local/share/opencode/opencode.db")
    p_harv.add_argument("--antigravity", action="store_true", help="Scan ~/.gemini/antigravity/brain")
    p_harv.add_argument("--t3", action="store_true", help="Scan ~/.t3/userdata/providers")
    p_harv.add_argument("--all-local", action="store_true", help="Scan all local CLI/IDE/T3 session directories")
    p_harv.add_argument(
        "--sources",
        default=None,
        help="Comma-separated local sources to scan (claude,codex,opencode,antigravity,t3,dsh,all,none)",
    )
    p_harv.add_argument(
        "--all-time",
        action="store_true",
        help="Import all historical local sessions regardless of age",
    )
    p_harv.add_argument("--chatgpt", default=None, help="Path to OpenAI ChatGPT export .zip or conversations.json")
    p_harv.add_argument("--codex-dir", default=None, help="Custom codex sessions directory override")
    p_harv.add_argument("--dsh-dir", default=None, help="Custom dsh sessions directory override")
    p_harv.add_argument("--claude-dir", default=None, help="Custom claude projects directory override")
    p_harv.add_argument("--opencode-dir", default=None, help="Custom opencode data directory or opencode.db override")
    p_harv.add_argument("--antigravity-dir", default=None, help="Custom antigravity brain directory override")
    p_harv.add_argument("--t3-dir", default=None, help="Custom T3 providers directory override")
    p_harv.add_argument("--home-dir", default=None, help="Home directory override for local session scanning")
    p_harv.add_argument("--since-days", type=int, default=14)
    p_harv.add_argument("--dry-run", action="store_true")

    # 17. install / init / hook-repo / upgrade-engine / mcp
    for cmd_alias in ("install", "init"):
        p_inst = sub.add_parser(cmd_alias, help="One-command machine setup + pre-commit secret blocker")
        p_inst.add_argument("--name", default=None)
        p_inst.add_argument("--github", default=None)
        p_inst.add_argument(
            "--lang",
            default=None,
            help="Preferred working language (e.g. en, zh-CN, zh-TW, ja, ko, es, fr, de)",
        )
        p_inst.add_argument("--timezone", default=None, help="Explicit IANA timezone (auto-detected if omitted)")
        p_inst.add_argument("--private-readme", action="store_true")
        p_inst.add_argument("--home-dir", default=None)
        p_inst.add_argument("--mode", choices=["interactive", "autonomous"], default="interactive")
        p_inst.add_argument("--agent", default=None, help="Agent name when --mode autonomous")
        p_inst.add_argument(
            "--probe",
            action="store_true",
            help="Read-only JSON environment & language probe (modifies zero files)",
        )
        p_inst.add_argument(
            "--clients",
            default=None,
            help="Selective local client wiring: <csv|all|none> (claude,codex,cursor,antigravity,t3,dsh)",
        )
        p_inst.add_argument(
            "--harvest-sources",
            default=None,
            help="Per-machine auto-harvest sources on sync: <csv|same|all|none>",
        )

    p_hook = sub.add_parser("hook-repo", help="Install lightweight post-commit passive pulse hook in a code repo")
    p_hook.add_argument("target_repo", help="Path to git code repository")
    p_hook.add_argument("--source", default="git-hook")

    p_upg = sub.add_parser("upgrade-engine", help="Upgrade engine files without touching user memory 01~04")
    p_upg.add_argument("--from", dest="source_dir", default=None, help="Optional local upstream kkMemo directory (omit to fetch latest release from GitHub)")
    p_upg.add_argument("--repo", dest="repo_url", default=None, help="Optional upstream git repository URL override")
    p_upg.add_argument("--tag", dest="tag", default=None, help="Optional upstream release tag (e.g. v1.4.7)")
    p_upg.add_argument("--check", action="store_true", help="Check upstream for a newer release without modifying files")
    p_upg.add_argument("--disable-check", action="store_true", help="Disable periodic update checks in 99-system/config.json")
    p_upg.add_argument("--enable-check", action="store_true", help="Enable periodic update checks in 99-system/config.json")
    p_upg.add_argument("--force", action="store_true", help="Reinstall engine files even if already on the latest upstream version")

    p_bump = sub.add_parser("bump", help="Bump SemVer VERSION in kkmemo_cli.py (patch|minor|major)")
    p_bump.add_argument("part", nargs="?", choices=["patch", "minor", "major"], default="patch")
    p_bump.add_argument("--set", dest="set_version", default=None, help="Set explicit X.Y.Z SemVer")

    p_mcp = sub.add_parser("mcp", help="Run zero-dependency MCP stdio JSON-RPC 2.0 server (12 tools; supports --inbox-only / --read-only)")
    mcp_tier_grp = p_mcp.add_mutually_exclusive_group()
    mcp_tier_grp.add_argument("--inbox-only", dest="inbox_only", action="store_true", help="Member-bot tier: expose only kkmemo_context, kkmemo_search, and kkmemo_inbox_add (add|list)")
    mcp_tier_grp.add_argument("--read-only", dest="read_only", action="store_true", help="Read-only tier: expose only kkmemo_context and kkmemo_search")

    return parser


def _dispatch_command(args: argparse.Namespace, repo_root: Path) -> int:
    if args.command == "context":
        return cmd_context(args, repo_root)
    if args.command == "inbox":
        if args.inbox_action == "list":
            return cmd_inbox_list(args, repo_root)
        if args.inbox_action == "drop":
            return cmd_inbox_drop(args, repo_root)
        return cmd_inbox_add(args, repo_root)
    if args.command == "remember":
        return cmd_remember(args, repo_root)
    if args.command == "slot":
        return cmd_slot(args, repo_root)
    if args.command == "automation":
        return cmd_automation(args, repo_root)
    if args.command == "task":
        return cmd_task(args, repo_root)
    if args.command == "touch":
        return cmd_touch(args, repo_root)
    if args.command == "promote":
        return cmd_promote(args, repo_root)
    if args.command == "supersede":
        return cmd_supersede(args, repo_root)
    if args.command == "pulse":
        return cmd_pulse(args, repo_root)
    if args.command in ("consolidate", "evolve"):
        return cmd_consolidate(args, repo_root)
    if args.command in ("status", "reindex", "compile"):
        now_ov = _effective_now(getattr(args, "now", None), repo_root) if getattr(args, "now", None) else None
        return cmd_status(repo_root, now_override=now_ov)
    if args.command == "search":
        return cmd_search(args, repo_root)
    if args.command == "redact":
        target = Path(args.path).expanduser().resolve() if args.path else repo_root
        sub_argv = [str(target)]
        if args.check:
            sub_argv.append("--check")
        if args.in_place:
            sub_argv.append("--in-place")
        return redact.main(sub_argv)
    if args.command == "sync":
        return cmd_sync(args, repo_root)
    if args.command == "pull":
        return cmd_pull(args, repo_root)
    if args.command == "undo":
        return cmd_undo(args, repo_root)
    if args.command == "handoff":
        return cmd_handoff(args, repo_root)
    if args.command == "log-session":
        return cmd_log_session(args, repo_root)
    if args.command == "harvest":
        return cmd_harvest(args, repo_root)
    if args.command in ("install", "init"):
        return cmd_install(args, repo_root)
    if args.command == "hook-repo":
        return cmd_hook_repo(args, repo_root)
    if args.command == "upgrade-engine":
        return cmd_upgrade_engine(args, repo_root)
    if args.command == "bump":
        return cmd_bump(args, repo_root)
    if args.command == "mcp":
        mcp_mode = (
            "read-only"
            if getattr(args, "read_only", False)
            else ("inbox-only" if getattr(args, "inbox_only", False) else "full")
        )
        return cmd_mcp(repo_root, access_mode=mcp_mode)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    _ensure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root).expanduser().resolve()

    mutating_cmds = {
        "inbox", "remember", "slot", "automation", "task", "touch", "promote",
        "supersede", "pulse", "consolidate", "evolve", "status", "reindex", "compile",
        "sync", "pull", "undo", "handoff", "log-session", "harvest",
        "install", "init", "hook-repo", "upgrade-engine",
    }
    is_readonly_probe = args.command in ("install", "init") and bool(getattr(args, "probe", False))
    if not is_readonly_probe and (
        args.command in mutating_cmds or (args.command == "redact" and getattr(args, "in_place", False))
    ):
        return int(_with_repo_lock(repo_root, lambda: _dispatch_command(args, repo_root)))
    return _dispatch_command(args, repo_root)


if __name__ == "__main__":
    sys.exit(main())
