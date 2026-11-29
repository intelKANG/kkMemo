#!/usr/bin/env python3
"""
kkMemo Unified CLI & MCP Engine (`./kkmemo`) — Role-Adaptive & Multi-Agent Hardened Memory OS
Zero-Dependency Python 3 (Stdlib Only).

Cognitive 4-Zone + Role-Adaptive Multi-View Lenses Layout:
  - `00-lenses/`    Derived scope/topic lenses (`<scope>.md`, <=150), `advisor.md` (<=180), `steward.md` (<=240)
  - `01-state/`     Living State: `handoff.md`, `profile.md`, `entities.md`, `automations.md`, `projects/`
  - `02-playbooks/` Unified Craft Handbooks, Rules, ADRs (`adr-NNN-<slug>.md`) & Insights (`<slug>.md`)
  - `03-episodes/`  Immutable Episodic History (`<source>/YYYY/MM/` & `expired-inbox/`)
  - `04-inbox/`     Zero-Friction Capture & Quarantine Buffer (`list|add|drop` + `promote`, 60-day TTL)
"""
from __future__ import annotations

import argparse
import contextlib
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
VERSION = "1.3.2"
MAX_KERNEL_LINES = 90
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
AUTO_MITOSIS_THRESHOLD = 3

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
    "project", "playbook", "adr", "sop", "rule", "insight", "decision",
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


def _ui_skeleton_from_lang(preferred_lang: str) -> str:
    s = (preferred_lang or "").strip()
    low = s.lower()
    if low.startswith("zh") or "中文" in s or "汉语" in s or "漢語" in s:
        return "zh"
    return "en"


