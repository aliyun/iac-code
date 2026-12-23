---
title: 環境変数
description: サポートされるすべての環境変数と優先順位ルール。
---

# 環境変数

デスクトップと Web は環境変数なしで設定画面から設定できます。以下は CI、サービス、起動時の上書き向けです。コマンドライン起動の優先順位は次のとおりです。

```text
CLI 引数 > 環境変数 > 設定ファイル
```

環境変数は、設定ファイルを編集せずに CI/CD パイプライン、コンテナ、一時的な上書きに便利です。

## LLM 設定

| 変数 | 説明 |
|---|---|
| `IAC_CODE_PROVIDER` | モデルプロバイダー名（大文字小文字不問）。有効な値：`DashScope`、`DashScope Token Plan`、`OpenAI`、`Anthropic`、`DeepSeek`、`Gemini`、`Azure OpenAI`、`ModelScope`、`Kimi CN`、`Kimi Intl`、`MiniMax CN`、`MiniMax Intl`、`ZhiPu CN`、`ZhiPu Intl`、`Volcengine CN`、`SiliconFlow CN`、`SiliconFlow Intl`、`Aliyun CodingPlan`、`Aliyun CodingPlan Intl`、`ZhiPu CN CodingPlan`、`ZhiPu Intl CodingPlan`、`Volcengine CodingPlan`、`OpenAPI Compatible`、`Anthropic Compatible`、`OpenRouter`、`Ollama`、`LM Studio` |
| `IAC_CODE_MODEL` | モデル名 |
| `IAC_CODE_BASE_URL` | 現在アクティブなプロバイダーの API エンドポイントを上書きします。保存済みの `apiBase` と組み込みの既定 URL より優先されます |
| `IAC_CODE_API_KEY` | プロバイダー API キー。`.credentials.yml` のアクティブプロバイダーのキーを上書きします |

詳細は [LLM プロバイダー](./llm-providers.md) をご覧ください。

## Alibaba Cloud 認証情報

| 変数 | 説明 |
|---|---|
| `ALIBABA_CLOUD_ACCESS_KEY_ID` | AccessKey ID |
| `ALIBABA_CLOUD_ACCESS_KEY_SECRET` | AccessKey Secret |
| `ALIBABA_CLOUD_SECURITY_TOKEN` | STS トークン。設定すると認証モードが STS に切り替わります |
| `ALIBABA_CLOUD_REGION_ID` | デフォルトリージョン |
| `ALIBABA_CLOUD_ECS_METADATA` | 任意の ECS RAM ロール名。モードがすでに `EcsRamRole` で、保存済みのロール名がない場合に使用されます。この変数だけではモードは選択されません |
| `ALIBABA_CLOUD_ECS_METADATA_DISABLED` | `true` に設定すると、ECS インスタンスメタデータ認証情報を無効にします |
| `ALIBABA_CLOUD_IMDSV1_DISABLED` | `true` に設定すると IMDSv2 を必須とし、IMDSv1 へのフォールバックを無効にします |

ECS メタデータ関連の環境変数は、認証モードを `EcsRamRole` に設定した後にのみ適用されます。IaC Code に保存されたロール名は `ALIBABA_CLOUD_ECS_METADATA` より優先され、どちらも設定されていない場合は IMDS からロール名を自動検出します。

詳細は [Alibaba Cloud 認証情報](./alibaba-cloud-credentials.md) をご覧ください。

## テレメトリ

