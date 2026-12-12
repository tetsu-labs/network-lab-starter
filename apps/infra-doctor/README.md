# InfraDoctor v0.1

Python 3.10+ / standard library. Run from repository root:

```
python apps/infra-doctor/doctor.py diagnose example.com --port 443
python apps/infra-doctor/doctor.py logs events.jsonl
python apps/infra-doctor/doctor.py labs
python -m unittest discover -s apps/infra-doctor -v
```

Only diagnose authorized targets. Output may include private addresses and log content; review before sharing. No configuration changes. DNS timeout follows OS resolver settings; TCP timeout applies per address. NETLAB scenarios are read-only and simulated. Python_Project triage module copied verbatim from blob 8104d2a203a6bab9402b57e18093b4f5daac0880; no SQLite migration. FileBridge source not located: local network checks are new code, not reused FileBridge. Windows/WSL live tests, GUI, Docker/AWS/Cisco live adapters remain pending. The module is integrated into main with seven synthetic/mocked tests executed by the assistant.



## NETLAB連携

```sh
python apps/infra-doctor/doctor.py diagnose localhost --port 443 --out diagnosis.json
python apps/infra-doctor/doctor.py logs events.jsonl --out triage.json
```

`--out`はUTF-8の新規ファイルへ保存し、既存ファイルを上書きしません。JSONLにはtimestamp（タイムゾーン付き）、host、severity（INFO/WARNING/CRITICAL）、messageが必要です。ログは候補分類と確認コマンドを提示するだけで実行しません。

NETLABの「診断ログ」でJSONを選択します。同じ内容は1件にまとめ、既存実技記録IDへ任意で紐づけます。結果は模擬演習の採点や未知10件中8件の達成数に加算しません。原因特定と復旧確認は別途必要です。全体JSONバックアップと成果物ZIPに含めます。CLIの採取ログや個人の診断JSONをGitへコミットしないでください。
