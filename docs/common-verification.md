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

resultは観測値から再計算される。FAIL・NOT_RUNを合格にしない。自己申告は常にUNVERIFIED。SHA-256は正規化したpayloadを対象とし、別経路で事前に保存したハッシュとの比較で改変を検知する。単に同梱されたハッシュだけが一致しても真正性を保証しない。verifyの終了コード0は形式と整合性の確認成功であり、試験合格そのものを意味しない。JSONのresultを確認する。外部署名と独立CIは下記参照。本人性認証と敵対的利用者の隔離は今後の課題。

本機能で認証済みの本人実績を生成しない。Packet Tracer、AWS実環境、任意外部OSSリポジトリの実行、全端末ログの自動取得は未実装。Containerlab/Batfishと電子署名は下記参照。既存のTerraform CLI検証とCI Docker試験は従来通り。

## テスト

```sh
python3 -m unittest discover -s apps/linux-fault-lab -v
python3 scripts/verify.py
python3 scripts/build_pages.py /tmp/new-pages
```

合成データ、実際の一時Linuxファイル、複合障害の一部復旧・全復旧、メタデータ変更、合否書き換え、再ハッシュと外部ハッシュ照合、重複JSONキー、バックアップの自己申告区分、AWS/Terraform模擬採点の再実行を検証する。Windowsは共通アダプター・静的試験のみ。全てソフトウェアの試験結果である。

## 外部検証アダプターと署名（追加）

専用の使い捨てLinux環境で実行する。クラウドリソースを自動作成しない。CLIの終了コード0は採点PASS、1はFAIL、2は実行・入力エラー。元の証跡形式は維持する。

- `python3 scripts/verify_external.py containerlab --out /tmp/link.json`：ContainerlabとDockerが必要。BusyBoxノード間で実際にping、リンク停止、復旧、ノード削除を確認。既存ネットワークには接続しない。
- `python3 scripts/verify_external.py batfish --out /tmp/ospf.json`：Dockerと指定のBatfishイメージが必要。既存3拠点OSPF設定を読み取り、R2のOSPF停止前後と復元後の経路を静的解析する。Packet Tracer実機ではない。
- `python3 scripts/verify_external.py terraform --out /tmp/tf.json`：既存Terraform検証のローカルLab 1/5/9のみ実際のCLIでplan/apply/destroyする。AWS APIは使用しない。
- `python3 scripts/verify_external.py aws-mock --out /tmp/mock.json`：実AWS CLIとローカルHTTP模擬APIの疎通・SG受入条件を確認。AWS未接続。--faultは意図的にFAILを生成する。
- AWS読み取り専用（実アカウントと最小権限が必要、実環境未検証）：`python3 scripts/verify_external.py aws-readonly --group sg-12345678 --region ap-northeast-1 --profile lab --port 443 --cidr 192.0.2.0/24 --out /tmp/cloud.json`。describe-security-groups以外は呼ばない。指定ポート・IPv4 CIDR単一ルールとの完全一致のみを採点し、他のネットワーク条件や実通信は保証しない。認証情報や生の応答を出力しない。

実環境観測、静的解析、模擬API、自己申告を区別する。CIは合成課題を実行する独立したランナーで、個人の能力認定ではない。出力は別途記録したハッシュで照合する。

### Ed25519署名

```sh
umask 077
openssl genpkey -algorithm ED25519 -out private.pem
openssl pkey -in private.pem -pubout -out public.pem
python3 apps/linux-fault-lab/evidence_signature.py fingerprint public.pem
python3 apps/linux-fault-lab/evidence_signature.py sign /tmp/tf.json --private private.pem --out /tmp/tf.sig
python3 apps/linux-fault-lab/evidence_signature.py verify /tmp/tf.json --signature /tmp/tf.sig --public public.pem --fingerprint <独立経路で確認した公開鍵SHA256>
```

秘密鍵はGitに追加しない。署名は完全な証跡内容と信頼済み鍵を結びつけるが、署名者の実名、自力解決、試験の真正性を保証しない。CIの署名用鍵は一時鍵で、公開鍵・指紋・合成証跡だけを短期保存する。第三者の信頼は独立して鍵の指紋を受領することが前提。
