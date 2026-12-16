# NETLAB 0.9.0-rc.1 リリース判定

暫定バージョンは0.9.0-rc.1。正式版・デプロイ済みという意味ではない。

## リリース候補を作る
確定コミットをcheckoutし、Node 22・Python 3.12でソフトウェアテストを実施。GitHub ActionsのWindows/LinuxとChromiumの結果が対象リビジョンに一致することを確認する。
```sh
python scripts/verify.py
python scripts/test_package_netlab.py
python scripts/package_netlab.py
```
配布ZIPはrelease-outに生成される。manifest.jsonにはソースコミットとSHA-256を記録する。パッケージ作成はテスト成功の証明ではない。manifestは署名ではない。配布対象は追跡済みdistと指定ドキュメントのみ。利用者データや別アプリは含めない。

## 判定表（実際に実施してから記録）
- [ ] 対象コミットのWindows/Linux CI成功
- [ ] 対象コミットのChromium CI成功
- [ ] 配布ZIP生成・再現性・ハッシュ検証
- [ ] 展開ZIPでlocalhost起動、9画面の基本確認
- [ ] 合成バックアップの復元と重複排除
- [ ] 実機iPhone/Safari操作（未検証なら明記）
- [ ] README・既知制約・ソースコミットを配布に添付
- [ ] Sitesを更新する場合は同一Site・既存の公開範囲を保持、更新前後のバックアップ確認、反映revisionを記録
- [ ] 実際のPacket Tracer通信・学習効果は別の検証記録として扱う

ソフトウェアのRC公開と教材の実測・教育効果の実証は異なる。未検証項目を合格にしない。失敗時は前の確定コミットへ戻す。ブラウザー記録を削除して解決しない。GitHubコミットではSitesは更新されない。リリースURLやデプロイ成功は実際に作成・確認後に追記する。

## 配布ZIPの起動検証
パッケージCIは展開したdistをHTTPで提供し、既存Chromiumシナリオ（合成履歴、保存失敗、復元、モバイル幅）と9画面の巡回を実行する。成功後のみCIのArtifactsにZIPを保存する。これはGitHub Releasesの公開ではなく、保存期間14日の検証用成果物。PRのCIは統合用リビジョンを対象とする場合があるため、正式配布前にmanifestのrevisionと対象mainを照合する。
