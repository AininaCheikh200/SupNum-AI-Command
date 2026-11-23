"""Command-line interface for the SUPNUM worker daemon."""

from __future__ import annotations

import argparse
import getpass
import json
import logging
import os
import signal
import sys
from typing import Any, Dict, List, Optional

from . import __version__
from .api_client import HubAuthError, HubError
from .auth_store import CredentialError, CredentialStore
from .config import ConfigError, WorkerConfig, load_config, write_config
from .daemon import EnrollmentRequired, WorkerDaemon
from .logging_setup import setup_logging
from .platform_info import collect_capabilities, find_docker, find_git, utcnow_iso
from .redaction import redact
from .runtime import DockerRuntime
from .state import Outbox

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NOT_READY = 3


def _common_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--config", help="Path to worker config JSON")
    parser.add_argument("--data-dir", help="Override the worker data directory")
    parser.add_argument("--hub", help="Hub base URL (https://...)")
    parser.add_argument("--name", help="Worker display name")
    parser.add_argument("--log-level", help="DEBUG, INFO, WARNING, ERROR, CRITICAL")
    parser.add_argument("--no-log-file", action="store_true", help="Log to stderr only")
    parser.add_argument(
        "--allow-insecure-http",
        action="store_true",
        help="Allow an http:// hub URL (development/private test only)",
    )
    parser.add_argument(
        "--insecure-tls",
        action="store_true",
        help="Disable TLS certificate verification (development only)",
    )
    parser.add_argument("--json", action="store_true", help="Machine-readable output where supported")
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="supnum-worker",
        description="SUPNUM AI COMMAND distributed worker daemon",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enroll = sub.add_parser("enroll", parents=[_common_parser()], help="Enroll this computer")
    enroll.add_argument("--token", help="One-time enrollment token (or SUPNUM_ENROLLMENT_TOKEN)")
    enroll.add_argument("--write-config", action="store_true", help="Persist the effective config first")

    run = sub.add_parser("run", parents=[_common_parser()], help="Run the worker daemon")
    run.add_argument("--once", action="store_true", help="Run one heartbeat/poll/execute cycle and exit")

    doctor = sub.add_parser("doctor", parents=[_common_parser()], help="Print environment readiness")
    doctor.add_argument(
        "--require-execution",
        action="store_true",
        help=f"Exit {EXIT_NOT_READY} when Docker is not execution-ready",
    )

    sub.add_parser("status", parents=[_common_parser()], help="Show local worker status")

    revoke = sub.add_parser("revoke", parents=[_common_parser()], help="Revoke this worker credential")
    revoke.add_argument(
        "--force-local",
        action="store_true",
        help="Delete the local credential even if the hub cannot confirm revocation",
    )

    config_cmd = sub.add_parser("config", help="Configuration utilities")
    config_sub = config_cmd.add_subparsers(dest="config_action", required=True)
    config_sub.add_parser("show", parents=[_common_parser()], help="Print the effective config (no secrets)")
    config_sub.add_parser("write", parents=[_common_parser()], help="Write the effective config file")

    sub.add_parser("version", help="Print daemon version")
    return parser


def _config_from_args(args: argparse.Namespace, require_hub: bool = True) -> WorkerConfig:
    overrides: Dict[str, Any] = {}
    if getattr(args, "hub", None):
        overrides["hub_url"] = args.hub
    if getattr(args, "name", None):
        overrides["name"] = args.name
    if getattr(args, "data_dir", None):
        overrides["data_dir"] = args.data_dir
    if getattr(args, "log_level", None):
        overrides["log_level"] = args.log_level
    if getattr(args, "allow_insecure_http", False):
        overrides["allow_insecure_http"] = True
    if getattr(args, "insecure_tls", False):
        overrides["verify_tls"] = False
    config = load_config(args.config, overrides=overrides, require_hub=require_hub)
    config.data_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(config.data_dir, 0o700)
    except OSError:
        pass
    return config


def _logger(config: WorkerConfig, args: argparse.Namespace) -> logging.Logger:
    log_file = None if getattr(args, "no_log_file", False) else (config.data_dir / "worker.log")
    level = getattr(args, "log_level", None) or config.log_level
    return setup_logging(level, log_file=log_file)


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, sort_keys=True, default=str))


