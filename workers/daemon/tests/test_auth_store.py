from __future__ import annotations

import json
import platform

import pytest

from supnum_worker.auth_store import (
    CredentialError,
    CredentialStore,
    dpapi_protect,
    dpapi_unprotect,
    new_credentials,
)


def test_store_roundtrip(tmp_path):
    store = CredentialStore(tmp_path)
    credentials = new_credentials("wrk_1", "super-secret-credential", "https://hub.example", "pc")
    store.save(credentials)
    loaded = store.load()
    assert loaded.worker_id == "wrk_1"
    assert loaded.credential == "super-secret-credential"
    assert loaded.hub_url == "https://hub.example"


def test_credential_is_not_stored_in_plaintext(tmp_path):
    store = CredentialStore(tmp_path)
    store.save(new_credentials("wrk_1", "super-secret-credential", "https://hub.example"))
    raw = store.path.read_text(encoding="utf-8")
    assert "super-secret-credential" not in raw
    envelope = json.loads(raw)
    assert envelope["version"] == 1
    assert envelope["protection"] in ("dpapi-v1", "plain-v1")


def test_delete_and_missing(tmp_path):
    store = CredentialStore(tmp_path)
    with pytest.raises(CredentialError):
        store.load()
    store.save(new_credentials("wrk_1", "secret-value", "https://hub.example"))
    assert store.delete() is True
    assert store.delete() is False
    assert not store.exists()


def test_corrupt_file_is_rejected(tmp_path):
    store = CredentialStore(tmp_path)
    store.path.write_text("{not json", encoding="utf-8")
    with pytest.raises(CredentialError):
        store.load()


@pytest.mark.skipif(platform.system() != "Windows", reason="DPAPI is Windows-only")
def test_dpapi_roundtrip():
    data = b"a credential that must stay secret"
    protected = dpapi_protect(data)
    assert data not in protected
    assert dpapi_unprotect(protected) == data


def test_redactor_hides_loaded_credential(tmp_path):
    store = CredentialStore(tmp_path)
    store.save(new_credentials("wrk_1", "another-secret", "https://hub.example"))
    redactor = store.redactor()
    assert "another-secret" not in redactor.redact("token=another-secret")
