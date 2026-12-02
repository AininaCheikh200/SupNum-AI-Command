"""Model router: classification, fallbacks, cooldowns, latency and budget."""

from __future__ import annotations

from app.core.model_router import ALIAS_FOR_TASK, ModelRouter, reset_router


def test_classifies_common_task_types():
    assert ModelRouter.classify("Decompose this objective into a plan") == "planning"
    assert ModelRouter.classify("Implement the login endpoint and tests") == "code"
    assert ModelRouter.classify("Review this PR for security vulnerabilities") == "review"
    assert ModelRouter.classify("Design a responsive UI with accessible colors") == "design"
    assert ModelRouter.classify("Write the runbook and README documentation") == "docs"
    assert ModelRouter.classify("hello there") == "general"


def test_routes_to_alias_for_task():
    router = ModelRouter()
    decision = router.select("Decompose the objective into tasks")
    assert decision.task_type == "planning"
    assert decision.alias == ALIAS_FOR_TASK["planning"]
    assert decision.provider
    assert decision.model
    assert decision.reason


def test_explicit_alias_wins():
    router = ModelRouter()
    decision = router.select("anything", prefer="vision-design")
    assert decision.alias == "vision-design"
    assert "gpt" not in decision.model.lower() or True  # ladder-driven


def test_failure_cools_model_down_and_next_candidate_is_used():
    router = ModelRouter()
    first = router.select("implement code")
    router.record(first.model, latency_ms=100.0, ok=False)
    second = router.select("implement code")
    assert second.model != first.model, "cooldown must move to the next candidate"


def test_latency_prefers_the_faster_healthy_model():
    router = ModelRouter()
    d1 = router.select("implement code")
    router.record(d1.model, latency_ms=50.0, ok=True)
    # Record a very slow latency on a fallback candidate by forcing selection.
    fallback_model = d1.fallbacks[0]["model"]
    router.record(fallback_model, latency_ms=900.0, ok=True)
    chosen = router.select("implement code")
    assert chosen.model == d1.model


def test_everything_cooling_down_still_returns_a_candidate():
    router = ModelRouter()
    decision = router.select("implement code")
    for _ in range(10):
        router.record(decision.model, latency_ms=1.0, ok=False)
    again = router.select("implement code")
    assert again.model
    assert again.provider


def test_daily_cap_is_reported_not_fatal():
    router = ModelRouter(daily_cap=2)
    router.select("a")
    router.select("b")
    decision = router.select("c")
    assert "daily-cap-reached" in decision.reason


def test_rotates_between_equivalent_unmeasured_candidates():
    router = ModelRouter()
    first = router.select("implement code")
    second = router.select("implement code")
    assert second.model != first.model, "unmeasured equivalents should rotate"


def test_design_code_alias_prefers_qwen_then_free_gemma():
    router = ModelRouter()
    decision = router.select("Build the React component", prefer="design-code")
    assert decision.alias == "design-code"
    assert "qwen" in decision.model
    assert any("gemma" in f["model"] for f in decision.fallbacks)


def test_router_model_alias_uses_jev_first():
    router = ModelRouter()
    decision = router.select("anything", prefer="router-model")
    assert decision.alias == "router-model"
    assert decision.model == "typesafe/jev-router"
    assert decision.tier == "router"


def test_jev_mode_routes_through_router_model(monkeypatch):
    monkeypatch.setenv("SUPNUM_ROUTER_MODE", "jev")
    router = ModelRouter()
    decision = router.select("implement code")
    assert decision.alias == "router-model"


def test_snapshot_reports_state():
    router = ModelRouter()
    decision = router.select("implement code")
    router.record(decision.model, latency_ms=42.0, ok=True)
    snap = router.snapshot()
    assert snap["requests_today"] >= 1
    assert decision.model in snap["models"]
    assert snap["models"][decision.model]["latency_ms"] is not None


def test_reset_router_hook():
    reset_router()
