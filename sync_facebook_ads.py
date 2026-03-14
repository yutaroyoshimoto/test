#!/usr/bin/env python3
"""
Facebook Ads Manager -> Google Sheets 自動同期スクリプト

Facebook Marketing APIからキャンペーンのインサイトデータを取得し、
Google Sheetsに書き込む。

Usage:
    python sync_facebook_ads.py
    python sync_facebook_ads.py --date-range 2025-10-08 2026-01-25
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

from dotenv import load_dotenv
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.adsinsights import AdsInsights
from facebook_business.api import FacebookAdsApi
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

load_dotenv()

# --- 設定 ---
FACEBOOK_ACCESS_TOKEN = os.environ["FACEBOOK_ACCESS_TOKEN"]
AD_ACCOUNT_ID = os.environ.get("AD_ACCOUNT_ID", "act_826588976542839")
CAMPAIGN_ID = os.environ.get("CAMPAIGN_ID", "120236867230020754")

GOOGLE_SHEET_ID = os.environ.get(
    "GOOGLE_SHEET_ID", "1aU8lDFgg8r19pXwph3O4YSzX4aa0LrPk8vkvJsiVRJg"
)
GOOGLE_CREDENTIALS_FILE = os.environ.get(
    "GOOGLE_CREDENTIALS_FILE", "google_credentials.json"
)
SHEET_NAME = os.environ.get("SHEET_NAME", "シート1")

# 取得するフィールド（必要に応じてカスタマイズ）
INSIGHT_FIELDS = [
    AdsInsights.Field.date_start,
    AdsInsights.Field.date_stop,
    AdsInsights.Field.campaign_name,
    AdsInsights.Field.impressions,
    AdsInsights.Field.clicks,
    AdsInsights.Field.spend,
    AdsInsights.Field.cpc,
    AdsInsights.Field.cpm,
    AdsInsights.Field.ctr,
    AdsInsights.Field.reach,
    AdsInsights.Field.frequency,
    AdsInsights.Field.actions,
    AdsInsights.Field.cost_per_action_type,
]

HEADER_ROW = [
    "日付(開始)",
    "日付(終了)",
    "キャンペーン名",
    "インプレッション",
    "クリック数",
    "消化金額",
    "CPC",
    "CPM",
    "CTR",
    "リーチ",
    "フリークエンシー",
    "コンバージョン数",
    "コンバージョン単価",
]


def get_facebook_insights(date_start: str, date_stop: str) -> list[list[str]]:
    """Facebook Marketing APIからキャンペーンインサイトを取得する。"""
    FacebookAdsApi.init(access_token=FACEBOOK_ACCESS_TOKEN)
    account = AdAccount(AD_ACCOUNT_ID)

    params = {
        "level": "campaign",
        "filtering": [
            {
                "field": "campaign.id",
                "operator": "IN",
                "value": [CAMPAIGN_ID],
            }
        ],
        "time_range": {"since": date_start, "until": date_stop},
        "time_increment": 1,  # 日別データ
    }

    print(f"Facebook APIからデータ取得中... ({date_start} ~ {date_stop})")
    insights = account.get_insights(fields=INSIGHT_FIELDS, params=params)

    rows = []
    for insight in insights:
        # actionsからコンバージョン関連データを抽出
        conversions = ""
        cost_per_conversion = ""
        if insight.get("actions"):
            for action in insight["actions"]:
                if action["action_type"] in (
                    "offsite_conversion",
                    "lead",
                    "complete_registration",
                    "purchase",
                ):
                    conversions = action.get("value", "")
                    break
        if insight.get("cost_per_action_type"):
            for cost_action in insight["cost_per_action_type"]:
                if cost_action["action_type"] in (
                    "offsite_conversion",
                    "lead",
                    "complete_registration",
                    "purchase",
                ):
                    cost_per_conversion = cost_action.get("value", "")
                    break

        row = [
            insight.get("date_start", ""),
            insight.get("date_stop", ""),
            insight.get("campaign_name", ""),
            insight.get("impressions", ""),
            insight.get("clicks", ""),
            insight.get("spend", ""),
            insight.get("cpc", ""),
            insight.get("cpm", ""),
            insight.get("ctr", ""),
            insight.get("reach", ""),
            insight.get("frequency", ""),
            conversions,
            cost_per_conversion,
        ]
        rows.append(row)

    print(f"  {len(rows)} 行のデータを取得しました。")
    return rows


def write_to_google_sheets(rows: list[list[str]]) -> None:
    """Google Sheetsにデータを書き込む。"""
    creds = Credentials.from_service_account_file(
        GOOGLE_CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()

    # ヘッダー行 + データ行
    values = [HEADER_ROW] + rows

    # シートをクリアしてから書き込み
    range_name = f"{SHEET_NAME}!A1"
    sheet.values().clear(
        spreadsheetId=GOOGLE_SHEET_ID,
        range=f"{SHEET_NAME}!A:Z",
    ).execute()

    sheet.values().update(
        spreadsheetId=GOOGLE_SHEET_ID,
        range=range_name,
        valueInputOption="USER_ENTERED",
        body={"values": values},
    ).execute()

    print(f"Google Sheetsに {len(rows)} 行を書き込みました。")
    print(
        f"  https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/edit"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Facebook Ads → Google Sheets 同期"
    )
    parser.add_argument(
        "--date-range",
        nargs=2,
        metavar=("START", "END"),
        help="取得期間 (例: 2025-10-08 2026-01-25)。省略時は昨日のデータ。",
    )
    args = parser.parse_args()

    if args.date_range:
        date_start, date_stop = args.date_range
    else:
        yesterday = datetime.now() - timedelta(days=1)
        date_start = "2025-10-08"
        date_stop = yesterday.strftime("%Y-%m-%d")

    rows = get_facebook_insights(date_start, date_stop)

    if not rows:
        print("データがありませんでした。")
        sys.exit(0)

    write_to_google_sheets(rows)
    print("同期完了!")


if __name__ == "__main__":
    main()
