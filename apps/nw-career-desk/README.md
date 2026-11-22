# NW Career Desk — 応募管理統合版

大阪府内のネットワーク構築補助・L2運用保守への応募判断、書類、面接、検証成果物を一元管理する本人用アプリです。

公開先: https://nw-career-desk-tetsu.kujomomotaro.chatgpt.site/

## 収録版

Sitesソースコミット `c3aaeb908c3b3a3d72f5cf195ba5909ee57df978`（公開バージョン3）を収録。公開サイトの機能コードを保持し、ホスティングのproject_idだけを除外しています。GitHubとSitesは別の保存・公開操作です。

- 求人条件・応募日・選考・面接結果・見送り理由
- 構築補助、L2運用、機器設定、障害切り分けを優先する業務評価
- Config・Evidence・障害記録・GitHub成果物の紐づけ
- 応募先別の履歴書・職務経歴書、書類の版、面接回答の改善履歴
- 育成条件・応募順位・次の行動1件・選考結果集計
- Apply Pilotからの直接取込とJSON取込。既存入力優先・重複排除・原記録保持
- NETLABへのリンク（データの自動同期ではありません）

## 実行

Node.js 22.13以上（移行テストはNode.js 22.18以上推奨）、npmを使用します。

```sh
cd apps/nw-career-desk
npm ci
npm run build
node --import ./scripts/sites-env.mjs ./node_modules/wrangler/bin/wrangler.js d1 execute DB --local --config dist/server/wrangler.json --persist-to .wrangler/state --file drizzle/0000_overconfident_mad_thinker.sql
npm run dev
```

ローカルD1は公開先のデータベースと別物です。SQLは初回だけ適用してください。ターミナルに表示されたURLを開きます。

## 検証

```sh
node --experimental-strip-types --test tests/application.mjs
npx tsc --noEmit
npm run build
```

取込テスト3件：履歴・原記録の保持、再取込の重複防止と既存編集の保持、サンプル除外・不正形式の拒否。公開時に型チェックとビルドも実施しています。直接取込の本番認証を含むブラウザ間の一連の操作は未確認で、JSON経由も利用できます。

## 移行とデータ

旧Apply Pilotの記録は、入力した端末・ブラウザ内にあります。統合先の「スキル設定 → 旧アプリから記録を直接取り込む」、または旧アプリのバックアップJSONを使用してください。受信後、プレビューを確認して保存します。URLまたは企業名・職種で照合し、既存入力を保持します。自動移行済みとは扱わないでください。

統合先はD1に記録を保存します。このリポジトリに応募内容・個人記録・D1データ・認証情報は含みません。コードの保存は応募データのバックアップではありません。JSONを書き出して保管してください。

`legacy/apply-pilot/index.html` は旧アプリの参照・移行用ソースです。ブラウザ保存の記録は含みません。直接取込はコード内に明示した既存の本人限定Sites間だけで動作します。

## 公開・アクセス

公開先は本人限定を維持してください。現在のAPIは本人限定のサイト入口を前提に、単一ワークスペースを保存する構造です。公開サイトや複数ユーザー用に転用する前に、サーバー認証・ユーザー単位のデータ分離が必要です。

再公開時は既存Siteのproject_idを`.openai/hosting.json`へ設定し、同じD1を使用します。GitHubの更新だけでは公開サイトは更新されません。
