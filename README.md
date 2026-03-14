# Facebook Ads → Google Sheets 自動同期

Facebook Ads ManagerのキャンペーンデータをGoogle Sheetsに毎日自動で同期するスクリプト。

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. Facebook Marketing API の準備

1. [Facebook Developers](https://developers.facebook.com/) でアプリを作成
2. Marketing API のアクセスを追加
3. [Graph API Explorer](https://developers.facebook.com/tools/explorer/) でアクセストークンを生成
   - 必要な権限: `ads_read`, `ads_management`
4. **長期トークンの取得**: デフォルトのトークンは短期間で失効するため、[System User](https://www.facebook.com/business/help/503306463479099) を使って長期トークンを取得することを推奨

### 3. Google Sheets API の準備

1. [Google Cloud Console](https://console.cloud.google.com/) でプロジェクトを作成
2. Google Sheets API を有効化
3. サービスアカウントを作成し、JSONキーをダウンロード
4. ダウンロードしたJSONファイルを `google_credentials.json` としてプロジェクトルートに配置
5. サービスアカウントのメールアドレスを対象のスプレッドシートに**編集者**として共有

### 4. 環境変数の設定

```bash
cp .env.example .env
# .env ファイルを編集して各値を設定
```

## 使い方

### 手動実行

```bash
# デフォルト: 2025-10-08〜昨日のデータを取得
python sync_facebook_ads.py

# 期間を指定して実行
python sync_facebook_ads.py --date-range 2025-10-08 2026-01-25
```

### 毎日自動実行 (cron)

```bash
# crontab -e で以下を追加（毎朝9時に実行）
0 9 * * * cd /path/to/this/project && /path/to/python sync_facebook_ads.py >> /var/log/fb_ads_sync.log 2>&1
```

### GitHub Actions で自動実行

`.github/workflows/sync.yml` を作成して定期実行も可能です：

```yaml
name: Sync Facebook Ads
on:
  schedule:
    - cron: '0 0 * * *'  # 毎日 UTC 0:00 (JST 9:00)
  workflow_dispatch:

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python sync_facebook_ads.py
        env:
          FACEBOOK_ACCESS_TOKEN: ${{ secrets.FACEBOOK_ACCESS_TOKEN }}
          GOOGLE_CREDENTIALS_FILE: google_credentials.json
```

※ GitHub Actions を使う場合、`google_credentials.json` の内容をSecretsに保存し、ワークフロー内でファイルとして書き出す処理を追加してください。

## 取得されるデータ

| 列 | 内容 |
|---|---|
| 日付(開始) | レポート期間の開始日 |
| 日付(終了) | レポート期間の終了日 |
| キャンペーン名 | キャンペーンの名前 |
| インプレッション | 表示回数 |
| クリック数 | クリック回数 |
| 消化金額 | 広告費用 |
| CPC | クリック単価 |
| CPM | 1000インプレッションあたりの費用 |
| CTR | クリック率 |
| リーチ | ユニークリーチ数 |
| フリークエンシー | 平均表示頻度 |
| コンバージョン数 | コンバージョン件数 |
| コンバージョン単価 | コンバージョンあたりの費用 |
