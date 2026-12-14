# 技術レビュー（旧版）
## 最優先
- 構成図にALBがあるがTerraformにはない。通常のリージョンのALBは2 AZ以上のサブネット、Target Group、Listenerが必要。
- EC2のSSHキー未設定。key_nameまたはSSMを設計する。
- SNS通知未実装。CloudWatch alarm_actions等で連携し通知の疎通を試験する。
- HTTP 80番の全公開は検証元CIDRに限定するかALB経由に変更する。
- .terraform.lock.hclをGit管理する。state、plan、秘密鍵、実際のtfvars、環境変数は公開しない。
- Dockerfile/compose.yaml未実装。Docker検証環境と再現手順が必要。
- check_web.shに接続・全体タイムアウトとcurl終了コードの扱いを追加。HTTP 200のみで正常性を保証しない。
- 状態収集スクリプトで失敗を隠さない。実ログには秘密情報が含まれ得るためマスキング。
- PDF 1,3,6ページの文字化けを修正。
## 技術説明の訂正
SIGKILLは最終手段。ping失敗だけでNW障害と断定しない。curl -kはTLS検証無効。HTTPSのIP直打ちはSNI/Hostの影響あり（curl --resolve等）。CPU閾値はベースライン・継続時間・影響から判断。Linux load averageはI/O待ちも含む。AWSのIPv4サブネットには通常5個の予約アドレスがある。WindowsイベントログはGet-WinEventを優先。docker compose downはコンテナとネットワークを削除する。restartはCompose設定変更を反映しない。kubectl操作前にcontext/namespace/権限確認。
Docker Exit 137はSIGKILLの可能性、OOMKilledをinspectで確認する。Exit 143はSIGTERMの可能性。終了コードだけで原因を断定しない。
## 追加する参照領域
Linux: ip route get, ip neigh, tcpdump, lsof -i, lsof +L1, df -i, journalctl -k, lsblk, findmnt, openssl s_client.
Cisco IOS: show running-config, show ip interface brief, show interfaces, show vlan brief, show interfaces trunk, show spanning-tree, show ip route, show ip ospf neighbor, show access-lists, show ip nat translations, show etherchannel summary, show logging.
Docker: inspect, stats --no-stream, system df, compose config, compose ps -a, events, network inspect, volume inspect.
AWS CLI: sts get-caller-identity, ec2 describe-instances, ec2 describe-instance-status, ec2 describe-security-groups, ec2 describe-route-tables, elbv2 describe-target-health, cloudwatch describe-alarms, logs tail.
## 面接
コード作成・構文検証・実機構築・障害試験・初見障害試験を区別する。実行前に「構築した」と言わない。AI支援の範囲を正直に説明する。L1/L2/L3は企業ごとに違う。
## 検証状態
前回レビュー: PDF13ページ確認、ZIP破損検査とBash構文検査3本合格と記録。Terraform/AWS/Docker実行未確認。今回はアーカイブ保存であり、修正版の実装・実機試験は行っていない。
## 次の優先順位
1. 誤記・危険操作・文字化け修正
2. Cisco/Linux/Docker/AWS CLI増補
3. IaCと構成図整合
4. Docker Composeラボと障害注入・復旧試験
5. 自動テスト・CI
6. 変更管理、切り戻し、初見障害10問（目標8問自力解決）
