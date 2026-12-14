import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import doctor


class AuditRegressions(unittest.TestCase):
    def test_command_lookup_ignores_relative_paths_and_unexpected_tools(self):
        with TemporaryDirectory() as directory:
            executable = Path(directory) / "aws.exe"
            executable.touch()
            with patch("doctor.os.access", return_value=True):
                self.assertIsNone(doctor.probe_executable("aws", "." + os.pathsep + "tools", True))
                self.assertIsNone(doctor.probe_executable("other", directory, True))
                self.assertEqual(doctor.probe_executable("aws", directory, True), str(executable))

    def test_truncated_output_cannot_be_treated_as_complete_evidence(self):
        result = subprocess.CompletedProcess([], 0, stdout="x" * 16001, stderr="")
        with patch("doctor.probe_executable", return_value="fixture"), patch(
            "doctor.subprocess.run", return_value=result
        ) as run:
            probe = doctor.command(["docker", "version"])
        self.assertEqual(probe["status"], "UNKNOWN")
        self.assertTrue(probe["truncated"])
        self.assertEqual(run.call_args.args[0], ["fixture", "version"])
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_bounded_log_and_error_position(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "events.jsonl"
            file.write_bytes(b'{}\ninvalid\n')
            with self.assertRaisesRegex(ValueError, "line 2"):
                doctor.analyze(file)
            with patch("doctor.LOG_LIMIT", 4), self.assertRaisesRegex(ValueError, "exceeds"):
                doctor.analyze(file)
