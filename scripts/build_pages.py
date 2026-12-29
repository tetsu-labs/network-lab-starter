"""Create a static Pages release from tracked application files only."""
from pathlib import Path
from shutil import copytree, copyfile
from zipfile import ZipFile, ZIP_DEFLATED
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
def build(destination):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError("Use a new output directory to avoid overwriting files")
    copytree(ROOT / "dist", destination, ignore=lambda _, names: {n for n in names if n.startswith(".")})
    quest = destination / "it-quest"
    quest.mkdir()
    original = ROOT / "apps/it-quest/IT_QUEST_v2.6.6.html"
    copyfile(original, quest / "index.html")
    lab = destination / "linux-fault-lab"
    lab.mkdir()
    copyfile(ROOT / "pages/linux-fault-lab/index.html", lab / "index.html")
    source = ROOT / "apps/linux-fault-lab"
    # Distribute only the tracked source-shaped files, not sessions or local evidence.
    names = ["faultlab.py", "assessment.py", "chain_lab.py", "dns_lab.py", "docker_lab.py",
             "evidence.py", "verification.py", "evidence_signature.py", "trial-schema.json", "lab_service.py", "multi_lab.py", "resource_lab.py", "storage_lab.py",
             "README.md", "INTEGRATION.md", "assessment-evidence-template.md"]
    with ZipFile(lab / "Linux_Fault_Lab_v0.10.zip", "w", ZIP_DEFLATED) as z:
        for name in names:
            z.write(source / name, "linux-fault-lab/" + name)
    (destination / ".nojekyll").touch()
    assert (quest / "index.html").read_bytes() == original.read_bytes()
    with ZipFile(lab / "Linux_Fault_Lab_v0.10.zip") as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == sorted("linux-fault-lab/" + n for n in names)
    assert (destination / "index.html").read_bytes() == (ROOT / "dist/index.html").read_bytes()
    print("PASS: NETLAB root preserved, IT QUEST byte-identical, Fault Lab ZIP verified")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/build_pages.py NEW_OUTPUT_DIR")
    build(sys.argv[1])
