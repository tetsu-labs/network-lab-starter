# Linux Fault Lab v0.9
IT QUESTから本物のLinuxへ移行するためのローカル練習教材。Python 3.9以降、Bash、Git、GNU coreutilsを使用。Ubuntu/WSL2の一般ユーザーで利用する。sudoは禁止。

## 開始
ZIPをUbuntu側のホームディレクトリ（/mnt/cではなくLinux側）へ展開し、次を実行する。

```bash
cd ~/linux_fault_lab
python3 faultlab.py start
```

表示された「作業場所」へ `cd` し、MISSION.txtを読み、Linuxコマンドで調査・復旧する。別ターミナルで教材ディレクトリから、表示された「採点用セッション」のパスを指定する。

```bash
python3 faultlab.py check ~/linux-fault-lab/lab-実際のID
python3 faultlab.py hint ~/linux-fault-lab/lab-実際のID
python3 faultlab.py report ~/linux-fault-lab/lab-実際のID > incident.md
```

上記のIDは置き換える。checkの終了コードは合格0、不合格1。reportはMarkdownで、原因、コマンド、切り戻し、再発防止は自分で記入する。経過時間は開始から採点までの壁時計時間で、休憩も含む。ヒント使用の有無は記録されるが、外部の助言を検出するものではない。採点用state.jsonは見ない・変更しない。無作為出題は復元抽出なので重複する場合がある。特定課題は `start --case permission` 等で指定可能。

## 安全性・制限
課題生成は新規の専用ディレクトリ内のみ。既存サービス、ネットワーク、実データを変更しない。これはファイル単位の作業分離であり、OSレベルのサンドボックスではない。受講者が入力するコマンドを制限しないため、重要データの近くで実行しない。DNS障害は実装済み。容量不足・高負荷の障害は実装済み（制限については各節参照）。Docker課題は明示的な選択で利用可能。HTTPサービス停止とポート競合は実装済み。Gitの環境設定を生成時には隔離するが、受講者自身のGit操作には既存設定が適用される場合がある。採点は復旧状態のみを確認し、原因特定や手順の妥当性は自動評価しない。GitHubへは個人情報、実際の機密設定を含まない記録だけ手動で保存する。自動投稿は未実装。

## テスト
```bash
python3 test_faultlab.py
python3 test_commands.py
```
模範コマンドを含むので初見演習前には読まないこと。一般ユーザー権限のLinuxで既存10件と新規2件を検証済み。WSL2実機未検証。

## HTTPサービス演習（v0.2）

```bash
python3 faultlab.py start --case service
# または
python3 faultlab.py start --case port
```
表示された作業場所で SERVICE.txt と service.log を確認し、別ターミナルで調査・起動する。採点は HTTP /health のステータスとセッション固有の期待応答を検査する。単に別のサービスが応答しても合格にならない。

演習終了後は教材ディレクトリから `python3 faultlab.py cleanup <実際のセッションパス>` を実行する。cleanup は Linux の pidfd 対応環境（Python 3.9+、Linux 5.3+、関連APIが利用可能）で、同一UIDかつ演習固有の引数とスクリプトのパスが一致するプロセスにだけ終了要求を送る。非対応の場合は起動した端末で Ctrl+C、または確認済みの演習プロセスだけを停止する。自動削除は行わない。各HTTPプロセスは原則1時間で終了する。ループバック限定の動的ポートを利用するが、サービス停止課題ではポート選定後に別プロセスが取得する可能性がある。systemdサービスの停止・再開そのものを再現する教材ではない。sudo不要。公開ネットワークや既存サービスを操作しないこと。

追加試験: `python3 test_service.py`（模範手順を含む）。

## Docker・Compose演習（v0.3）

Docker EngineとCompose V2がローカルUnixソケット `/var/run/docker.sock` で使用できるUbuntu/WSL2が必要。Docker DesktopのWSL連携等を事前に設定する。Dockerソケットへのアクセスは強い権限を持つため、権限変更やsudoで無理に回避しない。信頼できる専用学習環境でのみ実施する。

初回のみ、使用するローカルイメージを取得する（ネット接続が必要）。タグ指定であり、ダイジェスト固定ではない。

