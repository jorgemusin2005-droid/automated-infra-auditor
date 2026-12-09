import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from main import collect_docker, read_evidence, report


class AuditTest(unittest.TestCase):
    def test_fixture(self) -> None:
        findings = report(read_evidence(Path("examples/evidence.json")))
        self.assertEqual(6, len(findings))
        self.assertEqual(["fail"], [item.status for item in findings if item.status != "pass"])

    def test_missing_evidence(self) -> None:
        self.assertTrue(all(item.status == "unknown" for item in report({})))

    def test_numeric_user(self) -> None:
        for user, expected in (("000:0", "fail"), ("65532", "pass"), ("node", "unknown")):
            evidence = {"containers": [{"HostConfig": {}, "Config": {"User": user}}]}
            self.assertEqual(expected, report(evidence)[-1].status)

    def test_docker_collector_only_reads_required_fields(self) -> None:
        container_id = "a" * 64
        listing = subprocess.CompletedProcess([], 0, stdout=container_id + "\n")
        payload = '{"HostConfig":{"Privileged":false,"ReadonlyRootfs":true},"Config":{"User":"1000"}}'
        inspection = subprocess.CompletedProcess([], 0, stdout=payload + "\n")
        with patch("main.subprocess.run", side_effect=[listing, inspection]) as docker:
            evidence = collect_docker()
        self.assertEqual(1, len(evidence))
        command = docker.call_args.args[0]
        self.assertEqual(["docker", "inspect", "--type", "container"], command[:4])
        self.assertEqual(container_id, command[-1])