def _language_directive_line(preferred_lang: str) -> Optional[str]:
    s = (preferred_lang or "").strip()
    norm = s.lower().replace("_", "-")
    if not norm or norm in ("auto", "en", "en-us", "en-gb", "english", "zh-cn", "zh-hans", "zh", "简体中文"):
        return None
    safe_disp = re.sub(r"[*_`\r\n]+", "", s).strip()[:40]
    if not safe_disp:
        return None
    return (
        f"🌐 **Preferred Language**: Always write memory summaries, titles, playbooks, handoff notes, "
        f"and user-facing replies in **{safe_disp}** (keep structural Markdown section & table headers intact)."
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
    """Return `(ui_skeleton, preferred_lang)` where `ui_skeleton` is `'zh'` or `'en'`."""
    root = (repo_root or REPO_ROOT).resolve()
    cfg = _load_repo_config(root)
    raw_lang = str(cfg.get("language") or "").strip()
    if raw_lang and raw_lang.lower() != "auto":
        san, err = _sanitize_language_arg(raw_lang)
        eff = san if (san and not err) else "en"
        return _ui_skeleton_from_lang(eff), eff
    if _is_legacy_zh_vault(root, cfg):
        return "zh", "zh-CN"
    return "en", "en"


CANONICAL_CLIENTS: Tuple[str, ...] = (
    "claude",
    "codex",
    "cursor",
    "antigravity",
    "t3",
    "dsh",
)
HARVESTABLE_CLIENTS: Tuple[str, ...] = (
    "claude",
    "codex",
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


def _infer_doc_ui_skeleton(text: str, fallback: str = "zh") -> str:
    if not text:
        return fallback
    if any(
        zh_m in text
        for zh_m in ("历史演进记录", "核心事实槽位", "活跃事项实时交接表", "个人身份与长期背景", "活跃与已登记自动化任务表")
    ):
        return "zh"
    if any(
        en_m in text
        for en_m in (
            "## Bi-Temporal History",
            "## Atomic Fact Slots",
            "## 1. Active Workstreams",
            "## 1. Identity & Background",
            "## 1. Registered Automations",
        )
    ):
        return "en"
    return fallback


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
    r"^(?:[-*]\s*\*\((?:空白待建立|Empty|No active)[^)]*\)\*|"
    r"\|\s*\*\((?:空白待建立|暂无活跃待办|暂无注册的后台自动化任务|Empty|No active|No registered)[^)]*\)\*[^\n]*)$",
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


def _split_history_table(raw: str) -> Tuple[str, List[str]]:
    """Split a Markdown file into (main_part, history_table_rows)."""
    hist_match = re.search(r"(\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)[\s\S]*)", raw)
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
# Atomic Fact Slots & Entity Parsing Helpers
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
    """Parse Atomic Fact Slots table rows into [(key, value, date, source)]."""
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


def _render_slots_table(slots: List[Tuple[str, str, str, str]], ui_skeleton: str = "zh") -> str:
    hdr = (
        "| Slot (`slot`) | Value (`value`) | Updated | Source |"
        if ui_skeleton == "en"
        else "| 槽位键 (`slot`) | 当前值 (`value`) | 更新时间 | 来源 |"
    )
    lines = [
        hdr,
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
    ui_skeleton: str = "zh",
) -> Tuple[List[Tuple[str, str, str, str]], List[str]]:
    """Mutate slots in-place and produce Bi-Temporal change notes without touching other slots."""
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
                unchanged_lbl = "verified unchanged" if ui_skeleton == "en" else "核对保持"
                change_notes.append(f"slot[{k}]: {unchanged_lbl} {new_v}{suffix}")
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
            r"\|\s*(?:槽位键|Slot\s*\(`slot`\))[^\n]*\n\|\s*:---[^\n]*(?:\n\|[^\n]*)*",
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
# CJK / Japanese Kana / Korean Hangul 2-Gram Tokenizer & Search Helpers
# ---------------------------------------------------------------------------

CJK_KANA_HANGUL_RUN_RE = re.compile(
    r"[\u3040-\u309f\u30a0-\u30fa\u30fc-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af]+|[^\W_]+"
)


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
    norm_text = unicodedata.normalize("NFC", text).lower()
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
    norm_text = unicodedata.normalize("NFC", text or "").lower()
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
    r")",
    re.IGNORECASE,
)


def _strip_cn_framing(query: str) -> str:
    q = (query or "").strip()
    if not q:
        return ""
    cleaned = q
    en_m = _EN_CONV_QUERY_PREFIX_RE.match(cleaned)
    if en_m:
        cleaned = cleaned[en_m.end() :].strip()
        cleaned = re.sub(r"[?？.。!！]+$", "", cleaned).strip()
    framing_phrases = [
        "帮我查一下", "帮我搜一下", "帮我找一下", "请问之前关于", "请问一下",
        "查一下之前", "之前关于", "以前关于", "查一下", "搜一下", "找一下",
        "有关的", "相关的", "的记忆", "的记录", "的讨论", "之前的", "以前的",
        "请问", "关于",
    ]
    for phrase in framing_phrases:
        cleaned = cleaned.replace(phrase, " ")
    cleaned = re.sub(r"(?:^|\s+)(?:之前|以前|请问|一下)(?=\s|$)", " ", cleaned)
    cleaned = re.sub(r"(?:记忆|记录|之前|以前|一下|吗|呢)$", "", cleaned.strip())
    cleaned = re.sub(r"^(?:记忆|记录|之前|以前|一下)\s+", "", cleaned.strip())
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
    Normalize a raw scope into one of the 9 Canonical Seed Scopes (or custom/mitosis scopes):
    Returns `(resolved_scope, preserved_tag_or_none)`.
    """
    s = slugify(raw_scope or "general")
    if s in ("steward", "advisor"):
        return "general", s
    cfg = _load_repo_config(repo_root)
    custom_raw = cfg.get("custom_scopes") or []
    custom_scopes = {slugify(str(x)) for x in custom_raw if str(x).strip() and slugify(str(x)) not in ("steward", "advisor")}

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

    if _count_active_topic_items(repo_root, s, exclude_path=exclude_path) >= AUTO_MITOSIS_THRESHOLD:
        return s, None

    return "general", s


def _promote_mitosis_scopes(repo_root: Path) -> List[str]:
    """
    Auto-Mitosis: When >= 3 active projects/playbooks share a non-structural topic tag
    that was previously parked in `scope: "general"`, promote their `scope` to that topic!
    """
    tag_docs: Dict[str, List[Path]] = {}
    for sub_dir in ("01-state/projects", "02-playbooks"):
        base = repo_root / sub_dir
        if not base.exists():
            continue
        for p in sorted(base.glob("*.md")):
            if p.name.startswith(".") or p.name.lower() == "readme.md":
                continue
            meta, _ = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            if str(meta.get("status", "active")).lower() in RETIRED_STATUSES:
                continue
            sc = slugify(str(meta.get("scope") or "general"))
            tags = meta.get("topic_tags") or meta.get("tags") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            topics = {slugify(str(t)) for t in tags if str(t).strip()}
            if sc not in STRUCTURAL_TAGS:
                topics.add(sc)
            for tp in topics:
                if tp and tp not in STRUCTURAL_TAGS and tp not in SCOPE_SYNONYMS:
                    tag_docs.setdefault(tp, []).append(p)

    promoted_scopes: List[str] = []
    for tp, paths in sorted(tag_docs.items()):
        if len(paths) >= AUTO_MITOSIS_THRESHOLD:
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
    prev_entries = _load_previous_catalog(catalog_path)

    entity_ts_map = _collect_entity_timestamps(repo_root)

    catalog_entries: List[Dict[str, Any]] = []
    body_cache_by_path: Dict[str, str] = {}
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
            rel_path = fpath.relative_to(repo_root).as_posix()
            seen_paths.add(rel_path)
            layer = classify_layer(rel_path)
            counts_by_layer[layer] = counts_by_layer.get(layer, 0) + 1

            try:
                raw_text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            meta, body = parse_frontmatter(raw_text)
            body_cache_by_path[rel_path] = body
            parts = Path(rel_path).parts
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

    catalog_entries.sort(key=lambda e: str(e.get("path") or ""))

    with open(catalog_path, "w", encoding="utf-8") as fp:
        for entry in catalog_entries:
            fp.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # Build SQLite FTS5 Full-Text Search Index atomically (`99-system/.kkmemo_fts.db`)
    fts_path = sys_dir / ".kkmemo_fts.db"
    tmp_fts = sys_dir / f".kkmemo_fts.db.tmp.{os.getpid()}"
    try:
        if tmp_fts.exists():
            tmp_fts.unlink()
        with contextlib.closing(sqlite3.connect(str(tmp_fts))) as conn:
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
            for entry in catalog_entries:
                rel_p = entry["path"]
                body_txt = body_cache_by_path.get(rel_p, "")
                tags_str = " ".join(str(t) for t in (entry.get("tags") or []))
                rel_str = ", ".join(entry.get("related") or [])
                stale_str = ", ".join(entry.get("stale_refs") or [])
                rows_to_insert.append(
                    (
                        rel_p,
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
                )
            conn.executemany(
                "INSERT INTO docs_fts ("
                "path, layer, source, status, recorded_at, scope, kind, "
                "title_disp, summary_disp, related, stale_refs, body_raw, "
                "title_seg, tags_seg, summary_seg, body_seg"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows_to_insert,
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
        "ID (id)",
        "Slot (slot)",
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


TASKS_SECTION_HEADER = (
    "## 2. 跨会话近期日程与活跃待办队列 (Active Schedule & Tasks Queue)\n\n"
    "| 任务 ID | 事项标题 | 状态/类型 | 主理 (`steward`) | 期限 (`expires`) | 提醒状态 (`nudge_state`) | 详情描述 |\n"
    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
)
TASKS_SECTION_HEADER_EN = (
    "## 2. Active Schedule & Tasks Queue\n\n"
    "| Task ID | Title | Type | Steward (`steward`) | Expires (`expires`) | Nudge State (`nudge_state`) | Details |\n"
    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
)
TASKS_EMPTY_ROW = "| *(暂无活跃待办)* | - | - | - | - | - | - |"
TASKS_EMPTY_ROW_EN = "| *(No active tasks)* | - | - | - | - | - | - |"
TASKS_SEC2_RE = re.compile(
    r"(##\s+2\.\s+(?:跨会话|Active\s+(?:Schedule\s*&\s*)?Tasks)[^\n]*\n+(?:\|[^\n]*\n\|[^\n]*\n))([\s\S]*?)(?=\n##\s+(?!2\.)|\Z)"
)

AUTOMATIONS_EMPTY_ROW = "| *(暂无注册的后台自动化任务)* | - | - | - | - | - | - | - |"
AUTOMATIONS_EMPTY_ROW_EN = "| *(No registered background automations)* | - | - | - | - | - | - | - |"


def _tasks_section_header(ui_skeleton: str) -> str:
    return TASKS_SECTION_HEADER_EN if ui_skeleton == "en" else TASKS_SECTION_HEADER


def _tasks_empty_row(ui_skeleton: str) -> str:
    return TASKS_EMPTY_ROW_EN if ui_skeleton == "en" else TASKS_EMPTY_ROW


def _automations_empty_row(ui_skeleton: str) -> str:
    return AUTOMATIONS_EMPTY_ROW_EN if ui_skeleton == "en" else AUTOMATIONS_EMPTY_ROW


def _history_section_header(ui_skeleton: str, is_handoff: bool = False) -> str:
    if ui_skeleton == "en":
        if is_handoff:
            return (
                "## Bi-Temporal History\n\n"
                "| valid_from | valid_until | Agent | Handoff Summary |\n"
                "| :--- | :--- | :--- | :--- |"
            )
        return (
            "## Bi-Temporal History\n\n"
            "| valid_from | valid_until | Change Summary | Source Agent |\n"
            "| :--- | :--- | :--- | :--- |"
        )
    if is_handoff:
        return (
            "## 历史演进记录 (Bi-Temporal History)\n\n"
            "| 生效起 (valid_from) | 生效止 (valid_until) | 执勤 Agent | 阶段交接摘要 |\n"
            "| :--- | :--- | :--- | :--- |"
        )
    return (
        "## 历史演进记录 (Bi-Temporal History)\n\n"
        "| 生效起 (valid_from) | 生效止 (valid_until) | 变更说明 | 来源 Agent |\n"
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
    exp_tag = "[Auto-Expired]" if doc_ui == "en" else "[到期自动归档]"
    for ev in reversed(evicted):
        note = f"{exp_tag} {ev['id']} {ev['title']} (expired {ev['expires']})".replace("|", "/")
        new_hist.insert(0, f"| `{today}` | `{today}` | `auto-expiry` | {note} |")
    new_hist = new_hist[:MAX_HISTORY_ROWS]

    hist_header = _history_section_header(doc_ui, is_handoff=True)
    handoff_path.write_text(
        updated_main.rstrip() + "\n\n" + hist_header + "\n" + "\n".join(new_hist) + "\n",
        encoding="utf-8",
    )
    return [ev["id"] for ev in evicted]


def _ensure_automations_file(
    auto_path: Path, today: str, iso_now: str, ui_skeleton: Optional[str] = None
) -> None:
    if auto_path.exists():
        return
    eff_ui = ui_skeleton or _resolve_repo_language(auto_path.parent.parent)[0]
    auto_path.parent.mkdir(parents=True, exist_ok=True)
    if eff_ui == "en":
        auto_path.write_text(
            "\n".join(
                [
                    "---",
                    'id: "state-automations"',
                    "layer: STATE",
                    "type: automation",
                    'title: "Exclusive Automation Registry"',
                    "status: active",
                    "locked: true",
                    "confidence: high",
                    'source: "system-init"',
                    f'recorded_at: "{iso_now}"',
                    f'updated_at: "{iso_now}"',
                    f'valid_from: "{today}"',
                    "valid_until: null",
                    'topic_tags: ["automations", "cron", "locked"]',
                    'summary: "Cross-agent exclusive lock registry for background cron jobs and daemons."',
                    "---",
                    "",
                    "# Exclusive Automation Registry",
                    "",
                    "> **🔒 Exclusive Runner Lock**: Every autonomous agent MUST check this table before creating a Cron / Heartbeat / background poller. If an `id` is already `running` or `transferring` under another `active_runner`, do NOT duplicate it; pass `./kkmemo automation set ... --force-takeover` ONLY when the user explicitly orders a handoff and stop the previous host trigger.",
                    "",
                    "## 1. Registered Automations",
                    "",
                    "| ID (`id`) | Automation (`title`) | Schedule (`schedule`) | Host Trigger (`host_trigger`) | Active Runner (`active_runner`) | Status (`status`) | Updated | Notes (`notes`) |",
                    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                    AUTOMATIONS_EMPTY_ROW_EN,
                    "",
                    "## Bi-Temporal History",
                    "",
                    "| valid_from | valid_until | Change Summary | Source Agent |",
                    "| :--- | :--- | :--- | :--- |",
                    f"| `{today}` | `present` | Initialized exclusive automation lock registry | `system-init` |",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return
    auto_path.write_text(
        "\n".join(
            [
                "---",
                'id: "state-automations"',
                "layer: STATE",
                "type: automation",
                'title: "后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)"',
                "status: active",
                "locked: true",
                "confidence: high",
                'source: "system-init"',
                f'recorded_at: "{iso_now}"',
                f'updated_at: "{iso_now}"',
                f'valid_from: "{today}"',
                "valid_until: null",
                'topic_tags: ["automations", "cron", "locked"]',
                'summary: "跨 Agent 后台定时任务与常驻进程独占锁台账（防止多 Agent 重复创建定时任务）。"',
                "---",
                "",
                "# 后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)",
                "",
                "> **🔒 独占执行锁 (`Exclusive Runner Lock`)**：任何自主型 Agent 创建 Cron / Heartbeat / 后台轮询前必须先查本表。若同 `id` 已有 `running` 或 `transferring` 状态的其他 `active_runner` 执勤，严禁重复创建；仅在用户明确要求移交时使用 `./kkmemo automation set ... --force-takeover` 并停用旧宿主触发器。",
                "",
                "## 1. 活跃与已登记自动化任务表 (Registered Automations)",
                "",
                "| 任务 ID (`id`) | 自动化/常驻任务 (`title`) | 周期/触发 (`schedule`) | 物理触发器 (`host_trigger`) | 独占执勤 (`active_runner`) | 状态 (`status`) | 更新时间 | 备注/红线 (`notes`) |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                AUTOMATIONS_EMPTY_ROW,
                "",
                "## 历史演进记录 (Bi-Temporal History)",
                "",
                "| 生效起 (valid_from) | 生效止 (valid_until) | 变更说明 | 来源 Agent |",
                "| :--- | :--- | :--- | :--- |",
                f"| `{today}` | `present` | 初始化后台自动化独占锁注册表 | `system-init` |",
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
        if (
            not s.startswith("|")
            or ":---" in s
            or "任务 ID" in s
            or "ID (`id`)" in s
            or "暂无注册的后台自动化任务" in s
            or "No registered background automations" in s
        ):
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
        r"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+(?:历史演进记录|Bi-Temporal History)|\Z)",
        body,
    )
    if m_sec1:
        for ln in m_sec1.group(1).splitlines():
            s = ln.strip()
            if (
                not s.startswith("|")
                or ":---" in s
                or "事项 / 项目" in s
                or "Workstream (`focus`)" in s
                or "空白待建立" in s
                or "*(Empty" in s
            ):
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
    active_body = re.split(
        r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", body
    )[0].strip()
    active_body = re.sub(r"^#\s+[^\n]+\n*", "", active_body).strip()
    compact_lines = _strip_empty_tables_and_orphans(active_body.splitlines())

    out: List[str] = [f"### {title} ([`{rel_p}`](./{rel_p}))"]
    if not compact_lines:
        if eff_ui == "en":
            out.append("- *(Empty baseline — populate via `./kkmemo remember`)*")
        else:
            out.append("- *(空白基线，待通过 `./kkmemo remember` 沉淀)*")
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
                preview += (
                    f", etc. ({len(hidden_titles)} total)"
                    if eff_ui == "en"
                    else f" 等共 {len(hidden_titles)} 项"
                )
            if len(preview) > 220:
                preview = preview[:217] + "..."
            if eff_ui == "en":
                out.append(
                    f"- *({len(hidden_titles)} more active entries: {preview} — see [`{rel_p}`](./{rel_p}))*"
                )
            else:
                out.append(
                    f"- *(另有 {len(hidden_titles)} 条已生效记录: {preview}，详见 [`{rel_p}`](./{rel_p}))*"
                )
        else:
            if eff_ui == "en":
                out.append(f"- *(Full details in [`{rel_p}`](./{rel_p}))*")
            else:
                out.append(f"- *(完整详情点读 [`{rel_p}`](./{rel_p}))*")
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
    main_body = re.split(r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", body)[0]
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
      1) Auto-evict expired tasks (`expires < today` in owner timezone) & promote Auto-Mitosis scopes (`>=3` items).
      2) Derived Static Scope & Topic Lenses (`00-lenses/<scope>.md`, <=150 lines) ONLY for scopes/topics
         with >=1 real item (Zero-Item Auto-Hide + Zero-Blindness Overflow).
      3) Autonomous Steward Panorama (`00-lenses/steward.md`, <=240 lines) when repo has real state.
      4) Universal L0 Router (`CONTEXT.md`, <=90 lines) with `[AWAY]` banner, `automations` summary,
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
    promoted_mitosis = _promote_mitosis_scopes(repo_root)

    if index_data is None or evicted_tasks or promoted_mitosis:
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
            narrative = re.split(r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", body)[0].strip()
            narrative = re.sub(r"^#\s+[^\n]+\n*", "", narrative).strip()
            narrative = re.sub(
                r"##\s+(?:核心事实槽位|Atomic Fact Slots)[^\n]*\n+(?:\|[^\n]*(?:\n|$))+", "", narrative
            ).strip()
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

    # Load active playbooks (Craft Handbooks / SOPs / Rules / ADRs prioritized ahead of one-off Insights)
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

    # 2. Discover non-empty scopes + Auto-Mitosis topic lenses (`>=3` active projects/playbooks)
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
    mitosis_topics: Set[str] = {
        tg for tg, cnt in topic_counts.items()
        if cnt >= AUTO_MITOSIS_THRESHOLD and tg not in primary_scopes and tg not in ("steward", "advisor")
    }

    all_domain_lenses = sorted(primary_scopes | mitosis_topics)
    lenses_dir = repo_root / "00-lenses"
    lenses_dir.mkdir(parents=True, exist_ok=True)

    scope_stats: List[Dict[str, Any]] = []
    for scope in all_domain_lenses:
        is_mitosis = scope in mitosis_topics and scope not in primary_scopes
        match_doc = (
            (lambda it: it["scope"] == scope or scope in it["tag_slugs"])
            if is_mitosis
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
            lens_label = (
                (f"{scope} [Auto-Derived Topic]" if is_en else f"{scope} [自动派生专题]")
                if is_mitosis
                else scope
            )
            ll: List[str] = [
                "---",
                f'id: "lens-{scope}"',
                "layer: LENS",
                f'scope: "{scope}"',
                f'compiled_at: "{now_iso}"',
                'generator: "./kkmemo compile"',
                "---",
                "",
                (
                    f"# kkMemo Scope Lens — `{lens_label}` (`00-lenses/{scope}.md`)"
                    if is_en
                    else f"# kkMemo 域视图透镜 — `{lens_label}` (`00-lenses/{scope}.md`)"
                ),
                "",
                (
                    f"> Back to Global Kernel: [`../CONTEXT.md`](../CONTEXT.md) | Focus command: `./kkmemo context --scope {scope}`"
                    if is_en
                    else "> 返回全局内核：[`../CONTEXT.md`](../CONTEXT.md) | 聚焦命令：`./kkmemo context --scope " + scope + "`"
                ),
                "",
            ]
            if s_active_ws or s_dormant_ws:
                ll.append(
                    "## 1. Active Workstreams (`01-state/handoff.md`)"
                    if is_en
                    else "## 1. 本域动态事项交接 (`01-state/handoff.md`)"
                )
                if s_active_ws:
                    ll.append(
                        "| Workstream (`focus`) | Agent | Updated | Completed | Next Steps |"
                        if is_en
                        else "| 事项 (`focus`) | 执勤 | 更新 | 刚完成 | 下一步 |"
                    )
                    ll.append("| :--- | :--- | :--- | :--- | :--- |")
                    for w in s_active_ws[:8]:
                        ll.append(
                            f"| **{w['focus']}** | `{w['agent']}` | `{w['updated']}` | {w['completed'][:50]} | {w['next'][:50]} |"
                        )
                if s_dormant_ws:
                    d_names = ", ".join(w["focus"] for w in s_dormant_ws[:8])
                    ll.append(
                        f"- *(Dormant workstreams >{eff_ho_ttl}d untouched: {d_names} — auto-wakes on update)*"
                        if is_en
                        else f"- *(休眠事项 >{eff_ho_ttl}天未触碰: {d_names} — 再次更新自动唤醒)*"
                    )
                ll.append("")

            if s_entities:
                ll.append(
                    "## 2. Domain Entities & Slots (`01-state/entities.md`)"
                    if is_en
                    else "## 2. 本域实体节点与事实槽位 (`01-state/entities.md`)"
                )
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
                        if is_en
                        else f"- *(另有 {len(s_entities) - ent_cap} 个实体见 `../01-state/entities.md`)*"
                    )
                ll.append("")

            if s_active_proj or s_dormant_proj:
                ll.append(
                    "## 3. Active Projects & Atomic Slots (`01-state/projects/`)"
                    if is_en
                    else "## 3. 本域活跃项目与事实槽位 (`01-state/projects/`)"
                )
                shown_proj_total = proj_detail_cap + proj_list_cap
                for idx_p, proj in enumerate(s_active_proj[:shown_proj_total]):
                    rel_link = f"../{proj['path']}"
                    if idx_p < proj_detail_cap:
                        ll.append(f"### {proj['title']} ([`{proj['path']}`]({rel_link}))")
                        if proj["stale_refs"]:
                            refs_s = ", ".join(f"`[[{r}]]`" for r in proj["stale_refs"])
                            ll.append(
                                f"> ⚠️ **STALE_REF**: Referenced entity {refs_s} updated — please verify parameters!"
                                if is_en
                                else f"> ⚠️ **STALE_REF**: 关联实体 {refs_s} 已更新，请核对本文参数！"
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
                    ll.append(
                        f"- **More active projects ({len(overflow_p)})**: {ov_list}"
                        if is_en
                        else f"- **更多本域活跃项目 ({len(overflow_p)})**: {ov_list}"
                    )

                if s_dormant_proj:
                    ll.append("")
                    ll.append(
                        f"#### Dormant Projects (>{eff_proj_ttl}d inactive, auto-wakes on update)"
                        if is_en
                        else f"#### 休眠项目 (>{eff_proj_ttl}天未活跃，再次更新自动唤醒)"
                    )
                    ll.append(
                        "| Project | Updated | Path |" if is_en else "| 项目 | 最后更新 | 路径 |"
                    )
                    ll.append("| :--- | :--- | :--- |")
                    for dp in s_dormant_proj[:8]:
                        ll.append(
                            f"| {dp['title']} | `{dp['updated_at'][:10]}` | [`{dp['path']}`](../{dp['path']}) |"
                        )
                ll.append("")

            if s_playbooks:
                ll.append(
                    "## 4. Playbooks, ADRs & Insights (`02-playbooks/`)"
                    if is_en
                    else "## 4. 本域规则、架构决策与排障洞见 (`02-playbooks/`)"
                )
                ll.append(
                    "| Kind | Title | Summary & Alerts | Path |"
                    if is_en
                    else "| 类型 | 标题 | 摘要与预警 | 路径 |"
                )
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
                    ll.append(
                        f"- *({len(s_playbooks) - pb_cap} more in `./kkmemo search`)*"
                        if is_en
                        else f"- *(另有 {len(s_playbooks) - pb_cap} 篇见 `./kkmemo search`)*"
                    )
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
                (
                    "- *(Reached 150-line Lens cap; run `./kkmemo search` for more)*"
                    if is_en
                    else "- *(已达 Lens 150 行上限，更多运行 `./kkmemo search`)*"
                )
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
                "is_mitosis": is_mitosis,
            }
        )

    # 3. Compile Autonomous Steward Panorama (`00-lenses/steward.md`, <=240 lines) when state exists
    profile_path = repo_root / "01-state" / "profile.md"
    prof_has_real = False
    if profile_path.exists():
        _, p_body = parse_frontmatter(profile_path.read_text(encoding="utf-8", errors="replace"))
        p_act = re.split(r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", p_body)[0]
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
        steward_lines = _build_steward_panorama_lines(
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

        advisor_lines = _build_advisor_panorama_lines(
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

    # 4. Compile Minimal Global Kernel `CONTEXT.md` (<=90 lines)
    total_active_domain_items = len(active_projects) + len(active_playbooks)
    is_tiny_repo = total_active_domain_items > 0 and total_active_domain_items <= 3

    def _build_kernel_lines(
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
                'id: "kkmemo-l0-global-kernel"',
                "layer: L0",
                f'schema: "{SCHEMA_VERSION}"',
                f'compiled_at: "{now_iso}"',
                f"total_indexed_docs: {stats['total_documents']}",
                'generator: "./kkmemo compile"',
                "---",
                "",
                "# kkMemo — Global Cognitive Kernel (Global Kernel)",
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
                lines.append("| Workstream (`focus`) | Scope | Agent | Updated | Completed | Next Steps |")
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
                lines.append("| Scope (`scope`) | Active Projects | Dormant | Playbooks/ADR | Alerts | On-Demand Lens |")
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

        steward_ref = "[`00-lenses/steward.md`](./00-lenses/steward.md)" if has_any_real_state else "`00-lenses/steward.md`（首次写入后生成）"
        advisor_ref = "[`00-lenses/advisor.md`](./00-lenses/advisor.md)" if has_any_real_state else "`00-lenses/advisor.md`（首次写入后生成）"
        lines = [
            "---",
            'id: "kkmemo-l0-global-kernel"',
            "layer: L0",
            f'schema: "{SCHEMA_VERSION}"',
            f'compiled_at: "{now_iso}"',
            f"total_indexed_docs: {stats['total_documents']}",
            'generator: "./kkmemo compile"',
            "---",
            "",
            "# kkMemo — 全局认知路由内核 (Global Kernel)",
            "",
            f"> 🟢 工具型读本文件与 [`./AGENTS.md`](./AGENTS.md)（运行 `./kkmemo context --cwd \"$PWD\"`）；自主管家读 {steward_ref}；对话参谋（如 ChatGPT 网页端）直读 {advisor_ref}（严禁遍历 `03-episodes/`）。",
        ]
        if lang_directive:
            lines.append(f"- {lang_directive}")
        lines.append(
            "- **实时水位**: "
            f"State `{stats['counts_by_layer'].get('STATE', 0)}` | "
            f"Playbooks `{stats['counts_by_layer'].get('PLAYBOOK', 0)}` | "
            f"Episodes `{stats['counts_by_layer'].get('EPISODE', 0)}` | "
            f"Inbox `{len(pending_inbox)}` | "
            f"Lenses `{len(scope_stats)}`"
        )

        if away_windows:
            for aw in away_windows[:2]:
                exp_disp = f"至 `{aw['expires']}`" if aw["expires"] != "-" else "长期生效"
                lines.append(
                    f"- ✈️ **当前外出/免打扰期生效**: **{aw['title']}** ({exp_disp}) — 自动型 Agent 暂停非紧急居家/本机类催办"
                )

        if running_automations:
            auto_preview = ", ".join(
                f"`{a['id']}[{a['active_runner']}]`" for a in running_automations[:4]
            )
            if len(running_automations) > 4:
                auto_preview += f" 等 {len(running_automations)} 项"
            lines.append(
                f"- 🤖 **活跃后台自动化 ({len(running_automations)} 项)**: {auto_preview} — 自动型建定时任务前必查 [`01-state/automations.md`](./01-state/automations.md) 或 {steward_ref}"
            )

        if pending_inbox:
            oldest_age = max(
                (_age_days(_parse_dt_safe(str(it.get("recorded_at") or "")), ref_now) for it in pending_inbox),
                default=0.0,
            )
            if len(pending_inbox) >= INBOX_REVIEW_COUNT_HINT or oldest_age >= INBOX_REVIEW_AGE_DAYS_HINT:
                lines.append(
                    f"- 📬 **收件箱待盘点 ({len(pending_inbox)} 条)** — 对 AI 说「盘点收件箱」（运行 `./kkmemo inbox list`）即可列出编号勾选并入手册或 `drop` 清理"
                )
            for item in pending_inbox[:2]:
                m_cnt = int(item.get("mentions") or 1)
                tag_str = f"[高频共振 x{m_cnt}]" if m_cnt >= 2 else f"(总 {len(pending_inbox)} 条)"
                lines.append(
                    f"- 💡 待确认候选 {tag_str}: **{item['title']}** (`{item['path']}`) — 对 AI 说“确认转正 {item['title'][:18]}”即可升入主记忆"
                )

        if stale_by_path:
            lines.append(
                f"- ⚠️ **实体变更级联预警 (`STALE_REF`)**: 共有 `{len(stale_by_path)}` 篇文档引用了已更新实体，详见对应 `00-lenses/` 或运行 `./kkmemo consolidate`"
            )

        lines.append("")
        sec_num = 1

        # Global Profile
        prof_lines = _render_md_excerpt(
            profile_path, repo_root, max_lines=prof_max, list_overflow_entries=True, ui_skeleton="zh"
        )
        if prof_lines:
            lines.append(f"## {sec_num}. 全局画像与硬性红线 (`01-state/profile.md`)")
            lines.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
            lines.append("")
            sec_num += 1

        # Active Workstreams + Dormancy Collapse + Active Tasks
        lines.append(f"## {sec_num}. 跨 Agent 活跃事项交接 (`01-state/handoff.md`)")
        sec_num += 1
        if active_ws:
            lines.append("| 事项 (`focus`) | 域 | 执勤 | 更新 | 刚完成 | 下一步 |")
            lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
            for w in active_ws[:ws_cap]:
                lines.append(
                    f"| **{w['focus']}** | `{w['scope']}` | `{w['agent']}` | `{w['updated']}` | {w['completed'][:36]} | {w['next'][:36]} |"
                )
            if len(active_ws) > ws_cap:
                lines.append(f"- *(另有 {len(active_ws) - ws_cap} 个活跃事项见 `01-state/handoff.md`)*")
        else:
            lines.append("- *(暂无活跃交接事项，随时通过 `./kkmemo handoff` 或 `./kkmemo pulse` 新建)*")

        if dormant_ws:
            d_names = ", ".join(w["focus"] for w in dormant_ws[:8])
            if len(dormant_ws) > 8:
                d_names += " 等"
            lines.append(
                f"- *(另有 {len(dormant_ws)} 个休眠事项 >{eff_ho_ttl}天未触碰: {d_names} — 再次更新自动唤醒)*"
            )

        if regular_tasks:
            lines.append(f"- **活跃待办 ({len(regular_tasks)} 项)**: " + " ; ".join(
                f"`{t['id']}` {t['title']}({t['nudge_state']})"
                for t in regular_tasks[:task_cap]
            ))
        lines.append("")

        # Dynamic Lens Navigation Table (Zero-Item Auto-Hide guaranteed)
        if scope_stats:
            lines.append(f"## {sec_num}. 静态域上下文透镜路由 (`00-lenses/`)")
            sec_num += 1
            lines.append("| 域 (`scope`) | 活跃项目 | 休眠项目 | Playbooks/ADR | 预警 | 按需点读透镜 |")
            lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
            for ss in scope_stats[:lens_cap]:
                warn_s = f"⚠️ {ss['stale_cnt']}" if ss["stale_cnt"] else "-"
                sc = ss["scope"]
                proj_disp = (
                    f"0 (实体:{ss['entities']})"
                    if (ss["active_projects"] == 0 and ss["dormant_projects"] == 0 and ss["playbooks"] == 0 and ss["entities"] > 0)
                    else str(ss["active_projects"])
                )
                lines.append(
                    f"| `{sc}` | {proj_disp} | {ss['dormant_projects']} | {ss['playbooks']} | {warn_s} | [`00-lenses/{sc}.md`](./00-lenses/{sc}.md) |"
                )
            lines.append("")

        # Zero-hop direct preview when repo is small (<= 3 active projects+playbooks)
        if is_tiny_repo and tiny_preview_lines > 0:
            lines.append(f"## {sec_num}. 轻量直览（小仓零跳展开）")
            sec_num += 1
            for item in (active_projects + active_playbooks)[:3]:
                stale_tag = " ⚠️`STALE_REF`" if item.get("stale_refs") else ""
                lines.append(
                    f"- **{item['title']}**{stale_tag}: {item['summary'][:70]} ([`{item['path']}`](./{item['path']}))"
                )
            lines.append("")

        lines.extend(
            [
                f"## {sec_num}. `./kkmemo` 命令速查 (详见 [`./AGENTS.md`](./AGENTS.md))",
                "- **视图/同步**: `./kkmemo context [--mode interactive|autonomous|advisor|cron] [--cwd \"$PWD\"]` | `./kkmemo pull --smart` | `./kkmemo sync --push`",
                "- **记忆/盘点**: `./kkmemo remember --type <...> --title \"...\" [--slot k=v] [--untrusted]` | `./kkmemo slot <slug> --set k=v` | `./kkmemo inbox list|drop` | `./kkmemo undo`",
                "- **管家/待办**: `./kkmemo automation set|list|pause|remove` | `./kkmemo task add|nudge|snooze|mute|done` | `./kkmemo search \"词\"`",
                "",
            ]
        )
        return lines

    kernel_tiers = [
        (10, 8, 4, 10, 3),
        (8, 6, 3, 9, 2),
        (6, 5, 2, 8, 2),
        (4, 4, 2, 6, 0),
        (3, 3, 1, 5, 0),
        (2, 2, 1, 4, 0),
    ]
    final_lines: List[str] = []
    for kt in kernel_tiers:
        candidate = _build_kernel_lines(*kt)
        final_lines = candidate
        if len(candidate) <= MAX_KERNEL_LINES:
            break

    if len(final_lines) > MAX_KERNEL_LINES:
        final_lines = final_lines[: MAX_KERNEL_LINES - 1] + [
            (
                "- *(Reached 90-line Kernel cap; read `00-lenses/` or run `./kkmemo context`)*"
                if is_en
                else "- *(已达 Kernel 90 行上限，请按域点读 `00-lenses/` 或运行 `./kkmemo context`)*"
            )
        ]

    context_path = repo_root / "CONTEXT.md"
    _write_if_changed_ignoring_ts(context_path, "\n".join(final_lines) + "\n")
    return context_path


def _build_steward_panorama_lines(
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
            (
                "# kkMemo Autonomous Steward Panorama (`00-lenses/steward.md`)"
                if is_en
                else "# kkMemo 自主管家全景视图 (`00-lenses/steward.md`)"
            ),
            "",
            (
                f"> 🧭 For 24/7 Autonomous Agents | Local Date: `{today}` | Cron Heartbeat: `./kkmemo context --mode cron"
                + (f" --agent {agent_filter}`" if agent_filter else "`")
                if is_en
                else f"> 🧭 面向自主常驻 Agent | 本地日历基准: `{today}` | 心跳极简模式: `./kkmemo context --mode cron"
                + (f" --agent {agent_filter}`" if agent_filter else "`")
            ),
        ]
        if lang_directive:
            sl.append(f"- {lang_directive}")
        if away_windows:
            for aw in away_windows[:3]:
                if is_en:
                    exp_disp = f"until `{aw['expires']}`" if aw["expires"] != "-" else "ongoing"
                    sl.append(
                        f"- ✈️ **[AWAY] DND Window Active**: **{aw['title']}** ({exp_disp}) — pause non-urgent nudges! ({aw['content'][:60]})"
                    )
                else:
                    exp_disp = f"至 `{aw['expires']}`" if aw["expires"] != "-" else "长期生效"
                    sl.append(
                        f"- ✈️ **[AWAY] 外出/免打扰期生效**: **{aw['title']}** ({exp_disp}) — 暂停非紧急居家/本机催办！({aw['content'][:60]})"
                    )
        if pending_inbox:
            for item in pending_inbox[:2]:
                m_cnt = int(item.get("mentions") or 1)
                sl.append(
                    f"- 💡 Pending candidate (resonance x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                    if is_en
                    else f"- 💡 待确认候选 (共振 x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                )
        if stale_by_path:
            sl.append(
                f"- ⚠️ **STALE_REF Alert**: `{len(stale_by_path)}` doc(s) reference updated entities — verify latest slots!"
                if is_en
                else f"- ⚠️ **STALE_REF 预警**: `{len(stale_by_path)}` 篇文档引用了已变更实体，请核对最新槽位！"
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
            if is_en:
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
            else:
                sl.append(f"## 🎯 当前执勤管家聚焦 (`--agent {agent_filter}`)")
                sl.append(
                    f"- **本 Agent 独占定时任务 ({len(my_autos)} 项)**: "
                    + (", ".join(f"`{a['id']}`({a['schedule']})" for a in my_autos) or "无")
                )
                if other_autos:
                    sl.append(
                        "- **🔒 他人独占任务 (严禁重复创建)**: "
                        + ", ".join(f"`{a['id']}`->`{a['active_runner']}`" for a in other_autos[:8])
                    )
                sl.append(
                    f"- **本 Agent 关联待办 ({len(my_tasks)} 项)**: "
                    + (", ".join(f"`{t['id']}` {t['title']}[{t['nudge_state']}]" for t in my_tasks[:6]) or "无")
                )
            sl.append("")

        # 1. Profile & Red-Lines
        prof_lines = _render_md_excerpt(
            profile_path, repo_root, max_lines=prof_cap, list_overflow_entries=True, ui_skeleton=ui_skeleton
        )
        if prof_lines:
            sl.append(
                "## 1. Global Profile, Redlines & Goals (`01-state/profile.md`)"
                if is_en
                else "## 1. 全局画像、协作红线与长期目标 (`01-state/profile.md`)"
            )
            sl.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
            sl.append("")

        # 2. Exclusive Automation Registry
        sl.append(
            "## 2. Exclusive Automation Registry (`01-state/automations.md` — Check Before Creating Timers)"
            if is_en
            else "## 2. 后台自动化独占锁注册表 (`01-state/automations.md` — 建任务前必查)"
        )
        if automations_list:
            sl.append(
                "| ID | Title | Schedule | Host Trigger | Active Runner | Status | Notes |"
                if is_en
                else "| 任务 ID | 标题 | 周期 | 物理触发器 | 独占执勤 | 状态 | 备注 |"
            )
            sl.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for a in automations_list[:auto_cap]:
                sl.append(
                    f"| `{a['id']}` | **{a['title'][:28]}** | `{a['schedule']}` | `{a['host_trigger'][:28]}` | "
                    f"`{a['active_runner']}` | `{a['status']}` | {a['notes'][:36]} |"
                )
            if len(automations_list) > auto_cap:
                sl.append(
                    f"- *({len(automations_list) - auto_cap} more in `01-state/automations.md`)*"
                    if is_en
                    else f"- *(另有 {len(automations_list) - auto_cap} 项见 `01-state/automations.md`)*"
                )
        else:
            sl.append(
                "- *(No registered background automations; claim an exclusive lock via `./kkmemo automation set --id ...`)*"
                if is_en
                else "- *(暂无注册的后台自动化任务；新建前执行 `./kkmemo automation set --id ...` 登记独占锁)*"
            )
        sl.append("")

        # 3. Active Workstreams & Schedule/Tasks Queue
        sl.append(
            "## 3. Active Workstreams & Schedule/Tasks (`01-state/handoff.md` — Shared 2-Strike Cap)"
            if is_en
            else "## 3. 活跃事项交接与近期日程/待办 (`01-state/handoff.md` — 严守 2-Strike 封顶)"
        )
        if active_ws:
            for w in active_ws[:ws_cap]:
                if is_en:
                    sl.append(
                        f"- **[{w['scope']}] {w['focus']}** (`{w['agent']}`, `{w['updated']}`): Completed {w['completed'][:42]} → Next {w['next'][:42]}"
                    )
                else:
                    sl.append(
                        f"- **[{w['scope']}] {w['focus']}** (`{w['agent']}`, `{w['updated']}`): 已完成 {w['completed'][:42]} → 下一步 {w['next'][:42]}"
                    )
        if parsed_tasks:
            sl.append(
                "| Task ID | Title | Type | Steward | Expires | Nudge State | Details |"
                if is_en
                else "| 任务 ID | 标题 | 类型 | 主理 | 期限 | 提醒状态 | 详情 |"
            )
            sl.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for t in parsed_tasks[:task_cap]:
                sl.append(
                    f"| `{t['id']}` | {t['title'][:26]} | `{t['kind']}` | `{t['steward']}` | `{t['expires']}` | `{t['nudge_state']}` | {t['content'][:36]} |"
                )
        if not active_ws and not parsed_tasks:
            sl.append("- *(No active workstreams or tasks)*" if is_en else "- *(暂无活跃交接与待办)*")
        sl.append("")

        # 4. Core Entities & Server/Device Slots Quick-Ref
        ordered_ents = [e for e in entities_list if e["slug"] != "connected-agents"] + [
            e for e in entities_list if e["slug"] == "connected-agents"
        ]
        if ordered_ents:
            sl.append(
                "## 4. Core Entities & Device/Server Slots (`01-state/entities.md`)"
                if is_en
                else "## 4. 核心实体与设备/服务器槽位速查 (`01-state/entities.md`)"
            )
            for ent in ordered_ents[:ent_cap]:
                slot_kv = ", ".join(f"`{k}`={v[:38]}" for k, v, _, _ in ent["slots"][:ent_slot_cap])
                prose_hint = f" — {ent['prose'].splitlines()[0][:55]}" if (ent["prose"] and not slot_kv) else ""
                sl.append(f"- **{ent['title']}** (`{ent['scope']}`): {slot_kv}{prose_hint}")
            if len(ordered_ents) > ent_cap:
                sl.append(
                    f"- *({len(ordered_ents) - ent_cap} more entities in `01-state/entities.md`)*"
                    if is_en
                    else f"- *(另有 {len(ordered_ents) - ent_cap} 个实体见 `01-state/entities.md`)*"
                )
            sl.append("")

        # 5. Active Projects Summary (highlighting steward slots)
        if active_projects:
            sl.append(
                "## 5. Cross-Domain Active Projects (`01-state/projects/`)"
                if is_en
                else "## 5. 跨全域活跃项目总览 (`01-state/projects/`)"
            )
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
                sl.append(
                    f"- **More active projects ({len(active_projects) - proj_cap})**: {rem}"
                    if is_en
                    else f"- **更多活跃项目 ({len(active_projects) - proj_cap})**: {rem}"
                )
            sl.append("")

        return sl

    steward_tiers = [
        (20, 15, 8, 12, 14, 6, 16),
        (14, 12, 6, 10, 10, 5, 12),
        (10, 8, 5, 8, 8, 4, 8),
        (6, 6, 4, 6, 6, 3, 6),
        (4, 4, 3, 4, 4, 2, 4),
    ]
    out: List[str] = []
    for tier in steward_tiers:
        out = _assemble(*tier)
        if len(out) <= MAX_STEWARD_LINES:
            break
    if len(out) > MAX_STEWARD_LINES:
        out = out[: MAX_STEWARD_LINES - 1] + [
            (
                "- *(Reached 240-line Steward cap; read `01-state/` on demand)*"
                if is_en
                else "- *(已达 Steward 全景 240 行上限，详情按需点读 `01-state/`)*"
            )
        ]
    return out


def _build_advisor_panorama_lines(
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
    Build `00-lenses/advisor.md` (`<= 180` lines): 1-hop zero-cron-noise full panorama
    tailored for Conversational Advisor AIs (`ChatGPT / Claude Web & Mobile` via GitHub Plugin).
    Strictly excludes `automations.md` cron polling tables and `Connected Agents` hook paths.
    """
    ui_skeleton, preferred_lang = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"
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
            (
                "# kkMemo Conversational Advisor Panorama (`00-lenses/advisor.md`)"
                if is_en
                else "# kkMemo 对话参谋全景视图 (`00-lenses/advisor.md`)"
            ),
            "",
            (
                f"> 🌐 For Web/Mobile Conversational AI (ChatGPT / Claude) | Local Date: `{today}` | Rules: [`../AGENTS.md`](../AGENTS.md)"
                if is_en
                else f"> 🌐 面向对话/参谋型 AI（如 ChatGPT / Claude 网页与移动端）全景视图 | 本地日历基准: `{today}` | 读写规范: [`../AGENTS.md`](../AGENTS.md)"
            ),
        ]
        if lang_directive:
            al.append(f"- {lang_directive}")
        if away_windows:
            for aw in away_windows[:3]:
                if is_en:
                    exp_disp = f"until `{aw['expires']}`" if aw["expires"] != "-" else "ongoing"
                    note_part = f" — {aw['content'][:60]}" if (aw["content"] and aw["content"] != "-") else ""
                    al.append(f"- ✈️ Upcoming Travel / Away: **{aw['title']}** ({exp_disp}){note_part}")
                else:
                    exp_disp = f"至 `{aw['expires']}`" if aw["expires"] != "-" else "长期生效"
                    note_part = f" — {aw['content'][:60]}" if (aw["content"] and aw["content"] != "-") else ""
                    al.append(f"- ✈️ 当前近期行程: **{aw['title']}** ({exp_disp}){note_part}")
        if pending_inbox:
            for item in pending_inbox[:2]:
                m_cnt = int(item.get("mentions") or 1)
                al.append(
                    f"- 💡 Pending candidate (resonance x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                    if is_en
                    else f"- 💡 待确认候选 (共振 x{m_cnt}): **{item['title']}** (`{item['path']}`)"
                )
        al.append("")

        # 1. Full Profile, Preferences & Long-Term Goals
        al.append(
            "## 1. Profile, Preferences & Long-Term Goals (01-state/profile.md)"
            if is_en
            else "## 1. 完整个人画像、协作偏好与长期目标 (01-state/profile.md)"
        )
        prof_lines = _render_md_excerpt(
            profile_path, repo_root, max_lines=prof_cap, list_overflow_entries=True, ui_skeleton=ui_skeleton
        )
        if prof_lines:
            al.extend(prof_lines[1:] if len(prof_lines) > 1 else prof_lines)
        else:
            al.append("- *(No profile preferences recorded yet)*" if is_en else "- *(暂未录入个人画像偏好)*")
        al.append("")

        # 2. Active Workstreams & Schedule/Tasks (cleanly WITHOUT nudges:0/2 counters)
        al.append(
            "## 2. Active Workstreams & Upcoming Schedule (01-state/handoff.md)"
            if is_en
            else "## 2. 当前推进事项与近期重要日程/待办 (01-state/handoff.md)"
        )
        if active_ws:
            for w in active_ws[:ws_cap]:
                if is_en:
                    al.append(
                        f"- **[{w['scope']}] {w['focus']}** (`{w['updated']}`): Completed {w['completed'][:48]} → Next {w['next'][:48]}"
                    )
                else:
                    al.append(
                        f"- **[{w['scope']}] {w['focus']}** (`{w['updated']}`): 刚完成 {w['completed'][:48]} → 下一步 {w['next'][:48]}"
                    )
            if len(active_ws) > ws_cap:
                al.append(
                    f"- *({len(active_ws) - ws_cap} more workstreams in `01-state/handoff.md`)*"
                    if is_en
                    else f"- *(另有 {len(active_ws) - ws_cap} 项推进事项见 `01-state/handoff.md`)*"
                )
        if regular_tasks:
            for t in regular_tasks[:task_cap]:
                badge = (
                    (f"{t['kind']}·due:{t['expires']}" if is_en else f"{t['kind']}·期限:{t['expires']}")
                    if t["expires"] != "-"
                    else t["kind"]
                )
                detail = f": {t['content'][:65]}" if (t["content"] and t["content"] != "-") else ""
                al.append(f"- **[{badge}] {t['title']}**{detail}")
            if len(regular_tasks) > task_cap:
                al.append(
                    f"- *({len(regular_tasks) - task_cap} more tasks in `01-state/handoff.md`)*"
                    if is_en
                    else f"- *(另有 {len(regular_tasks) - task_cap} 项日程/待办见 `01-state/handoff.md`)*"
                )
        if not active_ws and not regular_tasks:
            al.append(
                "- *(No active workstreams or upcoming tasks)*"
                if is_en
                else "- *(暂无活跃推进事项与近期日程)*"
            )
        al.append("")

        # 3. Cross-Domain Active Projects Panorama
        al.append(
            "## 3. Cross-Domain Active Projects (01-state/projects/)"
            if is_en
            else "## 3. 跨领域活跃项目总览 (01-state/projects/)"
        )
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
                al.append(
                    f"- **More active projects ({len(active_projects) - proj_cap})**: {rem}"
                    if is_en
                    else f"- **更多活跃项目 ({len(active_projects) - proj_cap})**: {rem}"
                )
        else:
            al.append("- *(No active projects recorded)*" if is_en else "- *(暂无活跃项目档案)*")
        al.append("")

        # 4. Playbooks, Decision Principles & SOP Essence
        al.append(
            "## 4. Craft Handbooks, Decision Principles & SOPs (02-playbooks/)"
            if is_en
            else "## 4. 任务手册、决策原则与操作规范 (02-playbooks/)"
        )
        if active_playbooks:
            for pb in active_playbooks[:pb_cap]:
                al.append(
                    f"- **[{pb['scope']}|{pb['kind'].upper()}] {pb['title']}**: {pb['summary'][:75]} (`{pb['path']}`)"
                )
                for bl in (pb.get("key_bullets") or [])[:pb_bullet_cap]:
                    al.append(f"  - {bl[:95]}")
            if len(active_playbooks) > pb_cap:
                rem_pb = ", ".join(f"`{pb['slug']}`" for pb in active_playbooks[pb_cap:])
                al.append(
                    f"- **More playbooks & ADRs ({len(active_playbooks) - pb_cap})**: {rem_pb}"
                    if is_en
                    else f"- **更多任务手册与决策 ({len(active_playbooks) - pb_cap})**: {rem_pb}"
                )
        else:
            al.append("- *(No playbooks or SOPs recorded)*" if is_en else "- *(暂无已记录的任务手册与规范)*")
        al.append("")

        al.append(
            "> 💡 Need server SSH/port slots or background cron locks? Read `00-lenses/ops.md` or `00-lenses/steward.md` on demand."
            if is_en
            else "> 💡 如需查阅某台服务器底层 SSH/端口槽位或后台 Cron 锁，再按需点读 `00-lenses/ops.md` 或 `00-lenses/steward.md`。"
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
            (
                "> 💡 Need server SSH/port slots or background cron locks? Read `00-lenses/ops.md` or `00-lenses/steward.md` on demand."
                if is_en
                else "> 💡 如需查阅某台服务器底层 SSH/端口槽位或后台 Cron 锁，再按需点读 `00-lenses/ops.md` 或 `00-lenses/steward.md`。"
            )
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
    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"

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
        (
            "> 🟢 Routine green patrols perform 0 writes / 0 commits / 0 pushes; persist only real state changes."
            if is_en
            else "> 🟢 常规绿灯巡检严禁写盘/Commit/Push；仅状态真实变更时落盘推送。"
        ),
    ]
    if away_windows:
        for aw in away_windows[:2]:
            lines.append(
                f"- ✈️ **[AWAY] DND Active**: **{aw['title']}** (until `{aw['expires']}`) — pause non-urgent nudges"
                if is_en
                else f"- ✈️ **[AWAY] 免打扰生效**: **{aw['title']}** (至 `{aw['expires']}`) — 暂停非紧急催办"
            )
    else:
        lines.append(
            "- 🏠 No active `[AWAY]` DND window" if is_en else "- 🏠 当前无 `[AWAY]` 外出免打扰限制"
        )

    lines.append(
        f"## 1. Active Automations ({len(my_autos)})"
        if is_en
        else f"## 1. 执勤自动化任务 ({len(my_autos)})"
    )
    if my_autos:
        for a in my_autos[:8]:
            lines.append(f"- `{a['id']}` ({a['schedule']}, `{a['active_runner']}`): {a['title']} — {a['notes'][:45]}")
    else:
        lines.append("- *(No matching active automations)*" if is_en else "- *(无匹配的活跃自动化任务)*")

    lines.append(
        f"## 2. Actionable Tasks ({len(actionable_tasks)} — call `kkmemo task nudge` before reminding)"
        if is_en
        else f"## 2. 可提醒待办 ({len(actionable_tasks)} — 催办前必调 `kkmemo task nudge`)"
    )
    if actionable_tasks:
        for t in actionable_tasks[:8]:
            due_lbl = "due" if is_en else "期限"
            lines.append(f"- `{t['id']}` **{t['title']}** [`{t['nudge_state']}`, {due_lbl}:`{t['expires']}`]: {t['content'][:45]}")
    else:
        lines.append("- *(0 actionable tasks — stay silent)*" if is_en else "- *(零待催办事项，保持静默)*")

    if ops_entities:
        lines.append(
            "## 3. Ops Node Slots & Redlines (`ops`)"
            if is_en
            else "## 3. 运维节点关键槽位与红线 (`ops`)"
        )
        for ent in ops_entities[:6]:
            kv = ", ".join(f"`{k}`={v[:32]}" for k, v, _, _ in ent["slots"][:5])
            lines.append(f"- **{ent['title']}**: {kv or ent['prose'][:60]}")

    if len(lines) > MAX_CRON_LINES:
        lines = lines[: MAX_CRON_LINES - 1] + [
            "- *(Reached 50-line Cron cap)*" if is_en else "- *(已达 Cron 50 行硬上限)*"
        ]
    return "\n".join(lines) + "\n"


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
      - `autonomous` (<=240 lines): Broad Steward Panorama (`00-lenses/steward.md` + optional `--agent` spotlight).
      - `advisor` (<=180 lines): 1-hop Conversational Advisor Panorama (`00-lenses/advisor.md`, zero cron noise).
      - `cron` (<=50 lines): Ultra-lean heartbeat slice (`[AWAY]` + owned automations + actionable tasks + ops slots).
    """
    eff_mode = (mode or "interactive").strip().lower()
    if eff_mode == "cron":
        return render_cron_context(repo_root, agent=agent, now_override=now_override)

    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"

    ctx_path = repo_root / "CONTEXT.md"
    if refresh or not ctx_path.exists() or eff_mode in ("autonomous", "advisor"):
        def _refresh_views() -> None:
            idx_d_inner = build_catalog_and_stats(repo_root)
            compile_hot_context(repo_root, idx_d_inner, now_override=now_override)
        _with_repo_lock(repo_root, _refresh_views)

    if eff_mode == "advisor":
        advisor_file = repo_root / "00-lenses" / "advisor.md"
        if advisor_file.exists():
            return advisor_file.read_text(encoding="utf-8", errors="replace")
        owner_tz = _resolve_owner_tz(repo_root)
        ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
        today = ref_now.strftime("%Y-%m-%d")
        idx_d = build_catalog_and_stats(repo_root)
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
        a_lines = _build_advisor_panorama_lines(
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
        steward_file = repo_root / "00-lenses" / "steward.md"
        if not agent and steward_file.exists():
            return steward_file.read_text(encoding="utf-8", errors="replace")
        owner_tz = _resolve_owner_tz(repo_root)
        ref_now = now_override.astimezone(owner_tz) if now_override else dt.datetime.now(owner_tz)
        today = ref_now.strftime("%Y-%m-%d")
        idx_d = build_catalog_and_stats(repo_root)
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
        s_lines = _build_steward_panorama_lines(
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
                "- 🤖 **活跃后台自动化",
                "- ✈️ **当前外出/免打扰期生效",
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
        out_lines.append(
            f"## 🎯 Matched Workspace Project: {p_title} (`{rel_p}`)"
            if is_en
            else f"## 🎯 当前工作区聚焦项目: {p_title} (`{rel_p}`)"
        )
        slots = _parse_slots_table(p_body)
        if slots:
            out_lines.append(_render_slots_table(slots, ui_skeleton=ui_skeleton))
        narr = re.split(r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", p_body)[0].strip()
        narr = re.sub(r"^#\s+[^\n]+\n*", "", narr).strip()
        narr = re.sub(
            r"##\s+(?:核心事实槽位|Atomic Fact Slots)[^\n]*\n+(?:\|[^\n]*(?:\n|$))+", "", narr
        ).strip()
        narr = re.sub(
            r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", narr
        ).strip()
        narr_lines = [ln for ln in narr.splitlines() if ln.strip()]
        out_lines.extend(narr_lines[:14])
        out_lines.append("")

    elif matched_ent:
        out_lines.append(
            f"## 🎯 Matched Workspace Entity: {matched_ent['title']}"
            if is_en
            else f"## 🎯 当前工作区匹配实体: {matched_ent['title']}"
        )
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
                if not ln.strip().startswith(("> 返回全局内核", "> Back to Global Kernel"))
            ]
            out_lines.append(
                f"## 🔍 Focused Domain Lens (`00-lenses/{target_scope}.md`)"
                if is_en
                else f"## 🔍 聚焦域透镜 (`00-lenses/{target_scope}.md`)"
            )
            remaining_budget = max(10, MAX_FOCUSED_LINES - len(out_lines) - 2)
            out_lines.extend(lens_lines[:remaining_budget])
            if len(lens_lines) > remaining_budget:
                out_lines.append(
                    f"- *(Full lens in [`00-lenses/{target_scope}.md`](./00-lenses/{target_scope}.md))*"
                    if is_en
                    else f"- *(完整域透镜见 [`00-lenses/{target_scope}.md`](./00-lenses/{target_scope}.md))*"
                )

    if len(out_lines) > MAX_FOCUSED_LINES:
        out_lines = out_lines[: MAX_FOCUSED_LINES - 1] + [
            f"- *(Reached {MAX_FOCUSED_LINES}-line interactive context cap)*"
            if is_en
            else f"- *(已达交互聚焦上下文 {MAX_FOCUSED_LINES} 行硬上限)*"
        ]
    return "\n".join(out_lines) + "\n"


def cmd_context(args: argparse.Namespace, repo_root: Path) -> int:
    ref_now = _effective_now(getattr(args, "now", None), repo_root)
    txt = render_focused_context(
        repo_root,
        cwd=getattr(args, "cwd", None),
        scope=getattr(args, "scope", None),
        mode=getattr(args, "mode", "interactive") or "interactive",
        agent=getattr(args, "agent", None),
        refresh=bool(getattr(args, "refresh", False) or getattr(args, "now", None)),
        now_override=ref_now if getattr(args, "now", None) else None,
    )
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
                    if is_en
                    else f"\n- `[{today}]` 群聊冷却期内补充 (`{args.source}`, <6h 不计入共振): {safe_content[:120]}"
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
            note = (
                f"\n- `[{today}]` Resonated mention (`{args.source}`): {safe_content[:120]}"
                if is_en
                else f"\n- `[{today}]` 再次共振提及 (`{args.source}`): {safe_content[:120]}"
            )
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
    meta_bullets = (
        [
            f"- **Source Agent**: `{args.source}` | **Scope**: `{scope}`",
            f"- **Target Layer**: `{target_layer}` (`{proposed_file}`)",
            f"- **Confidence**: `{conf_val}`",
            "",
            "## Candidate Content",
        ]
        if is_en
        else [
            f"- **来源 Agent**: `{args.source}` | **域**: `{scope}`",
            f"- **目标层级**: `{target_layer}` (`{proposed_file}`)",
            f"- **置信度**: `{conf_val}`",
            "",
            "## 候选内容正文",
        ]
    )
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
        anchor_patterns.append(r"(##\s+2\.\s+(?:全局|Global Preferences)[^\n]*\n+)")
    elif item_type == "entity":
        anchor_patterns.append(r"(##\s+1\.\s+(?:核心实体台账|Canonical Entity Registry)[^\n]*\n+)")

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
    Upsert a preference, goal, entity (with Atomic Fact Slots!), or task into
    `01-state/profile.md`, `01-state/entities.md`, or `01-state/handoff.md`.
    """
    if not target_path.exists():
        return
    raw = target_path.read_text(encoding="utf-8", errors="replace")
    repo_ui, _ = _resolve_repo_language(target_path.parent.parent)
    doc_ui = _infer_doc_ui_skeleton(raw, fallback=repo_ui)
    is_en = doc_ui == "en"

    # Resolve canonical entity title early so entity_ts_<slug> tracks the canonical entity!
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

    action_verb = "Added" if is_en else "新增"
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
            action_verb = "Completed" if is_en else "完结"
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
            done_tag = "[Task Completed]" if is_en else "[待办完结]"
            clean_summary = f"{done_tag} {removed_desc}".replace("|", "/")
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
            add_lbl = "Added" if is_en else "新增"
            clean_summary = f"{add_lbl} {new_task['kind'].lower()}: {title} ({task_id})".replace("|", "/")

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
            action_verb = "Upgraded" if is_en else "原地自升级"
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
            action_verb = "Upgraded" if is_en else "原地自升级"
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


