"""Conservative, auditable portfolio from evidence interchange records."""
import argparse
from pathlib import Path
try:
    from .evidence_bridge import envelope, load
except ImportError:
    from evidence_bridge import envelope, load

LABELS = {
    "SIMULATED": "模擬演習",
    "SELF_REPORTED": "本人申告・外部未検証",
    "LIVE_OBSERVED": "実環境観測・実施者未認証",
    "EXTERNALLY_REVIEWED": "第三者レビュー申告・照合必要",
}

def markdown(bundle):
    rows = envelope(bundle["records"])["records"]
    escape = lambda v: str(v).replace("|", "\\|").replace("\n", " ").replace("\r", " ")
    lines = [
        "# Network / Infrastructure Evidence Portfolio", "",
        "## 注意事項",
        "この一覧は記録の要約です。SHA-256は内容整合性を示すだけで、本人の作業・実機実施・第三者検証は証明しません。",
        "面接・公開前に全記録を照合し、顧客情報やIPアドレス等を除去してください。",
        "", "| ID | 日時 | 出所 | 内容 | 区分 |", "|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(escape(x) for x in (
            row["id"][:12], row["observed_at"], row["source"], row["summary"][:180], LABELS[row["verification"]]
        )) + " |")
    if not rows:
        lines.append("| — | — | — | 記録なし（実績未確認） | — |")
    lines += ["", "## 実技とレビューの確認欄", "",
              "- [ ] 構築・障害発生・原因特定・復旧・切り戻しを再現",
              "- [ ] 機器から取得したCLI・Config・試験ログを照合",
              "- [ ] 外部レビューURLとレビュー担当者を確認",
              "- [ ] 機密情報を除去してから公開", "", "## 証跡参照（未検証リンク）", ""]
    for row in rows:
        lines.extend(["### " + row["id"], ""])
        if not row["evidence"]:
            lines.append("- 参照なし")
        for ref in row["evidence"]:
            lines.append("- " + escape(ref)[:300])
        lines.append("")
    return "\n".join(lines) + "\n"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.input.resolve() == a.out.resolve():
        p.error("input and output must differ")
    a.out.write_text(markdown(load(a.input)), encoding="utf-8")

if __name__ == "__main__":
    main()