def _unknown(value: Any) -> str:
    return "unknown" if value is None else str(value)


def cmd_doctor(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=False)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    _logger(config, args)
    runtime = DockerRuntime(config.docker)
    report = collect_capabilities(
        data_dir=config.data_dir,
        docker_binary=config.docker.binary,
        labels=config.labels,
        name=config.name,
        docker_status=runtime.status,
    )
    store = CredentialStore(config.data_dir)
    outbox = Outbox(config.data_dir)
    payload = {
        "daemon_version": __version__,
        "timestamp": utcnow_iso(),
        "config_path": str(config.config_path) if config.config_path else None,
        "data_dir": str(config.data_dir),
        "hub_url": config.hub_url or None,
        "enrolled": store.exists(),
        "outbox_pending": outbox.count(),
        "git": find_git(),
        "docker_binary": find_docker(),
        "capabilities": report.to_wire(),
        "limits": {
            "heartbeat_interval_seconds": config.heartbeat_interval_seconds,
            "poll_interval_seconds": config.poll_interval_seconds,
            "lease_seconds": config.lease_seconds,
            "max_concurrent_jobs": config.max_concurrent_jobs,
        },
    }
    if args.json:
        _print_json(payload)
    else:
        lines = [
            f"SUPNUM worker daemon {__version__}",
            f"Host:            {report.hostname} ({report.os} {report.os_version}, {report.architecture})",
            f"Python:          {report.python_version}",
            f"CPU cores:       {report.cpu_cores} ({_unknown(report.cpu_model)})",
            f"Memory:          {_unknown(report.memory_total_mb)} MB total, {_unknown(report.memory_available_mb)} MB available",
            f"Disk available:  {_unknown(report.disk_available_mb)} MB",
            f"Git:             {_unknown(find_git())}",
            f"Docker CLI:      {_unknown(find_docker())}",
            f"Docker server:   {'ready ' + str(report.docker_version) if report.execution_ready else 'NOT READY'}",
            f"Execution ready: {report.execution_ready}",
            f"Enrolled:        {store.exists()}",
            f"Outbox pending:  {outbox.count()}",
            f"Data directory:  {config.data_dir}",
            f"Config file:     {config.config_path}",
        ]
        if not report.execution_ready and report.docker_error:
            lines.append(f"Docker error:    {report.docker_error}")
        print("\n".join(lines))
    if args.require_execution and not report.execution_ready:
        print(
            "Worker is ONLINE_NOT_EXECUTION_READY: it may enroll and heartbeat but must not "
            "receive execution jobs until Docker is healthy.",
            file=sys.stderr,
        )
        return EXIT_NOT_READY
    return EXIT_OK


