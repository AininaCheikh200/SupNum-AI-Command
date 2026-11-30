from __future__ import annotations

import json

import pytest

from supnum_worker.config import (
    ConfigError,
    env_overrides,
    load_config,
    write_config,
)


def test_http_hub_requires_explicit_opt_in(tmp_path):
    env = {"SUPNUM_WORKER_DATA_DIR": str(tmp_path)}
    with pytest.raises(ConfigError):
        load_config(None, overrides={"hub_url": "http://hub.local"}, environ=env)
    config = load_config(
        None,
        overrides={"hub_url": "http://hub.local", "allow_insecure_http": True},
        environ=env,
    )
    assert config.hub_url == "http://hub.local"


def test_https_is_default(tmp_path):
    config = load_config(
        None,
        overrides={"hub_url": "https://hub.example.ts.net"},
        environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
    )
    assert config.verify_tls is True
    assert config.max_concurrent_jobs == 1


def test_embedded_credentials_rejected(tmp_path):
    with pytest.raises(ConfigError):
        load_config(
            None,
            overrides={"hub_url": "https://user:pass@hub.example"},
            environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"heartbeat_interval_seconds": 1},
        {"poll_interval_seconds": 0},
        {"lease_seconds": 10},
        {"heartbeat_interval_seconds": 100, "lease_seconds": 90},
        {"max_concurrent_jobs": 2},
        {"name": "bad name with spaces"},
        {"artifact_max_bytes": 10, "artifact_inline_max_bytes": 20},
        {"log_level": "LOUD"},
    ],
)
def test_invalid_settings_rejected(tmp_path, overrides):
    values = {"hub_url": "https://hub.example"}
    values.update(overrides)
    with pytest.raises(ConfigError):
        load_config(None, overrides=values, environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)})


def test_docker_network_requires_opt_in(tmp_path):
    with pytest.raises(ConfigError):
        load_config(
            None,
            overrides={
                "hub_url": "https://hub.example",
                "docker": {"network_mode": "bridge"},
            },
            environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
        )
    config = load_config(
        None,
        overrides={
            "hub_url": "https://hub.example",
            "docker": {"network_mode": "bridge", "allow_network_jobs": True},
        },
        environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
    )
    assert config.docker.network_mode == "bridge"


def test_env_overrides_parse_types():
    values = env_overrides(
        {
            "SUPNUM_WORKER_HUB_URL": "https://hub.example",
            "SUPNUM_WORKER_VERIFY_TLS": "false",
            "SUPNUM_WORKER_POLL_SECONDS": "7",
            "SUPNUM_WORKER_DOCKER_IMAGE": "image:tag",
        }
    )
    assert values["verify_tls"] is False
    assert values["poll_interval_seconds"] == 7
    assert values["docker"]["default_image"] == "image:tag"


def test_config_file_roundtrip(tmp_path):
    config = load_config(
        None,
        overrides={
            "hub_url": "https://hub.example",
            "name": "worker-01",
            "data_dir": str(tmp_path / "data"),
        },
        environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path / "data")},
    )
    path = write_config(config, tmp_path / "config.json")
    assert path.is_file()
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert "credential" not in raw
    loaded = load_config(path, environ={})
    assert loaded.hub_url == "https://hub.example"
    assert loaded.name == "worker-01"


def test_missing_explicit_config_is_an_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.json", environ={})


def test_labels_must_be_an_object(tmp_path):
    with pytest.raises(ConfigError, match="labels must be an object"):
        load_config(
            None,
            overrides={"hub_url": "https://hub.example", "labels": ["a", "b"]},
            environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
        )


def test_label_scalars_are_normalised(tmp_path):
    config = load_config(
        None,
        overrides={
            "hub_url": "https://hub.example",
            "labels": {"gpu": False, "zone": 2, "owner": "team-b"},
        },
        environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
    )
    assert config.labels == {"gpu": "false", "zone": "2", "owner": "team-b"}


def test_require_hub_false_allows_unenrolled_doctor(tmp_path):
    config = load_config(
        None,
        overrides={"data_dir": str(tmp_path)},
        environ={"SUPNUM_WORKER_DATA_DIR": str(tmp_path)},
        require_hub=False,
    )
    assert config.hub_url == ""