```bash
docker --host unix:///var/run/docker.sock pull busybox:1.37.0
python3 faultlab.py start --case docker-stop
# 他の課題: docker-config / docker-response
# Dockerを含むランダム出題: python3 faultlab.py start --include-docker
```

表示された作業場所で `MISSION.txt`、`SERVICE.txt` を読み、`bash lab-compose.sh ps -a`、`bash lab-compose.sh logs`、`bash lab-compose.sh config` 等で調査。復旧時は `bash lab-compose.sh up -d --pull never --no-build` を使用できる。採点と終了処理は従来どおり `faultlab.py check <session>` / `cleanup <session>`。

各課題は専用プロジェクト名・セッションラベルを使用し、初期構成はホストマウントなし、外部通信なし、公開ポートなし、非root、読み取り専用ルート、限定tmpfs、CPU/メモリ/PID制限付き。教材が自動実行する操作は専用プロジェクトに限定するが、受講者によるCompose編集やDockerコマンドは制限しない。完全なセキュリティサンドボックスではない。既存のImmich等を操作しないこと。cleanupは一致する2種類のラベルを持つコンテナだけを削除し、イメージ・既存ボリュームは削除しない。設定に独自のネットワーク・ボリューム等を追加しないこと。

Dockerの採点は設定検証、対象コンテナの稼働、内部HTTP応答を確認する。こちらの開発環境にはDocker CLI/Engineがないため、Docker実機の試験は未実施。`python3 test_docker_lab.py` は生成設定および模擬Docker応答の試験であり、実機試験の代替ではない。

## DNS演習（v0.4）

```bash
python3 faultlab.py start --case dns-record
# または
python3 faultlab.py start --case dns-missing
```
作業場所の DNS.txt に従い、dig（Ubuntuのdnsutils等、導入済みの場合）または付属Pythonクライアントで対象と対照ホストを問い合わせる。records.json を編集して期待値へ復旧し、通常の check と cleanup を実行する。採点は実際のUDP DNS応答を用い、対象Aレコード、対照Aレコード、存在しない名前のNXDOMAINを確認する。OSのDNS設定、/etc/resolv.conf、/etc/hosts は編集しない。ループバックの動的ポートのみ使用し、再帰問い合わせ・外部転送は行わない。学習用の最小限のDNSサーバーであり、BIND等の設定形式、TCP、DNSSEC、キャッシュ、OSのリゾルバー障害は再現しない。1時間で自動終了するが、終了時は cleanup を使用する。pidfd 非対応時は確認済みの演習プロセスのみ手動停止する。digとWSL2実機は未検証。テストは `python3 -m unittest discover -v`（解答を含む）。

## ストレージ演習（v0.5）

```bash
python3 faultlab.py start --case space
python3 faultlab.py start --case inode
```
通常のLinuxで実行可能。実ファイルを使用するが、1MiBの論理容量予算と64ファイルの個数予算を教材が採点する方式であり、OSのENOSPCや実inode枯渇ではない。容量課題の生成データは約1.125MiB、個数課題は空ファイル64個。作業場所でSTORAGE.txtを読み、du、find等で不要データを調査する。重要ファイルの内容を保ったまま256KiB・8ファイル以上の余裕を回復すると合格。ホストのdfは教材内の予算を表示しない。

```bash
python3 faultlab.py start --case docker-space
python3 faultlab.py start --case docker-inode
```
Docker演習の事前条件はv0.3と同じ。専用コンテナ内の4MiB・128 inodeのtmpfsを使用し、生成時に書き込み失敗とdf上の空きゼロを確認する設計。初期書き込みは最大5MiB/160ファイルに限定。作業場所から `bash lab-compose.sh exec web sh` で入り、df -h /tmp、df -i /tmp、du等で調査する。重要ファイル保持、同一コンテナの継続、256KiBと8 inode以上の空きを採点する。演習終了時は通常のcleanupを行う。再作成での復旧は不可。コンテナは1時間で停止するが、cleanupは必要。Docker実機がないためtmpfsオプションの実適用、BusyBoxのdf、ENOSPC発生は未検証。模擬テストで生成・不合格・合格判定を確認したのみ。WSL2実機も未検証。ホストのディスクを埋めるコマンドやsudoを使わないこと。