def cmd_enroll(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=True)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    _logger(config, args)
    token = args.token or os.environ.get("SUPNUM_ENROLLMENT_TOKEN")
    if not token:
        if sys.stdin.isatty():
            token = getpass.getpass("One-time enrollment token: ")
        if not token:
            print(
                "An enrollment token is required (--token or SUPNUM_ENROLLMENT_TOKEN).",
                file=sys.stderr,
            )
            return EXIT_ERROR
    if args.write_config:
        path = write_config(config, args.config)
        print(f"Wrote config: {path}")
    daemon = WorkerDaemon(config)
    try:
        credentials = daemon.enroll(token)
    except HubAuthError as exc:
        print(f"Enrollment rejected: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except HubError as exc:
        print(f"Enrollment failed: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    if args.json:
        _print_json(
            {
                "worker_id": credentials.worker_id,
                "hub_url": credentials.hub_url,
                "name": credentials.name,
                "enrolled_at": credentials.enrolled_at,
            }
        )
    else:
        print(f"Enrolled worker {credentials.worker_id} with {credentials.hub_url}")
        print(f"Credential stored at {CredentialStore(config.data_dir).path}")
    return EXIT_OK


def cmd_run(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=True)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    logger = _logger(config, args)
    try:
        daemon = WorkerDaemon(config, logger=logger)
    except CredentialError as exc:
        print(f"{exc}\nRun `supnum-worker enroll` first.", file=sys.stderr)
        return EXIT_ERROR
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    def stop_handler(signum, frame):  # noqa: ANN001 - signal signature
        logger.warning("Signal %s received; stopping", signum)
        daemon.request_stop(reason=f"signal {signum}", cancel_job=True)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), stop_handler)
            except (ValueError, OSError):
                pass

    try:
        summary = daemon.run(once=args.once)
    except EnrollmentRequired as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_ERROR
    except HubAuthError as exc:
        print(f"Authentication failed: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        logger.exception("Worker daemon crashed")
        print(f"Worker daemon failed: {redact(exc)}", file=sys.stderr)
        return EXIT_ERROR
    if args.json:
        _print_json(summary.to_dict())
    else:
        print(
            "Worker stopped: "
            f"jobs={summary.jobs_executed} ok={summary.jobs_succeeded} "
            f"failed={summary.jobs_failed} cancelled={summary.jobs_cancelled} "
            f"outbox_pending={summary.outbox_remaining} reason={summary.stop_reason}"
        )
    return EXIT_OK


def cmd_status(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=False)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    store = CredentialStore(config.data_dir)
    if not store.exists():
        payload = {
            "enrolled": False,
            "data_dir": str(config.data_dir),
            "config_path": str(config.config_path) if config.config_path else None,
            "outbox_pending": Outbox(config.data_dir).count(),
        }
        if args.json:
            _print_json(payload)
        else:
            print("Worker is not enrolled.")
            print(f"Data directory: {config.data_dir}")
            print(f"Outbox pending: {payload['outbox_pending']}")
        return EXIT_OK
    try:
        daemon = WorkerDaemon(config)
    except CredentialError as exc:
        print(f"Credential error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    payload = daemon.status_snapshot()
    if args.json:
        _print_json(payload)
    else:
        print(f"Worker:         {payload['worker_id']} ({payload['name']})")
        print(f"Hub:            {payload['hub_url']}")
        print(f"Desired state:  {payload['desired_state']}")
        print(f"Execution ready:{payload['execution_ready']}")
        print(f"Last heartbeat: {_unknown(payload['last_heartbeat_at'])}")
        print(f"Current job:    {payload['current_job']['job_id'] if payload['current_job'] else 'none'}")
        print(f"Outbox pending: {payload['outbox_pending']}")
        print(f"Data directory: {payload['data_dir']}")
    return EXIT_OK


def cmd_revoke(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=True)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    _logger(config, args)
    store = CredentialStore(config.data_dir)
    if not store.exists():
        print("Worker is not enrolled.", file=sys.stderr)
        return EXIT_ERROR
    try:
        daemon = WorkerDaemon(config)
    except CredentialError as exc:
        print(f"Credential error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    try:
        assert daemon.client is not None
        daemon.client.revoke()
    except HubAuthError as exc:
        print(f"Revocation failed: {exc}", file=sys.stderr)
        if not args.force_local:
            print("Local credential kept. Use --force-local only if you accept that the hub may still trust it.", file=sys.stderr)
            return EXIT_ERROR
    except HubError as exc:
        print(f"Revocation request failed: {exc}", file=sys.stderr)
        if not args.force_local:
            print("Local credential kept. Use --force-local only if you accept that the hub may still trust it.", file=sys.stderr)
            return EXIT_ERROR
    store.delete()
    print("Worker credential revoked and removed locally.")
    return EXIT_OK


def cmd_config(args: argparse.Namespace) -> int:
    try:
        config = _config_from_args(args, require_hub=False)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    if args.config_action == "write":
        path = write_config(config, args.config)
        print(f"Wrote config: {path}")
        return EXIT_OK
    payload = config.public_dict()
    payload["daemon_version"] = __version__
    if args.json:
        _print_json(payload)
    else:
        print(json.dumps(payload, indent=2, sort_keys=True))
    return EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return EXIT_OK
    if args.command == "doctor":
        return cmd_doctor(args)
    if args.command == "enroll":
        return cmd_enroll(args)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "status":
        return cmd_status(args)
    if args.command == "revoke":
        return cmd_revoke(args)
    if args.command == "config":
        return cmd_config(args)
    parser.error(f"unknown command {args.command}")
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
