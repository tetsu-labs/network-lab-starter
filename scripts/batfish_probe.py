"""Run inside a disposable Batfish image with its matching pybatfish client."""
import json, pathlib, sys, tempfile, time, uuid
from pybatfish.client.session import Session

configs=json.load(sys.stdin)
bf=Session(host="localhost")
for attempt in range(40):
    try:
        bf.set_network("netlab-"+uuid.uuid4().hex)
        break
    except Exception:
        if attempt==39: raise
        time.sleep(2)
def has_route(fault):
    with tempfile.TemporaryDirectory() as t:
        d=pathlib.Path(t)/"configs"; d.mkdir()
        for name,code in configs.items():
            lines=[x for x in code.splitlines() if x.strip() not in ("configure terminal","end","write memory")]
            if fault and name.startswith("R2-"):
                lines=lines[:lines.index("router ospf 1")]
            (d/name).write_text("version 15.2\n!\n"+"\n".join(lines)+"\n")
        bf.init_snapshot(t,name="snap-"+uuid.uuid4().hex)
        routes=bf.q.routes().answer().frame()
        return any(str(row["Node"]).lower()=="r1-hq" and str(row["Network"])=="192.168.20.0/24" and "ospf" in str(row["Protocol"]).lower() for _,row in routes.iterrows())
print(json.dumps({"baseline":has_route(False),"fault":not has_route(True),"restoration":has_route(False)}))
