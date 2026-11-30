"""Secure storage for the worker credential.

Windows uses DPAPI (per-user, no reusable key on disk). POSIX uses a 0600 file
because no standard-library secret service exists; the installer is responsible
for a dedicated service account. The raw credential is never logged or placed
in the config file.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import platform
import stat
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .redaction import SecretRedactor

_DPAPI_PREFIX = "dpapi-v1"
_PLAIN_PREFIX = "plain-v1"
_ENTROPY = b"SUPNUM-AI-COMMAND-WORKER-CREDENTIAL-V1"


class CredentialError(RuntimeError):
    pass


@dataclass
class Credentials:
    worker_id: str
    credential: str
    hub_url: str
    name: str = ""
    enrolled_at: str = ""
    credential_expires_at: Optional[str] = None

    def to_secret_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def redacted(self) -> Dict[str, Any]:
        data = asdict(self)
        data["credential"] = "[REDACTED]"
        return data


def credentials_path(data_dir: os.PathLike[str] | str) -> Path:
    return Path(data_dir) / "credentials.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


# --------------------------------------------------------------------------- DPAPI
def _dpapi_available() -> bool:
    return platform.system().lower().startswith("win")


def _blob(data: bytes):
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data)
    blob = DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    return buffer, blob


def _dpapi_call(data: bytes, protect: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    entropy_buffer, entropy = _blob(_ENTROPY)
    in_buffer, blob_in = _blob(data)
    out = DATA_BLOB()
    if protect:
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            "SUPNUM worker credential",
            ctypes.byref(entropy),
            None,
            None,
            0x1,  # CRYPTPROTECT_UI_FORBIDDEN
            ctypes.byref(out),
        )
        operation = "CryptProtectData"
    else:
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            ctypes.byref(entropy),
            None,
            None,
            0x1,
            ctypes.byref(out),
        )
        operation = "CryptUnprotectData"
    if not ok:
        raise CredentialError(f"{operation} failed (error {ctypes.GetLastError()})")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def dpapi_protect(data: bytes) -> bytes:
    if not _dpapi_available():
        raise CredentialError("DPAPI is only available on Windows")
    return _dpapi_call(data, protect=True)


def dpapi_unprotect(data: bytes) -> bytes:
    if not _dpapi_available():
        raise CredentialError("DPAPI is only available on Windows")
    return _dpapi_call(data, protect=False)


# --------------------------------------------------------------------------- store
class CredentialStore:
    def __init__(self, data_dir: os.PathLike[str] | str, logger: Optional[logging.Logger] = None) -> None:
        self.data_dir = Path(data_dir)
        self.path = credentials_path(self.data_dir)
        self.logger = logger or logging.getLogger("supnum_worker.credentials")

    def exists(self) -> bool:
        return self.path.is_file()

    def save(self, credentials: Credentials) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        raw = json.dumps(credentials.to_secret_dict(), separators=(",", ":")).encode("utf-8")
        if _dpapi_available():
            protection = _DPAPI_PREFIX
            payload = base64.b64encode(dpapi_protect(raw)).decode("ascii")
        else:
            protection = _PLAIN_PREFIX
            payload = base64.b64encode(raw).decode("ascii")
            self.logger.warning(
                "Storing worker credential in a 0600 file (no OS secret store on this platform)"
            )
        envelope = {"version": 1, "protection": protection, "payload": payload}
        self._atomic_write(json.dumps(envelope, indent=2).encode("utf-8"))
        self._restrict_permissions()

    def load(self) -> Credentials:
        if not self.path.is_file():
            raise CredentialError(f"worker is not enrolled: {self.path} does not exist")
        try:
            envelope = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CredentialError(f"cannot read credential file: {exc}") from exc
        if not isinstance(envelope, dict) or envelope.get("version") != 1:
            raise CredentialError("unsupported credential file format")
        protection = envelope.get("protection")
        try:
            payload = base64.b64decode(envelope.get("payload", ""), validate=True)
        except (ValueError, TypeError) as exc:
            raise CredentialError("credential payload is corrupted") from exc
        if protection == _DPAPI_PREFIX:
            if not _dpapi_available():
                raise CredentialError("credential was protected with DPAPI and cannot be read here")
            raw = dpapi_unprotect(payload)
        elif protection == _PLAIN_PREFIX:
            raw = payload
        else:
            raise CredentialError(f"unknown credential protection: {protection!r}")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CredentialError("credential contents are corrupted") from exc
        required = ("worker_id", "credential", "hub_url")
        if not all(isinstance(data.get(key), str) and data.get(key) for key in required):
            raise CredentialError("credential file is missing required fields")
        return Credentials(
            worker_id=data["worker_id"],
            credential=data["credential"],
            hub_url=data["hub_url"],
            name=str(data.get("name") or ""),
            enrolled_at=str(data.get("enrolled_at") or ""),
            credential_expires_at=data.get("credential_expires_at"),
        )

    def delete(self) -> bool:
        try:
            self.path.unlink()
            return True
        except FileNotFoundError:
            return False

    def redactor(self) -> SecretRedactor:
        redactor = SecretRedactor()
        try:
            redactor.add(self.load().credential)
        except CredentialError:
            pass
        return redactor

    def is_expired(self) -> bool:
        """Return True if the stored credential has expired."""
        try:
            creds = self.load()
            if creds.credential_expires_at is None:
                return False
            expires = datetime.fromisoformat(creds.credential_expires_at.replace("Z", "+00:00"))
            return datetime.now(timezone.utc) >= expires
        except CredentialError:
            return True  # Treat missing/unreadable as expired

    def expires_soon(self, within: timedelta = timedelta(hours=24)) -> bool:
        """Return True if the credential expires within the given window."""
        try:
            creds = self.load()
            if creds.credential_expires_at is None:
                return False
            expires = datetime.fromisoformat(creds.credential_expires_at.replace("Z", "+00:00"))
            return datetime.now(timezone.utc) + within >= expires
        except CredentialError:
            return False

    def get_expiry_info(self) -> dict:
        """Return expiry information for logging/status."""
        try:
            creds = self.load()
            if creds.credential_expires_at is None:
                return {"configured": False}
            expires = datetime.fromisoformat(creds.credential_expires_at.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            remaining = expires - now
            return {
                "configured": True,
                "expires_at": creds.credential_expires_at,
                "remaining_seconds": int(remaining.total_seconds()),
                "is_expired": remaining <= timedelta(0),
                "expires_soon_24h": remaining <= timedelta(hours=24),
            }
        except CredentialError:
            return {"configured": False, "error": "credential file missing or unreadable"}

    def _atomic_write(self, data: bytes) -> None:
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)

    def _restrict_permissions(self) -> None:
        try:
            if platform.system().lower().startswith("win"):
                # DPAPI protects the payload; still remove inherited access for other users
                # where icacls is available. Failure is non-fatal and logged.
                import subprocess

                username = os.environ.get("USERNAME")
                if username:
                    subprocess.run(
                        ["icacls", str(self.path), "/inheritance:r", "/grant:r", f"{username}:F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=10,
                        check=False,
                    )
            else:
                os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)
        except Exception as exc:  # pragma: no cover - platform dependent
            self.logger.warning("Could not tighten credential file permissions: %s", exc)


def new_credentials(
    worker_id: str,
    credential: str,
    hub_url: str,
    name: str = "",
    credential_expires_at: Optional[str] = None,
) -> Credentials:
    return Credentials(
        worker_id=worker_id,
        credential=credential,
        hub_url=hub_url,
        name=name,
        enrolled_at=_now_iso(),
        credential_expires_at=credential_expires_at,
    )
