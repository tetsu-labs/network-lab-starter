"""Build a deterministic local NETLAB source package. No publication or user data."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DOCS = ("docs/netlab-user-guide.md", "docs/practical-curriculum.md", "docs/ccna-coverage.md", "docs/releases/rc1-checklist.md")
def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)
def source_files():
    if git("status", "--porcelain", "--untracked-files=no").strip():
        raise ValueError("Tracked files modified; commit the source before packaging")
    revision = git("rev-parse", "HEAD").decode().strip()
    names = git("ls-files", "-z", "--", "dist").decode().split("\0")
    names = sorted([n for n in names if n and not n.endswith("/.gitignore")] + list(DOCS))
    if len(names) != len(set(names)) or "dist/index.html" not in names:
        raise ValueError("Invalid file list")
    files = {}
    for name in names:
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
            raise ValueError("Unsafe package path")
        if name.startswith("dist/") and (p.suffix not in {".html",".css",".js",".json",".md",".txt",".svg"} or any(part.startswith(".") for part in p.parts)):
            raise ValueError("Unexpected static asset: " + name)
        if p.suffix == ".json" and name != "dist/scenarios.json":
            raise ValueError("Unreviewed JSON excluded: " + name)
        files[name] = git("show", revision + ":" + name)
    return revision, files

def build(output):
    revision, files = source_files()
    manifest = {"schema":1, "version":"0.9.0-rc.1", "revision":revision, "verification":"NOT_ATTESTED_BY_PACKAGER", "files":{n:hashlib.sha256(b).hexdigest() for n,b in files.items()}}
    files["manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=2)+"\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as z:
        for name, content in sorted(files.items()):
            i = ZipInfo(name, date_time=(1980,1,1,0,0,0))
            i.compress_type = ZIP_DEFLATED
            i.create_system = 3
            i.external_attr = 0o100644 << 16
            z.writestr(i,content)
    verify(output, revision)
    return manifest

def verify(path, expected=None):
    with ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or z.testzip() is not None:
            raise ValueError("Invalid ZIP")
        manifest=json.loads(z.read("manifest.json"))
        if expected and manifest["revision"]!=expected:
            raise ValueError("Revision mismatch")
        if set(names)!=set(manifest["files"])|{"manifest.json"}:
            raise ValueError("Unexpected files")
        for n,digest in manifest["files"].items():
            p=PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n or ":" in n:
                raise ValueError("Unsafe path")
            if not (n.startswith("dist/") or n in DOCS):
                raise ValueError("Unexpected path")
            if hashlib.sha256(z.read(n)).hexdigest()!=digest:
                raise ValueError("Hash mismatch: "+n)
    return manifest

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=ROOT/"release-out"/"netlab-0.9.0-rc.1.zip")
    args=p.parse_args()
    print(json.dumps(build(args.out),ensure_ascii=False,indent=2))
