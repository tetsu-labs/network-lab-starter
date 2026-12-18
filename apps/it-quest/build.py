from pathlib import Path
import json
root=Path(__file__).resolve().parent
modules=[(root/n).read_text(encoding="utf-8") for n in ("infra.html","git.html","bridge.html")]
js="const modules="+json.dumps(modules,ensure_ascii=True).replace("<",r"\u003c")+";"+(root/"main.js").read_text(encoding="utf-8")
assert "</script" not in js.lower()
out=root/"IT_QUEST_v2.6.6.html"
out.write_text((root/"shell.html").read_text(encoding="utf-8").replace("/*__ITQ_SCRIPT__*/",js,1),encoding="utf-8")
print(out)