テスト: `python3 -m unittest discover -v` （模範操作を含む）。

## v0.6 CPU・メモリ演習

`python3 faultlab.py start --case cpu` または `--case memory`。表示されたセッションを使い `python3 faultlab.py check SESSION`、終了時は `python3 faultlab.py cleanup SESSION`。

`ps -u $(id -u) -o pid,pcpu,rss,args` や `top` で演習専用の resource_worker.py を特定し、対象 PID のみ `kill PID` で停止する。CPU は25ms稼働・225ms休止（1論理CPUの約10%）、メモリは32MiBの追加割当。10分で自動終了し、期限付近・期限後の停止は合格扱いしない。ホスト全体の高負荷やOOMを再現するものではない。1回に1セッションを推奨。Linux pidfd 対応が必要。採点は対象の終了を確認するもので、調査手順や停止理由は自動評価しない。

一般ユーザー nobody で unittest 13件合格。Docker は模擬試験のみ。WSL2実機未検証。

## 複合障害モード v0.7

```bash
python3 faultlab.py start --case multi --count 3
```

`--count 2` も選択可能。表示された work/MISSION.txt を読み、component-1 ～ component-3 に移動して調査する（各ディレクトリは専用作業領域へのリンク）。親セッションを check / hint / report / cleanup に指定する。全構成要素の同時正常性が合格条件。checkには components_passed と components_total が追加される。個々の状態の詳細は表示しない。終了時は必ず親セッションを cleanup する。

既存14種類を3グループに分け、異なるグループから2～3種類を無作為抽出する。順序を除く組合せは165通り（2要素65、3要素100）。独立した構成要素を同時復旧する演習で、サービス間依存関係や連鎖障害を再現するものではない。Docker・CPU・メモリ課題は複合出題から除外。単独課題は従来通り利用可能。初見性や外部助言の有無は自己申告。採点状態の改変に対する耐タンパー性はない。

## 連鎖障害（v0.8）
`python3 faultlab.py start --case chain-upstream`（上流停止）、`--case chain-route`（経路設定不備）、`--case chain-double`（両方）。SERVICE.txt に正常時の仕様がある。`curl` で frontend と backend を個別確認し、`ss -lntp`、`ps`、設定ファイルを調査する。必要なサービスは別端末で起動する。採点は backend、frontend の実際の HTTP 応答と route.json を確認する。frontend は backend が正常な場合だけ200を返し、異常時503を返す。ループバック専用、30分で自動終了。終了時は既存 cleanup コマンドを使用。動的ポートの予約から起動までに競合する可能性があり、その場合は新規演習を開始する。実際のリバースプロキシやDBではなく簡易HTTP依存サービス。Docker/WSL2実機未検証。

## v0.9 実力試験（Linux Skill Assessment）

一般ユーザーで教材ディレクトリから実行する。

```bash
EXAM=$(python3 assessment.py start)
python3 assessment.py next "$EXAM"
# 表示された作業場所で復旧する。別ターミナルで操作する場合は EXAM の値を引き継ぐ。
python3 assessment.py submit "$EXAM"
# next → 復旧 → submit を10問繰り返す。
python3 assessment.py report "$EXAM" > assessment-report.md
```

未解決の場合は `python3 assessment.py skip "$EXAM"`。submit/skip は採点後に演習用プロセスを停止する。next を繰り返しても進行中の問題は変わらない。途中終了時は skip を実行してから終了すること。試験は逐次実行し、複数ターミナルから同時に試験管理コマンドを実行しない。

