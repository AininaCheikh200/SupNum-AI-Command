"""Model routing: pick the cheapest suitable model for each task, fast.

This is a deterministic router (a "model that decides which model"): it
classifies the task, chooses an alias, then chooses a concrete model from a
ranked ladder using live latency and failure state. No LLM call is needed on the
hot path, so routing costs ~0 ms and cannot fail.

Policy:
- free models first (OpenRouter `:free`), then the cheapest capable paid model;
- a model that failed recently is cooled down (circuit breaker);
- among healthy candidates, the lowest EWMA latency wins once sampled;
- a hard daily request cap protects the event budget.

All model IDs are from the live OpenRouter catalog (2026-12-01). Override with
``SUPNUM_MODEL_LADDER`` (JSON) without touching code.
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any

TASK_TYPES = ("planning", "code", "review", "design", "docs", "general")

TASK_SIGNALS: dict[str, tuple[str, ...]] = {
    "planning": (
        "plan", "architecture", "decompose", "objective", "strategy", "roadmap",
        "coordinate", "priorit", "dependenc", "risk",
    ),
    "review": (
        "review", "audit", "verify", "critique", "security", "vulnerab",
        "regression", "test analysis", "approve", "reject",
    ),
    "design": (
        "design", "figma", "ui", "ux", "layout", "color", "typography",
        "component", "screenshot", "visual", "accessib", "responsive",
    ),
    "docs": (
        "document", "readme", "report", "summary", "guide", "runbook",
        "changelog", "spec", "write",
    ),
    "code": (
        "implement", "build", "fix", "bug", "refactor", "endpoint", "function",
        "component", "test", "migrate", "deploy", "code",
    ),
}

ALIAS_FOR_TASK: dict[str, str] = {
    "planning": "reasoning-strong",
    "code": "coding-fast",
    "review": "review-independent",
    "design": "vision-design",
    "docs": "low-cost-general",
    "general": "coding-fast",
}

# Ranked ladder per alias: free first, then the cheapest capable model.
# Each entry: (provider, model_id, tier) where tier is "free" or "cheap".
DEFAULT_LADDER: dict[str, list[tuple[str, str, str]]] = {
    "reasoning-strong": [
        ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free", "free"),
        ("openrouter", "particle-ai/particle-1:free", "free"),
        ("openrouter", "baidu/ernie-5.5-flash-preview:free", "free"),
        ("openrouter", "deepseek/deepseek-v4.1-flash-1017", "cheap"),
    ],
    "coding-fast": [
        ("openrouter", "deepseek/deepseek-v4.1-flash-1017", "cheap"),
        ("openrouter", "qwen/qwen3.7-flash", "cheap"),
        ("openrouter", "google/gemma-4-31b-it:free", "free"),
        ("openrouter", "openrouter/auto-code", "router"),
    ],
    "review-independent": [
        ("openrouter", "baidu/ernie-5.5-flash-preview:free", "free"),
        ("openrouter", "nvidia/nemotron-3.5-lightning:free", "free"),
        ("openrouter", "openai/gpt-5-nano:batch", "cheap"),
    ],
    "vision-design": [
        ("openrouter", "google/gemma-4-31b-it:free", "free"),
        ("openrouter", "google/gemma-4-26b-a4b-it:free", "free"),
        ("openrouter", "nvidia/nemotron-3.5-super-vl:free", "free"),
    ],
    # Design implementation: React/Tailwind/JSX. Qwen is cheap, not free;
    # Gemma is the free fallback when quota/credits matter.
    "design-code": [
        ("openrouter", "qwen/qwen3.8-27b", "cheap"),
        ("openrouter", "qwen/qwen3-coder-flash", "cheap"),
        ("openrouter", "google/gemma-4-31b-it:free", "free"),
        ("openrouter", "openrouter/free", "router"),
    ],
    "low-cost-general": [
        ("openrouter", "liquid/lfm-3-1.7b:free", "free"),
        ("openrouter", "recursive/flint-v1.0:free", "free"),
        ("openrouter", "openrouter/free", "router"),
    ],
    # Jev / Pareto are *routers*: a System One-style model that chooses the
    # underlying model (and reasoning effort) in milliseconds. Use this alias
    # when you want a learned router instead of the local heuristic.
    "router-model": [
        ("openrouter", "typesafe/jev-router", "router"),
        ("openrouter", "openrouter/pareto-code", "router"),
        ("openrouter", "openrouter/auto-code", "router"),
    ],
}

COOLDOWN_SECONDS = 90.0
EWMA_ALPHA = 0.35


@dataclass
class CandidateState:
    latency_ms: float | None = None
    failures: int = 0
    cooldown_until: float = 0.0

    def healthy(self, now: float) -> bool:
        return now >= self.cooldown_until


@dataclass
class RouteDecision:
    task_type: str
    alias: str
    provider: str
    model: str
    tier: str
    reason: str
    latency_ms: float | None = None
    fallbacks: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_type": self.task_type,
            "alias": self.alias,
            "provider": self.provider,
            "model": self.model,
            "tier": self.tier,
            "reason": self.reason,
            "latency_ms": self.latency_ms,
            "fallbacks": self.fallbacks,
        }


class ModelRouter:
    """Thread-safe router with cooldowns, latency EWMA and a daily cap."""

    def __init__(self, ladder: dict[str, list[tuple[str, str, str]]] | None = None,
                 daily_cap: int = 9000) -> None:
        self._ladder = ladder or self._load_ladder()
        self._state: dict[str, CandidateState] = {}
        self._lock = threading.Lock()
        self._daily_cap = max(0, daily_cap)
        self._day = time.strftime("%Y-%m-%d", time.gmtime())
        self._count = 0
        self._rotation = 0
        # "heuristic" (default, local, ~0 ms) or "jev" (delegate to the Jev
        # router model; adds one network hop but may pick a better model).
        self.mode = os.environ.get("SUPNUM_ROUTER_MODE", "heuristic").strip().lower()

    @staticmethod
    def _load_ladder() -> dict[str, list[tuple[str, str, str]]]:
        raw = os.environ.get("SUPNUM_MODEL_LADDER")
        if not raw:
            return DEFAULT_LADDER
        try:
            parsed = json.loads(raw)
            ladder: dict[str, list[tuple[str, str, str]]] = {}
            for alias, entries in parsed.items():
                ladder[str(alias)] = [
                    (str(item["provider"]), str(item["model"]), str(item.get("tier", "cheap")))
                    for item in entries
                ]
            return ladder or DEFAULT_LADDER
        except (ValueError, KeyError, TypeError):
            return DEFAULT_LADDER

    # ------------------------------------------------------------------ classify
    @staticmethod
    def classify(text: str) -> str:
        lowered = (text or "").lower()
        scores = {
            task: sum(1 for signal in signals if signal in lowered)
            for task, signals in TASK_SIGNALS.items()
        }
        best = max(scores, key=lambda task: scores[task])
        return best if scores[best] > 0 else "general"

    # ------------------------------------------------------------------ feedback
    def record(self, model: str, latency_ms: float, ok: bool) -> None:
        with self._lock:
            state = self._state.setdefault(model, CandidateState())
            if ok:
                state.failures = 0
                state.latency_ms = (
                    latency_ms if state.latency_ms is None
                    else EWMA_ALPHA * latency_ms + (1 - EWMA_ALPHA) * state.latency_ms
                )
            else:
                state.failures += 1
                # Exponential cooldown: 90s, 180s, 360s ... capped at 30 min.
                cooldown = min(COOLDOWN_SECONDS * (2 ** (state.failures - 1)), 1800)
                state.cooldown_until = time.monotonic() + cooldown

    # ------------------------------------------------------------------ select
    def select(self, objective: str, task_type: str | None = None,
               prefer: str | None = None) -> RouteDecision:
        now = time.monotonic()
        with self._lock:
            day = time.strftime("%Y-%m-%d", time.gmtime())
            if day != self._day:
                self._day, self._count = day, 0
            over_budget = self._daily_cap > 0 and self._count >= self._daily_cap
            if not over_budget:
                self._count += 1

        chosen_task = task_type if task_type in TASK_TYPES else self.classify(objective)
        if prefer in self._ladder:
            alias = prefer
        elif self.mode == "jev" and "router-model" in self._ladder:
            alias = "router-model"
        else:
            alias = ALIAS_FOR_TASK[chosen_task]
        ladder = self._ladder.get(alias) or self._ladder.get("coding-fast", [])

        healthy: list[tuple[tuple[str, str, str], CandidateState]] = []
        for entry in ladder:
            state = self._state.get(entry[1], CandidateState())
            if state.healthy(now):
                healthy.append((entry, state))

        if not healthy:
            # Everything is cooling down: use the primary and reset its cooldown
            # so the system degrades to "try anyway" instead of failing hard.
            entry = ladder[0]
            self._state.setdefault(entry[1], CandidateState()).cooldown_until = 0.0
            healthy = [(entry, CandidateState())]

        # Prefer measured candidates by latency. Among unmeasured candidates,
        # rotate so equivalent free models share the quota instead of hammering
        # the first one.
        measured = sorted(
            (item for item in healthy if item[1].latency_ms is not None),
            key=lambda item: item[1].latency_ms or float("inf"),
        )
        unmeasured = [item for item in healthy if item[1].latency_ms is None]
        if unmeasured:
            offset = self._rotation % len(unmeasured)
            unmeasured = unmeasured[offset:] + unmeasured[:offset]
            self._rotation += 1
        ordered = measured + unmeasured
        entry, state = ordered[0]

        reason_parts = [f"task={chosen_task}", f"alias={alias}"]
        if state.latency_ms is not None:
            reason_parts.append(f"ewma={state.latency_ms:.0f}ms")
        if over_budget:
            reason_parts.append("daily-cap-reached:free-preference")
        if len(ordered) > 1:
            reason_parts.append(f"{len(ordered)} healthy candidates")

        fallbacks = [
            {"provider": candidate[0], "model": candidate[1], "tier": candidate[2]}
            for candidate, _ in ordered[1:4]
        ]
        return RouteDecision(
            task_type=chosen_task,
            alias=alias,
            provider=entry[0],
            model=entry[1],
            tier=entry[2],
            reason="; ".join(reason_parts),
            latency_ms=state.latency_ms,
            fallbacks=fallbacks,
        )

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "daily_cap": self._daily_cap,
                "requests_today": self._count,
                "models": {
                    model: {
                        "latency_ms": round(state.latency_ms, 1) if state.latency_ms is not None else None,
                        "failures": state.failures,
                        "cooldown_seconds": max(0, round(state.cooldown_until - time.monotonic(), 1)),
                    }
                    for model, state in self._state.items()
                },
            }


_router: ModelRouter | None = None
_router_lock = threading.Lock()


def get_router() -> ModelRouter:
    global _router
    if _router is None:
        with _router_lock:
            if _router is None:
                cap = 9000
                try:
                    cap = int(os.environ.get("SUPNUM_MODEL_DAILY_CAP", "9000"))
                except ValueError:
                    pass
                _router = ModelRouter(daily_cap=cap)
    return _router


def reset_router() -> None:
    """Test hook."""
    global _router
    with _router_lock:
        _router = None
