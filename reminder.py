"""
再診リマインド送信処理
長期間来院がない患者さんへ自動でメッセージを送ります
"""
import os
from typing import Dict

from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    PushMessageRequest,
    TextMessage,
)

from database import get_users_for_reminder, get_all_users
from clinic_config import REMINDER_MESSAGE, CLINIC_NAME


def _get_messaging_api() -> tuple:
    """LINE Messaging APIクライアントを取得する"""
    configuration = Configuration(
        access_token=os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
    )
    return configuration


def send_reminder_to_one_user(user_id: str, messaging_api: MessagingApi) -> bool:
    """
    1人の患者さんにリマインドを送る
    成功したら True、失敗したら False を返す
    """
    try:
        messaging_api.push_message(
            PushMessageRequest(
                to=user_id,
                messages=[TextMessage(type="text", text=REMINDER_MESSAGE)]
            )
        )
        print(f"✅ リマインド送信成功: {user_id[:8]}...")
        return True
    except Exception as e:
        print(f"❌ リマインド送信失敗 ({user_id[:8]}...): {e}")
        return False


def send_reminders_to_inactive(days: int = 90) -> Dict:
    """
    指定日数以上来院がない患者さん全員にリマインドを送る

    引数：
        days: 何日以上来院がない患者さんに送るか（デフォルト90日）

    返り値：
        送信結果のまとめ
    """
    configuration = _get_messaging_api()
    users = get_users_for_reminder(days)

    if not users:
        return {"total": 0, "success": 0, "failed": 0, "message": "対象ユーザーがいません"}

    success_count = 0
    fail_count = 0

    with ApiClient(configuration) as api_client:
        messaging_api = MessagingApi(api_client)
        for user_id in users:
            if send_reminder_to_one_user(user_id, messaging_api):
                success_count += 1
            else:
                fail_count += 1

    print(f"リマインド送信完了: 成功{success_count}件 / 失敗{fail_count}件 / 合計{len(users)}件")
    return {
        "total": len(users),
        "success": success_count,
        "failed": fail_count,
        "days_threshold": days,
    }


def send_reminders_to_all() -> Dict:
    """
    全登録ユーザーにリマインドを送る（デモ・テスト用）

    返り値：
        送信結果のまとめ
    """
    configuration = _get_messaging_api()
    users = get_all_users()

    if not users:
        return {"total": 0, "success": 0, "failed": 0, "message": "登録ユーザーがいません"}

    success_count = 0
    fail_count = 0

    with ApiClient(configuration) as api_client:
        messaging_api = MessagingApi(api_client)
        for user_id in users:
            if send_reminder_to_one_user(user_id, messaging_api):
                success_count += 1
            else:
                fail_count += 1

    print(f"全ユーザーリマインド送信完了: 成功{success_count}件 / 失敗{fail_count}件")
    return {
        "total": len(users),
        "success": success_count,
        "failed": fail_count,
    }
