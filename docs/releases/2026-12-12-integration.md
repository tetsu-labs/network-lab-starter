# Evidence Folio / InfraDoctor統合リリース

確認日: 2026-12-12（日本時間）。実装コミット: 45272b02965bed222873d60acbdc0f64c74ce9dd。

|既存サイト|公開版のソース|公開処理|
|---|---|---|
|[NETLAB](https://tetsu-network-fault-lab.kujomomotaro.chatgpt.site/)|5b44a4d01488b8e346aec2760a66e36333fe9260|succeeded / appgdep_6b1d3c9f36608191a35a13eab0627c2c|
|[Career Desk](https://nw-career-desk-tetsu.kujomomotaro.chatgpt.site/)|4d0d000e9ac7ce862ea87d4b09c9a4a92081038d|succeeded / appgdep_6b1d3c830e5481918c968c41e9f51a6b|

同じSite ID・本人限定の公開範囲を維持。Career Deskの既存D1 bindingとデータベーススキーマを継続使用。本番データの削除・初期化・合成データ投入は行っていない。

## 利用手順

1. InfraDoctorをローカルで実行し、--outで診断JSONを保存。NETLABの「診断ログ」で取り込み、既存実技記録へ紐づける。
2. NETLABの「成果物エクスポート」で「Career Desk用JSON」を保存。
3. Career Deskの「検証・成果物」で「旧Evidence FolioのJSONを取り込む」を開き、NETLAB用JSONまたは旧Folioのバックアップを選択。プレビューを確認して保存する。
4. 同じ成果物から履歴書・職務経歴書・面接説明文・READMEを生成。編集内容は原本と別の下書きへ保存する。

旧アプリを削除せず原本バックアップを保持する。容量超過は処理中断として通知される。個人のブラウザー内記録は自動移行していない。

## 確認した範囲

- [実装コミットのCI](https://github.com/tetsu-labs/network-lab-starter/actions/runs/48973660217): Windows/Linuxとも成功。
- OSPF 27件、Career Desk 10件、InfraDoctor 7件の計44テスト。既存3スイート、診断ログ検査、実際のNETLAB出力をCareer Deskへ取込む契約テストも成功。
- Career DeskのTypeScript型チェックと公開用ビルド成功。
- ローカルD1で合成成果物の追加・保存・再読込・出力切替をUI確認。NETLABの診断ログとCareer Desk用出力の画面を確認。
- 両公開処理の成功はSitesの結果で確認。公開Career Deskはログイン画面を確認し、ログイン後の本番書込・個人記録の実移行は未実施。
- Packet Tracer/AWS実操作は未実施。診断候補を実技合格や本人の実務実績へ加算しない。
