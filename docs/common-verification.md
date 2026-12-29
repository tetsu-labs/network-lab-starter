# 共通検証エンジン（初期版）

既存アプリと保存形式を維持する。infra-evidence/v1 は変更しない。共通規格 infra-trial/v1 と infra-evidence/v2 は別ファイルに出力するため、既存の成績・ポートフォリオには自動加算しない。

## Linux 実状態観測（非rootの専用Linux/WSL2）

既存の faultlab.setup/check/cleanup と multi_lab.choose を直接再利用する。新規作業ディレクトリを指定する。実験には本番データを使わない。Docker課題は既存のDocker前提条件に従う。

```sh
cd apps/linux-fault-lab
python3 verification.py linux --base ~/trial-01 --case permission --out ~/evidence-01.json
# 別の端末で指定ディレクトリを復旧してから Enter
python3 verification.py verify ~/evidence-01.json --expected-sha256 <独立して受領した64桁ハッシュ>
```

検査は初期障害、修正後の状態、状態メタデータの変更有無、cleanupの正常終了。完了しなければ合格にしない。cleanupの正常終了はホスト全体の残留資源がないことの証明ではない。メタデータが変更された場合は自動cleanupを止め、操作者が元の専用環境を確認する。中断時も既存の cleanup 手順を参照。

`--case multi --count 2` または `--count 3` は既存の異なる分野からの複合障害選択を利用する。結果にseedと構成要素を含める。同じ実装・Python環境で `--seed N` を指定すれば組み合わせを再現できる（ポート、トークン、時刻は再生成）。試験前にseedを公開した場合は初見試験と主張できない。経過時間は観測開始から提出確認までmonotonic時計で測る。ヒント操作・本人性・自力・全端末操作は自動認証しない。試験は同一UIDの操作者を信頼する設計であり、敵対的ユーザーからの隔離や本番環境の安全性を保証しない。

## 既存記録の読み取り専用アダプター（リポジトリルート）

```sh
python3 scripts/verify_evidence.py packet-tracer labs/packet-lab0/session-template.json --out /tmp/packet.json
python3 scripts/verify_evidence.py it-quest /path/to/it-quest-backup.json --out /tmp/quest.json
python3 scripts/verify_evidence.py netlab /path/to/netlab-backup.json --out /tmp/netlab.json
python3 scripts/verify_evidence.py legacy-linux /path/to/v1-evidence.json --out /tmp/linux-v1.json
python3 scripts/verify_evidence.py simulation /path/to/single-aws-or-terraform-attempt.json --out /tmp/simulation.json
python3 scripts/verify_evidence.py simulation /path/to/single-aws-or-terraform-attempt.json --check-existing /tmp/simulation.json --expected-sha256 <独立受領ハッシュ>
```

- Packet Tracer: 元Lab 0〜3の既存session-templateの全検査IDと実測記入を照合する。未実行・未対応・不合格を保持し、実機の自動合格にしない。
- IT QUEST／NETLAB／旧Linux証跡: バックアップの形式を限定的に確認し、すべてUNVERIFIEDとする。アプリ内の完全なバックアップ検証や採点を代替しない。
- simulation: AWSの障害模擬4種類とTerraformの模擬5種類の既存validateAWS/validateBlindRecordをNodeで再実行する。元の単一試行（NETLABのaws.attemptsの1要素）を渡す。実AWSやCLIの実行証明ではない。第三者は原記録を別経路で受領し、再実行結果を照合できる。
- 入力はローカルに保持し、原文、自由記述、認証情報、端末ログ、個人情報を共通証跡にコピーしない。JSON出力は新規作成のみ。公開前に内容を確認する。

## 信頼境界

resultは観測値から再計算される。FAIL・NOT_RUNを合格にしない。自己申告は常にUNVERIFIED。SHA-256は正規化したpayloadを対象とし、別経路で事前に保存したハッシュとの比較で改変を検知する。単に同梱されたハッシュだけが一致しても真正性を保証しない。verifyの終了コード0は形式と整合性の確認成功であり、試験合格そのものを意味しない。JSONのresultを確認する。外部署名、認証済み実行環境、採点者を独立させる仕組みは今後の課題。

本機能で認証済みの本人実績を生成しない。Packet Tracer、AWS実環境、任意外部OSSリポジトリの実行、Containerlab/Batfish連携、全端末ログの自動取得、電子署名は未実装。既存のTerraform CLI検証とCI Docker試験は従来通り。

## テスト

```sh
python3 -m unittest discover -s apps/linux-fault-lab -v
python3 scripts/verify.py
python3 scripts/build_pages.py /tmp/new-pages
```

合成データ、実際の一時Linuxファイル、複合障害の一部復旧・全復旧、メタデータ変更、合否書き換え、再ハッシュと外部ハッシュ照合、重複JSONキー、バックアップの自己申告区分、AWS/Terraform模擬採点の再実行を検証する。Windowsは共通アダプター・静的試験のみ。全てソフトウェアの試験結果である。
