#!/usr/bin/env python3
"""Print the exact same-Wi-Fi setup for serving workers from this machine.

Usage:
    python scripts/check_network.py
    python scripts/check_network.py --port 8787 --token <enroll-token>
"""

from __future__ import annotations

import argparse
import platform
import socket
import urllib.error
import urllib.request


def lan_ips() -> list[str]:
    ips: set[str] = set()
    # The UDP connect trick discovers the outbound interface address without
    # sending any packets.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = info[4][0]
            if not address.startswith("127."):
                ips.add(address)
    except OSError:
        pass
    return sorted(ips)


def probe(url: str) -> str:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return f"OK {response.status} {response.read(120).decode('utf-8', 'replace')}"
    except urllib.error.HTTPError as exc:
        return f"HTTP {exc.code} (bridge is up but rejected the path)"
    except Exception as exc:  # noqa: BLE001 - CLI
        return f"unreachable: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--token", default="<ENROLLMENT_TOKEN>")
    args = parser.parse_args()

    ips = lan_ips()
    print("SUPNUM same-Wi-Fi network check")
    print(f"Host: {socket.gethostname()} ({platform.system()} {platform.release()})")
    print("")
    if not ips:
        print("No LAN IP detected. Connect to Wi-Fi/Ethernet and retry.")
    for ip in ips:
        print(f"LAN IP:        {ip}")
        print(f"Bridge URL:    http://{ip}:{args.port}")
        print(f"Health check:  {probe(f'http://{ip}:{args.port}/health')}")
        print(
            "Worker enroll: supnum-worker enroll "
            f"--hub http://{ip}:{args.port} --token {args.token} --allow-insecure-http"
        )
        print("")

    print("On the hub (Windows, once, as Administrator):")
    print(
        f'  New-NetFirewallRule -DisplayName "SUPNUM Bridge {args.port}" '
        f"-Direction Inbound -Protocol TCP -LocalPort {args.port} "
        "-Action Allow -Profile Private"
    )
    print("")
    print("Start the bridge bound to all interfaces:")
    print(f"  uvicorn app.main:app --host 0.0.0.0 --port {args.port}")
    print("")
    print("If this is WSL2, other machines cannot reach it directly — see")
    print("docs/networking-and-resilience.md (portproxy or Tailscale).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
