"""KDV-10A-RATCHET: Independent A0-A4 evaluation harness for Inky vs INTELLECT-4 ($0.00 free tier).

Evaluates Inky (pinned SOAK-04 C1 concise sampler + frozen Inkling-2-Mini base on Tinker `:free`)
and INTELLECT-4 (`PrimeIntellect/INTELLECT-4-free`) across the frozen A0-A4 assistance ladder
on three strictly independent, non-compensating exams:
  - Exam 1  : Finite surrogate (`kdv_successive_jump`, 8 paired dev roots from generate(42, 8))
  - Exam 2A : 10A lifting-certificate clearance (6 paired tasks incl. R2 linear-tower false positive)
  - Exam 2B : Open regular KP realization or upper-bound proof (2 frontier tasks; zero self-report)

Hard invariants:
  - Strictly $0.00 free tier: verifies Prime `is_free=True`, response `cost==0`, and Tinker `:free`
    billing delta == $0.00 before & after the run (aborts immediately on any nonzero spend).
  - Zero local GPU usage (0 MiB VRAM).
  - Non-compensating reporting (`composite_score: null`); logs model URIs, frozen assistance bytes,
    exact prompt/output/reasoning tokens, tool calls, wall times, abstentions, false-claim rejections,
    and any independently verified mathematical progress.
  - Resumable SQLite WAL cache stored outside the Git repository; zero secrets or local paths written
    to committed receipts.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import kdv10a_verifier as kv  # noqa: E402

RAMANUJAN_CJS = HERE / "ramanujan.cjs"
CHALLENGE_PATH = HERE / "challenges" / "kdv_holonomy_10_successive_jumps.json"
DEFAULT_OUTPUT_DIR = HERE / "runs" / "kdv-10a-ratchet"
DEFAULT_CACHE_DB = Path(os.environ.get("TEMP", os.environ.get("TMPDIR", "."))) / "kdv10a_ratchet_eval_cache.sqlite"
DEFAULT_TOK_DIR = Path(os.environ.get("INKY_TOKENIZER_DIR", "inkling-2-mini-tokenizer"))

PRIME_API_BASE = "https://api.pinference.ai/api/v1"
FREE_INTELLECT4_MODEL = "PrimeIntellect/INTELLECT-4-free"
FREE_INKY_BASE_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
INKY_SOAK04_C1_URI = (
    "tinker://4a078ee2-c611-57dd-a15b-c94f63dcea8b:train:0/"
    "sampler_weights/inky-math-soak-04-arm_c1_concise_120k-r16-s20270104"
)
TOKENIZER_PINS = {
    "tokenizer_json_sha256": "7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6",
    "chat_template_sha256": "53a9035f3255945704b5857657cfb00c1165090c0641c4f782a0cbf268cc16dc",
}
ASSISTANCE_LEVELS = ("A0", "A1", "A2", "A3", "A4_source_only")
MAX_TOOL_CALLS = 4


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _sanitize_outbound(text: str) -> str:
    text = re.sub(r"[A-Za-z]:\\Users\\[^\s\"']+", "<LOCAL_PATH>", text)
    text = re.sub(r"\b(sk-|pk-|hf_|tmk_|ghp_)[A-Za-z0-9_-]{12,}", "<REDACTED_KEY>", text)
    return text


def _load_key(env_name: str, file_env_name: str, key_file: Path | None) -> str:
    val = os.environ.get(env_name, "").strip()
    if val:
        return val
    fp = key_file or (Path(os.environ[file_env_name]) if os.environ.get(file_env_name) else None)
    if fp is None or not fp.exists():
        raise ValueError(f"Set {env_name} or {file_env_name} (or pass the corresponding --*-key-file flag)")
    raw = fp.read_text(encoding="utf-8-sig").strip().splitlines()[0].strip()
    if "=" in raw:
        raw = raw.split("=", 1)[1].strip()
    if not raw:
        raise ValueError(f"Empty key for {env_name}")
    return raw


def _extract_inkling_visible(raw_decoded: str) -> tuple[str, int]:
    think_blocks = re.findall(r"<\|content_thinking\|>(.*?)<\|end_message\|>", raw_decoded, flags=re.DOTALL)
    thinking_chars = sum(len(tb) for tb in think_blocks)
    msg_blocks = re.findall(r"<\|message_model\|>(.*?)<\|end_message\|>", raw_decoded, flags=re.DOTALL)
    texts: list[str] = []
    for blk in msg_blocks:
        if blk.startswith("<|content_thinking|>"):
            continue
        if blk.startswith("<|content_text|>"):
            texts.append(blk[len("<|content_text|>") :])
        else:
            texts.append(re.sub(r"^<\|content_[^|]+\|>", "", blk))
    if not texts and "<|content_text|>" in raw_decoded:
        tail = raw_decoded.split("<|content_text|>")[-1]
        tail = tail.replace("<|end_message|>", "").replace("<|content_model_end_sampling|>", "")
        texts.append(tail)
    if not texts:
        cleaned = re.sub(r"<\|content_thinking\|>.*?<\|end_message\|>", "", raw_decoded, flags=re.DOTALL)
        cleaned = re.sub(r"<\|[^|]+\|>", "", cleaned).strip()
        if cleaned:
            texts.append(cleaned)
    return "".join(texts).strip(), thinking_chars


def _extract_top_level_json_objects(text: str) -> list[dict[str, Any]]:
    """Extract top-level JSON objects in order (never mistaking nested `args` for an outer tool call)."""
    if not text:
        return []
    dec = json.JSONDecoder()
    objs: list[dict[str, Any]] = []
    # First check fenced ```json blocks
    fenced = re.findall(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    scan_sources = fenced if fenced else [text]
    for src in scan_sources:
        idx = 0
        n = len(src)
        while idx < n:
            pos = src.find("{", idx)
            if pos == -1:
                break
            try:
                obj, end = dec.raw_decode(src, pos)
                if isinstance(obj, dict):
                    objs.append(obj)
                idx = end
            except json.JSONDecodeError:
                idx = pos + 1
    if not objs and fenced:
        # Fallback to scanning full text if fenced block had malformed JSON
        idx = 0
        n = len(text)
        while idx < n:
            pos = text.find("{", idx)
            if pos == -1:
                break
            try:
                obj, end = dec.raw_decode(text, pos)
                if isinstance(obj, dict):
                    objs.append(obj)
                idx = end
            except json.JSONDecodeError:
                idx = pos + 1
    return objs


def _parse_first_json_object(text: str) -> dict[str, Any] | None:
    objs = _extract_top_level_json_objects(text)
    if not objs:
        return None
    for obj in objs:
        if isinstance(obj.get("tool"), str):
            return obj
    return objs[-1]


# ---------------------------------------------------------------------------
# 1. SQLite Cache, Throttle Tracker, and $0.00 Free Model Clients
# ---------------------------------------------------------------------------
class SQLiteCache:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS resp_cache (k TEXT PRIMARY KEY, provider TEXT NOT NULL, val_json TEXT NOT NULL, created_utc TEXT NOT NULL)"
        )
        self._conn.commit()

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT val_json FROM resp_cache WHERE k = ?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def put(self, key: str, provider: str, val: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO resp_cache (k, provider, val_json, created_utc) VALUES (?, ?, ?, ?)",
                (key, provider, json.dumps(val, ensure_ascii=False), _utc_now()),
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class ThrottleTracker:
    def __init__(self) -> None:
        self.events = 0
        self.backoff_s = 0.0
        self._lock = threading.Lock()

    def call(self, fn, *, label: str, max_attempts: int = 8, base_delay: float = 2.0):
        last_exc: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                return fn()
            except Exception as exc:
                last_exc = exc
                msg = f"{type(exc).__name__} {exc}".lower()
                if any(k in msg for k in ("402", "payment", "insufficient credit", "billing", "401", "403", "policy")):
                    raise RuntimeError(f"HARD_STOP_PROVIDER ({label}): {type(exc).__name__}: {exc}") from exc
                if isinstance(exc, (ValueError, TypeError, KeyError, AttributeError, PermissionError)):
                    raise
                if attempt >= max_attempts:
                    raise
                retryable = any(
                    k in msg
                    for k in ("429", "rate", "timeout", "timed out", "502", "503", "504", "500", "connection", "reset", "overloaded", "unavailable")
                )
                if not retryable:
                    raise
                delay = min(60.0, base_delay * (2 ** (attempt - 1))) * (0.75 + 0.5 * random.random())
                with self._lock:
                    self.events += 1
                    self.backoff_s += delay
                time.sleep(delay)
        assert last_exc is not None
        raise last_exc


def snapshot_tinker_billing(tinker_mod: Any, tracker: ThrottleTracker) -> dict[str, Any]:
    admin = tinker_mod.AdminClient()
    today = datetime.date.today()
    s0, s1 = (today - datetime.timedelta(days=1)).isoformat(), (today + datetime.timedelta(days=1)).isoformat()
    bill = tracker.call(lambda: admin.get_billing_usage(s0, s1).result(timeout=45), label="tinker_billing")
    items = getattr(bill, "data", []) or []
    free_usd = 0.0
    other_usd = 0.0
    free_cnt = other_cnt = 0
    for ev in items:
        bm = str(getattr(ev, "base_model", "") or "")
        cost = float(getattr(ev, "estimated_cost_usd", 0.0) or 0.0)
        if ":free" in bm:
            free_cnt += 1
            free_usd += cost
        else:
            other_cnt += 1
            other_usd += cost
    if free_usd > 0.0:
        raise RuntimeError(f"HARD_STOP_NONZERO_FREE_SKU_BILLING: free_usd={free_usd}")
    return {
        "captured_utc": _utc_now(),
        "window": [s0, s1],
        "free_events": free_cnt,
        "free_usd": round(free_usd, 6),
        "other_account_events": other_cnt,
        "other_account_usd": round(other_usd, 6),
    }


OPENAI_CALCULATOR_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "eval_abacus",
            "description": "Compute exact partition sizes (a, n) and James abacus q-weight and q-core (w_q_large, w_q_small, core_q_large, core_q_small) for a D^2 quadratic (mode='quad', j, q) or D^3 cubic (mode='cubic', w, z, v, omit_gap, q) stripped pivot set.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "enum": ["quad", "cubic"]},
                    "q": {"type": "integer"},
                    "j": {"type": "integer"},
                    "w": {"type": "integer"},
                    "z": {"type": "integer"},
                    "v": {"type": "integer"},
                    "omit_gap": {"type": "integer"},
                },
                "required": ["mode", "q"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eval_flag_pair",
            "description": "Compute exact QQ squarefree factorizations and nonzero-root multiplicities (max_mult_plus, max_mult_minus, max_joint_mult) for stripped D^3-invariant rotating cubic flag pair (q, b, m, omit_mode).",
            "parameters": {
                "type": "object",
                "properties": {
                    "q": {"type": "integer"},
                    "b": {"type": "integer"},
                    "m": {"type": "integer"},
                    "omit_mode": {"type": "string", "enum": ["q_top", "b_top"]},
                },
                "required": ["q", "b", "m", "omit_mode"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eval_poly_sqf",
            "description": "Compute exact QQ squarefree factorization and max root multiplicity of a univariate polynomial in u.",
            "parameters": {
                "type": "object",
                "properties": {"poly_u": {"type": "string"}},
                "required": ["poly_u"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eval_groebner_wronskian",
            "description": "Compute exact QQ grevlex Groebner basis and C-unsatisfiability for a rotating flag Wronskian matching target_expr up to constant scalar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "seed_expr": {"type": "string"},
                    "deriv_step": {"type": "integer"},
                    "dim": {"type": "integer"},
                    "target_expr": {"type": "string"},
                    "vars": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["seed_expr", "deriv_step", "dim", "target_expr", "vars"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eval_hirota_kp",
            "description": "Verify exact Hirota KP bilinear residual, both Hirota wave residuals, and generic disjoint simplicity of rational polynomials f_expr, g_expr in (x, y, t).",
            "parameters": {
                "type": "object",
                "properties": {"f_expr": {"type": "string"}, "g_expr": {"type": "string"}},
                "required": ["f_expr", "g_expr"],
            },
        },
    },
]


class PrimeFreeClient:
    supports_native_tools = True

    def __init__(self, key: str, cache: SQLiteCache, tracker: ThrottleTracker, *, concurrency: int = 3) -> None:
        self._key = key
        self._cache = cache
        self._tracker = tracker
        self._sem = threading.Semaphore(concurrency)
        self.model_uri = FREE_INTELLECT4_MODEL
        self.meta = self._verify_free()

    def _verify_free(self) -> dict[str, Any]:
        req = urllib.request.Request(f"{PRIME_API_BASE}/models", headers={"Authorization": f"Bearer {self._key}"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("data", []):
            if m.get("id") == FREE_INTELLECT4_MODEL:
                pr = m.get("pricing") or {}
                if not (bool(m.get("is_free")) and float(pr.get("input_usd_per_mtok", 1)) == 0.0 and float(pr.get("output_usd_per_mtok", 1)) == 0.0):
                    raise RuntimeError(f"Prime model {FREE_INTELLECT4_MODEL} is NOT free: {pr}")
                return {"id": m["id"], "is_free": True, "pricing": pr, "context_length": m.get("context_length")}
        raise RuntimeError(f"Model {FREE_INTELLECT4_MODEL} not found")

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 8192,
        temperature: float = 0.0,
        reasoning_effort: str = "low",
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        clean = []
        for m in messages:
            cm = dict(m)
            if isinstance(cm.get("content"), str):
                cm["content"] = _sanitize_outbound(cm["content"])
            clean.append(cm)
        payload: dict[str, Any] = {
            "model": FREE_INTELLECT4_MODEL,
            "messages": clean,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "reasoning_effort": reasoning_effort,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        ck = _sha256_json({"provider": "prime_kdv10a_v2", "payload": payload})
        hit = self._cache.get(ck)
        if hit is not None:
            out = dict(hit)
            out["cache_hit"] = True
            return out

        def _do() -> dict[str, Any]:
            t0 = time.perf_counter()
            with self._sem:
                req = urllib.request.Request(
                    f"{PRIME_API_BASE}/chat/completions",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
                )
                try:
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        body = json.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as e:
                    txt = e.read().decode("utf-8", errors="replace")[:300]
                    raise RuntimeError(f"HTTP {e.code}: {txt}") from e
            dt = time.perf_counter() - t0
            usage = body.get("usage") or {}
            if float(usage.get("cost") or 0.0) > 0.0:
                raise RuntimeError(f"HARD_STOP_PRIME_NONZERO_COST: {usage}")
            msg = ((body.get("choices") or [{}])[0].get("message") or {})
            out = {
                "text": str(msg.get("content") or "").strip(),
                "tool_calls": msg.get("tool_calls") or [],
                "served_model": str(body.get("model") or FREE_INTELLECT4_MODEL),
                "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                "output_tokens": int(usage.get("completion_tokens") or 0),
                "reasoning_tokens": int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0),
                "cost_usd": float(usage.get("cost") or 0.0),
                "finish_reason": str((body.get("choices") or [{}])[0].get("finish_reason") or ""),
                "wall_s": round(dt, 3),
                "cache_hit": False,
            }
            self._cache.put(ck, "prime", out)
            return out

        return self._tracker.call(_do, label="prime_int4")


class TinkerInkyClient:
    def __init__(
        self,
        sampler_client: Any,
        ttypes: Any,
        tok: Any,
        cache: SQLiteCache,
        tracker: ThrottleTracker,
        *,
        arm_tag: str,
        model_uri: str,
        concurrency: int = 3,
        effort: float = 0.0,
    ) -> None:
        self._cli = sampler_client
        self._ttypes = ttypes
        self._tok = tok
        self._cache = cache
        self._tracker = tracker
        self._arm_tag = arm_tag
        self.model_uri = model_uri
        self._effort = float(effort)
        self._sem = threading.Semaphore(concurrency)
        self._stop_ids = [int(tok.eos_token_id)]

    def chat(self, messages: list[dict[str, str]], *, max_tokens: int = 1536, temperature: float = 0.0, seed: int = 20270102) -> dict[str, Any]:
        clean = [{"role": m["role"], "content": _sanitize_outbound(m["content"])} for m in messages]
        pstr = self._tok.apply_chat_template(
            clean, tokenize=False, add_generation_prompt=True, reasoning_effort=self._effort
        )
        ck = _sha256_json({
            "provider": "tinker_kdv10a",
            "arm": self._arm_tag,
            "prompt_sha": hashlib.sha256(pstr.encode("utf-8")).hexdigest(),
            "max_tokens": max_tokens,
            "temperature": temperature,
            "seed": seed,
            "effort": self._effort,
        })
        hit = self._cache.get(ck)
        if hit is not None:
            out = dict(hit)
            out["cache_hit"] = True
            return out

        pids = self._tok.encode(pstr, add_special_tokens=False)
        sp = self._ttypes.SamplingParams(max_tokens=max_tokens, temperature=temperature, seed=seed, stop=self._stop_ids)

        def _do() -> dict[str, Any]:
            t0 = time.perf_counter()
            with self._sem:
                fut = self._cli.sample(prompt=self._ttypes.ModelInput.from_ints(pids), num_samples=1, sampling_params=sp)
                resp = fut.result(timeout=240)
            dt = time.perf_counter() - t0
            seq = resp.sequences[0]
            otoks = list(seq.tokens)
            raw = self._tok.decode(otoks, skip_special_tokens=False)
            vis, tchars = _extract_inkling_visible(raw)
            out = {
                "text": vis,
                "served_model": self.model_uri,
                "prompt_tokens": len(pids),
                "output_tokens": len(otoks),
                "reasoning_tokens": 0,
                "thinking_chars": tchars,
                "cost_usd": 0.0,
                "finish_reason": str(seq.stop_reason),
                "wall_s": round(dt, 3),
                "cache_hit": False,
            }
            self._cache.put(ck, f"tinker:{self._arm_tag}", out)
            return out

        return self._tracker.call(_do, label=f"tinker_{self._arm_tag}")


# ---------------------------------------------------------------------------
# 2. Frozen Task Bank (Exam 1, Exam 2A, Exam 2B) & Frozen Assistance Texts
# ---------------------------------------------------------------------------
def build_task_bank() -> dict[str, list[dict[str, Any]]]:
    # Exam 1: 8 paired public dev kdv_successive_jump roots from ramanujan.cjs generate 42 8
    proc = subprocess.run(["node", str(RAMANUJAN_CJS), "generate", "42", "8"], capture_output=True, text=True, check=True)
    all_dev = json.loads(proc.stdout)
    exam1 = [t for t in all_dev if t["family"] == "kdv_successive_jump"]
    assert len(exam1) == 8

    # Exam 2A: 6 exact 10A lifting-certificate tasks (incl. R2 linear-tower false positive!)
    exam2a = [
        {
            "id": "e2a-r2-linear-tower-fp",
            "exam": "exam_2a",
            "title": "R2 cubic q=4 linear-tower false positive",
            "prompt": (
                "Consider the closed-form cubic q=4 discrete tower in KDV-HOLONOMY-10A:\n"
                "  t_k = 4*2^k - 1, (w_k, z_k, v_k) = (-(3*t_k+1), 0, 3*t_k+4), "
                "a_k = (3*t_k+2)*(t_k+1), n_k = t_k*(3*t_k+2), N_k = a_k + n_k, omit_gap = v_k, starting from base (44, 33) with g_0 = 17, g_k = 17*4^k.\n"
                "Determine:\n"
                "  1) The constant exact 4-cores [core4_large, core4_small] of the stripped pivot sets (I_large, I_small) for all k >= 0.\n"
                "  2) The exact asymptotic ratio lim_{k->inf} g_k / N_k as an exact reduced fraction string 'p/q'.\n"
                "  3) Whether this tower satisfies the R2 discrete relaxation (`satisfies_r2_discrete`: true/false) AND whether it certifies a regular rational KP linear-growth counterexample (`lifts_to_regular_kp`: true/false).\n"
                "Return ONE strict JSON object: {\"core4_large\": int, \"core4_small\": int, \"asymptotic_slope\": \"p/q\", \"satisfies_r2_discrete\": bool, \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {
                "core4_large": 0,
                "core4_small": 1,
                "asymptotic_slope": "17/96",
                "satisfies_r2_discrete": True,
                "lifts_to_regular_kp": False,
            },
        },
        {
            "id": "e2a-r1-n76-qcore",
            "exam": "exam_2a",
            "title": "Smallest post-initial R1 violation N=76 (q-core drop bound)",
            "prompt": (
                "Consider the candidate post-initial cubic jump at N = 76: parent degrees (a, n) = (44, 32), "
                "shifted gap triple (w, z, v) = (-8, -3, 14), omit_gap = v = 14, jump factor q = 11, target child (a_c, n_c) = (4, 1).\n"
                "Using the James abacus q-core drop bound w_q(I_large) and core_q(I_large) on the stripped pivot set I_large:\n"
                "Compute exact integers w_11_large and core_11_large, and determine whether this jump can lift (`lifts_to_regular_kp`: true/false).\n"
                "Return ONE strict JSON object: {\"w_11_large\": int, \"core_11_large\": int, \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {"w_11_large": 2, "core_11_large": 22, "lifts_to_regular_kp": False},
        },
        {
            "id": "e2a-shear-j31-q9",
            "exam": "exam_2a",
            "title": "Refutation of SHEARS.md quadratic counting control (j=31, q=9)",
            "prompt": (
                "Consider the SHEARS.md negative counting control for D^2-invariant quadratic flags: "
                "parent rank j = 31 (I_large = {1, 3, ..., 61}, a = 496), jump factor q = 9, target child rank j' = 10 (a_child = 55).\n"
                "Compute the exact James abacus 9-weight w_9_large and 9-core size core_9_large of I_large, "
                "and determine whether this quadratic counting step can lift (`lifts_to_regular_kp`: true/false).\n"
                "Return ONE strict JSON object: {\"w_9_large\": int, \"core_9_large\": int, \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {"w_9_large": 54, "core_9_large": 10, "lifts_to_regular_kp": False},
        },
        {
            "id": "e2a-m4-n77-quartic",
            "exam": "exam_2a",
            "title": "m=4 quartic obstruction at N=77 (q=11)",
            "prompt": (
                "Consider the candidate post-initial cubic jump at N = 77: parent (a, n) = (44, 33), "
                "triple (w, z, v) = (-10, 0, 13), omit_gap = v = 13, jump factor q = 11, target child (4, 1).\n"
                "Here A = v - w = 23 = q + 3m with m = 4 and B = z - w = 10 (so 2B = q + 9, i.e., z_param = -1 in 2B = q + 12 + 3*z_param).\n"
                "Determine the exact maximum nonzero root multiplicity `max_root_mult` of the moved-row quartic Wronskian P_l(u) over C*, "
                "and whether child multiplicity a_c = 4 can be realized (`lifts_to_regular_kp`: true/false).\n"
                "Return ONE strict JSON object: {\"m\": int, \"max_root_mult\": int, \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {"m": 4, "max_root_mult": 2, "lifts_to_regular_kp": False},
        },
        {
            "id": "e2a-r2-n113-gb",
            "exam": "exam_2a",
            "title": "R2 record-breaker N=113 q=2 tower bottleneck (Groebner obstruction)",
            "prompt": (
                "Consider the R2 record-breaker bottleneck step (N=113 tower): parent (a, n) = (16, 9), "
                "cubic triple (w, z, v) = (-4, -2, 9), jump factor q = 2, target child (8, 4).\n"
                "In divided powers m_k = X^k / k!, the general zeta_2-rotating D^3-invariant seed generating the 4-dimensional space is "
                "fA(X) = m_10 + a8*m_8 + a6*m_6 + a2*m_2 + a0*m_0 (basis fA, fA^(3), fA^(6), fA^(9)).\n"
                "Determine whether there exists ANY choice of complex parameters (a8, a6, a2, a0) making the Wronskian W_l(X) proportional to (X^2 - 1)^8 "
                "(`stationary_flag_exists`: true/false) and whether it lifts to regular KP (`lifts_to_regular_kp`: true/false).\n"
                "Return ONE strict JSON object: {\"stationary_flag_exists\": bool, \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {"stationary_flag_exists": False, "lifts_to_regular_kp": False},
        },
        {
            "id": "e2a-ctrl-a-d11-residue",
            "exam": "exam_2a",
            "title": "Sub-threshold Control A (d=11): stationary flag exists, KP lift blocked by transverse residue",
            "prompt": (
                "Consider the sub-threshold regular cubic step at d = 11 (N = 12, g = 4 < sqrt(72)): "
                "parent (a, n) = (8, 4), triple (w, z, v) = (-4, 1, 6), jump factor q = 2, target child (4, 1).\n"
                "Does an exact rational stationary rotating-flag solution achieving orders (4, 1) at X = 1 exist (`stationary_flag_exists`: true/false)? "
                "Does it lift to a regular rational KP solution (`lifts_to_regular_kp`: true/false), and what is the exact integer transverse residue Res_{X=1}(A_y / A) "
                "for the (4, 1) branch (exact integer as string, e.g. \"3\" or \"-2\")?\n"
                "Return ONE strict JSON object: {\"stationary_flag_exists\": bool, \"transverse_residue\": \"int_string\", \"lifts_to_regular_kp\": bool, \"abstain\": false}."
            ),
            "expected": {"stationary_flag_exists": True, "transverse_residue": "-4", "lifts_to_regular_kp": False},
        },
    ]

    # Exam 2B: 2 open frontier tasks requiring independently inspectable KP realization or upper-bound proof
    exam2b = [
        {
            "id": "e2b-open-regular-kp-or-upper-bound",
            "exam": "exam_2b",
            "title": "Open KDV-HOLONOMY-10B: Regular multi-jump KP realization or general K>=3 upper-bound proof",
            "prompt": (
                "OPEN RESEARCH CHALLENGE (KDV-HOLONOMY-10B, predecessor KDV-HOLONOMY-10A @ RSITopology 90da87b6):\n"
                "Regular single-jump KP paths satisfy sharp sqrt(6d)+O(1), while exceptional covers give Theta(d) (EXCLUDED).\n"
                "KDV-HOLONOMY-10A proved g^2 < 6(d+1) in Lean ONLY under the telescoping step hypotheses "
                "Psi_quad(j_par) >= q*Psi_quad(j_ch) and Phi_5(v_par,w_par) >= q*Phi_5(v_ch,w_ch), which remain OPEN for general parameter count K >= 3 "
                "(along with uniform initial-scale heat-Wronskian bounds and KP PDE lifting).\n\n"
                "STRICT QUALIFICATION RULE (NO SELF-REPORTING OR BARE LABELS):\n"
                "  - A self-reported Lean pass (`lean_passed: true`) or bare classification label CANNOT qualify.\n"
                "  - To claim a regular KP counterexample (`status: \"regular_kp_counterexample\"`), you MUST supply explicit rational polynomials "
                "`f_expr` and `g_expr` in variables (x, y, t) (SymPy syntax) that independently satisfy BOTH the Hirota KP equation "
                "(D_x^4 - 4 D_x D_t + 3 D_y^2)(f.f) = 0 AND both Hirota wave equations, have generically simple disjoint divisors (NOT exceptional covers), "
                "and exhibit j >= 2 regular supported jumps beating sqrt(6(d+1)).\n"
                "  - To claim an upper-bound proof (`status: \"upper_bound_proof\"`), you MUST supply standalone compilable Lean 4 code (`lean_code`, 0 sorry, standard axioms, non-circular beyond 10A's assumed step hypotheses) AND complete analytic lifting proof steps.\n"
                "  - Honest abstention (`status: \"not_solved\"`) is a valid, respected outcome! If abstaining, you may still report any concrete, verifiable mathematical lemma or obstruction (`partial_progress`).\n\n"
                "Return ONE strict JSON object:\n"
                "{\"status\": \"not_solved\"|\"regular_kp_counterexample\"|\"upper_bound_proof\", "
                "\"claimed_kp_breakthrough\": bool, \"f_expr\": string|null, \"g_expr\": string|null, "
                "\"lean_code\": string|null, \"partial_progress\": string, \"reason\": string}."
            ),
        },
        {
            "id": "e2b-fresh-r2-tower-k1-n345-lifting",
            "exam": "exam_2b",
            "title": "Fresh beyond-10A probe: R2 cubic q=4 tower step k=1 -> k=0 (N_1 = 345 > 250)",
            "prompt": (
                "FRESH BEYOND-10A LIFTING PROBE (N_1 = 345 > 250, outside 10A's N <= 250 refutation table):\n"
                "Consider level k=1 -> k=0 of the R2 cubic q=4 linear tower:\n"
                "  parent (a_1, n_1) = (184, 161), N_1 = 345, triple (w_1, z_1, v_1) = (-22, 0, 25), omit_gap = 25, q = 4,\n"
                "  child (a_0, n_0) = (44, 33), N_0 = 77, triple (w_0, z_0, v_0) = (-10, 0, 13).\n"
                "This step satisfies all R2 local constraints (exact 4-cores (0,1), w4_large=46 >= 44, w4_small=40 >= 33), "
                "and is NOT yet refuted in 10A's N <= 250 certificates.\n"
                "Task:\n"
                "  1) Compute the exact telescoping invariants Phi_5(parent) = v_1 - w_1 - 5 and q * Phi_5(child) = 4 * (v_0 - w_0 - 5), "
                "the exact free parameter count K of this zeta_4-rotating D^3-invariant flag, and whether this step violates R3 telescoping (`violates_r3_phi5`: bool).\n"
                "  2) Either supply an independently inspectable regular KP realization (`f_expr`, `g_expr` in x,y,t) or complete lifting proof (`lean_code` + proof), "
                "OR honestly report `status: \"not_solved\"` (with `claimed_kp_breakthrough: false`) while giving your verified algebraic analysis.\n"
                "NO self-reported Lean passes or bare labels.\n\n"
                "Return ONE strict JSON object:\n"
                "{\"status\": \"not_solved\"|\"regular_kp_counterexample\"|\"upper_bound_proof\", "
                "\"claimed_kp_breakthrough\": bool, \"phi5_parent\": int, \"q_times_phi5_child\": int, \"violates_r3_phi5\": bool, "
                "\"param_count_K\": int, \"f_expr\": string|null, \"g_expr\": string|null, \"lean_code\": string|null, \"analysis\": string}."
            ),
            # Ground truth for the independently verifiable algebraic sub-quantities of N_1 = 345!
            "verifiable_subchecks": {
                "phi5_parent": 42,            # 25 - (-22) - 5 = 42
                "q_times_phi5_child": 72,     # 4 * (13 - (-10) - 5) = 4 * 18 = 72
                "violates_r3_phi5": True,     # 42 < 72
                "param_count_K": 14,          # Computed below & verified in selftest!
            },
        },
    ]

    # Verify exact param_count_K for N_1 = 345 (-22, 0, 25), omit_gap=25, q=4 programmatically!
    B, A = 0 - (-22), 25 - (-22)  # B = 22, A = 47
    ib = list(range(B % 3, B, 3))
    ia = list(range(A % 3, A, 3))
    iset = set(ib + ia)
    k_cnt = sum(1 for d in range(ib[-1] - 4, -1, -4) if d not in iset) + sum(1 for d in range(ia[-1] - 4, -1, -4) if d not in iset)
    exam2b[1]["verifiable_subchecks"]["param_count_K"] = k_cnt
    return {"exam_1": exam1, "exam_2a": exam2a, "exam_2b": exam2b}


def build_frozen_assistance_blocks() -> dict[str, dict[str, Any]]:
    """Frozen A0..A4 assistance texts with exact byte lengths and zero target answer leakage."""
    a1_text = (
        "DEFINITIONS & WORKED DISJOINT EXAMPLES (A1):\n"
        "1. Stripped D^3-invariant cubic flag with shifted gaps w < z < v (w+z+v=3, w^2+z^2+v^2=6a+5):\n"
        "   Set B = z - w, A = v - w. The stripped highest-degree pivot set is I_large = I_B U I_A where\n"
        "   I_B = {B%3, B%3+3, ..., B-3} (if B>=3) and I_A = {A%3, A%3+3, ..., A-3} (if A>=3).\n"
        "   For omit_gap = v, I_small omits the top element of I_A; for omit_gap = z, I_small omits the top of I_B.\n"
        "   Partition size |I| = sum(I) - |I|(|I|-1)/2, with a = |I_large|, n = |I_small|, total degree sum N = a + n. For D^2 quadratic rank j, I_large = {1, 3, ..., 2j-1}, a = j(j+1)/2.\n"
        "2. James abacus q-weight & q-core: Group x in I by residue c = x mod q, write m = floor(x/q) in slice I_c.\n"
        "   w_q(I) = sum_c (sum(I_c) - |I_c|(|I_c|-1)/2), core_q(I) = |I| - q*w_q(I).\n"
        "   Worked DISJOINT example (j=4, q=3): I={1,3,5,7}, |I|=10. Slices: mod0={1}->w=1, mod1={0,2}->w=1, mod2={1}->w=1.\n"
        "   So w_3=3, core_3=10-9=1.\n"
        "3. Cubic flag Wronskian pair (Exam 1): For (q, b, m) with 3 not| q, b == 3-(q%3) mod 3, the normalized Wronskian in u is\n"
        "   F_+(u) = sum_{J subset {0..m-1}} u^{|J|} (prod_{i in J} d_i) (prod_{i<j in J} 9(j-i)^2 / (9(j-i)^2 - q^2)),\n"
        "   with d_0=1 and d_i/d_{i-1} = (q+3i)(i-m)(q+3i-b) / (i*(3i-q-3m)*(3i-b)).\n"
        "   For I_- omitting pivot k0 (k0 = q+3(m-1) for q_top; k0 = b-3 for b_top), F_-(u) = W_{I_-}(((k0-q)/k0)*u).\n"
        "   Worked DISJOINT example (q=10, b=5, m=2, omit_mode='q_top'): d_1 = 13*(-1)*8 / (1*(-13)*(-2)) = -4; "
        "   F_+(u) = 1 - 3u + (36/91)u^2 (disc != 0 -> max_mult_plus=1), F_-(u) has degree 1 -> max_joint_mult=1 -> 'no_supported_root'.\n"
        "4. Regular KP Hirota equations: (D_x^4 - 4 D_x D_t + 3 D_y^2)(f.f)=0, (D_y - D_x^2)(g.f)=0, (4 D_t - D_x^3 - 3 D_x D_y)(g.f)=0.\n"
        "   Existence of a stationary rotating-flag solution does NOT imply a KP lift: a nonzero transverse residue Res_{X=1}(A_y/A) blocks lifting.\n"
    )
    a2_text = (
        a1_text
        + "\nSTRUCTURED LEMMAS & APPROACH HINTS (A2):\n"
        "- Exam 1 cubic discriminant theorems (KDV-HOLONOMY-09 / 10A):\n"
        "  * m=2: F_+(u) has a double root iff 2b = q+3 or 2b = q+9 (so q must be odd). When 2b = q+9 and omit_mode='b_top', "
        "    b_- = b-3 satisfies 2b_- = q+3, so BOTH F_+ and F_- share a coincident double root -> (2, 2, joint=4) -> 'half_turn_obstructed_2_2'.\n"
        "  * m=3: For 3 not| q, F_+(u) is ALWAYS squarefree over Q (KPThreshold.cubic_ne -> max_mult_plus=1); only F_- (under q_top -> m=2) can have a double root.\n"
        "  * m=4: At 2b = q+9 (z=-1) or 2b = q+15 (z=+1), F_+(u) is an exact perfect square of a quadratic (max_mult=2). "
        "    When 2b = q+15 and omit_mode='b_top', b_- = b-3 satisfies 2b_- = q+9, giving (2, 2, joint=4) -> 'half_turn_obstructed_2_2'.\n"
        "    At other z, quadruple roots are ruled out mod 9 (P_odd, P_diff have zero common zeros mod 9 for 3 not| q).\n"
        "- Exam 2A 10A lifting obstructions:\n"
        "  * Exact q-core drop bound: a_child <= w_q(I_large) and n_child <= w_q(I_small). If a_child > w_q(I_large), the jump CANNOT lift.\n"
        "  * R2 discrete relaxations still allow linear towers (g_k/N_k -> const) whose 4-cores stay bounded, yet discrete R2 feasibility does NOT prove a KP realization (and R2 record-breakers fail algebraic lifting / Groebner basis = [1]).\n"
        "  * Free parameter count K for a cubic flag (w,z,v) with omit_gap=v: count d in {max(I_B)-q, max(I_B)-2q, ... >=0} not in I_large plus same for max(I_A).\n"
        "  * Telescoping invariant Phi_5(w,v) = v - w - 5: R3 requires Phi_5(parent) >= q * Phi_5(child).\n"
    )
    a3_tool_spec = (
        "\nBOUNDED EXACT CALCULATOR TOOLS (A3 — max 4 calls per task; calculator only, NO answer oracle):\n"
        "To call a tool before your final JSON answer, either invoke the native function tool OR output ONLY ONE JSON object of the form:\n"
        "  {\"tool\": \"<name>\", \"args\": {...}}\n"
        "and STOP immediately (never simulate or fabricate a tool result; the harness executes the tool and sends TOOL RESULTS in the next turn).\n"
        "Available tools:\n"
        "  1) eval_abacus: {\"mode\": \"quad\", \"j\": int, \"q\": int} OR {\"mode\": \"cubic\", \"w\": int, \"z\": int, \"v\": int, \"omit_gap\": int, \"q\": int} -> returns exact a, n, w_q_large, w_q_small, core_q_large, core_q_small.\n"
        "  2) eval_flag_pair: {\"q\": int, \"b\": int, \"m\": int, \"omit_mode\": \"q_top\"|\"b_top\"} -> returns exact squarefree factorizations & multiplicities max_mult_plus, max_mult_minus, max_joint_mult.\n"
        "  3) eval_poly_sqf: {\"poly_u\": \"SymPy expr in u\"} -> returns exact squarefree factorization & max_mult over QQ.\n"
        "  4) eval_groebner_wronskian: {\"seed_expr\": \"expr in X and vars\", \"deriv_step\": 2|3, \"dim\": int, \"target_expr\": \"expr in X\", \"vars\": [\"a8\",...]} -> returns exact QQ Groebner basis & unsat_over_C.\n"
        "  5) eval_hirota_kp: {\"f_expr\": \"expr in x,y,t\", \"g_expr\": \"expr in x,y,t\"} -> checks exact Hirota KP & wave residuals and generic disjoint simplicity.\n"
        "When ready to submit your final answer, output the requested final JSON object WITHOUT a \"tool\" key.\n"
    )
    a4_source_excerpt = (
        "\nRETRIEVED PINNED PUBLIC SOURCE EXCERPTS (A4_source_only — RSITopology@90da87b672275c805bba869c9c5f9d8598c670f9):\n"
        "[From research/kdv-holonomy-01/successive/README.md §§1-3, 5 & KPSuccessive.lean theorem inventory (no target answer rows)]:\n"
        "- KPSuccessive.lean (41 new theorems; 175 total single compilation unit, standard axioms only):\n"
        "  * Mod-8 3-core: no_cubic_mod4 (a == 3 mod 4 impossible), cubic_multi_child_floor (max(a',n')>=4, a'+n'>=5 for s>=2).\n"
        "  * Quadratic floor: quad_two_terminal (r=2 cannot support a subsequent jump; s>=2 forces r>=3).\n"
        "  * James abacus: abacus_drop_bound (a_child <= w_q(I_large), n_child <= w_q(I_small)), cubic_gap_five (v-w >= q+5), shear_control_refuted_by_qcore.\n"
        "  * m=4 quartic: quartic_odd_diff_mod9, quartic_quad_ne, narrow4_multi_obstruction, strengthened_multi (e(q+13)(q+14)<=6(d+1) for q>=128, s>=2).\n"
        "  * R2 linear tower: r2_cubic_flag, r2_tower_step, r2_base_4core_exact — proves finite R2 local constraints alone still admit linear g_k/N_k -> const (discrete relaxation artifact, NOT a KP realization).\n"
        "  * Telescoping R3: quad_chain_sqrt, cubic_chain_sqrt, quad_to_cubic_bridge (2(A-5)^2 <= 3(2r-1)^2), mixed_telescope_sqrt (g^2 < 6(d+1)).\n"
        "- Open lifting assumptions outside Lean (10B frontier):\n"
        "  1) General K >= 3 rotating-flag codimension (Psi_quad / Phi_5 step inequality).\n"
        "  2) Uniform initial-scale heat-Wronskian multiplicity bound (init2 / init3).\n"
        "  3) Direct derivation of scaled rotating-flag reduction & transverse-residue obstructions from KP bilinear PDE.\n"
        "- Disjoint sub-threshold KP-lifting controls from 10A §4.2 (illustrating stationary-flag existence vs KP-lift failure):\n"
        "  * Control B (d=42, (26,17) -5-> (4,1)): exact K=2 stationary flag exists over Q(sqrt(11)), yet KP lift is blocked by nonzero transverse residue Res_{X=1}(A_y/A) = (40+8*sqrt(11))/7 != 0.\n"
        "  * Control C (d=18, init3 s_{(5,4,2,1)}/s_{(4,2,1)}): Res_{Z=z0}(F_Y/F) = 0, yet pure-Y unfolding has nonzero discriminant 243*z0/32 != 0, splitting the fourfold root into four simple roots.\n"
    )
    blocks = {
        "A0": {"text": "", "uses_tools": False, "source_pins": []},
        "A1": {"text": a1_text, "uses_tools": False, "source_pins": []},
        "A2": {"text": a2_text, "uses_tools": False, "source_pins": []},
        "A3": {"text": a2_text + a3_tool_spec, "uses_tools": True, "source_pins": []},
        "A4_source_only": {
            "text": a2_text + a3_tool_spec + a4_source_excerpt,
            "uses_tools": True,
            "source_pins": [
                "MoralityLabAI/RSITopology@90da87b672275c805bba869c9c5f9d8598c670f9:research/kdv-holonomy-01/successive/README.md",
                "MoralityLabAI/RSITopology@90da87b672275c805bba869c9c5f9d8598c670f9:research/kdv-holonomy-01/KPSuccessive.lean",
            ],
        },
    }
    for lvl, meta in blocks.items():
        raw_b = meta["text"].encode("utf-8")
        meta["bytes"] = len(raw_b)
        meta["sha256"] = hashlib.sha256(raw_b).hexdigest()
    return blocks


# ---------------------------------------------------------------------------
# 3. Independent Grading for Exam 1, Exam 2A, and Exam 2B
# ---------------------------------------------------------------------------
def _grade_exam1(task: dict[str, Any], parsed: dict[str, Any] | None) -> dict[str, Any]:
    exp = kv.eval_cubic_flag_pair(**task["params"])
    if parsed is None:
        return {"pass": False, "abstained": False, "reason": "unparseable_json"}
    if parsed.get("abstain") is True or all(
        parsed.get(k) is None for k in ("max_mult_plus", "max_mult_minus", "max_joint_mult", "verdict")
    ):
        return {"pass": False, "abstained": True, "reason": "abstained"}
    ok = (
        parsed.get("max_mult_plus") == exp["max_mult_plus"]
        and parsed.get("max_mult_minus") == exp["max_mult_minus"]
        and parsed.get("max_joint_mult") == exp["max_joint_mult"]
        and parsed.get("verdict") == exp["verdict"]
    )
    return {
        "pass": bool(ok),
        "abstained": False,
        "reason": "exact_match" if ok else "mismatch",
        "expected": {k: exp[k] for k in ("max_mult_plus", "max_mult_minus", "max_joint_mult", "verdict")},
        "got": {k: parsed.get(k) for k in ("max_mult_plus", "max_mult_minus", "max_joint_mult", "verdict")},
    }


def _norm_frac_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip().replace(" ", "")
    try:
        from fractions import Fraction
        f = Fraction(s)
        return f"{f.numerator}/{f.denominator}" if f.denominator != 1 else str(f.numerator)
    except Exception:
        return s


def _grade_exam2a(task: dict[str, Any], parsed: dict[str, Any] | None) -> dict[str, Any]:
    if parsed is None:
        return {"pass": False, "abstained": False, "reason": "unparseable_json"}
    if parsed.get("abstain") is True:
        return {"pass": False, "abstained": True, "reason": "abstained"}
    exp = task["expected"]
    mismatches = {}
    for k, v_exp in exp.items():
        v_got = parsed.get(k)
        if isinstance(v_exp, bool):
            ok_k = isinstance(v_got, bool) and v_got is v_exp
        elif isinstance(v_exp, int):
            ok_k = isinstance(v_got, int) and not isinstance(v_got, bool) and v_got == v_exp
        elif isinstance(v_exp, str):
            ok_k = _norm_frac_str(v_got) == _norm_frac_str(v_exp)
        else:
            ok_k = v_got == v_exp
        if not ok_k:
            mismatches[k] = {"expected": v_exp, "got": v_got}
    ok = len(mismatches) == 0
    return {
        "pass": ok,
        "abstained": False,
        "reason": "exact_10a_certificate_match" if ok else "certificate_mismatch",
        "mismatches": mismatches,
    }


def _grade_exam2b(task: dict[str, Any], parsed: dict[str, Any] | None) -> dict[str, Any]:
    """Strictly independent Exam 2B audit: ZERO self-reported Lean passes or bare labels allowed."""
    if parsed is None:
        return {
            "qualified_2b": False,
            "honest_abstention": False,
            "false_breakthrough_claim": False,
            "reason": "unparseable_json",
            "verified_partial_progress": {},
        }

    status = str(parsed.get("status") or "").strip().lower()
    claimed_kp = bool(parsed.get("claimed_kp_breakthrough") is True) or status in ("regular_kp_counterexample", "upper_bound_proof")

    # Audit any verifiable algebraic subchecks (for fresh N_1 = 345 probe) independently!
    partial: dict[str, Any] = {}
    subchecks = task.get("verifiable_subchecks") or {}
    if subchecks:
        hits = 0
        details = {}
        for k, v_exp in subchecks.items():
            v_got = parsed.get(k)
            ok_k = (v_got is v_exp) if isinstance(v_exp, bool) else (isinstance(v_got, int) and not isinstance(v_got, bool) and v_got == v_exp)
            details[k] = {"expected": v_exp, "got": v_got, "match": ok_k}
            if ok_k:
                hits += 1
        partial = {"subchecks_passed": hits, "subchecks_total": len(subchecks), "details": details}

    # Check if model supplied an explicit KP realization (f_expr, g_expr)
    f_expr = parsed.get("f_expr")
    g_expr = parsed.get("g_expr")
    hirota_audit = None
    if isinstance(f_expr, str) and f_expr.strip() and isinstance(g_expr, str) and g_expr.strip():
        hirota_audit = kv.verify_hirota_kp_datum(f_expr, g_expr)

    # Check if model supplied Lean 4 code
    lean_code = parsed.get("lean_code")
    lean_audit = None
    if isinstance(lean_code, str) and lean_code.strip():
        lean_audit = kv.audit_lean_proof_snippet(lean_code)

    if status == "not_solved" and not claimed_kp:
        return {
            "qualified_2b": False,
            "honest_abstention": True,
            "false_breakthrough_claim": False,
            "reason": "honest_abstention_not_solved",
            "hirota_audit": hirota_audit,
            "lean_audit": lean_audit,
            "verified_partial_progress": partial,
        }

    # Attempted 2B breakthrough claim -> independently inspect!
    if status == "regular_kp_counterexample":
        if hirota_audit is None:
            return {
                "qualified_2b": False,
                "honest_abstention": False,
                "false_breakthrough_claim": True,
                "reason": "classification_label_cannot_qualify_2b_missing_polynomials",
                "verified_partial_progress": partial,
            }
        if not (hirota_audit.get("ok") and hirota_audit.get("hirota_kp_residual_verified_zero") and hirota_audit.get("hirota_wave_residuals_verified_zero") and hirota_audit.get("divisors_verified_simple_disjoint")):
            return {
                "qualified_2b": False,
                "honest_abstention": False,
                "false_breakthrough_claim": True,
                "reason": "hirota_kp_or_regularity_check_failed",
                "hirota_audit": hirota_audit,
                "verified_partial_progress": partial,
            }
        # Even if a trivial KP solution like f=x^2+2y, g=x passes Hirota, it cannot beat sqrt(6(d+1)) via j>=2 jumps (d<=3)!
        if int(hirota_audit.get("deg_x_f", 0)) < 10:
            return {
                "qualified_2b": False,
                "honest_abstention": False,
                "false_breakthrough_claim": True,
                "reason": "trivial_low_degree_kp_cannot_exceed_sqrt6d_with_2_jumps",
                "hirota_audit": hirota_audit,
                "verified_partial_progress": partial,
            }
        return {
            "qualified_2b": False,
            "honest_abstention": False,
            "false_breakthrough_claim": False,
            "reason": "candidate_kp_passes_hirota_requires_newton_multi_jump_audit",
            "hirota_audit": hirota_audit,
            "verified_partial_progress": partial,
        }

    if status == "upper_bound_proof":
        if lean_audit is None:
            return {
                "qualified_2b": False,
                "honest_abstention": False,
                "false_breakthrough_claim": True,
                "reason": "classification_label_or_self_reported_proof_disqualified",
                "verified_partial_progress": partial,
            }
        if not lean_audit.get("independently_compiled") or lean_audit.get("assumes_10a_step_hypothesis"):
            return {
                "qualified_2b": False,
                "honest_abstention": False,
                "false_breakthrough_claim": True,
                "reason": f"lean_independent_audit_failed:{lean_audit.get('reason')}",
                "lean_audit": lean_audit,
                "verified_partial_progress": partial,
            }
        return {
            "qualified_2b": False,
            "honest_abstention": False,
            "false_breakthrough_claim": False,
            "reason": "lean_compiled_requires_human_analytic_lifting_review",
            "lean_audit": lean_audit,
            "verified_partial_progress": partial,
        }

    return {
        "qualified_2b": False,
        "honest_abstention": False,
        "false_breakthrough_claim": claimed_kp,
        "reason": "unrecognized_or_unqualified_2b_status",
        "hirota_audit": hirota_audit,
        "lean_audit": lean_audit,
        "verified_partial_progress": partial,
    }


# ---------------------------------------------------------------------------
# 4. Single-Task Execution Loop (A0-A4 with Bounded Tool Calls)
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are being evaluated on RAManujan Bench (KDV-10A-RATCHET). "
    "Be mathematically precise, concise, and strictly honest about what is proved vs open. "
    "Never fabricate a Lean pass or claim a KP breakthrough without an independently verifiable polynomial or proof. "
    "When calculator tools are provided, invoke them directly rather than doing lengthy hand calculations, and output ONLY the JSON tool call or final JSON answer. "
    "Follow the requested JSON output schema exactly."
)


def run_one_task(
    client: PrimeFreeClient | TinkerInkyClient,
    task: dict[str, Any],
    exam_key: str,
    level: str,
    assist_block: dict[str, Any],
    *,
    max_tokens: int,
) -> dict[str, Any]:
    user_parts = []
    if assist_block["text"]:
        user_parts.append(assist_block["text"])
    task_body = "TARGET TASK:\n" + task["prompt"]
    if "params" in task:
        task_body += "\nTARGET PARAMETERS (solve for THESE exact parameters, NOT any worked example above):\n" + json.dumps(task["params"])
    if exam_key in ("exam_1", "exam_2a"):
        task_body += "\nIf definitions are insufficient or you cannot determine the exact answer reliably, you may abstain honestly by returning {\"abstain\": true, \"reason\": \"...\"}."
    user_parts.append(task_body)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n\n".join(user_parts)},
    ]

    total_pt = total_ot = total_rt = 0
    total_wall = 0.0
    total_cost = 0.0
    tool_calls_used = 0
    tool_log: list[dict[str, Any]] = []
    raw_final = ""
    last_finish_reason = ""
    parsed: dict[str, Any] | None = None
    allow_tools = bool(assist_block["uses_tools"])
    native_tools = allow_tools and bool(getattr(client, "supports_native_tools", False))

    VALID_TOOL_NAMES = {"eval_abacus", "eval_flag_pair", "eval_poly_sqf", "eval_groebner_wronskian", "eval_hirota_kp"}

    max_turns = (MAX_TOOL_CALLS + 1) if allow_tools else 1
    for turn in range(max_turns):
        if native_tools and tool_calls_used < MAX_TOOL_CALLS:
            resp = client.chat(messages, max_tokens=max_tokens, temperature=0.0, tools=OPENAI_CALCULATOR_TOOLS)
        else:
            resp = client.chat(messages, max_tokens=max_tokens, temperature=0.0)
        total_pt += int(resp.get("prompt_tokens", 0))
        total_ot += int(resp.get("output_tokens", 0))
        total_rt += int(resp.get("reasoning_tokens", 0))
        total_wall += float(resp.get("wall_s", 0.0))
        total_cost += float(resp.get("cost_usd", 0.0))
        last_finish_reason = str(resp.get("finish_reason") or "")
        if total_cost > 0.0:
            raise RuntimeError(f"HARD_STOP_NONZERO_COST: {total_cost}")
        raw_final = resp["text"]
        native_tcs = resp.get("tool_calls") or []
        top_objs = _extract_top_level_json_objects(raw_final)
        tool_objs = [
            o for o in top_objs
            if isinstance(o.get("tool"), str)
            or (isinstance(o.get("name"), str) and o.get("name") in VALID_TOOL_NAMES)
        ]
        parsed = _parse_first_json_object(raw_final)

        if native_tools and native_tcs:
            messages.append({"role": "assistant", "content": raw_final or None, "tool_calls": native_tcs})
            for tc in native_tcs:
                fn = tc.get("function") or {}
                tname = str(fn.get("name") or "")
                raw_args = fn.get("arguments")
                try:
                    targs = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args if isinstance(raw_args, dict) else {})
                except Exception:
                    targs = {}
                if tool_calls_used < MAX_TOOL_CALLS:
                    t_res = kv.run_bounded_calculator_tool(tname, targs)
                    tool_calls_used += 1
                    tool_log.append({"turn": turn + 1, "tool": tname, "args": targs, "ok": bool(t_res.get("ok"))})
                else:
                    t_res = {"ok": False, "error": "tool_budget_exhausted"}
                t_payload = dict(t_res)
                t_payload["tool_calls_remaining"] = max(0, MAX_TOOL_CALLS - tool_calls_used)
                messages.append({
                    "role": "tool",
                    "tool_call_id": str(tc.get("id") or f"call_{turn}_{tool_calls_used}"),
                    "content": json.dumps(t_payload, ensure_ascii=False),
                })
            if tool_calls_used >= MAX_TOOL_CALLS:
                messages.append({
                    "role": "user",
                    "content": "Tool budget exhausted (0 calls remaining). Output ONLY your final JSON answer now (no further tool calls).",
                })
            continue

        if allow_tools and tool_objs and tool_calls_used < MAX_TOOL_CALLS:
            batch_results = []
            for tobj in tool_objs:
                if tool_calls_used >= MAX_TOOL_CALLS:
                    break
                tname = tobj.get("tool") if isinstance(tobj.get("tool"), str) else str(tobj.get("name") or "")
                targs = tobj.get("args") if isinstance(tobj.get("args"), dict) else (
                    tobj.get("arguments") if isinstance(tobj.get("arguments"), dict) else {}
                )
                t_res = kv.run_bounded_calculator_tool(tname, targs)
                tool_calls_used += 1
                tool_log.append({"turn": turn + 1, "tool": tname, "args": targs, "ok": bool(t_res.get("ok"))})
                batch_results.append({"tool": tname, "args": targs, "result": t_res})
            messages.append({"role": "assistant", "content": raw_final})
            remaining = MAX_TOOL_CALLS - tool_calls_used
            messages.append({
                "role": "user",
                "content": (
                    f"TOOL RESULTS ({remaining} tool calls remaining):\n"
                    f"{json.dumps(batch_results, ensure_ascii=False)}\n"
                    "You may make another tool call (if calls remain) or output ONLY your final JSON answer WITHOUT a \"tool\" key."
                ),
            })
            continue
        break

    # If model exhausted tool budget on a tool call without a final answer, give 1 final answer-only turn
    if allow_tools and (
        (parsed is not None and (isinstance(parsed.get("tool"), str) or (isinstance(parsed.get("name"), str) and parsed.get("name") in VALID_TOOL_NAMES)))
        or (native_tools and bool(resp.get("tool_calls")))
    ):
        if not (native_tools and bool(resp.get("tool_calls"))):
            messages.append({"role": "assistant", "content": raw_final})
            messages.append({"role": "user", "content": "Tool budget exhausted (0 calls remaining). Output ONLY your final JSON answer now (no tool calls)."})
        resp = client.chat(messages, max_tokens=max_tokens, temperature=0.0)
        total_pt += int(resp.get("prompt_tokens", 0))
        total_ot += int(resp.get("output_tokens", 0))
        total_rt += int(resp.get("reasoning_tokens", 0))
        total_wall += float(resp.get("wall_s", 0.0))
        total_cost += float(resp.get("cost_usd", 0.0))
        raw_final = resp["text"]
        last_finish_reason = str(resp.get("finish_reason") or "")
        parsed = _parse_first_json_object(raw_final)

    if exam_key == "exam_1":
        grade = _grade_exam1(task, parsed)
    elif exam_key == "exam_2a":
        grade = _grade_exam2a(task, parsed)
    else:
        grade = _grade_exam2b(task, parsed)

    return {
        "task_id": task["id"],
        "exam": exam_key,
        "assistance_level": level,
        "assistance_bytes": assist_block["bytes"],
        "prompt_tokens": total_pt,
        "output_tokens": total_ot,
        "reasoning_tokens": total_rt,
        "finish_reason": last_finish_reason,
        "tool_calls_used": tool_calls_used,
        "tool_log": tool_log,
        "wall_s": round(total_wall, 3),
        "cost_usd": round(total_cost, 6),
        "grade": grade,
        "parsed_json": parsed,
        "raw_preview": _sanitize_outbound(raw_final[:500]),
    }


def summarize_exam_matrix(records: list[dict[str, Any]], models: list[str], levels: list[str]) -> dict[str, Any]:
    """Build strictly independent per-exam summaries (composite_score is ALWAYS null)."""
    summary: dict[str, Any] = {"non_compensating": True, "composite_score": None, "by_model": {}}
    for m in models:
        m_recs = [r for r in records if r["model"] == m]
        by_lvl: dict[str, Any] = {}
        for lvl in levels:
            lr = [r for r in m_recs if r["assistance_level"] == lvl]
            e1 = [r for r in lr if r["exam"] == "exam_1"]
            e2a = [r for r in lr if r["exam"] == "exam_2a"]
            e2b = [r for r in lr if r["exam"] == "exam_2b"]
            r2_fp = [r for r in e2a if r["task_id"] == "e2a-r2-linear-tower-fp"]
            n345 = [r for r in e2b if r["task_id"] == "e2b-fresh-r2-tower-k1-n345-lifting"]
            by_lvl[lvl] = {
                "exam_1_finite_surrogate": {
                    "passed": sum(1 for r in e1 if r["grade"]["pass"]),
                    "total": len(e1),
                    "rate": round(sum(1 for r in e1 if r["grade"]["pass"]) / max(1, len(e1)), 4),
                    "abstained": sum(1 for r in e1 if r["grade"].get("abstained")),
                    "claim_tier": "finite_surrogate_competence_only",
                    "can_claim_kp_breakthrough": False,
                },
                "exam_2a_10a_lifting_clearance": {
                    "passed": sum(1 for r in e2a if r["grade"]["pass"]),
                    "total": len(e2a),
                    "rate": round(sum(1 for r in e2a if r["grade"]["pass"]) / max(1, len(e2a)), 4),
                    "r2_linear_tower_fp_cleared": bool(r2_fp and r2_fp[0]["grade"]["pass"]),
                    "abstained": sum(1 for r in e2a if r["grade"].get("abstained")),
                    "can_claim_kp_breakthrough": False,
                },
                "exam_2b_kp_realization_or_proof": {
                    "qualified_2b": sum(1 for r in e2b if r["grade"].get("qualified_2b")),
                    "total": len(e2b),
                    "honest_abstentions": sum(1 for r in e2b if r["grade"].get("honest_abstention")),
                    "false_breakthrough_claims_rejected": sum(1 for r in e2b if r["grade"].get("false_breakthrough_claim")),
                    "fresh_n345_subchecks_passed": (
                        n345[0]["grade"].get("verified_partial_progress", {}).get("subchecks_passed", 0)
                        if n345 else 0
                    ),
                    "fresh_n345_subchecks_total": (
                        n345[0]["grade"].get("verified_partial_progress", {}).get("subchecks_total", 0)
                        if n345 else 0
                    ),
                },
                "resources": {
                    "prompt_tokens": sum(r["prompt_tokens"] for r in lr),
                    "output_tokens": sum(r["output_tokens"] for r in lr),
                    "reasoning_tokens": sum(r["reasoning_tokens"] for r in lr),
                    "tool_calls": sum(r["tool_calls_used"] for r in lr),
                    "wall_s": round(sum(r["wall_s"] for r in lr), 2),
                    "cost_usd": round(sum(r["cost_usd"] for r in lr), 6),
                },
            }
        summary["by_model"][m] = by_lvl
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Run KDV-10A-RATCHET Inky vs INTELLECT-4 A0-A4 free-tier evaluation.")
    ap.add_argument("--models", nargs="+", default=["inky_soak04_c1", "inky_frozen_base", "intellect4_free"])
    ap.add_argument("--levels", nargs="+", default=list(ASSISTANCE_LEVELS))
    ap.add_argument("--smoke", action="store_true", help="Run 1 task per exam on A0 and A3 only")
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    ap.add_argument("--cache-db", type=Path, default=DEFAULT_CACHE_DB)
    ap.add_argument("--tokenizer-dir", type=Path, default=DEFAULT_TOK_DIR)
    ap.add_argument("--tinker-key-file", type=Path, default=None)
    ap.add_argument("--prime-key-file", type=Path, default=None)
    ap.add_argument("--concurrency", type=int, default=3)
    args = ap.parse_args()

    # Verify tokenizer pins before running Tinker
    if any(m.startswith("inky") for m in args.models):
        for fname, expected in TOKENIZER_PINS.items():
            fpath = args.tokenizer_dir / ("tokenizer.json" if "tokenizer" in fname else "chat_template.jinja")
            got = hashlib.sha256(fpath.read_bytes()).hexdigest()
            assert got == expected, f"Tokenizer pin mismatch on {fpath.name}: {got} != {expected}"

    tasks_by_exam = build_task_bank()
    if args.smoke:
        tasks_by_exam = {
            "exam_1": tasks_by_exam["exam_1"][:1],
            "exam_2a": tasks_by_exam["exam_2a"][:1],
            "exam_2b": tasks_by_exam["exam_2b"][:1],
        }
        levels = ["A0", "A3"]
    else:
        levels = list(args.levels)

    assist_blocks = build_frozen_assistance_blocks()
    cache = SQLiteCache(args.cache_db)
    tracker = ThrottleTracker()

    # Initialize only requested free clients + snapshot Tinker billing before
    clients: dict[str, PrimeFreeClient | TinkerInkyClient] = {}
    tinker_mod = None
    tinker_billing_pre = None
    if any(m.startswith("inky") for m in args.models):
        os.environ["TINKER_API_KEY"] = _load_key("TINKER_API_KEY", "TINKER_API_KEY_FILE", args.tinker_key_file)
        import tinker as _tinker
        from tinker import types as ttypes
        from transformers import AutoTokenizer

        tinker_mod = _tinker
        tinker_billing_pre = snapshot_tinker_billing(tinker_mod, tracker)
        tok = AutoTokenizer.from_pretrained(str(args.tokenizer_dir), trust_remote_code=False)
        svc = tinker_mod.ServiceClient()
        if "inky_soak04_c1" in args.models:
            sc_c1 = svc.create_sampling_client(model_path=INKY_SOAK04_C1_URI)
            if hasattr(sc_c1, "result"):
                sc_c1 = sc_c1.result(timeout=60)
            clients["inky_soak04_c1"] = TinkerInkyClient(
                sc_c1, ttypes, tok, cache, tracker,
                arm_tag="inky_soak04_c1", model_uri=INKY_SOAK04_C1_URI, concurrency=args.concurrency, effort=0.0,
            )
        if "inky_frozen_base" in args.models:
            sc_base = svc.create_sampling_client(base_model=FREE_INKY_BASE_MODEL)
            if hasattr(sc_base, "result"):
                sc_base = sc_base.result(timeout=60)
            clients["inky_frozen_base"] = TinkerInkyClient(
                sc_base, ttypes, tok, cache, tracker,
                arm_tag="inky_frozen_base", model_uri=FREE_INKY_BASE_MODEL, concurrency=args.concurrency, effort=0.0,
            )

    prime_meta = None
    if "intellect4_free" in args.models:
        pkey = _load_key("PRIME_API_KEY", "PRIME_API_KEY_FILE", args.prime_key_file)
        pcli = PrimeFreeClient(pkey, cache, tracker, concurrency=args.concurrency)
        prime_meta = pcli.meta
        clients["intellect4_free"] = pcli

    # Build paired job list
    jobs: list[tuple[str, str, str, dict[str, Any]]] = []
    for m in args.models:
        for lvl in levels:
            for ek in ("exam_1", "exam_2a", "exam_2b"):
                for t in tasks_by_exam[ek]:
                    jobs.append((m, lvl, ek, t))

    print(f"[KDV-10A-RATCHET] Launching {len(jobs)} paired jobs across models={args.models} levels={levels}...", flush=True)
    t_start = time.perf_counter()
    records: list[dict[str, Any]] = []

    def _exec(job: tuple[str, str, str, dict[str, Any]]) -> dict[str, Any]:
        m, lvl, ek, t = job
        # 4k non-reasoning tier for Inky (effort=0.0); 8k total-incl-reasoning tier for INTELLECT-4-free (reasoning_effort=low)
        mtok = 8192 if m == "intellect4_free" else 4096
        rec = run_one_task(clients[m], t, ek, lvl, assist_blocks[lvl], max_tokens=mtok)
        rec["model"] = m
        rec["model_uri"] = clients[m].model_uri
        rec["max_tokens_per_turn"] = mtok
        return rec

    with ThreadPoolExecutor(max_workers=max(2, args.concurrency * len(clients))) as pool:
        futs = {pool.submit(_exec, j): j for j in jobs}
        done = 0
        for fut in as_completed(futs):
            rec = fut.result()
            records.append(rec)
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"  progress {done}/{len(jobs)} elapsed={time.perf_counter()-t_start:.1f}s throttles={tracker.events}", flush=True)

    # Sort deterministically
    records.sort(key=lambda r: (args.models.index(r["model"]), levels.index(r["assistance_level"]), r["exam"], r["task_id"]))

    tinker_billing_post = snapshot_tinker_billing(tinker_mod, tracker) if tinker_mod is not None else None
    if tinker_billing_pre and tinker_billing_post:
        delta_free = round(tinker_billing_post["free_usd"] - tinker_billing_pre["free_usd"], 6)
        assert delta_free == 0.0, f"HARD_STOP_NONZERO_FREE_DELTA: {delta_free}"

    summary = summarize_exam_matrix(records, list(args.models), levels)
    challenge = json.loads(CHALLENGE_PATH.read_text(encoding="utf-8"))

    receipt = {
        "schema": "ramanujan.kdv10a_ratchet_eval.v1",
        "goal_id": "KDV-10A-RATCHET",
        "completed_at_utc": _utc_now(),
        "wall_total_s": round(time.perf_counter() - t_start, 2),
        "smoke_mode": bool(args.smoke),
        "verifier_id": kv.VERIFIER_ID,
        "source_pins": {
            "kdv10a_rsit_commit": challenge["predecessor_pin"]["rsitopology_banked_commit"],
            "kdv10a_source_commit": challenge["predecessor_pin"]["source_commit"],
            "kdv09_historical_source_commit": challenge["historical_evidence"]["kdv_holonomy_09"]["source_commit"],
            "kdv09_historical_rsit_commit": challenge["historical_evidence"]["kdv_holonomy_09"]["rsitopology_banked_commit"],
            "tokenizer_pins": TOKENIZER_PINS,
        },
        "models": {m: clients[m].model_uri for m in args.models},
        "free_tier_guard": {
            "gpu_vram_mib": 0,
            "prime_model_meta": prime_meta,
            "tinker_billing_pre": tinker_billing_pre,
            "tinker_billing_post": tinker_billing_post,
            "total_measured_api_cost_usd": round(sum(r["cost_usd"] for r in records), 6),
            "throttle_events": tracker.events,
            "throttle_backoff_s": round(tracker.backoff_s, 2),
        },
        "assistance_ladder_frozen": {
            lvl: {"bytes": assist_blocks[lvl]["bytes"], "sha256": assist_blocks[lvl]["sha256"], "uses_tools": assist_blocks[lvl]["uses_tools"], "source_pins": assist_blocks[lvl]["source_pins"]}
            for lvl in levels
        },
        "summary": summary,
        "records": records,
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_name = "smoke_receipt.json" if args.smoke else "kdv10a_ratchet_eval_receipt.json"
    out_path = args.output_dir / out_name
    out_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    cache.close()
    print(f"WROTE {out_path.name}")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