| 変数 | 説明 |
|---|---|
| `IAC_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | `1` / `true` / `yes` / `on` に設定すると、重要でないテレメトリトラフィックを無効にします |
| `DISABLE_TELEMETRY` | `1` / `true` / `yes` / `on` に設定すると、すべてのテレメトリを無効にします |
| `IAC_CODE_TELEMETRY_ENDPOINT` | ベース OTLP エンドポイント。個別のシグナルエンドポイントはこの値がデフォルトになります |
| `IAC_CODE_TELEMETRY_TRACES_ENDPOINT` | トレース用のオーバーライドエンドポイント |
| `IAC_CODE_TELEMETRY_METRICS_ENDPOINT` | メトリクス用のオーバーライドエンドポイント |
| `IAC_CODE_TELEMETRY_LOGS_ENDPOINT` | ログ用のオーバーライドエンドポイント |
| `IAC_CODE_TELEMETRY_HEADERS` | カスタム OTLP ヘッダー（JSON またはキー=値形式） |
| `IAC_CODE_CHANNEL` | 安定した低カーディナリティのテレメトリソースチャネル（デフォルト：`unknown`）。例：`ros_official`、`partner_acme` |

## その他

| 変数 | 説明 |
|---|---|
| `IAC_CODE_CONFIG_DIR` | ランタイム設定ディレクトリを上書き（デフォルト `~/.iac-code/`）。`~` と `$VAR` の展開をサポート。永続化されるすべての成果物（認証情報、設定、履歴、projects、image-cache、skills、telemetry など）はこのディレクトリに従います |
| `IAC_CODE_LOG_DIR` | ローカルの起動/デバッグログディレクトリを上書き（デフォルト `<config-dir>/logs/`）。`~` と `$VAR` の展開をサポート。権限監査レコードはセッションレイアウトに従い、この変数では移動されません |
| `IAC_CODE_PERMISSION_AUDIT_INCLUDE_TOOL_INPUT` | `permissions.audit.include_tool_input` を上書きします。`1` / `true` / `yes` / `on` に設定すると、権限監査レコードに形状のみのツール入力を含め、業務 payload の生文字列の代わりに型/長さ/フィンガープリントを記録し、ホワイトリスト外のフィールド名もフィンガープリント化します |
| `IAC_CODE_ENV` | デプロイ環境ラベル（デフォルト：`production`） |
| `IAC_CODE_TENANT_ID` | テレメトリ用テナント識別子。`iac_tenant_` プレフィックスが付いていない場合は自動的に付加されます |
| `IAC_CODE_GIT_BASH_PATH` | Windows で Git Bash が PATH にない場合の `bash.exe` パス |
| `IAC_CODE_A2A_PUSH_KEYRING` | 環境管理された A2A 暗号化プッシュシークレットキーリング（JSON 形式） |
| `IAC_CODE_A2A_EXTREME_PERFORMANCE` | A2A パフォーマンスモード。デフォルトで有効です。`0`、`false`、`no`、`off`、`disabled` で無効化できます。Linux では自動循環 GC の代わりに現在のプロセス RSS を 10 秒ごとに確認し、2GiB 以上で、できるだけリクエストのない時に回収します。回収の間隔は 30 秒以上です。コンテナーのメモリー上限が小さい場合はしきい値を下げ、逼迫時はリクエスト中にも回収します。メモリーを監視できない場合は元の GC 動作を維持します。 |
| `IAC_CODE_A2A_STARTUP_WARMUP` | A2A Server 専用。リクエストの受付前にモデル SDK モジュール、組み込みスキル、静的ルールを読み込みます。デフォルトで有効です。`0`、`false`、`no`、`off`、`disabled` で無効化できます。セッションの作成やクラウド API の呼び出しは行いません。`IAC_CODE_WIKI_AUTO_SEARCH=1` を設定すると、起動時にパッケージに含まれる Wiki インデックスを読み込み、本文のスナップショットを展開します。 |
| `IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED` | A2A Server 専用。`1`、`true`、`yes`、`on`（大文字小文字を区別しない）でリソースセレクター機能の公開と登録を有効にします。未設定、空、その他の値では無効になり、既定値は無効です |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 標準 OpenTelemetry エンドポイント。設定すると OTLP エクスポートが有効になります |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | スパンで GenAI メッセージ/ツールコンテンツをキャプチャ：`SPAN_ONLY`、`EVENT_ONLY`、`SPAN_AND_EVENT` |


## セッションバックアップ

| 変数 | 説明 |
|---|---|
| `IAC_CODE_CONFIG_BACKUP_DIR` | 任意のセッションバックアップ先で、`~` と `$VAR` 展開をサポートし、Windows では `%VAR%` 展開もサポートします。PowerShell では具体的なパスを渡すか、`iac-code` 起動前にシェル側で `$env:VAR` を展開してください。sandbox 環境では OSS のマウント先を指定することが一般的ですが、`IAC_CODE_CONFIG_DIR` やセッションソースとは独立し、重ならない場所にし、重要チェックポイントに十分な低レイテンシである必要があります。UNC パス、マップドライブ、OSS マウントパスは、インクリメンタルミラーリングに必要な `.backup-lock` ファイルロック、atomic replace、ファイルメタデータを保つ必要があります。アクティブなセッションソース、バックアップルート、ミラーされたセッションでは、シンボリックリンク、junction、reparse point の祖先パスを避けてください。有効にすると、チェックポイントで各 v2 セッションを元と同じ構成のまま `<backup>/projects/<project>/<session_id>/` にミラーします。`.backup-state.json` と `.backup-lock` はローカルに残りコピーされません。通常チャットのターン終了バックアップは `normal_turn_end` を使い、応答をブロックしません。`critical=true` チェックポイントの失敗だけが公開をブロックします。共有 A2A task/context インデックスは別にマウントできます。 |
| `IAC_CODE_CONFIG_BACKUP_TMP_DIR` | `iac-code a2a` 用の任意のローカル一時バックアップディレクトリです。`IAC_CODE_CONFIG_BACKUP_DIR` も必要です。A2A バックアップは不変の `<session_id>_vX` スナップショットがローカルで完成するまでだけブロックし、その後は専用プロセスがバージョン順に最終バックアップ先へコピーし、成功後に削除します。両方とも重複しない絶対パスで、このディレクトリは `IAC_CODE_CONFIG_DIR` の外に置く必要があります。他の実行モードはこの設定を無視します。 |
