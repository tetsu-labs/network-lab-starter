# L2運用保守ポートフォリオの要点（再整理）
目的: 小規模Web基盤の運用保守・障害切り分け・構築補助に必要な基礎を示す。旧ZIPの資料の要約であり、全文の代替ではない。
## 構成
実装済み旧コード: VPC / public subnet / IGW / route table / SG / EC2 / nginx / CPU alarm.
設計案（未実装）: ALB / Target Group / Listener / 2 AZ / SNS / SSM.
## 障害対応
- Web不可: 影響範囲・変更履歴 → dig → TCP疎通 nc → curl → ss → systemctl status nginx → journalctl。AWSではSG/NACL/Route Table/Target Healthも確認。
- SSH不可: timeoutとconnection refusedとpermission deniedを区別。接続先、ユーザー、鍵、経路、SG、NACL、sshd、認証ログを確認。
- DNS: 参照リゾルバ、応答コード、A/AAAA、TTL、権威サーバ、キャッシュ。社内ドメインを許可なく外部DNSへ送信しない。
- Docker: docker ps -a / docker compose ps -a、logs、inspectのState、stats、port、network、volume。秘密情報に注意。原因と復旧手順を確認して承認後に変更。down -v、prune等はデータ削除リスク。
- ディスク: df -h、df -i、du、lsof +L1。無断削除禁止。
## 障害報告テンプレート（未実施）
事象 / 発生時刻 / 影響範囲 / 確認済み事項・ログ / 仮説 / 未確認事項 / 暫定対応・承認 / 復旧確認 / 再発防止 / エスカレーション判断。
## 変更管理
対象、目的、承認、作業前後の状態、差分、影響、切り戻し条件、確認結果、報告。検証用の操作を本番で無断実行しない。
## AWS費用
実行前に費用・アカウント・リージョン・planを確認。検証終了後は対象を確認してdestroyを計画し、残存EC2/EBS/ALB/IPv4/NAT/ログ等を確認する。
## 面接
現在は構成コードと手順の作成段階。実機試験後にのみ構築・障害試験実績を説明する。自宅検証と業務経験は区別する。
