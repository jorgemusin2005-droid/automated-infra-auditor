"""Audit selected Linux and Docker hardening controls from bounded evidence."""
from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

Status = Literal["pass", "fail", "unknown"]
MAX_BYTES = 1_048_576
LOGGER = logging.getLogger("infra")
KERNEL_CONTROLS = {
    "kernel.randomize_va_space": ("2", "Full ASLR"),
    "kernel.dmesg_restrict": ("1", "Kernel log access restricted"),
    "fs.suid_dumpable": ("0", "Setuid core dumps disabled"),
}
INSPECT_FORMAT = (
    '{"HostConfig":{"Privileged":{{json .HostConfig.Privileged}},'
    '"ReadonlyRootfs":{{json .HostConfig.ReadonlyRootfs}}},'
    '"Config":{"User":{{json .Config.User}}}}'
)


@dataclass(frozen=True)
class Finding:
    target: str
    control: str
    status: Status


def check(target: str, control: str, condition: bool | None) -> Finding:
    status: Status = "unknown" if condition is None else "pass" if condition else "fail"
    return Finding(target, control, status)


def report(evidence: object) -> list[Finding]:
    if not isinstance(evidence, dict):
        raise ValueError("evidence must be an object")
    sysctls, containers = evidence.get("sysctl", {}), evidence.get("containers", [])
    if not isinstance(sysctls, dict) or not isinstance(containers, list):
        raise ValueError("invalid evidence sections")
    findings = []
    for key, (expected, control) in KERNEL_CONTROLS.items():
        value = sysctls.get(key)
        findings.append(check("linux", control, value == expected if isinstance(value, str) else None))
    for index, container in enumerate(containers, 1):
        if not isinstance(container, dict):
            raise ValueError("invalid container evidence")
        host, config = container.get("HostConfig"), container.get("Config")
        if not isinstance(host, dict) or not isinstance(config, dict):
            raise ValueError("expected docker inspect HostConfig and Config")
        target = f"container-{index}"
        for key, expected_flag, control in (
            ("Privileged", False, "Privileged mode disabled"),
            ("ReadonlyRootfs", True, "Read-only root filesystem"),
        ):
            flag = host.get(key)
            findings.append(check(target, control, flag == expected_flag if type(flag) is bool else None))
        user = config.get("User")
        principal = user.split(":", 1)[0] if isinstance(user, str) else None
        nonroot: bool | None
        if principal in ("", "root"):
            nonroot = False
        elif principal and principal.isascii() and principal.isdecimal():
            nonroot = bool(principal.strip("0"))
        else:
            nonroot = None  # Resolving a named image user requires image evidence.
        findings.append(check(target, "Explicit numeric non-root user", nonroot))
    return findings


def collect_linux() -> dict[str, str]:
    evidence = {}
    for key in KERNEL_CONTROLS:
        node = Path("/proc/sys").joinpath(*key.split("."))
        try:
            evidence[key] = node.read_text(encoding="ascii").strip()
        except (OSError, UnicodeError):
            LOGGER.warning(json.dumps({"event": "kernel_evidence_unavailable", "control": key}))
    return evidence


def read_evidence(path: Path) -> object:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("evidence too large")
    return json.loads(raw)


def collect_docker() -> list[object]:
    listing = subprocess.run(
        ["docker", "ps", "--all", "--quiet", "--no-trunc"],
        text=True, capture_output=True, check=True, timeout=20,
    )
    container_ids = listing.stdout.splitlines()
    if len(container_ids) > 512 or any(
        not re.fullmatch(r"[a-f0-9]{64}", container_id) for container_id in container_ids
    ):
        raise ValueError("unexpected Docker container inventory")
    evidence: list[object] = []
    for offset in range(0, len(container_ids), 32):
        batch = container_ids[offset:offset + 32]
        inspected = subprocess.run(
            ["docker", "inspect", "--type", "container", "--format", INSPECT_FORMAT, *batch],
            text=True, capture_output=True, check=True, timeout=20,
        )
        lines = inspected.stdout.splitlines()
        if len(lines) != len(batch):
            raise ValueError("incomplete Docker evidence")
        evidence.extend(json.loads(line) for line in lines)
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--live-linux", action="store_true")
    parser.add_argument("--live-docker", action="store_true")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()
    if args.input and (args.live_linux or args.live_docker):
        parser.error("--input cannot be combined with live collectors")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.live_linux or args.live_docker:
            evidence: object = {
                "sysctl": collect_linux() if args.live_linux else {},
                "containers": collect_docker() if args.live_docker else [],
            }
        else:
            evidence = read_evidence(args.input or Path("examples/evidence.json"))
        findings = report(evidence)
        if args.live_docker and not args.live_linux:
            findings = [item for item in findings if item.target != "linux"]
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        LOGGER.error(json.dumps({"event": "invalid_evidence"}))
        return 2
    if args.format == "json":
        print(json.dumps({"findings": [asdict(item) for item in findings]}, indent=2))
    else:
        print("| Target | Control | Status |\n| --- | --- | --- |")
        for item in findings:
            print(f"| {item.target} | {item.control} | {item.status} |")
    return 1 if any(item.status != "pass" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