def cmd_remember(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Fast-Path Admission, Atomic Fact Slots, Scope Normalization & Security Guard:
    - Blocks suspected prompt-injection payloads before entering `01-state/` or `02-playbooks/`.
    - `--untrusted` quarantines external email/web content into `04-inbox/` (`confidence: low`).
    - Subjective `preference`/`goal` without `--confirmed-by-user` -> routed to `04-inbox/`.
    - Normalizes scopes into the 9 Canonical Seed Scopes (preserving synonym tags & Auto-Mitosis).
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
            raw_body = "Completed" if is_en else "已完成"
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

    # Gate 3 Goldilocks Guardrail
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

        # Preserve & mutate Atomic Fact Slots independently of narrative!
        old_slots = _parse_slots_table(old_body)
        final_slots, slot_notes = _apply_slot_mutations(
            old_slots, set_slots, del_slots, today=today, source=args.source, ui_skeleton=eff_doc_ui
        )
        _echo_slot_diffs(slot_notes)

        # Isolate existing narrative cleanly (without slots table or history table)
        old_active = re.split(
            r"\n##\s+(?:历史演进记录|Bi-Temporal History|Changelog)", old_body
        )[0].strip()
        old_active = re.sub(r"^#\s+[^\n]+\n*", "", old_active).strip()
        old_active = re.sub(
            r"##\s+(?:核心事实槽位|Atomic Fact Slots)[^\n]*\n+(?:\|[^\n]*(?:\n|$))+", "", old_active
        ).strip()
        old_active = re.sub(
            r"^##\s+(?:项目背景与活跃正文|Project Narrative)[^\n]*\n*", "", old_active
        ).strip()

        if not safe_content.strip():
            final_narrative = old_active
        elif mode == "append" and old_active:
            app_hdr = (
                f"### [{today}] Incremental Update (`{args.source}`)"
                if doc_is_en
                else f"### [{today}] 增量演进 (`{args.source}`)"
            )
            final_narrative = f"{old_active}\n\n{app_hdr}\n\n{safe_content}"
        else:
            final_narrative = safe_content

        _, old_hist = _split_history_table(old_body)
        for ln_s in old_hist:
            history_rows.append(ln_s.replace("| `present` |", f"| `{today}` |"))

        notes_to_log: List[str] = list(slot_notes)
        if safe_content.strip():
            upg_lbl = f"In-place upgrade ({mode})" if doc_is_en else f"原地自升级 ({mode})"
            notes_to_log.append(
                f"{upg_lbl}: {safe_content.replace(chr(10), ' ').strip()[:60]}"
            )
        ref_lbl = f"Refreshed ({mode})" if doc_is_en else f"核对刷新 ({mode})"
        change_note = "; ".join(notes_to_log).replace("|", "/") if notes_to_log else ref_lbl
        history_rows.append(f"| `{today}` | `present` | {change_note} | `{args.source}` |")
    else:
        doc_is_en = eff_doc_ui == "en"
        final_slots, slot_notes = _apply_slot_mutations(
            [], set_slots, [], today=today, source=args.source, ui_skeleton=eff_doc_ui
        )
        _echo_slot_diffs(slot_notes)
        init_note = (
            "Initial admission (`./kkmemo remember`)"
            if doc_is_en
            else "初始准入写入 (`./kkmemo remember`)"
        )
        if slot_notes:
            init_note += "; " + "; ".join(slot_notes)
        history_rows.append(f"| `{today}` | `present` | {init_note.replace('|', '/')} | `{args.source}` |")

    summary_src = final_narrative or " ".join(f"{k}={v}" for k, v, _, _ in final_slots) or safe_title
    summary_line = summary_src.replace("\n", " ").strip()[:140]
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
                "## Atomic Fact Slots" if eff_doc_ui == "en" else "## 核心事实槽位 (Atomic Fact Slots)",
                "",
                _render_slots_table(final_slots, ui_skeleton=eff_doc_ui),
            ]
        )
    if final_narrative:
        if args.type == "project" and final_slots:
            body_sections.extend(
                [
                    "",
                    "## Project Narrative"
                    if eff_doc_ui == "en"
                    else "## 项目背景与活跃正文 (Project Narrative)",
                ]
            )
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
    _promote_mitosis_scopes(repo_root)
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
    """Dedicated Atomic Fact Slot editor (`./kkmemo slot <slug> --set k=v [--del k]`)."""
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
            m, _ = parse_frontmatter(proj_candidate.read_text(encoding="utf-8", errors="replace"))
            resolved_title = str(m.get("title") or target_arg)
    else:
        proj_candidate = repo_root / "01-state" / "projects" / f"{target_slug}.md"
        if proj_candidate.exists():
            resolved_type = "project"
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
# Exclusive Automation Registry (`./kkmemo automation`) & Prospective Tasks (`./kkmemo task`)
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
        if is_en:
            hist_summary = (
                f"[Takeover] {new_entry['id']}: {existing['active_runner']}({existing['host_trigger']}) -> {runner}({eff_trig})"
                if handoff_alert and existing
                else f"{'Updated' if existing else 'Registered'} lock {new_entry['id']}: runner={runner}, status={eff_status}, schedule={eff_sched}"
            ).replace("|", "/")
        else:
            hist_summary = (
                f"[移交接管] {new_entry['id']}: {existing['active_runner']}({existing['host_trigger']}) -> {runner}({eff_trig})"
                if handoff_alert and existing
                else f"{'更新' if existing else '登记'}自动化锁 {new_entry['id']}: runner={runner}, status={eff_status}, schedule={eff_sched}"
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
        p_tag = "[Paused]" if is_en else "[暂停]"
        hist_summary = f"{p_tag} {existing['id']} (runner={existing['active_runner']})".replace("|", "/")
        handoff_alert = None

    elif action == "remove":
        if not existing:
            print(f"[kkmemo automation] Error: automation id not found: {target_id}", file=sys.stderr)
            return 1
        new_items = [x for x in items if x["id"].lower() != target_id.lower()]
        src_actor = getattr(args, "source", None) or "cli-agent"
        hist_summary = (
            f"[Removed] {existing['id']} (prev runner={existing['active_runner']})"
            if is_en
            else f"[注销移除] {existing['id']} (原 runner={existing['active_runner']})"
        ).replace("|", "/")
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
            content="Completed" if is_en else "已完成",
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
                hist_note = (
                    f"[Nudge Cap Muted] {target_task['id']} auto-muted at 2/2 cap"
                    if is_en
                    else f"[催办封顶静默] {target_task['id']} 已达 2/2 上限自动转为 muted"
                )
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
            nudge_tag = "[Nudge]" if is_en else "[催办计数]"
            hist_note = f"{nudge_tag} {target_task['id']} ({target_task['title']}) -> {target_task['nudge_state']}"

    elif action == "snooze":
        until_val = (args.until or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", until_val):
            print(f"[kkmemo task] Error: --until must be YYYY-MM-DD (got {until_val!r})", file=sys.stderr)
            return 1
        target_task["nudge_state"] = f"snooze:{until_val}"
        snz_tag = "[Snoozed]" if is_en else "[延后提醒]"
        hist_note = f"{snz_tag} {target_task['id']} ({target_task['title']}) -> snooze:{until_val}"
        msg_out = f"[kkmemo task] Snoozed '{target_task['id']}' until {until_val}"

    elif action == "mute":
        target_task["nudge_state"] = "muted"
        mute_tag = "[Muted]" if is_en else "[静默免催]"
        hist_note = f"{mute_tag} {target_task['id']} ({target_task['title']}) -> muted"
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
    if re.search(r"##\s+(?:历史演进记录|Bi-Temporal History)", updated):
        t_note = (
            "Verified referenced entity parameters (STALE_REF cleared)"
            if doc_ui == "en"
            else "核对关联实体参数 (STALE_REF cleared)"
        )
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
    m_hist = re.search(r"(\n##\s+(?:历史演进记录|Bi-Temporal History)[\s\S]*)", raw_updated)
    if doc_ui == "en":
        by_clause = f" (superseded by `{safe_by}`)" if safe_by else ""
        reason_clean = f"Status changed to `{new_status}`{by_clause}: {safe_reason}".replace("|", "/").replace("\n", " ")
    else:
        by_clause = f" (被 `{safe_by}` 替代)" if safe_by else ""
        reason_clean = f"状态变更为 `{new_status}`{by_clause}: {safe_reason}".replace("|", "/").replace("\n", " ")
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
# Passive Capture (`./kkmemo pulse`) & Sleep-Time Metabolism (`./kkmemo consolidate`)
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
            title=(
                f"Observed preference signal: {cand_pref.strip()[:36]}"
                if is_en
                else f"观测到的偏好信号: {cand_pref.strip()[:36]}"
            ),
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
            next="Continue next step" if is_en else "待接手继续",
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
            next="Continue next step" if is_en else "待接手继续",
            status="active",
            done=False,
            done_task=None,
            now=getattr(args, "now", None),
        )
        return cmd_handoff(ho_ns, repo_root)

    # Unknown workspace -> stage safely in 04-inbox/ instead of polluting State!
    inbox_ns = argparse.Namespace(
        title=(
            f"Unknown workspace pulse: {cwd_path.name}"
            if is_en
            else f"未知工作区脉冲: {cwd_path.name}"
        ),
        type="insight",
        source=source,
        source_conv="passive-pulse-unknown-cwd",
        confidence="low",
        content=(
            f"Workspace `{cwd_path}` recorded progress pulse:\n\n{safe_summary}"
            if is_en
            else f"工作区 `{cwd_path}` 记录到进度脉冲：\n\n{safe_summary}"
        ),
        scope=slugify(explicit_scope or "general"),
        tags="",
        now=getattr(args, "now", None),
    )
    return cmd_inbox_add(inbox_ns, repo_root)


def cmd_consolidate(args: argparse.Namespace, repo_root: Path) -> int:
    """
    Sleep-Time Metabolism & Forgetting Curve Engine (`./kkmemo consolidate`, aliased `evolve`):
    1. Expires stale `04-inbox/` candidates (> `inbox_ttl_days`, `mentions < 2`) to `03-episodes/expired-inbox/`.
    2. Auto-evicts overdue `handoff.md` tasks (`expires < today` in owner timezone) & promotes Auto-Mitosis scopes.
    3. Rebuilds catalog + FTS5 + `CONTEXT.md` (<=90) + `00-lenses/<scope>.md` (<=150) + `steward.md` (<=240).
    """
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
    _promote_mitosis_scopes(repo_root)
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
    print(f"  kkMemo v{VERSION} Self-Metabolizing Consolidation (./kkmemo consolidate)")
    print("============================================================")
    print(f"  1. Global Kernel (CONTEXT.md)  : {ctx_lines} / {MAX_KERNEL_LINES} lines ({'HEALTHY' if ctx_lines <= MAX_KERNEL_LINES else 'OVER'})")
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
    print(f"  5. Inbox Metabolism ({inbox_ttl}d TTL)  : {len(inbox_items)} pending ({len(resonant_items)} high-resonance >=2x), {len(expired_moved)} expired -> 03-episodes/expired-inbox/")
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


def _make_clean_snippet(body_raw: str, summary_disp: str, match_terms: List[str]) -> str:
    text = (body_raw or "").strip()
    if not text:
        return (summary_disp or "").strip()[:160]
    text_l = text.lower()
    for term in match_terms:
        if not term:
            continue
        idx = text_l.find(term.lower())
        if idx != -1:
            start = max(0, idx - 45)
            end = min(len(text), idx + 115)
            return re.sub(r"\s+", " ", text[start:end]).strip()
    clean_lines = [
        ln.strip()
        for ln in text.splitlines()
        if ln.strip() and not ln.strip().startswith(("#", ">", "---", "|"))
    ]
    return clean_lines[0][:160] if clean_lines else (summary_disp or text)[:160]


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

    layer_filter = _normalize_layer_filter(getattr(args, "layer", None))
    scope_filter = None
    if getattr(args, "scope", None):
        raw_sc = slugify(args.scope)
        scope_filter = SCOPE_SYNONYMS.get(raw_sc, raw_sc)
    raw_phrases = [p.strip().lower() for p in core_query.split() if p.strip()]
    match_terms = raw_phrases + query_tokens

    scored_results: List[Tuple[int, Dict[str, Any], str]] = []
    fts_ok = False

    if fts_path.exists():
        try:
            fts_clauses = [
                f'"{tok}"*'
                if (re.fullmatch(r"[^\W_]{2,}", tok) and not _is_cjk_kana_hangul_char(tok[0]))
                else f'"{tok}"'
                for tok in query_tokens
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

            for (
                r_path, r_layer, r_source, r_status, r_rec, r_scope, r_kind,
                r_title, r_summary, r_related, r_stale, r_body, r_bm25,
            ) in rows:
                title_l = str(r_title or "").lower()
                summary_l = str(r_summary or "").lower()
                body_l = str(r_body or "").lower()
                haystack = f"{title_l}\n{summary_l}\n{body_l}"

                base_bm25 = max(2, int(abs(float(r_bm25)) * 3) + 5)
                token_hits = sum(1 for tok in query_tokens if tok in haystack)
                coverage_bonus = int((token_hits / max(1, len(query_tokens))) * 18)

                phrase_bonus = 0
                for ph in raw_phrases:
                    if ph in title_l:
                        phrase_bonus += 20
                    elif ph in summary_l:
                        phrase_bonus += 12
                    elif ph in body_l:
                        phrase_bonus += 8

                layer_boost = _search_layer_adjustment(str(r_layer), str(r_status))
                total_score = base_bm25 + coverage_bonus + phrase_bonus + layer_boost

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
            haystack = f"{entry.get('title', '')}\n{entry.get('summary', '')}\n{body_txt}".lower()
            hits = sum(1 for tok in query_tokens if tok in haystack)
            if hits > 0:
                score = hits * 4 + _search_layer_adjustment(
                    str(entry.get("layer", "")), str(entry.get("status", "active"))
                )
                snippet = _make_clean_snippet(body_txt, str(entry.get("summary", "")), match_terms)
                scored_results.append((score, entry, snippet))

    scored_results.sort(key=lambda x: x[0], reverse=True)
    top = scored_results[: args.limit]

    if not top:
        print(f"[kkmemo search] No matches found for query: '{query_raw}'")
        return 0

    ui_skeleton, _ = _resolve_repo_language(repo_root)
    is_en = ui_skeleton == "en"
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
            role_badge = " [RETIRED]" if is_en else " [已退役]"
        elif lay_up == "EPISODE":
            role_badge = (
                " [COLD ARCHIVE · verify live state in 01-state/]"
                if is_en
                else " [历史冷档·现行参数以01-state为准]"
            )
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
    print(f"  kkMemo v{VERSION} Role-Adaptive 4-Zone Memory — Status & Index")
    print("============================================================")
    print(f"  Repository Root : {repo_root}")
    print(f"  Global Kernel   : {ctx_path.relative_to(repo_root).as_posix()} | Lenses: {len(lenses)}")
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

def _get_git_env() -> Dict[str, str]:
    git_env = dict(os.environ)
    git_env["GIT_EDITOR"] = "true"
    git_env["PYTHONUTF8"] = "1"
    git_env["PYTHONIOENCODING"] = "utf-8"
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
    try:
        st_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        _chmod_private(st_path)
    except OSError:
        pass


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
    if remotes:
        print("[kkmemo pull] Pulling latest memory from GitHub remote (conflict-free rebase)...")
        git_env = _get_git_env()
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
        if dirty_status and not redact.scan_path(repo_root, in_place=False):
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
            subprocess.run(
                ["git", "commit", "-m", f"chore(pull): seal pending local edits [{now_s}] [kkmemo-sync]"],
                cwd=repo_root,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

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
                pulled_ok = True
                _record_local_pull_ts(repo_root)
            else:
                print("[kkmemo pull] Warning: remote fetch non-zero; falling back to cached local memory.", file=sys.stderr)
        except subprocess.TimeoutExpired:
            print("[kkmemo pull] Warning: remote pull timed out (8s); falling back to cached local memory.", file=sys.stderr)
        except Exception as exc:
            subprocess.run(["git", "rebase", "--abort"], cwd=repo_root, check=False, stderr=subprocess.DEVNULL)
            print(f"[kkmemo pull] Warning: remote rebase warning ({exc}); falling back to local memory.", file=sys.stderr)

    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data)

    # Auto-harvest closed local sessions & auto-flush unpushed local commits!
    if remotes and pulled_ok:
        if _maybe_auto_harvest_local(repo_root) > 0:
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
            ).stdout.strip() and not redact.scan_path(repo_root, in_place=False):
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
        if post_ahead > 0 and not redact.scan_path(repo_root, in_place=False):
            git_env = _get_git_env()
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
            r"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+(?:历史演进记录|Bi-Temporal History)|\Z)",
            old_raw,
        )
        if m_sec1:
            for ln in m_sec1.group(1).splitlines():
                ln_s = ln.strip()
                if (
                    not ln_s.startswith("|")
                    or ":---" in ln_s
                    or "事项 / 项目" in ln_s
                    or "Workstream (`focus`)" in ln_s
                    or "空白待建立" in ln_s
                    or "*(Empty" in ln_s
                ):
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
            r"(\n##\s+(?!1\.|2\.|历史演进记录|Bi-Temporal History)[\s\S]*?)(?=\n##\s+(?:历史演进记录|Bi-Temporal History)|\Z)",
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
            if is_en
            else "| *(空白待建立 — 随工作推进按事项动态生成)* | - | - | - | - | - |"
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
            t_done_tag = "[Task Completed]" if is_en else "[待办完结]"
            history_rows.insert(
                0, f"| `{today}` | `{today}` | `{args.source}` | {t_done_tag} {removed_task_desc} |"
            )

    if is_done:
        hist_note = (
            f"[Workstream Completed] {c_focus}: {c_done}"
            if is_en
            else f"[事项完结折叠] {c_focus}: {c_done}"
        )
        summary_short = (
            f"[{args.source}] Completed: {c_focus}"
            if is_en
            else f"[{args.source}] 完结事项: {c_focus}"
        )
        valid_until_col = f"`{today}`"
    else:
        hist_note = (
            f"[{c_focus}] ({eff_scope}) Completed: {c_done[:55]} → Next: {c_next[:55]}"
            if is_en
            else f"[{c_focus}] ({eff_scope}) 已完成: {c_done[:55]} → 下一步: {c_next[:55]}"
        )
        summary_short = (
            f"[{args.source}] Focus: {c_focus[:50]} | Next: {c_next[:50]}"
            if is_en
            else f"[{args.source}] 事项: {c_focus[:50]} | 下一步: {c_next[:50]}"
        )
        valid_until_col = "`present`"

    history_rows.insert(0, f"| `{today}` | {valid_until_col} | `{args.source}` | {hist_note} |")
    history_rows = history_rows[:MAX_HISTORY_ROWS]

    if is_en:
        md_parts = [
            "---",
            'id: "state-handoff-and-tasks"',
            "layer: STATE",
            "type: handoff",
            'title: "Dynamic Workstream Handoff & Active Tasks"',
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
            "# Dynamic Workstream Handoff & Active Tasks",
            "",
            "> **Vacation-Safe Cooling & DND Guardrails**: Workstream rows update in-place by `focus` (the 3 most recent items are immune to cooling; older items untouched > `45 days` fold into dormant state). Schedule & task rows support `AWAY` DND windows, `expires` auto-archival, and a shared cross-agent **2-Strike (`nudges:2/2`) cap**.",
            "",
            "## 1. Active Workstreams",
            "",
            "| Workstream (`focus`) | Scope (`scope`) | Last Agent (`last_agent`) | Updated | Completed (`completed`) | Next Steps (`next_steps`) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
            *updated_table_rows,
            "",
            tasks_section.rstrip(),
        ]
    else:
        md_parts = [
            "---",
            'id: "state-handoff-and-tasks"',
            "layer: STATE",
            "type: handoff",
            'title: "跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)"',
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
            "# 跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)",
            "",
            "> **动态自生长、休假保护与免打扰机制**：按 `focus` 动态原地更新或新增交接行（最近 **3 项**受休假保护锁豁免永不冷却，其余超 `45 天` 温和折叠为休眠态）；下方日程与待办支持 `AWAY` 外出免打扰窗、`expires` 到期自动归档与跨 Agent 共享 **2-Strike (`nudges:2/2`) 催办封顶**。",
            "",
            "## 1. 活跃事项实时交接表 (Active Workstreams — 接手必读)",
            "",
            "| 事项 / 项目 (`focus`) | 域 (`scope`) | 最近执勤 (`last_agent`) | 更新时间 | 刚完成 (`completed`) | 下一步紧接动作 (`next_steps`) |",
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
    if is_existing:
        try:
            existing_meta, _ = parse_frontmatter(out_path.read_text(encoding="utf-8", errors="replace"))
            if existing_meta.get("content_hash") == content_hash:
                setattr(args, "_wrote_episode", False)
                print(
                    f"[kkmemo log-session] Session unchanged (stateless hash match), skipped duplicate write: {rel_path}"
                )
                return 0
            if existing_meta.get("created_at"):
                created_at_iso = str(existing_meta["created_at"])
        except OSError:
            pass

    ep_date = created_at_iso[:10] if len(created_at_iso) >= 10 else today
    yaml_summary = safe_summary.replace("\n", " ").strip()[:160]
    ui_skeleton, _ = _resolve_repo_language(repo_root)
    ep_meta_lines = (
        [
            f"- **Source Agent**: `{source_slug}` | **Host**: `{host_slug}`",
            f"- **Session ID**: `{canonical_sid}`",
            f"- **Archived At**: `{iso_now}`",
            f"- **Summary**: {safe_summary}",
            "",
            "## Session Transcript & Key Notes",
        ]
        if ui_skeleton == "en"
        else [
            f"- **来源 Agent**: `{source_slug}` | **设备节点**: `{host_slug}`",
            f"- **会话 ID**: `{canonical_sid}`",
            f"- **归档时间**: `{iso_now}`",
            f"- **核心摘要**: {safe_summary}",
            "",
            "## 会话内容与关键记录",
        ]
    )

    md = "\n".join(
        [
            "---",
            f"id: {_yaml_dq(f'ep-{source_slug}-{ep_date}-{short_hash}')}",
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

    git_env = _get_git_env()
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
                role = str(payload.get("role") or "").lower()
                text = _clean_content(payload.get("content"))
        elif top_type == "event_msg" and isinstance(payload, dict):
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


def _strip_injected_prompt_wrappers(raw_text: str) -> str:
    """Strip IDE/harness wrapper blocks (<t3_code_instructions>, <runtime_info>, <recommended_plugins>, etc.) while keeping user prose."""
    if not raw_text:
        return ""
    s = raw_text
    for tag in (
        "t3_code_instructions",
        "runtime_info",
        "recommended_plugins",
        "context_summary",
        "additional_metadata",
        "user_settings_change",
        "environment_context",
        "system-reminder",
    ):
        s = re.sub(rf"(?is)<{tag}(?:\s[^>]*)?>[\s\S]*?</{tag}>", "", s)
    s = re.sub(r"(?is)<external_codex_apps[^>]*>[\s\S]*?</external_codex_apps[^>]*>", "", s)
    m_req = re.search(r"(?is)<user_request>\s*([\s\S]*?)\s*</user_request>", s)
    if m_req:
        return m_req.group(1).strip()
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
        use_antigravity = bool(getattr(args, "antigravity", False)) or ("antigravity" in src_set)
        use_t3 = bool(getattr(args, "t3", False)) or ("t3" in src_set)
        if not any([chatgpt_src, use_codex, use_dsh, use_claude, use_antigravity, use_t3]):
            setattr(args, "_harvested_count", 0)
            if not quiet:
                print("[kkmemo harvest] Completed: 0 session(s) archived, 0 unchanged/trivial skipped.")
            return 0
    else:
        all_local = bool(getattr(args, "all_local", False))
        use_codex = bool(getattr(args, "codex", False)) or all_local
        use_dsh = bool(getattr(args, "dsh", False)) or all_local
        use_claude = bool(getattr(args, "claude", False)) or all_local
        use_antigravity = bool(getattr(args, "antigravity", False)) or all_local
        use_t3 = bool(getattr(args, "t3", False)) or all_local
        if not any([chatgpt_src, use_codex, use_dsh, use_claude, use_antigravity, use_t3]):
            use_codex = True
            use_dsh = True
            use_claude = True
            use_antigravity = True
            use_t3 = True

    home_dir = Path(getattr(args, "home_dir", None) or Path.home()).expanduser()
    sources_to_scan: List[Tuple[str, Path]] = []
    if use_codex:
        c_dir = Path(getattr(args, "codex_dir", None) or (home_dir / ".codex" / "sessions")).expanduser()
        sources_to_scan.append(("codex", c_dir))
    if use_dsh:
        d_dir = Path(getattr(args, "dsh_dir", None) or (home_dir / ".dsh" / "sessions")).expanduser()
        sources_to_scan.append(("dsh", d_dir))
    if use_claude:
        cc_dir = Path(getattr(args, "claude_dir", None) or (home_dir / ".claude" / "projects")).expanduser()
        sources_to_scan.append(("claude-code", cc_dir))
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
                turns = [(r, _strip_injected_prompt_wrappers(t)) for r, t in turns if _strip_injected_prompt_wrappers(t)]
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

            first_u = custom_title or re.sub(r"\s+", " ", (user_turns[0].splitlines() or [sess_stem])[0]).strip()[:64]
            last_a = re.sub(r"\s+", " ", (asst_turns[-1] if asst_turns else first_u)).strip()[:140]
            body_txt = "\n\n".join(
                f"{'### User' if r == 'user' else '### Assistant'}\n{t}" for r, t in turns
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
                session_id=f"{src_name}-{sess_stem}",
                summary=last_a,
                content=body_txt,
                file=None,
                now=start_dt.isoformat(),
                created_at=start_dt.isoformat(),
                skip_recompile=True,
            )
            cmd_log_session(log_ns, repo_root)
            watermarks[f_key] = {"mtime": st.st_mtime, "size": st.st_size}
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
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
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

    if ui_skeleton == "en" and not is_legacy_kkai:
        return f"""# {hub_brand} — {display_name}'s Private AI Unified Memory Hub

> 🤖 **AI Agent Startup Routing (Read First)**:
> 1. **Desktop AI & Coding Tools (`interactive`, visual desktop apps & CLIs — e.g. Claude Code / Codex / Cursor / WorkBuddy, etc.)**: Read [`./CONTEXT.md`](./CONTEXT.md) (`<=90` lines) and [`./AGENTS.md`](./AGENTS.md), and run `./kkmemo context --cwd "$PWD"` (`<=160` lines). **Record key changes in-turn; never scan `03-episodes/`**.
> 2. **24/7 Autonomous Steward (`autonomous`, e.g. OpenClaw / Bot)**: Read `00-lenses/steward.md` (or [`./CONTEXT.md`](./CONTEXT.md) if empty; or run `./kkmemo context --mode autonomous --agent <name>`, `<=240` lines); scheduled heartbeats run ONLY `./kkmemo context --mode cron --agent <name>` (`<=50` lines).
> 3. **Chat AI Apps (`connector`, e.g. ChatGPT / Claude across web, mobile & desktop chat apps)**: No local terminal; read `00-lenses/advisor.md` (`<=180` lines panorama; or [`./CONTEXT.md`](./CONTEXT.md) if empty) and [`./AGENTS.md`](./AGENTS.md). Read target `01-state/` files in full before committing incremental edits (GitHub Actions scrubs secrets & recompiles views automatically; never edit derived files).
> 4. **Onboarding, Deploy Keys, Chat AI Bridges & MCP Setup**: See [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md).{lang_quote}
---

## {display_name}'s Everyday Quick Reference

### 1. First-Time Memory Import (3 Paths — Start Without an Empty Vault)
Pick whichever source(s) you already use — secrets are scrubbed automatically and reruns deduplicate safely (paths #1 & #3 make past chat transcripts searchable, while path #2 populates your live profile, active projects, and preferences):
1. **Desktop AI Chats (`Claude Code` / `Codex` / `Antigravity` / `T3 Code` / `DSH`)**: Run `./kkmemo harvest --all-local --since-days 365` (or `./kkmemo harvest --sources claude,codex --all-time` for selected tools & full history) to import past local sessions into `03-episodes/` (searchable chat archive).
2. **Previous Chat AI Memory (`ChatGPT` / `Claude` chat apps)**: Say **"Help me export memory from my old AI"** to any connected client (or copy **Scenario D** below) to extract a structured baseline from your previous Chat AI apps.
3. **Official `ChatGPT` `.zip` Export**: Run `./kkmemo harvest --chatgpt <export.zip>` to import your full OpenAI conversation archive without truncation.

---

### 2. Everyday Natural Conversation (Intent Examples — NOT Fixed Commands)
Speak naturally in your own words — the phrases below are **examples of intent, not rigid commands to memorize**. Confirmed decisions and config changes are also recorded automatically during normal work:
1. **Resume across tools** — e.g., *"Read my memory and pick up where we left off"* or *"What's the latest status on this project?"*
2. **Save preferences or decisions** — e.g., *"Remember this: ..."* or *"Always format weekly summaries this way"*
3. **Review staged drafts** — e.g., *"Review inbox"* or *"Check pending drafts in my memory inbox"* (merge into handbooks or `drop`)
4. **Search past context** — e.g., *"Search past memory about ..."* or *"How did we fix that proxy timeout?"*
5. **Wrap up & sync** — e.g., *"Wrap up / sync memory"* (redacts & archives local transcripts to `03-episodes/` and pushes)

---

### 3. Client Onboarding & Legacy Memory Export Prompts (Copy-Paste)

#### Scenario A: Connect Desktop AI & Coding Tools (Visual Desktop Apps & CLIs — e.g. Claude Code / Codex / Cursor / WorkBuddy, etc.)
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

#### Scenario C: Connect Chat AI Apps — ChatGPT / Claude on Web, Mobile & Desktop (GitHub Connector or Notion Bridge)
1. **Path 1 (Official GitHub Connector — Recommended)**: Authorize GitHub with `Only select repositories` -> **select ONLY `{repo_slug}`**, then paste into `Custom Instructions` (ChatGPT `Personalization -> Custom Instructions` or Claude `Settings -> Profile` / `Project Instructions`):
```text
My unified cross-AI long-term memory lives in the private GitHub repository `{repo_slug}` (connected via GitHub integration).
1. Small-talk & general-knowledge exemption: Reply directly without reading the repository for greetings, translations, or general questions unrelated to my personal context.
2. Tool-aware on-demand loading:
   - **When GitHub tools are available**: On the first turn involving my personal projects, preferences, or "read my memory", read `00-lenses/advisor.md` (or `CONTEXT.md` if empty) and `AGENTS.md` (read `00-lenses/<scope>.md` only when drilling into a domain; never scan `03-episodes/`).
   - **When GitHub tools are unavailable (e.g. standard mobile chat)**: Do NOT complain about missing GitHub access; answer normally and mention switching to Web/Work mode only if I explicitly ask to read or write the `kkMemo` repo.
3. Cloud write-back: When write access is available and I say "Remember this..." or finalize a decision/parameter change, follow `AGENTS.md` — never edit derived files (`CONTEXT.md`/`00-lenses/**`/`99-system/**`); read `01-state/` files in full before making incremental edits, or commit new playbooks to `02-playbooks/<slug>.md` (GitHub Actions scrubs secrets and recompiles views). Never fake writes in read-only sessions.
```
2. **First Check-In Prompt (for Chat AI apps with GitHub integration enabled)**:
```text
Please read `00-lenses/advisor.md` (or `CONTEXT.md` if empty), `AGENTS.md`, and `01-state/entities.md` in my private repository `{repo_slug}`, incrementally register your entrypoint under `Connected Agents` (preserving existing slots), commit, and summarize my active workstreams.
```
3. **Path 2 (Two-Way Online Notebook Bridge via Notion — fallback when GitHub Connector is unavailable or restricted on personal ChatGPT plans)**:
   - Create a private Notion page **`kkMemo Exchange`** with child pages **`kkMemo Advisor Panorama`** (body of `00-lenses/advisor.md`) and **`kkMemo Inbox`** (staged items);
   - Sync either **on demand** via desktop Notion MCP ("Sync Notion Exchange") or **daily** via a 24/7 steward bot (`99-system/ONBOARDING.md` §4.3);
   - Paste into `Custom Instructions`:
```text
Notion is connected, and "kkMemo Exchange" is my cross-AI long-term memory bridge:
1. Reply directly without calling Notion for small talk, translations, or general knowledge unrelated to me.
2. Whenever a topic involves my personal projects, background, preferences, or "read my memory" (once per session), read "kkMemo Advisor Panorama" under "kkMemo Exchange" first so your answer reflects my latest state.
3. When I say "Remember this..." or we finalize a decision, preference update, milestone, or todo, append a dated concise bullet (zero passwords, API keys, or card numbers) to "kkMemo Inbox" under "kkMemo Exchange" without overwriting prior entries or editing "kkMemo Advisor Panorama".
```

#### Scenario D: Export Baseline Memory from Legacy Chat AI Apps ("Help me export memory from my old AI")
1. **Step 1 — Send to your previous Chat AI app (e.g. ChatGPT or Claude)**:
```text
I am migrating to a personal cross-AI unified memory hub (kkMemo). Please review everything you know about me from saved memories and past conversations, filter out one-off small talk and outdated trivia (NEVER output plaintext passwords or API keys), and organize a structured Markdown baseline under these 4 sections:
1. [Global Identity & Preferences]: Professional/technical background, hard communication & formatting rules, and long-term goals;
2. [Multi-Month Active Projects]: Ongoing projects, domain scope (dev/ops/work/wealth/creator/learning/health/life), tech stack / key config parameters, and current status;
3. [Devices & Infrastructure Entities]: Primary workstations, servers, or NAS nodes, roles, and operational redlines (use placeholders for credentials);
4. [Craft Handbooks & Decisions (Playbooks/ADRs)]: Troubleshooting root causes, architecture principles, and repeatable workflow SOPs.
```
2. **Step 2 — Paste the exported baseline into a kkMemo-connected Desktop AI** *(for desktop AI chats run `./kkmemo harvest --all-local --since-days 365` or `--sources <csv> --all-time`; for an official ChatGPT `.zip` archive run `./kkmemo harvest --chatgpt <export.zip>`)*:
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
./kkmemo upgrade-engine --from <path-to-kkMemo>
```
"""

    rendered = f"""# {hub_brand} — {display_name}'s Private AI Unified Memory Hub

> 🤖 **AI Agent 角色启动路由（请先读本段）**：
> 1. **桌面端 AI 与开发工具 (`interactive`，可视化桌面端与 CLI，如 Claude Code / Codex / Cursor / WorkBuddy 等)**：读取 [`./CONTEXT.md`](./CONTEXT.md)（`<=90 行`）与 [`./AGENTS.md`](./AGENTS.md)，运行 `./kkmemo context --cwd "$PWD"`（`<=160 行`）。**关键改动当轮记录，严禁遍历 `03-episodes/`**。
> 2. **自主管家型 (`autonomous`，如 OpenClaw / 常驻 Bot)**：读取 `00-lenses/steward.md`（若空仓则读 [`./CONTEXT.md`](./CONTEXT.md)；或运行 `./kkmemo context --mode autonomous --agent <name>`，`<=240 行`）；定时心跳仅运行 `./kkmemo context --mode cron --agent <name>`（`<=50 行`）。
> 3. **对话型 AI (`connector`，如 ChatGPT / Claude 网页版、手机端与桌面聊天端)**：无本地终端；启动直读 `00-lenses/advisor.md`（`<=180 行` 参谋全景；若空仓则读 [`./CONTEXT.md`](./CONTEXT.md)）与 [`./AGENTS.md`](./AGENTS.md)，修改 `01-state/` 前先读全文再增量提交 Commit（由 GitHub Actions 自动脱敏并重编视图，禁止手改派生文件）。
> 4. **首次建库、Deploy Key、对话型 AI 桥接与 MCP 配置**：见 [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)。{lang_quote}
---

## {display_name} 的日常使用速查

### 1. 首次导入既有记忆（三种路径，不必从空白库起步）
按你平时使用的工具任选其一或组合使用（全程自动脱敏，重复运行自动去重；路径 1 与 3 让过往对话原稿可随时全文检索，路径 2 负责填充现行个人画像、活跃项目与协作偏好）：
1. **自动导入本机桌面端 AI 历史对话（`Claude Code` / `Codex` / `Antigravity` / `T3 Code` / `DSH`）**：运行 `./kkmemo harvest --all-local --since-days 365`（或指定工具与全量历史 `./kkmemo harvest --sources claude,codex --all-time`），扫描本机过往会话并归档至 `03-episodes/`（可搜索对话归档区）。
2. **提炼旧对话型 AI 记忆（`ChatGPT` / `Claude` 等）**：对已接入的 AI 说 **「帮我导出旧 AI 的记忆」**（或复制下方 **场景 D** 提示词），从旧对话型 AI 导出结构化记忆基线。
3. **导入 `ChatGPT` 官方导出包**：若有 OpenAI 官方导出的 `.zip` 数据包，运行 `./kkmemo harvest --chatgpt <export.zip>` 完整归档全部历史对话。

---

### 2. 日常自然对话（以下仅为自然意图示例，并非固定口令）
平时按你习惯的自然表达方式交流即可，**无需背诵固定句式或命令行参数**；日常写代码、改配置或确定方案时，关键变更也会在对话中自动记录。常见意图示例：
1. **跨工具续接进度** — 如 *“读下记忆，接着上次做”* 或 *“看看这个项目目前做到哪一步了”*
2. **记录偏好或结论** — 如 *“你记住：……”* 或 *“以后周报统一按这个结构输出”*
3. **整理待确认规则** — 如 *“盘点一下收件箱”* 或 *“看看收件箱里有哪些暂存规则”*（按序号并入任务手册或移除）
4. **检索过往经验** — 如 *“查一下之前关于……的记忆”* 或 *“上次那个网关超时是怎么修好的？”*
5. **阶段收尾同步** — 如 *“收工 / 同步一下记忆”*（将本机完整对话脱敏归档至 `03-episodes/` 并推送远端私仓）

---

### 3. 新客户端接入与旧记忆导出提示词（直接复制）

#### 场景 A：接入桌面端 AI 与开发工具（可视化桌面端与 CLI，如 Claude Code / Codex / Cursor / WorkBuddy 等）
```text
请接入我的个人 AI 统一记忆库（GitHub 私仓：{repo_slug}）：
1. 若本机尚无仓库，请执行 `mkdir -p ~/Documents && gh repo clone {repo_slug} ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install`（可加 `--clients claude,cursor` 仅接入本机指定工具；云端容器如需跳过历史归档正文，可按仓内 `99-system/ONBOARDING.md` 第 2.B 节使用稀疏检出）。
2. 若本机已有 `~/Documents/kkMemo`，请运行 `cd ~/Documents/kkMemo && ./kkmemo pull --smart && ./kkmemo context --cwd "$PWD"`。
3. 严禁遍历读取 `03-episodes/`；读取 `CONTEXT.md` 与 `AGENTS.md`，修改参数或确定方案后当轮调用 `slot`/`remember` 记录，阶段任务完结执行 `sync --push`。
```

#### 场景 B：接入常驻管家型 Agent（如 OpenClaw / Muse）
```text
请以自主管家身份接入我的个人统一记忆私仓 `{repo_slug}`，并将现有积累整理入库：
1. 权限与路径检测：若本机已有 `~/Documents/kkMemo` 则直接使用；若在云端或新环境尚无权限，请先连接 GitHub 账号发起授权（若环境不支持网页授权，再生成专用 SSH 公钥发我添加 Deploy Key），完成授权后再继续。
2. 克隆仓库（可用稀疏检出跳过 `03-episodes` 正文，勿加 `--depth 1`），阅读仓内 `AGENTS.md` 与 `99-system/ONBOARDING.md`。
3. 按仓内规范完成持久化挂载与签到登记（保留你原有的本地短期记忆不变，双轨并行），将历史积累与在跑后台任务整理入库并执行 `./kkmemo sync --push`。
```

#### 场景 C：接入对话型 AI —— ChatGPT / Claude 网页版、手机端与桌面聊天端（GitHub 直连或 Notion 交换区）
1. **路径一（官方 GitHub 连接器直连 —— 推荐首选）**：授权 GitHub 插件时选择 `Only select repositories` -> **仅勾选 `{repo_slug}`**，随后将下方指令粘贴至自定义指令（ChatGPT `Personalization -> Custom Instructions`，或 Claude `Settings -> Profile` / `Project Instructions`）：
```text
我的跨 AI 统一长期记忆库位于 GitHub 私有仓库 `{repo_slug}`（你已连接 GitHub 插件）。
1. 闲聊与通用常识豁免：纯寒暄测试、文本翻译或与我个人背景无关的公共常识直接回复，不读取仓库。
2. 按工具可用性自适应加载（兼容移动端聊天模式无插件场景）：
   - **若当前会话已挂载 GitHub 工具（如工作模式或网页端）**：凡涉及与“我”个人相关的事项、背景偏好或我说“读下记忆”时（同一会话仅首次加载一次），直接读取仓内 `00-lenses/advisor.md`（若空仓则读 `CONTEXT.md`）与 `AGENTS.md`（深挖单域细节再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。读写规则以仓内最新 `AGENTS.md` 为准；
   - **若当前会话未挂载 GitHub 工具（如移动端普通聊天模式）**：请勿报错提示“连不上 GitHub”打断对话，直接降级使用自带原生记忆正常回答；仅当我明确要求“读写 kkMemo 仓库”时，简短提示切换至工作模式或网页端。
3. 云端写回：在具备 GitHub 写权限的模式下，当我说“你记住…”或确定方案与参数变更时，遵循仓内 `AGENTS.md` 规范——禁止自建目录或手改 `CONTEXT.md`/`00-lenses/**`/`99-system/**` 派生文件；修改 `01-state/` 文件前先读取最新全文再增量编辑（不覆盖其他工具记录），或新建 `02-playbooks/<slug>.md` 直接提交 Commit（由 GitHub Actions 自动脱敏重编）；无写权限时仅输出摘要或提示切换模式，切勿伪造写回结果。
```
2. **首次接入签到提示词（发给已连接 GitHub 插件的对话型 AI）**：
```text
请通过 GitHub 插件读取我私有仓库 `{repo_slug}` 的 `00-lenses/advisor.md`（若为空仓则读 `CONTEXT.md`）、`AGENTS.md` 与 `01-state/entities.md`，在 `Connected Agents` 实体槽位中增量登记你的入口（保留原有全部槽位不覆盖）并提交 Commit，完成后向我汇报当前活跃事项概况。
```
3. **路径二（Notion 在线笔记本双向交换区桥接 —— 适用于个人/消费版 ChatGPT 等未开放或受限 GitHub 私仓连接时）**：
   - 在 Notion 私人顶层新建 **`kkMemo 交换区`** 及子页面 **`kkMemo 参谋全景`**（存放 `00-lenses/advisor.md` 正文）与 **`kkMemo 收件箱`**（存放待归档条目）；
   - **同步方式任选其一**：① 有常驻管家时由管家每日自动双向同步；② **无常驻管家时**，对挂载了 Notion MCP 的桌面端 AI（如 Cursor、Codex 或 Claude Code）说「同步一下 Notion 交换区」即可按需归档与刷新。
   - 在自定义指令中填入：
```text
我已为你连接 Notion，其中「kkMemo 交换区」是我的跨 AI 统一长期记忆中转站：
1. 纯寒暄、文本翻译或与我个人无关的通用常识直接回复，无需调用 Notion。
2. 凡涉及与“我”个人相关的事项、需要结合我背景或偏好的讨论，或我说“读下记忆”时（同一会话仅首次读取一次），先去 Notion 读取「kkMemo 交换区」下的《kkMemo 参谋全景》，对齐最新近况、项目与偏好后再回答，不要凭旧印象猜测当前状态。
3. 当我说“记一下…”或在对话中确定了新决策、偏好更正、项目进展或待办事项时，将精炼结论（标上当天日期，不含密码、密钥或卡号）追加写入「kkMemo 交换区」下的《kkMemo 收件箱》，不要覆盖已有内容，也不要修改《kkMemo 参谋全景》。
```

#### 场景 D：导出旧对话型 AI 历史记忆基线（说「帮我导出旧 AI 的记忆」）
1. **第一步 — 发给曾长期使用的对话型 AI（如 ChatGPT 或 Claude）**：
```text
我正在迁移到一套个人跨 AI 统一记忆库（kkMemo）。请你回顾你所掌握的关于我的全部历史记忆与过往对话，剔除一次性闲聊与过期琐事（严禁输出任何明文密码/API Key），按以下 4 类整理成一份结构化 Markdown 记忆基线清单发给我：
1. 【全局画像与协作偏好】：我的职业/技术背景、沟通与输出风格硬性偏好、长期目标；
2. 【跨月持续项目】：正在推进或长期维护的项目名称、所属领域（dev/ops/work/wealth/creator/learning/health/life）、核心技术栈/关键配置参数与当前进展；
3. 【设备与基础设施实体】：常用设备/服务器/NAS 代号、职责分工与运维红线（敏感凭据一律用占位符代替）；
4. 【长期经验与任务手册（Playbooks/ADR）】：踩坑排障根因、重要研究或业务结论、架构选型原则、固定工作流 SOP。
```
2. **第二步 — 将导出的清单发给已接入 kkMemo 的桌面端 AI** *(导入本机历史会话可运行 `./kkmemo harvest --all-local --since-days 365` 或 `--sources <csv> --all-time`；若有 ChatGPT 官方 `.zip` 导出包可直接运行 `./kkmemo harvest --chatgpt <export.zip>`)*：
```text
以下是我从旧 AI 导出的历史记忆基线。请先阅读 `{onboarding_path}` 第 1 节建库规范，按四分区结构做去重与准入核对（先列出拟写入清单供我确认，确认后通过 `./kkmemo remember` / `./kkmemo slot` 入库并执行 `./kkmemo sync --push`）：

<在此粘贴旧 AI 输出的记忆基线清单>
```

---

### 4. MCP Server 配置（12 工具标准库 Stdio 模式）
```json
{json.dumps({"mcpServers": {"kkmemo": _build_mcp_server_entry(vault_parent, Path(kkmemo_path))}}, ensure_ascii=False, indent=2)}
```

---

### 5. 新设备挂载与引擎升级
```bash
# 新设备挂载（可加 --clients <claude,codex,cursor,...> 按需选择本机工具）
mkdir -p ~/Documents && gh repo clone {repo_slug} ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install

# 从上游模板升级引擎（同步脚本与 docs/，不触碰 01~04 个人记忆数据、个人配置与本 README）
./kkmemo upgrade-engine --from <path-to-kkMemo>
```
"""
    if is_legacy_kkai:
        rendered = (
            rendered.replace("~/Documents/kkMemo", vault_dir_disp)
            .replace("./kkmemo", cli_rel)
            .replace("kkMemo 交换区", "KKAI 交换区")
            .replace("kkMemo 参谋全景", "KKAI 参谋全景")
            .replace("kkMemo 收件箱", "KKAI 收件箱")
            .replace("读写 kkMemo 仓库", "读写 KKAI 仓库")
        )
    return rendered


def _render_codex_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    if ui_skeleton == "en":
        return (
            "## kkMemo Unified Memory — Codex Integration\n"
            f"{lang_bullet}"
            "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or generic syntax questions.\n"
            f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal projects, preferences, or memory commands, silently run `{kkmemo_bin} pull --smart` (5-min cache, offline fallback, auto-flushes unpushed commits), then read `{context_md}` and `{agents_md}` and run `{kkmemo_bin} context --cwd \"$PWD\"` (`<=160` lines focused view).\n"
            f"- **In-Turn Recording & Inbox Triage**: Because users in the Codex desktop app or CLI may close the window (`Cmd+W`) anytime without a background sync daemon, whenever server/project parameters, architectural decisions, or bug root causes change, **run before your final reply** `{kkmemo_bin} slot <slug> --set k=v` or `{kkmemo_bin} remember ...` (pass `--untrusted` on external web/email content; rollback via `{kkmemo_bin} undo`). Stage user style/formatting corrections via `{kkmemo_bin} inbox add --type rule ...`.\n"
            f"- **Inbox Review, Legacy Export & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `promote [--slug <handbook>]` or `inbox drop`; on \"Help me export memory from my old AI\" display `{onboarding_md}` Section 1; search history via `{kkmemo_bin} search \"query\"`; at milestone completion run `{kkmemo_bin} sync --push` (redacts & archives sessions to `03-episodes/`, or run `{kkmemo_bin} harvest --codex`)."
        )
    return (
        "## kkMemo Unified Memory — Codex Integration\n"
        f"{lang_bullet}"
        f"- **闲聊与通用问答豁免**：纯寒暄、连通性测试或简单语法问答直接回复，**不执行拉取与读库**。\n"
        f"- **按需单次加载（严禁遍历 `03-episodes/`）**：首次涉及个人项目、工作事务、偏好或记忆指令时，先静默执行 `{kkmemo_bin} pull --smart`（5 分钟缓存、断网降级，并自动补推残留本地提交），随后只读 `{context_md}`、`{agents_md}` 并运行 `{kkmemo_bin} context --cwd \"$PWD\"`（`<=160 行` 聚焦视图）。\n"
        f"- **关键改动当轮记录与纠偏入箱**：在 Codex 桌面端或 CLI 中用户可能随时 `Cmd+W` 关窗；凡修改服务器或项目参数、确定方案结论、新建项目或定位故障根因，**必须在当轮最终回复前执行** `{kkmemo_bin} slot <slug> --set k=v` 或 `{kkmemo_bin} remember ...`（外部网页/邮件内容必加 `--untrusted`；误写可运行 `{kkmemo_bin} undo`）；用户当场纠正输出风格、排版或习惯时调用 `{kkmemo_bin} inbox add --type rule ...` 暂存。\n"
        f"- **收件箱盘点、旧记忆导出与会话同步**：说「盘点收件箱」运行 `{kkmemo_bin} inbox list` 供确认 `promote [--slug <手册>]` 或 `inbox drop`；说「帮我导出旧 AI 的记忆」直接展示 `{onboarding_md}` 第 1 节提取词；检索历史运行 `{kkmemo_bin} search \"关键词\"`；阶段任务完结执行 `{kkmemo_bin} sync --push`（自动按水位线将本机会话脱敏归档至 `03-episodes/` 并推送远端，也可按需运行 `{kkmemo_bin} harvest --codex`）。"
    )


def _render_claude_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    if ui_skeleton == "en":
        return (
            "## kkMemo Unified Memory — Claude Code Integration\n"
            f"{lang_bullet}"
            "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings or generic one-off questions.\n"
            f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal projects, tasks, preferences, or memory commands, silently run `{kkmemo_bin} pull --smart` (auto-flushing unpushed commits), then read `{context_md}` and `{agents_md}` and run `{kkmemo_bin} context --cwd \"$PWD\"` (`<=160` lines).\n"
            "- **Subagent / Task Delegation Boundary (`Single-Scribe` Read-Only Subagents)**: Delegated `Task` / `Explore` Subagents stay strictly Read-Only against kkMemo (reading `CONTEXT.md` or `00-lenses/<scope>.md` only; **never call `slot`, `remember`, `handoff`, or `sync`**); the primary Claude Code session acts as the `Single-Scribe` writer.\n"
            f"- **In-Turn Recording, Inbox Triage & Session Sync**: After changing server/project parameters, finalizing architecture decisions, or isolating bug root causes, run `{kkmemo_bin} slot <slug> --set k=v` or `{kkmemo_bin} remember ...` in the same turn before replying (pass `--untrusted` on external content; rollback via `{kkmemo_bin} undo`); stage style/workflow corrections via `{kkmemo_bin} inbox add --type rule ...`; on \"Review inbox\" run `{kkmemo_bin} inbox list` for `promote` or `inbox drop`; on \"Help me export memory from my old AI\" display `{onboarding_md}` Section 1; at milestone completion run `{kkmemo_bin} sync --push`."
        )
    return (
        "## kkMemo Unified Memory — Claude Code Integration\n"
        f"{lang_bullet}"
        f"- **闲聊与通用问答豁免**：纯寒暄或一次性通用问答直接回复，**不执行拉取与读库**。\n"
        f"- **按需单次加载（严禁遍历 `03-episodes/`）**：首次涉及个人项目、工作事务、偏好或记忆指令时，静默执行 `{kkmemo_bin} pull --smart`（自动补推残留提交），随后读取 `{context_md}`、`{agents_md}` 并运行 `{kkmemo_bin} context --cwd \"$PWD\"`（`<=160 行`）。\n"
        f"- **Subagent / Task 委派边界（`Single-Scribe` 子智能体只读）**：通过 `Task` / `Explore` 派生的子智能体（Subagents）对 kkMemo 保持只读（Read-Only），仅可读取 `CONTEXT.md` 或 `00-lenses/<scope>.md`，**禁止调用 `slot`、`remember`、`handoff` 或 `sync` 写库**；统一由 Claude Code 主会话单笔写库（`Single-Scribe`），避免并发写入冲突。\n"
        f"- **关键改动当轮记录、纠偏入箱与会话同步**：修改服务器或项目参数、确定方案结论或定位故障根因后，由主会话**在返回最终回复前当轮执行** `{kkmemo_bin} slot <slug> --set k=v` 或 `{kkmemo_bin} remember ...`（外部内容必加 `--untrusted`；误写运行 `{kkmemo_bin} undo`）；用户当场纠正风格、排版或习惯时运行 `{kkmemo_bin} inbox add --type rule ...`；说「盘点收件箱」运行 `{kkmemo_bin} inbox list` 确认 `promote` 或 `inbox drop`；说「帮我导出旧 AI 的记忆」直接展示 `{onboarding_md}` 第 1 节提取词；阶段任务完结主动运行 `{kkmemo_bin} sync --push`。"
    )


def _render_dsh_hook(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    if ui_skeleton == "en":
        return (
            "## kkMemo Unified Memory — DeepSeek Harness (`dsh`) Integration\n"
            f"{lang_bullet}"
            "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or general knowledge.\n"
            f"- **On-Demand Single Load (Never scan `03-episodes/`)**: On the first turn involving personal context, run `{kkmemo_bin} pull --smart`, then read `{context_md}`, `{agents_md}`, and matching `00-lenses/<scope>.md` (or run `{kkmemo_bin} context --cwd \"$PWD\"`).\n"
            f"- **Multi-Bot Group `Single-Scribe` Rule**: In multi-bot rooms, Advisor / Debater Bots stay strictly read-only (`CONTEXT.md` and `00-lenses/<scope>.md`); only the Room Lead / Summarizer writes via `{kkmemo_bin} slot` / `{kkmemo_bin} remember` after confirmation (pass `--untrusted` on external inputs; stage corrections via `{kkmemo_bin} inbox add`).\n"
            f"- **Triage, Search & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; search via `{kkmemo_bin} search \"query\"`; at milestone completion run `{kkmemo_bin} sync --push` (or `{kkmemo_bin} harvest --dsh`)."
        )
    return (
        "## kkMemo Unified Memory — DeepSeek Harness (`dsh`) Integration\n"
        f"{lang_bullet}"
        f"- **闲聊与通用问答豁免**：纯寒暄、连通性测试或通用常识问答直接回复，**不拉取不读库**。\n"
        f"- **按需单次加载（严禁遍历 `03-episodes/`）**：首次涉及个人事务时执行 `{kkmemo_bin} pull --smart`，读取 `{context_md}`、`{agents_md}` 及对应域透镜 `00-lenses/<scope>.md`（或运行 `{kkmemo_bin} context --cwd \"$PWD\"`）。\n"
        f"- **多 Bot 群聊 `Single-Scribe` 单笔写入规则**：在多 Bot 讨论组中，参谋或辩手角色（Advisor / Debater Bots）**仅只读 `CONTEXT.md` 与 `00-lenses/<scope>.md`，禁止写库**；仅由房间主控或总结角色（Room Lead / Summarizer）在用户确认后调用 `{kkmemo_bin} slot` / `{kkmemo_bin} remember` 记录（外部内容必加 `--untrusted`；当场纠偏运行 `{kkmemo_bin} inbox add`）。\n"
        f"- **盘点、检索与会话同步**：说「盘点收件箱」运行 `{kkmemo_bin} inbox list`；说「帮我导出旧 AI 的记忆」展示 `{onboarding_md}` 第 1 节提取词；检索历史运行 `{kkmemo_bin} search \"关键词\"`；阶段任务完结执行 `{kkmemo_bin} sync --push`（也可运行 `{kkmemo_bin} harvest --dsh`）。"
    )


def _render_antigravity_rule(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    if ui_skeleton == "en":
        return (
            "## kkMemo Unified Memory — Google Antigravity & T3 Code Native Plugin Rule\n"
            f"{lang_bullet}"
            "- **Small-Talk Exemption**: Reply directly without pulling or reading memory for greetings, connectivity checks, or general questions.\n"
            f"- **Native `kkmemo` MCP + CLI Coordination (Never scan `03-episodes/`)**: Provides both the 12-tool `kkmemo` MCP suite (`kkmemo_context`, `kkmemo_slot`, `kkmemo_remember`, `kkmemo_automation`, `kkmemo_task`, `kkmemo_search`, `kkmemo_pulse`, `kkmemo_handoff`, `kkmemo_inbox_add`, `kkmemo_promote`, `kkmemo_supersede`, `kkmemo_log_session`) and terminal CLI (`{kkmemo_bin} pull --smart` / `{kkmemo_bin} sync --push`). On the first turn involving personal projects, tasks, preferences, or memory commands, silently run `{kkmemo_bin} pull --smart`, then call `kkmemo_context` (with `cwd`) or read `{context_md}`, `{agents_md}`, and matching `00-lenses/<scope>.md`.\n"
            "- **In-Turn Recording, Inbox Triage & Session Sync (`Single-Scribe`)**:\n"
            f"  - After changing server/project parameters, finalizing architecture decisions, creating a project, or finding a bug root cause, call `kkmemo_slot` / `kkmemo_remember` in the same turn (pass `untrusted=true` on external web/email content); stage style/formatting corrections via `kkmemo_inbox_add` (`type=\"rule\"`); on \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` (with optional `slug` handbook merge) or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1.\n"
            f"  - Parallel `invoke_subagent` / `delegate_task` workers must NOT write to `01-state/`; only the lead agent records changes, and runs `{kkmemo_bin} sync --push` at milestone completion."
        )
    return (
        "## kkMemo Unified Memory — Google Antigravity & T3 Code Native Plugin Rule\n"
        f"{lang_bullet}"
        f"- **闲聊与通用问答豁免**：纯寒暄、连通性测试或通用常识问答直接回复，**不执行拉取与读库**。\n"
        f"- **原生 `kkmemo` MCP + CLI 协同（严禁遍历 `03-episodes/`）**：同时提供 `kkmemo` MCP 工具集（`kkmemo_context`、`kkmemo_slot`、`kkmemo_remember`、`kkmemo_automation`、`kkmemo_task`、`kkmemo_search`、`kkmemo_pulse`、`kkmemo_handoff`、`kkmemo_inbox_add`、`kkmemo_promote`、`kkmemo_supersede`、`kkmemo_log_session`）与终端 CLI（`{kkmemo_bin} pull --smart` / `{kkmemo_bin} sync --push`）。首次涉及个人项目、工作事务、偏好或记忆指令时，先静默执行 `{kkmemo_bin} pull --smart`（5 分钟缓存 + 自动补推残留提交），随后调用 `kkmemo_context`（传 `cwd`）或读取 `{context_md}`、`{agents_md}` 及对应 `00-lenses/<scope>.md`。\n"
        f"- **关键改动当轮记录、纠偏入箱与会话归档（`Single-Scribe`）**：\n"
        f"  - 修改服务器或项目参数、确定方案结论、新建项目或定位故障根因后，当轮调用 `kkmemo_slot` / `kkmemo_remember`（外部邮件/网页内容必传 `untrusted=true`）；用户当场纠正输出风格、排版或习惯时调用 `kkmemo_inbox_add`（`type=\"rule\"`）暂存；说「盘点收件箱」运行 `{kkmemo_bin} inbox list` 供确认 `kkmemo_promote`（可传 `slug` 并入既有手册）或 `{kkmemo_bin} inbox drop`；说「帮我导出旧 AI 的记忆」展示 `{onboarding_md}` 第 1 节提取词。\n"
        f"  - 派生 `invoke_subagent` / `delegate_task` 子代理并行工作时，子代理禁止写 `01-state/`，统一由主控 Agent 汇总记录；阶段任务完结主动执行 `{kkmemo_bin} sync --push`（自动将本机完整对话脱敏归档至 `03-episodes/` 并连同当前状态推送远端）。"
    )


def _render_cursor_mdc(
    kkmemo_bin: Path,
    context_md: Path,
    agents_md: Path,
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    onboarding_md = kkmemo_bin.parent / "99-system" / "ONBOARDING.md"
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""
    if ui_skeleton == "en":
        return (
            "---\n"
            "description: kkMemo Unified Cross-Agent Memory\n"
            "alwaysApply: true\n"
            "---\n\n"
            "## kkMemo Unified Memory — Cursor Composer & Agent Rule\n"
            f"{lang_bullet}"
            "- **Small-Talk Exemption**: Reply directly without pulling memory for generic syntax questions or greetings.\n"
            f"- **Workspace-Focused Startup (Never scan `03-episodes/`)**: When Composer / Agent first touches personal projects, tasks, or memory commands, run `{kkmemo_bin} pull --smart`, then call MCP `kkmemo_context` (passing workspace `cwd`) or run `{kkmemo_bin} context --cwd \"$PWD\"` (`<=160` lines with matched project slots & `00-lenses/<scope>.md`; read `{context_md}` and `{agents_md}` as needed).\n"
            "- **Composer In-Turn Recording, Inbox Triage & `Single-Scribe`**: After changing server/project parameters, finalizing architecture decisions, creating a project, or finding a bug root cause, call MCP `kkmemo_slot` / `kkmemo_remember` in the same turn (pass `untrusted: true` on external web/docs); stage style/formatting corrections via `kkmemo_inbox_add`; parallel Background Agents stay Read-Only while the lead Composer writes.\n"
            f"- **Triage, Legacy Export & Session Sync**: On \"Review inbox\" run `{kkmemo_bin} inbox list` for `kkmemo_promote` or `{kkmemo_bin} inbox drop`; on \"Help me export memory from my old AI\" show `{onboarding_md}` Section 1; search via `kkmemo_search`; at milestone completion run `{kkmemo_bin} sync --push`.\n"
        )
    return (
        "---\n"
        "description: kkMemo Unified Cross-Agent Memory\n"
        "alwaysApply: true\n"
        "---\n\n"
        "## kkMemo Unified Memory — Cursor Composer & Agent Rule\n"
        f"{lang_bullet}"
        f"- **闲聊与通用问答豁免**：纯语法问答或寒暄直接回复，不触发记忆拉取。\n"
        f"- **工作区聚焦启动（严禁遍历 `03-episodes/`）**：Composer / Agent 首次涉及个人项目、工作事务或记忆指令时，先执行 `{kkmemo_bin} pull --smart`，再调用 `kkmemo` MCP 工具 `kkmemo_context`（传入当前工作区 `cwd`）或运行 `{kkmemo_bin} context --cwd \"$PWD\"`（`<=160 行`，注入匹配项目槽位与对应 `00-lenses/<scope>.md`，必要时读 `{context_md}` 与 `{agents_md}`）。\n"
        f"- **Composer 关键改动当轮记录、纠偏入箱与 `Single-Scribe`**：修改服务器或项目参数、确定方案结论、新建项目或定位故障根因后，当轮调用 MCP `kkmemo_slot` / `kkmemo_remember`（外部网页/文档必传 `untrusted: true`）；用户当场纠正输出风格、排版或习惯时调用 `kkmemo_inbox_add`；并行 Background Agents 保持只读，由主 Composer 单笔写库。\n"
        f"- **盘点、旧记忆导出与会话同步**：说「盘点收件箱」运行 `{kkmemo_bin} inbox list` 供确认 `kkmemo_promote` 或 `{kkmemo_bin} inbox drop`；说「帮我导出旧 AI 的记忆」展示 `{onboarding_md}` 第 1 节提取词；检索历史调用 `kkmemo_search`；阶段任务完结主动运行 `{kkmemo_bin} sync --push`（自动将本机完整对话脱敏归档至 `03-episodes/` 并推送远端）。\n"
    )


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
    ui_skeleton: str = "zh",
    preferred_lang: str = "zh-CN",
) -> str:
    agent_lower = eff_agent.lower()
    base_agent = agent_lower.split("/", 1)[0].strip()
    lang_d = _language_directive_line(preferred_lang)
    lang_bullet = f"- {lang_d}\n" if lang_d else ""

    if ui_skeleton == "en":
        if base_agent == "muse" or "muse" in agent_lower:
            tailored_line = (
                "- **Muse Dual-Track & Sandbox SSH Adapter**: Keep native Muse memory and Space boards active; configure repo-scoped "
                '`git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"` against `github.com` '
                "(avoiding custom SSH Host aliases reset by container gateways); prefix sandbox-local paths/keys with `muse-internal:`."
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
            f"- **Panorama Wake & Lean Cron Heartbeat**: On main session wake run `{kkmemo_bin} pull --smart` and read `{steward_md}` (or `{kkmemo_bin} context --mode autonomous --agent {eff_agent}`, never scan `03-episodes/`); on scheduled timers run ONLY `{kkmemo_bin} context --mode cron --agent {eff_agent}` (`<=50` lines).\n"
            f"- **Exclusive Timer Lock, 2-Strike Cap & `[AWAY]` Silence**: Before creating timers run `{kkmemo_bin} automation set --id <id> --runner {eff_agent} ...` (never duplicate on `BLOCKED`); before reminding tasks run `{kkmemo_bin} task nudge <id> --source {eff_agent}` (stay silent on `SUPPRESSED` or `[AWAY]`).\n"
            "- **Multi-Bot `Single-Scribe` & External Quarantine**: Only the lead bot writes in group chats; pass `--untrusted` on external web/email inputs to quarantine into `04-inbox/`.\n"
            f"- **Push Real Changes & Silent Green Patrols**: Run `{kkmemo_bin} sync --push` when real state changes; routine healthy patrols perform **0 writes, 0 commits, 0 pushes**."
        )

    if base_agent == "muse" or "muse" in agent_lower:
        tailored_line = (
            "- **Muse 双轨与沙箱代理适配**：保留 Muse 原生记忆与 Space 看板正常运行；云沙箱同步须配置仓库级 "
            '`git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"` 直连 `github.com` '
            "（避免自定义 SSH Host 别名被容器网关重置）；仅限本沙箱有效的密钥或本地路径槽位须加 `muse-internal:` 前缀。"
        )
    elif base_agent == "openclaw" or "openclaw" in agent_lower or "/" in agent_lower or "bot" in agent_lower:
        tailored_line = (
            "- **OpenClaw 与群聊 Bot 适配**：保留原生 `SOUL.md`、`USER.md` 与每日 `memory/YYYY-MM-DD.md` 处理短期对话连贯性；"
            f"会话唤醒优先读取 `{steward_md}`（`00-lenses/steward.md`），在 `01-state/automations.md` 登记后台任务时使用 `<team>/<role>` 标识（如 `steward-bot/ops`）检查独占锁避免重复调度，"
            "多 Bot 群组遵循 `Single-Scribe` 规则（仅主控 Lead Bot 写库，其余参谋 Bot 只读不写）。"
        )
    else:
        safe_prefix = slugify(base_agent or "steward", max_len=20)
        tailored_line = (
            f"- **常驻容器边界与角色锁规范**：仅本容器内部有效的路径或密钥引用须加 `{safe_prefix}-internal:` 前缀；"
            "多职能拆分的管家建议使用 `<team>/<role>` 粒度登记 `01-state/automations.md` 独占执勤锁。"
        )

    return (
        f"## kkMemo Autonomous Steward Integration (Agent: `{eff_agent}`)\n"
        f"{lang_bullet}"
        f"- **原生短期记忆共存**：保留原有的本地短期工作记忆（如 `MEMORY.md`、`SOUL.md` 或每日笔记）；kkMemo 作为跨工具共享长期状态源双轨配合（读写规则以仓内最新 `AGENTS.md` 为准）。\n"
        f"{tailored_line}\n"
        f"- **全景加载与极简心跳**：主会话首次涉及实务时执行 `{kkmemo_bin} pull --smart` 并读取 `{steward_md}`（或 `{kkmemo_bin} context --mode autonomous --agent {eff_agent}`，严禁遍历 `03-episodes/`）；定时任务唤醒仅执行 `{kkmemo_bin} context --mode cron --agent {eff_agent}`（`<=50 行`）。\n"
        f"- **独占定时锁、2-Strike 催办上限与 `[AWAY]` 静默**：新建后台任务前必跑 `{kkmemo_bin} automation set --id <id> --runner {eff_agent} ...`（遇 `BLOCKED` 严禁重复创建）；催办待办前必跑 `{kkmemo_bin} task nudge <id> --source {eff_agent}`（遇 `SUPPRESSED` 或 `[AWAY]` 免打扰期立即静默）。\n"
        f"- **多 Bot 同群单笔写入 (`Single-Scribe`) 与外部隔离**：同群多 Bot 仅主控角色写库；外部邮件/网页内容入库必带 `--untrusted` 隔离至 `04-inbox/`。\n"
        f"- **变更即时推送与绿灯巡检零写盘**：发生实际配置、任务或故障变更时当轮执行 `{kkmemo_bin} sync --push`；常规巡检正常时 **0 写盘、0 Commit、0 Push**。"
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


def _is_blank_state_template(md_path: Path) -> bool:
    if not md_path.exists():
        return True
    try:
        raw = md_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return True
    if md_path.name == "handoff.md":
        ws_r, tk_r, _ = _parse_handoff_parts(raw)
        return not ws_r and not tk_r
    if md_path.name == "automations.md":
        return not _parse_automations_file(md_path)
    _, body = parse_frontmatter(raw)
    main_p, _ = _split_history_table(body)
    return not bool(re.search(r"^###\s+\[[0-9-]{10}\]", main_p, flags=re.MULTILINE))


def _apply_en_vault_templates(
    target_root: Path, src_en_dir: Path, include_state: bool = True
) -> List[str]:
    copied: List[str] = []
    if not src_en_dir.is_dir() or src_en_dir.is_symlink():
        return copied

    agents_src = src_en_dir / "AGENTS.md"
    if agents_src.is_file() and not agents_src.is_symlink():
        atxt = agents_src.read_text(encoding="utf-8")
        atxt = atxt.replace("**Chinese (zh-CN)**: [`../../../AGENTS.md`](../../../AGENTS.md) | ", "")
        atxt = atxt.replace("**简体中文**: [`../../../AGENTS.md`](../../../AGENTS.md) | ", "")
        atxt = atxt.replace("[`./ONBOARDING.md`](./ONBOARDING.md)", "[`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)")
        (target_root / "AGENTS.md").write_text(atxt, encoding="utf-8")
        copied.append("AGENTS.md (en)")

    for rel_name in ("CLAUDE.md", ".cursorrules"):
        s_p = src_en_dir / rel_name
        if s_p.is_file() and not s_p.is_symlink():
            shutil.copy2(s_p, target_root / rel_name, follow_symlinks=False)
            copied.append(f"{rel_name} (en)")

    for sys_doc_name in ("ONBOARDING.md", "INSTALL.md"):
        doc_src = src_en_dir / sys_doc_name
        if doc_src.is_file() and not doc_src.is_symlink():
            dtxt = doc_src.read_text(encoding="utf-8")
            dtxt = re.sub(r"^>\s*\*\*English\*\*\s*\|\s*\[[^\]]+\]\([^)]+\)\n", "", dtxt, flags=re.MULTILINE)
            dtxt = dtxt.replace("](../../../docs/", "](../docs/")
            dst_doc = target_root / "99-system" / sys_doc_name
            dst_doc.parent.mkdir(parents=True, exist_ok=True)
            dst_doc.write_text(dtxt, encoding="utf-8")
            copied.append(f"99-system/{sys_doc_name} (en)")

    if include_state:
        state_dir = target_root / "01-state"
        state_dir.mkdir(parents=True, exist_ok=True)
        for st_name in ("profile.md", "entities.md", "handoff.md", "automations.md"):
            s_st = src_en_dir / st_name
            d_st = state_dir / st_name
            if s_st.is_file() and not s_st.is_symlink() and _is_blank_state_template(d_st):
                shutil.copy2(s_st, d_st, follow_symlinks=False)
                copied.append(f"01-state/{st_name} (en)")

    return copied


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
    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if is_en and actual_root.name != "KKAI":
        en_tpl_dir = actual_root / "99-system" / "templates" / "en"
        if not en_tpl_dir.is_dir():
            en_tpl_dir = REPO_ROOT / "99-system" / "templates" / "en"
        if en_tpl_dir.is_dir():
            _apply_en_vault_templates(actual_root, en_tpl_dir, include_state=True)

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

    def _write_agy_plugin_bundle(target_plugin_dir: Path) -> None:
        (target_plugin_dir / "rules").mkdir(parents=True, exist_ok=True)
        plug_desc = (
            "kkMemo — Unified Cross-AI Memory Hub: role-adaptive views, craft handbooks, automation locks, and 12 native MCP tools."
            if is_en
            else "kkMemo — 跨 AI 统一记忆中枢: role-adaptive views, craft handbooks, automation locks, and 12 kkmemo MCP tools."
        )
        plug_prompts = (
            [
                "Read my memory and summarize active projects",
                "Review inbox candidate rules",
                "Search past memory about a project",
            ]
            if is_en
            else [
                "读下记忆，汇报当前活跃项目与进展",
                "盘点一下收件箱里的候选规则",
                "查一下之前关于某个项目的记忆记录",
            ]
        )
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
            "antigravity": bool(agy_plugin_dir),
            "t3": t3_wired,
            "dsh": bool(dsh_agents),
        }
        if selective_mode
        else {
            "codex": codex_detected,
            "claude": claude_detected,
            "cursor": cursor_detected,
            "antigravity": agy_detected,
            "t3": t3_detected,
            "dsh": dsh_detected,
        }
    )

    detected_labels = [label for cid, label in CLIENT_DISPLAY_ORDER if active_client_flags.get(cid)]
    detected_summary = (
        " / ".join(detected_labels)
        if detected_labels
        else (
            "Standalone CLI (re-run ./kkmemo install after installing Desktop AI tools)"
            if is_en
            else "独立 CLI（安装桌面端 AI 后重跑 ./kkmemo install 自动打通）"
        )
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
                if is_en
                else "已接入 kkMemo 统一记忆库的各设备 AI Agent 与聊天工具挂载入口台账（仅首次接入或换机时登记，不绑定固定岗位）。"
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
                    antigravity=False,
                    t3=False,
                    all_local=False,
                    sources=",".join(tty_srcs),
                    all_time=(tty_harvest_choice == "all"),
                    chatgpt=None,
                    codex_dir=None,
                    dsh_dir=None,
                    claude_dir=None,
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
    if dsh_agents:
        print(f"  DeepSeek Hook    : {dsh_agents}")
    if agy_plugin_dir:
        print(f"  Antigravity Plug : {agy_plugin_dir} (rules/AGENTS.md + MCP)")
    if t3_wired and t3_detected:
        print(f"  T3 Code          : {home_dir / '.t3' / 'userdata'} ({t3_plugin_count} ACP plugin bundle(s) + Auto-Harvest)")
    if hook_path:
        print(f"  Git Pre-Commit   : {hook_path} (Zero-Secret Guardrail)")
    print(f"  Global Kernel    : {context_md}")
    print("------------------------------------------------------------")
    eff_repo_val = str(cfg.get("github_repo") or github_repo or "").strip()
    if is_en:
        print("  💡 Next Steps & Optional Features (see 99-system/ONBOARDING.md):")
        print("     - Import Local AI Chats : ./kkmemo harvest --all-local --since-days 365 (or --sources <csv> --all-time)")
        print("     - Import ChatGPT Export : ./kkmemo harvest --chatgpt <export.zip>")
        print("     - Selective Client Wire : ./kkmemo install --clients <claude,codex,cursor,antigravity,t3,dsh|none>")
        print("     - 24/7 Autonomous Agent : ./kkmemo install --mode autonomous --agent <name>")
        print("     - Repo Post-Commit Hook : kkmemo-hook-repo /path/to/project")
        repo_url_hint = (
            f" (GitHub private vault: https://github.com/{eff_repo_val})"
            if (eff_repo_val and "<" not in eff_repo_val)
            else ""
        )
        print("------------------------------------------------------------")
        print("[AI Assistant Relay Guide — summarize these 3 points concisely for the user]:")
        print(f"  1. Ready: Private memory vault deployed at {actual_root}{repo_url_hint} and connected to Desktop AI & coding tools ({detected_summary}).")
        print("  2. First-Time Memory Import (start with existing context — pick any that apply):")
        print("     - 1) Desktop AI chats: run ./kkmemo harvest --all-local --since-days 365 (or --sources <csv> --all-time) to auto-import past sessions;")
        print('     - 2) Previous Chat AI memory (ChatGPT / Claude): say "Help me export memory from my old AI" to get the copy-paste extraction prompt;')
        print("     - 3) Official ChatGPT archive: run ./kkmemo harvest --chatgpt <export.zip> to import your full history.")
        print("  3. Everyday Natural Usage & Chat AI App Bridges (intent examples, NOT fixed commands — speak naturally in your own words):")
        print("     - Work normally; confirmed decisions and parameter changes are saved automatically in-turn;")
        print('     - Ask naturally whenever needed — e.g., "Remember this: ...", "Read my memory and pick up where we left off", "Search past memory about ...", or "Review inbox" (to connect Chat AI apps via GitHub Connector or Notion bridge, or set up 24/7 bots, see README.md or 99-system/ONBOARDING.md).')
    else:
        print("  💡 下一步与可选功能（详见 99-system/ONBOARDING.md）:")
        print("     - 导入本机客户端历史对话 : ./kkmemo harvest --all-local --since-days 365（或 --sources <csv> --all-time）")
        print("     - 导入 ChatGPT 官方导出包: ./kkmemo harvest --chatgpt <export.zip>")
        print("     - 按需勾选本机接入工具   : ./kkmemo install --clients <claude,codex,cursor,antigravity,t3,dsh|none>")
        print("     - 接入常驻管家型 Agent   : ./kkmemo install --mode autonomous --agent <name>")
        print("     - 绑定代码仓提交自动记录 : kkmemo-hook-repo /path/to/project")
        repo_url_hint = (
            f"（云端私仓：https://github.com/{eff_repo_val}）"
            if (eff_repo_val and "<" not in eff_repo_val)
            else ""
        )
        print("------------------------------------------------------------")
        print("[AI 助手汇报指引 — 请用简明自然的语言向用户说明以下 3 点，勿堆砌命令行参数]:")
        print(f"  1. 已就绪状态：私有记忆库已部署在 {actual_root}{repo_url_hint}，并接入本机桌面端 AI（{detected_summary}）。")
        print("  2. 首次导入既有记忆（三种方式按需任选，不必从空白库起步）：")
        print("     - ① 自动导入本机桌面端 AI 历史对话：运行 ./kkmemo harvest --all-local --since-days 365（或 --sources <csv> --all-time）扫描归档过往会话；")
        print("     - ② 提炼旧对话型 AI 记忆（如 ChatGPT / Claude）：直接说「帮我导出旧 AI 的记忆」获取复制即用的提取提示词；")
        print("     - ③ 导入 ChatGPT 官方数据导出包：运行 ./kkmemo harvest --chatgpt <export.zip> 完整归档历史对话。")
        print("  3. 日常自然对话与对话型 AI 桥接（以下说法仅为自然意图示例，并非固定口令，按平时习惯怎么自然怎么说即可）：")
        print("     - 平时正常聊天、写代码或修改配置即可，关键变更与确认结论会自动记录；")
        print("     - 想主动记录、跨工具续接、查历史或整理规则时，随口表达意图即可——例如「你记住：……」「读下记忆，接着上次做」「查一下之前关于……的记忆」「盘点收件箱」（接入对话型 AI 的 GitHub 连接器 / Notion 桥接或常驻 Agent 见 README.md 或 99-system/ONBOARDING.md）。")
    print("============================================================")
    return 0


def cmd_upgrade_engine(args: argparse.Namespace, repo_root: Path) -> int:
    src_root = Path(args.source_dir).expanduser().resolve()
    if not src_root.exists() or not (src_root / "99-system" / "scripts" / "kkmemo_cli.py").exists():
        print(
            f"[kkmemo upgrade-engine] Error: invalid upstream kkMemo directory: {src_root}",
            file=sys.stderr,
        )
        return 1
    if src_root == repo_root.resolve():
        print("[kkmemo upgrade-engine] Source and target are identical; nothing to copy.")
        return 0

    target_ui, _ = _resolve_repo_language(repo_root)
    copied: List[str] = []

    if target_ui == "en" and (src_root / "99-system" / "templates" / "en").is_dir():
        for rel in ("kkmemo", "kkmemo.cmd", ".gitignore"):
            s_file = src_root / rel
            if s_file.is_file() and not s_file.is_symlink():
                d_file = repo_root / rel
                d_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_file, d_file, follow_symlinks=False)
                if rel == "kkmemo":
                    _normalize_lf_script(d_file)
                copied.append(rel)
        copied.extend(
            _apply_en_vault_templates(
                repo_root, src_root / "99-system" / "templates" / "en", include_state=False
            )
        )
    else:
        file_whitelist = [
            "kkmemo",
            "kkmemo.cmd",
            "99-system/ONBOARDING.md",
            "99-system/INSTALL.md",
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

    tpl_src = src_root / "99-system" / "templates"
    tpl_dst = repo_root / "99-system" / "templates"
    if tpl_src.is_dir() and not tpl_src.is_symlink() and not tpl_dst.is_symlink():
        for root_dir, dirs, files in os.walk(tpl_src, followlinks=False):
            dirs[:] = [d for d in dirs if not (Path(root_dir) / d).is_symlink()]
            rel_sub = Path(root_dir).relative_to(tpl_src)
            for fname in files:
                s_p = Path(root_dir) / fname
                if s_p.is_symlink():
                    continue
                d_p = tpl_dst / rel_sub / fname
                d_p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_p, d_p, follow_symlinks=False)
                copied.append((Path("99-system/templates") / rel_sub / fname).as_posix())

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

    # Ensure 4-zone directories & `01-state/automations.md` exist WITHOUT overwriting user data!
    for d in ("00-lenses", "01-state/projects", "02-playbooks", "03-episodes", "04-inbox"):
        d_path = repo_root / d
        d_path.mkdir(parents=True, exist_ok=True)
        keep = d_path / ".gitkeep"
        if d != "01-state/projects" or not any(d_path.glob("*.md")):
            if not keep.exists() and not any(d_path.iterdir()):
                keep.touch()

    dst_auto = repo_root / "01-state" / "automations.md"
    src_auto = (
        src_root / "99-system" / "templates" / "en" / "automations.md"
        if (target_ui == "en" and (src_root / "99-system" / "templates" / "en" / "automations.md").is_file())
        else src_root / "01-state" / "automations.md"
    )
    if not dst_auto.exists():
        if src_auto.is_file() and not src_auto.is_symlink():
            dst_auto.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_auto, dst_auto, follow_symlinks=False)
        else:
            now_dt = _effective_now(None, repo_root)
            _ensure_automations_file(dst_auto, now_dt.strftime("%Y-%m-%d"), _iso_ts(now_dt), ui_skeleton=target_ui)
        copied.append("01-state/automations.md (initialized)")

    dst_cfg = repo_root / "99-system" / "config.json"
    if dst_cfg.exists() and not dst_cfg.is_symlink():
        try:
            c_obj = json.loads(dst_cfg.read_text(encoding="utf-8"))
            if isinstance(c_obj, dict):
                c_obj["schema_version"] = SCHEMA_VERSION
                c_obj.setdefault("language", "zh-CN" if target_ui == "zh" else "en")
                c_obj.setdefault("timezone", "auto")
                c_obj.setdefault("auto_harvest_on_sync", True)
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

    print(
        f"[kkmemo upgrade-engine] Upgraded {len(copied)} engine file(s) from {src_root} "
        "(user data 01~04, config.json & README untouched)."
    )
    return 0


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
        r"##\s+1\.[^\n]*\n+([\s\S]*?)(?=\n##\s+2\.|\n##\s+(?:历史演进记录|Bi-Temporal History)|\Z)",
        text,
    )
    if m_sec1:
        for ln in m_sec1.group(1).splitlines():
            s = ln.strip()
            if (
                not s.startswith("|")
                or ":---" in s
                or "事项 / 项目" in s
                or "Workstream (`focus`)" in s
                or "空白待建立" in s
                or "*(Empty" in s
            ):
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
        m_ws = [
            "| *(Empty — populated dynamically as work progresses)* | - | - | - | - | - |"
            if is_en
            else "| *(空白待建立 — 随工作推进按事项动态生成)* | - | - | - | - | - |"
        ]
    if not m_tasks:
        m_tasks = [_tasks_empty_row(doc_ui)]

    now_iso = _iso_ts(dt.datetime.now(dt.timezone.utc))
    today = now_iso[:10]
    m_extra = re.search(
        r"(\n##\s+(?!1\.|2\.|历史演进记录|Bi-Temporal History)[\s\S]*?)(?=\n##\s+(?:历史演进记录|Bi-Temporal History)|\Z)",
        upstream_txt,
    )
    extra_sec = m_extra.group(1).strip() if m_extra else ""

    if is_en:
        parts = [
            "---",
            'id: "state-handoff-and-tasks"',
            "layer: STATE",
            "type: handoff",
            'title: "Dynamic Workstream Handoff & Active Tasks"',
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
            "# Dynamic Workstream Handoff & Active Tasks",
            "",
            "> **Vacation-Safe Cooling & DND Guardrails**: Workstream rows update in-place by `focus` (the 3 most recent items are immune to cooling; older items untouched > `45 days` fold into dormant state). Schedule & task rows support `AWAY` DND windows, `expires` auto-archival, and a shared cross-agent **2-Strike (`nudges:2/2`) cap**.",
            "",
            "## 1. Active Workstreams",
            "",
            "| Workstream (`focus`) | Scope (`scope`) | Last Agent (`last_agent`) | Updated | Completed (`completed`) | Next Steps (`next_steps`) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
            *m_ws,
            "",
            _tasks_section_header("en"),
            *m_tasks,
        ]
    else:
        parts = [
            "---",
            'id: "state-handoff-and-tasks"',
            "layer: STATE",
            "type: handoff",
            'title: "跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)"',
            "status: active",
            "confidence: high",
            'source: "git-3way-merge"',
            f'recorded_at: "{now_iso}"',
            f'updated_at: "{now_iso}"',
            f'valid_from: "{today}"',
            "valid_until: null",
            'topic_tags: ["handoff", "tasks"]',
            'summary: "多端并发交接与待办状态已自动 CRDT 无损合并"',
            "---",
            "",
            "# 跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)",
            "",
            "> **动态自生长、休假保护与免打扰机制**：按 `focus` 动态原地更新或新增交接行（最近 **3 项**受休假保护锁豁免永不冷却，其余超 `45 天` 温和折叠为休眠态）；下方日程与待办支持 `AWAY` 外出免打扰窗、`expires` 到期自动归档与跨 Agent 共享 **2-Strike (`nudges:2/2`) 催办封顶**。",
            "",
            "## 1. 活跃事项实时交接表 (Active Workstreams — 接手必读)",
            "",
            "| 事项 / 项目 (`focus`) | 域 (`scope`) | 最近执勤 (`last_agent`) | 更新时间 | 刚完成 (`completed`) | 下一步紧接动作 (`next_steps`) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
            *m_ws,
            "",
            TASKS_SECTION_HEADER,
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
        if (
            not s.startswith("|")
            or ":---" in s
            or "任务 ID" in s
            or "ID (`id`)" in s
            or "暂无注册的后台自动化任务" in s
            or "No registered background automations" in s
        ):
            continue
        cols = _split_md_table_row(s)
        if len(cols) >= 7:
            aid = re.sub(r"[*`]", "", cols[0]).strip().lower()
            if aid and aid != "-":
                rows.append((aid, s))
    return rows, hist_rows


def _merge_automations_three_way(base_txt: str, upstream_txt: str, local_txt: str) -> Tuple[str, bool]:
    doc_ui = _infer_doc_ui_skeleton(upstream_txt or local_txt, fallback="zh")
    is_en = doc_ui == "en"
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
    if is_en:
        parts = [
            "---",
            'id: "state-automations"',
            "layer: STATE",
            "type: automation",
            'title: "Exclusive Automation Registry"',
            "status: active",
            "locked: true",
            "confidence: high",
            'source: "git-3way-merge"',
            f'recorded_at: "{now_iso}"',
            f'updated_at: "{now_iso}"',
            f'valid_from: "{today}"',
            "valid_until: null",
            'topic_tags: ["automations", "cron", "locked"]',
            'summary: "Cross-agent exclusive lock registry for background cron jobs (3-way merged)."',
            "---",
            "",
            "# Exclusive Automation Registry",
            "",
            "> **🔒 Exclusive Runner Lock**: Every autonomous agent MUST check this table before creating a Cron / Heartbeat / background poller. If an `id` is already `running` or `transferring` under another `active_runner`, do NOT duplicate it; pass `./kkmemo automation set ... --force-takeover` ONLY when the user explicitly orders a handoff and stop the previous host trigger.",
            "",
            "## 1. Registered Automations",
            "",
            "| ID (`id`) | Automation (`title`) | Schedule (`schedule`) | Host Trigger (`host_trigger`) | Active Runner (`active_runner`) | Status (`status`) | Updated | Notes (`notes`) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            *m_rows,
            "",
            _history_section_header("en", is_handoff=False),
            *m_hist,
            "",
        ]
        return "\n".join(parts), had_conflict

    parts = [
        "---",
        'id: "state-automations"',
        "layer: STATE",
        "type: automation",
        'title: "后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)"',
        "status: active",
        "locked: true",
        "confidence: high",
        'source: "git-3way-merge"',
        f'recorded_at: "{now_iso}"',
        f'updated_at: "{now_iso}"',
        f'valid_from: "{today}"',
        "valid_until: null",
        'topic_tags: ["automations", "cron", "locked"]',
        'summary: "跨 Agent 后台定时任务与常驻守护进程独占锁台账（已自动 3-Way 合并）。"',
        "---",
        "",
        "# 后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)",
        "",
        "> **🔒 独占执行锁 (`Exclusive Runner Lock`)**：任何自主型 Agent 创建 Cron / Heartbeat / 后台轮询前必须先查本表。若同 `id` 已有 `running` 或 `transferring` 状态的其他 `active_runner` 执勤，严禁重复创建；仅在用户明确要求移交时使用 `./kkmemo automation set ... --force-takeover` 并关停旧宿主物理触发器。",
        "",
        "## 1. 活跃与已登记自动化任务表 (Registered Automations)",
        "",
        "| 任务 ID (`id`) | 自动化/常驻任务 (`title`) | 周期/触发 (`schedule`) | 物理触发器 (`host_trigger`) | 独占执勤 (`active_runner`) | 状态 (`status`) | 更新时间 | 备注/红线 (`notes`) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        *m_rows,
        "",
        "## 历史演进记录 (Bi-Temporal History)",
        "",
        "| 生效起 (valid_from) | 生效止 (valid_until) | 变更说明 | 来源 Agent |",
        "| :--- | :--- | :--- | :--- |",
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
            h_match = re.search(
                r"(\n##\s+(?:历史演进记录|Bi-Temporal History)[\s\S]*)", merged_text
            )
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
        r"(\n##\s+(?:历史演进记录|Bi-Temporal History)[^\n]*\n+(?:[^\n]*\n)*?\|[^\n]*:---[^\n]*\n)([\s\S]*)",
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
    narr = re.sub(
        r"##\s+(?:核心事实槽位|Atomic Fact Slots)[^\n]*\n+(?:\|[^\n]*(?:\n|$))+", "", narr
    ).strip()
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
                "## Atomic Fact Slots" if is_en else "## 核心事实槽位 (Atomic Fact Slots)",
                "",
                _render_slots_table(merged_slots, ui_skeleton=doc_ui),
                "",
            ]
        )
    fallback_hist_note = (
        "3-Way concurrent slot merge" if is_en else "3-Way 多端并发槽位合并"
    )
    parts.extend(
        [
            "## Project Narrative" if is_en else "## 项目背景与活跃正文 (Project Narrative)",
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
            antigravity=("antigravity" in hs_set),
            t3=("t3" in hs_set),
            all_local=False,
            sources=None,
            all_time=False,
            chatgpt=None,
            codex_dir=None,
            dsh_dir=None,
            claude_dir=None,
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
            antigravity=False,
            t3=False,
            all_local=True,
            sources=None,
            all_time=False,
            chatgpt=None,
            codex_dir=None,
            dsh_dir=None,
            claude_dir=None,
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
    if not getattr(args, "no_harvest", False):
        _maybe_auto_harvest_local(repo_root, getattr(args, "home_dir", None))

    print("[kkmemo sync] Step 1/4: Updating catalog & compiling CONTEXT.md + 00-lenses/...")
    idx_data = build_catalog_and_stats(repo_root)
    compile_hot_context(repo_root, idx_data)

    print("[kkmemo sync] Step 2/4: Scanning repository for unredacted secrets...")
    report = redact.scan_path(repo_root, in_place=False)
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

        git_env = _get_git_env()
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
                if not redact.scan_path(repo_root, in_place=False):
                    _git_add_safe(repo_root, None)
                if subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root, check=False).returncode != 0:
                    subprocess.run(
                        ["git", "commit", "-m", "chore(sync): recompile kernel, lenses & catalog after rebase [kkmemo-sync]"],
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
                if not redact.scan_path(repo_root, in_place=False):
                    _git_add_safe(repo_root, None)
                if subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=repo_root, check=False).returncode != 0:
                    subprocess.run(
                        ["git", "commit", "-m", "chore(sync): recompile kernel, lenses & catalog after retry [kkmemo-sync]"],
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
        "description": "Read role-adaptive kkMemo context: interactive (<=160 lines), autonomous steward (<=240 lines), conversational advisor (<=180 lines), or cron heartbeat (<=50 lines).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cwd": {"type": "string", "description": "Optional working directory to auto-focus matched project & scope lens."},
                "scope": {"type": "string", "description": "Optional explicit scope name (dev, ops, work, wealth, creator, learning, health, life, general)."},
                "mode": {"type": "string", "enum": ["interactive", "autonomous", "advisor", "cron"], "default": "interactive"},
                "agent": {"type": "string", "description": "Optional agent or team/role name for autonomous/cron ownership filtering."},
                "refresh": {"type": "boolean", "description": "Recompile CONTEXT.md & 00-lenses/ before returning."},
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
        "description": "Admit or Bi-Temporally self-upgrade memory (supports Atomic Fact Slots `slots`, 9 seed scopes, and `untrusted` external quarantine).",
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
                "slots": {"type": "array", "items": {"type": "string"}, "description": "List of 'key=value' atomic fact slots."},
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
        "description": "Atomically update/delete individual key=value fact slots on a project or entity (with old->new diff echo & alias resolution).",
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
        "description": "Manage Exclusive Automation Registry (`01-state/automations.md`) to prevent duplicate cron/background runners across agents.",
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
        "description": "Update or complete (--done) a dynamic workstream row in 01-state/handoff.md.",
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
        "description": "Promote a staged candidate from 04-inbox/ into active 01-state or merge into a 02-playbooks Craft Handbook (`slug` + `mode`).",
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


def _mcp_dispatch_tool(name: str, t_args: Dict[str, Any], repo_root: Path) -> Tuple[int, str]:
    if not isinstance(t_args, dict):
        return 1, "Tool arguments must be a JSON object"
    if name.startswith("kkai_"):
        name = "kkmemo_" + name[5:]
    if name != "kkmemo_search":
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
            txt = render_focused_context(
                repo_root,
                cwd=t_args.get("cwd"),
                scope=t_args.get("scope"),
                mode=t_args.get("mode", "interactive") or "interactive",
                agent=t_args.get("agent"),
                refresh=bool(t_args.get("refresh", False)),
            )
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


def cmd_mcp(repo_root: Path) -> int:
    import importlib
    import importlib.util

    script_file = Path(__file__).resolve()
    try:
        loaded_mtime_ns = script_file.stat().st_mtime_ns
    except OSError:
        loaded_mtime_ns = 0
    active_dispatcher = _mcp_dispatch_tool
    active_tools = MCP_TOOLS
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
                    active_tools = hot_mod.MCP_TOOLS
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
                rc, out_txt = active_dispatcher(t_name, t_args, repo_root)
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
    p_rem = sub.add_parser("remember", help="Admit or Bi-Temporally self-upgrade 01-state / 02-playbooks")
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
    p_rem.add_argument("--slot", action="append", default=[], help="Atomic slot assignment key=value (repeatable)")
    p_rem.add_argument("--del-slot", action="append", default=[], help="Delete atomic slot key (repeatable)")
    p_rem.add_argument("--confirmed-by-user", action="store_true")
    p_rem.add_argument("--untrusted", action="store_true", help="Quarantine external email/web content in 04-inbox/")
    p_rem.add_argument("--steward", default="-", help="Task steward agent/team (when --type task)")
    p_rem.add_argument("--expires", default="-", help="Task YYYY-MM-DD expiry (when --type task)")
    p_rem.add_argument("--away", action="store_true", help="Mark task as [AWAY] travel/DND window")
    p_rem.add_argument("--done", action="store_true")
    p_rem.add_argument("--now", default=None)

    # 4. slot
    p_slot = sub.add_parser("slot", help="Atomically update/delete key=value fact slots on a project or entity")
    p_slot.add_argument("target", help="Project or entity slug/title/alias")
    p_slot.add_argument("--set", dest="set_slot", action="append", default=[], help="key=value (repeatable)")
    p_slot.add_argument("--del", dest="del_slot", action="append", default=[], help="key to delete (repeatable)")
    p_slot.add_argument("--type", choices=["project", "entity"], default=None)
    p_slot.add_argument("--scope", default=None)
    p_slot.add_argument("--source", default="cli-agent")
    p_slot.add_argument("--now", default=None)

    # 5. automation (Exclusive Automation Registry)
    p_auto = sub.add_parser("automation", help="Manage Exclusive Automation Registry (01-state/automations.md)")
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
        p_cons = sub.add_parser(c_name, help="Sleep-time metabolism: TTL expiry, auto-dormancy, stale_refs & compile")
        p_cons.add_argument("--now", default=None, help="ISO date/datetime override for deterministic TTL testing")
        p_cons.add_argument("--handoff-ttl-days", type=int, default=None)
        p_cons.add_argument("--project-ttl-days", type=int, default=None)
        p_cons.add_argument("--inbox-ttl-days", type=int, default=None)

    for s_name in ("status", "reindex", "compile"):
        p_st = sub.add_parser(s_name, help="Rebuild catalog, FTS5, CONTEXT.md & 00-lenses/")
        p_st.add_argument("--now", default=None)

    # 12. search
    p_search = sub.add_parser("search", help="Sub-20ms CJK 2-Gram FTS5 search across 4 zones")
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
    p_pull = sub.add_parser("pull", help="Pull latest remote changes and recompile kernel + lenses")
    p_pull.add_argument("--smart", action="store_true", help="Skip network pull if pulled within --max-age seconds")
    p_pull.add_argument("--force", action="store_true", help="Force network pull even with --smart")
    p_pull.add_argument("--max-age", type=int, default=300, help="Freshness window in seconds for --smart (default: 300)")

    p_undo = sub.add_parser("undo", help="Safely revert last commit (git revert --no-edit HEAD) and recompile")
    p_undo.add_argument("--push", action="store_true")

    # 15. handoff
    p_ho = sub.add_parser("handoff", help="Update dynamic workstream handoff table (01-state/handoff.md)")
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
    p_harv.add_argument("--antigravity", action="store_true", help="Scan ~/.gemini/antigravity/brain")
    p_harv.add_argument("--t3", action="store_true", help="Scan ~/.t3/userdata/providers")
    p_harv.add_argument("--all-local", action="store_true", help="Scan all local CLI/IDE/T3 session directories")
    p_harv.add_argument(
        "--sources",
        default=None,
        help="Comma-separated local sources to scan (claude,codex,antigravity,t3,dsh,all,none)",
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
    p_upg.add_argument("--from", dest="source_dir", required=True)

    p_bump = sub.add_parser("bump", help="Bump SemVer VERSION in kkmemo_cli.py (patch|minor|major)")
    p_bump.add_argument("part", nargs="?", choices=["patch", "minor", "major"], default="patch")
    p_bump.add_argument("--set", dest="set_version", default=None, help="Set explicit X.Y.Z SemVer")

    sub.add_parser("mcp", help="Run zero-dependency MCP stdio JSON-RPC 2.0 server (12 tools)")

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
        return cmd_mcp(repo_root)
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
