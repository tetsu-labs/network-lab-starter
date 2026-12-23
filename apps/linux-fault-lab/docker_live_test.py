"""Opt-in live Docker tests, intended for a disposable Ubuntu runner only."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

import docker_lab as docker
import storage_lab as storage
import faultlab

class DockerLive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("FAULTLAB_LIVE_DOCKER") != "1":
            raise unittest.SkipTest("Explicit opt-in required")
        if not docker.available():
            raise RuntimeError("Local Docker/Compose and pre-pulled image required")

    def test_all_five(self):
        with tempfile.TemporaryDirectory(prefix="faultlab-live-") as tmp:
            for kind in (*docker.KINDS, *storage.DOCKER):
                with self.subTest(kind=kind):
                    session = faultlab.setup(Path(tmp), kind)
                    _, work, meta = faultlab.load(session)
                    try:
                        self.assertFalse(faultlab.check(session)["passed"], kind)
                        if kind in docker.KINDS:
                            if kind == "docker-stop":
                                docker.compose(work, meta, "up", "-d", "--pull", "never", "--no-build")
                            else:
                                (work/"compose.yaml").write_text(json.dumps(docker.config(meta,"docker-stop")))
                                docker.compose(work, meta, "up", "-d", "--pull", "never", "--no-build")
                        else:
                            ident, = docker.ids(meta)
                            self.assertEqual(ident, meta["storage_id"])
                            docker.run("exec",ident,"sh","-ec","rm -f /tmp/cache.bin /tmp/cache-*")
                            self.assertEqual(docker.ids(meta), [ident])
                        deadline = time.monotonic() + 15
                        while not faultlab.check(session)["passed"] and time.monotonic() < deadline:
                            time.sleep(.25)
                        self.assertTrue(faultlab.check(session)["passed"], kind)
                        print(f"{kind}: injected FAIL -> recovered PASS", flush=True)
                    finally:
                        faultlab.cleanup(session)
                        self.assertEqual(docker.ids(meta), [])
                        print(f"{kind}: cleanup PASS", flush=True)

if __name__ == "__main__":
    unittest.main(verbosity=2)
