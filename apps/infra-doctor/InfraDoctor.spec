from pathlib import Path

app = Path(SPECPATH).resolve()
repo = app.parents[1]
analysis = Analysis(
    [str(app / "doctor.py")],
    datas=[(str(repo / "dist" / "scenarios.json"), "dist")],
)
archive = PYZ(analysis.pure)
exe = EXE(
    archive,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="InfraDoctor",
    console=True,
    upx=False,
)