- Docker未検証の5課題を除く21種類から10種類を重複なしで抽出する。未出題分野があれば分野ごとに最低1問選択する。
- 同じ試験保存先の過去の出題予定も除外する。未出題が10種類未満なら新規試験を拒否する。復習は `start --repeat` を使用する。通常練習の履歴は参照しない。
- 復旧状態が正常、アプリ内ヒント0回、30分以内（CPU・メモリは安全タイマーのため595秒以内）の全条件を満たすと合格。10問中8問以上で試験合格。休憩を含む壁時計時間を用いる。
- 問題ID・判定・経過時間・ヒント数・分野別集計をMarkdown出力する。GitHubへ保存する際は本人が内容を確認する。自動アップロードはしない。
- ローカル自己評価用であり、外部支援、状態ファイルの閲覧や改変、通常練習での既出、採点前の手動cleanupなどを検知できない。試験中に state.json/exam.json を閲覧・変更せず、採点前のcleanupを行わないこと。原因特定・切り戻し・再発防止・作業証跡は別途記述する。
- WSL2・Docker実機は未検証。完全なセキュリティサンドボックスではない。

## v0.10: InfraDoctor 証跡アダプター

InfraDoctor `infra-doctor-v01` の `apps/infra-doctor/doctor.py` が出力する `source: live-local` JSON に対応。実環境の診断と演習を共通形式 `infra-evidence/v1` に変換する。元の診断結果は変更しない。

```bash
# InfraDoctor 側（許可済みの対象のみ）
python3 apps/infra-doctor/doctor.py diagnose 127.0.0.1 --port 8080 > diagnostic.json
# Fault Lab 側（各パスは実際の場所に置換）
python3 evidence.py diagnostic diagnostic.json > diagnostic-evidence.json
python3 evidence.py session /path/to/lab-session > training-evidence.json
python3 evidence.py assessment /path/to/exam > assessment-evidence.json
```

診断は interfaces/routes/dns/tcp の状態のみ出力し、対象名、IP、ログ、経路詳細を転記しない。演習は `training`、実環境診断は `live-local` と区別。TCP成功はアプリ正常性を保証しない。出力は自己申告型で改ざん耐性なし。GitHubに保存する前に内容を確認。生の診断JSON、演習の state.json、exam.json は公開しない。InfraDoctor本体への逆方向取り込みやGUI統合は未実装。


### 定量試験の原因特定・操作メモ
既存の assessment.py の next 後、復旧操作前に以下を実行する。原因コードは既存POOLの分類（permission, link, config, service, port, dns-record, dns-missing, space等。正確な一覧はassessment.pyのGROUPSを参照）。コードは回答として1回のみ確定し、正誤はsubmit後に判定する。

```bash
python3 assessment.py note "$EXAM" 'ls -l / 観測した結果を記録'
python3 assessment.py diagnose "$EXAM" permission
# 実際に修正し、必要な実出力を採取
python3 assessment.py submit "$EXAM"
python3 assessment.py report "$EXAM"
python3 evidence.py assessment "$EXAM" > assessment-evidence.json
```

EXAMはstartで表示された試験フォルダ。permissionは例であり、どの問題にも使う正解ではない。復旧成功の従来合格と、原因も正解した定量合格は別。操作メモは自己申告でシェルの全操作を自動収集しない。exam.jsonに保存した操作メモ・秒・実ファイル等の採点結果はローカル訓練証跡であり、本番障害対応や第三者認証ではない。

実コマンドと出力の記録が必要な場合、課題のworkディレクトリで `script -q ../terminal.log` を開始し、演習コマンドを実行後 `exit` で終了する（秘密情報を入力しない）。提出前に `python3 assessment.py attach-log "$EXAM"` を実行すると、その課題のログのバイト数とSHA-256が保存される。ログ原本は各セッションのterminal.logに残る。ログの収集範囲はこのサブシェル内のみ。ハッシュは真実性・本人性ではなく内容一致を確認するためのもの。

## 共通検証CLI（追加）

`python3 verification.py linux --base ~/trial-01 --case permission --out ~/evidence-01.json` で専用セッションを生成し、別端末で復旧してEnterを押す。既存の採点を使い、自己申告の成績には加算しない。`python3 verification.py verify ~/evidence-01.json` で整合性と合否を確認し、別経路で保管したハッシュがあれば `--expected-sha256` を指定する。署名・本人性・敵対的利用者からの隔離は未実装。複合障害の組み合わせは `--case multi --count 3 --seed N` で再現可能。詳しくは[共通検証仕様](https://github.com/tetsu-labs/network-lab-starter/blob/main/docs/common-verification.md)。
