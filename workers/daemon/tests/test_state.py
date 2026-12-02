from __future__ import annotations

from supnum_worker.state import DaemonState, Outbox, OutboxItem, StateStore


def test_state_roundtrip(tmp_path):
    store = StateStore(tmp_path)
    store.load()
    store.set_worker_id("wrk_1")
    store.mark_heartbeat()
    store.set_desired_state("pause")
    store.set_current_job({"job_id": "job-1", "lease_token": "lease-1"})
    reloaded = StateStore(tmp_path)
    state = reloaded.load()
    assert state.worker_id == "wrk_1"
    assert state.desired_state == "pause"
    assert state.current_job["job_id"] == "job-1"
    assert state.last_heartbeat_at


def test_corrupt_state_is_recovered(tmp_path):
    (tmp_path / "state.json").write_text("garbage", encoding="utf-8")
    store = StateStore(tmp_path)
    state = store.load()
    assert isinstance(state, DaemonState)
    assert state.worker_id is None
    assert (tmp_path / "state.corrupt").exists()


def test_completed_jobs_are_bounded(tmp_path):
    store = StateStore(tmp_path)
    store.load()
    for index in range(250):
        store.mark_completed(f"job-{index}")
    assert len(store.state.completed_job_ids) == 200
    assert store.was_completed("job-249")


def test_outbox_enqueue_list_remove(tmp_path):
    outbox = Outbox(tmp_path)
    item = OutboxItem(
        kind="complete",
        job_id="job/1",
        lease_token="lease",
        idempotency_key="idem",
        payload={"status": "succeeded"},
    )
    outbox.enqueue(item)
    assert outbox.count() == 1
    pending = outbox.list_pending()
    assert pending[0].job_id == "job/1"
    assert pending[0].payload["status"] == "succeeded"
    outbox.remove(pending[0])
    assert outbox.count() == 0


def test_outbox_records_attempt_and_backoff(tmp_path):
    outbox = Outbox(tmp_path)
    item = OutboxItem(
        kind="fail",
        job_id="job-2",
        lease_token="lease",
        idempotency_key="idem",
        payload={"code": "WORKER_RESTARTED"},
    )
    outbox.enqueue(item)
    loaded = outbox.list_pending()[0]
    assert outbox.is_due(loaded)
    outbox.record_attempt(loaded, "hub down")
    reloaded = outbox.list_pending()[0]
    assert reloaded.attempts == 1
    assert reloaded.next_attempt_at is not None
    assert not outbox.is_due(reloaded)


def test_outbox_paths_do_not_collide_after_sanitising(tmp_path):
    outbox = Outbox(tmp_path)
    first = OutboxItem(
        kind="complete",
        job_id="job:a",
        lease_token="lease-a",
        idempotency_key="idem-a",
        payload={"job": "a"},
    )
    second = OutboxItem(
        kind="complete",
        job_id="job_a",
        lease_token="lease-b",
        idempotency_key="idem-b",
        payload={"job": "b"},
    )
    outbox.enqueue(first)
    outbox.enqueue(second)
    assert outbox.count() == 2
    assert {item.payload["job"] for item in outbox.list_pending()} == {"a", "b"}


def test_outbox_removes_only_the_target_job(tmp_path):
    outbox = Outbox(tmp_path)
    first = OutboxItem(
        kind="fail",
        job_id="job:a",
        lease_token="lease-a",
        idempotency_key="idem-a",
        payload={},
    )
    second = OutboxItem(
        kind="fail",
        job_id="job_a",
        lease_token="lease-b",
        idempotency_key="idem-b",
        payload={},
    )
    outbox.enqueue(first)
    outbox.enqueue(second)
    outbox.remove(first)
    remaining = outbox.list_pending()
    assert [item.job_id for item in remaining] == ["job_a"]


def test_outbox_quarantines_corrupt_entries(tmp_path):
    outbox = Outbox(tmp_path)
    outbox.directory.mkdir(parents=True)
    (outbox.directory / "broken.json").write_text("nope", encoding="utf-8")
    assert outbox.list_pending() == []
    assert (outbox.directory / "broken.corrupt").exists()
