import unittest
from unittest.mock import Mock, patch

from docker_checks import docker_status


class DockerStatusTests(unittest.TestCase):
    @patch.dict("os.environ", {"DOCKER_HOST": "tcp://remote", "DOCKER_CONTEXT": "production"})
    def test_local_engine_and_container_state(self):
        command = Mock(side_effect=[
            {"status": "OK", "detail": "28.5.1\n"},
            {"status": "OK", "detail": f"{'a' * 64} running unhealthy\n{'b' * 64} exited \n"},
        ])
        result = docker_status("wsl", command)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["containers"][0]["health"], "unhealthy")
        self.assertIsNone(result["containers"][1]["health"])
        for call in command.call_args_list:
            self.assertEqual(call.args[0][:3], ["docker", "--host", "unix:///var/run/docker.sock"])
            self.assertNotIn("DOCKER_CONTEXT", call.kwargs["env"])
            self.assertNotIn("DOCKER_HOST", call.kwargs["env"])

    def test_engine_unavailable_stops_before_listing(self):
        command = Mock(return_value={"status": "UNKNOWN", "detail": "private path"})
        result = docker_status("windows", command)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertNotIn("private path", str(result))
        command.assert_called_once()

    def test_no_containers_distinguished_from_bad_output(self):
        for listing, status, rows in (("", "OK", []), ("truncated", "UNKNOWN", None)):
            with self.subTest(listing=listing):
                command = Mock(side_effect=[
                    {"status": "OK", "detail": "28.5.1"},
                    {"status": "OK", "detail": listing},
                ])
                result = docker_status("linux", command)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["containers"], rows)
