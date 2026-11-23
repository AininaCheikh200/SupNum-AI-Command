from __future__ import annotations

import json

from supnum_worker.cli import EXIT_ERROR, EXIT_OK, main


def test_version(capsys):
    assert main(["version"]) == EXIT_OK
    assert capsys.readouterr().out.strip()


def test_doctor_json_without_enrollment(tmp_path, capsys):
    code = main(
        [
            "doctor",
            "--data-dir",
            str(tmp_path),
            "--json",
            "--no-log-file",
        ]
    )
    assert code == EXIT_OK
    output = json.loads(capsys.readouterr().out)
    assert output["enrolled"] is False
    assert output["daemon_version"]
    assert output["capabilities"]["execution_ready"] in (True, False)
    assert output["outbox_pending"] == 0


def test_status_when_not_enrolled(tmp_path, capsys):
    code = main(["status", "--data-dir", str(tmp_path), "--json", "--no-log-file"])
    assert code == EXIT_OK
    output = json.loads(capsys.readouterr().out)
    assert output["enrolled"] is False


def test_config_show_does_not_leak_secrets(tmp_path, capsys):
    code = main(
        [
            "config",
            "show",
            "--data-dir",
            str(tmp_path),
            "--hub",
            "https://hub.example.ts.net",
            "--json",
            "--no-log-file",
        ]
    )
    assert code == EXIT_OK
    output = json.loads(capsys.readouterr().out)
    assert output["hub_url"] == "https://hub.example.ts.net"
    assert "credential" not in json.dumps(output)


def test_config_write(tmp_path):
    code = main(
        [
            "config",
            "write",
            "--data-dir",
            str(tmp_path),
            "--hub",
            "https://hub.example.ts.net",
            "--no-log-file",
        ]
    )
    assert code == EXIT_OK
    assert (tmp_path / "config.json").is_file()


def test_run_requires_enrollment(tmp_path, capsys):
    code = main(
        [
            "run",
            "--once",
            "--data-dir",
            str(tmp_path),
            "--hub",
            "https://hub.example.ts.net",
            "--no-log-file",
        ]
    )
    assert code == EXIT_ERROR
    assert "not enrolled" in capsys.readouterr().err.lower()
