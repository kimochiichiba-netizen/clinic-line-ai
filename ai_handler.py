"""
AI（Claude）を使った問診処理
患者さんのメッセージに対して、院長スタイルで自動返答を生成します
"""
import os
from typing import List, Dict, Tuple

import anthropic

from clinic_config import SYSTEM_PROMPT, EMERGENCY_KEYWORDS, CLINIC_NAME

# Claude AIクライアントの初期化
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


def check_emergency(message: str) -> bool:
    """
    緊急ワードが含まれているか確認する
    含まれていれば True を返す
    """
    for keyword in EMERGENCY_KEYWORDS:
        if keyword in message:
            return True
    return False


def get_ai_response(
    user_message: str,
    conversation_history: List[Dict]
) -> Tuple[str, bool]:
    """
    Claude AIから返答を取得する

    引数：
        user_message: 患者さんが送ったメッセージ
        conversation_history: 過去の会話履歴（文脈を覚えさせるため）

    返り値：
        (ai_reply, is_emergency)
        ai_reply: AIが生成した返答テキスト
        is_emergency: 緊急ワードが含まれていたか（True/False）
    """
    is_emergency = check_emergency(user_message)

    # 会話履歴に今のメッセージを追加
    messages = conversation_history + [
        {"role": "user", "content": user_message}
    ]

    # 緊急の場合はシステムプロンプトに追記
    system = SYSTEM_PROMPT
    if is_emergency:
        system += (
            "\n\n【緊急対応モード】"
            "患者が非常に深刻な症状を訴えています。"
            "すぐにクリニックへ来院するか、状況によっては救急車を呼ぶよう伝えてください。"
            "担当スタッフにも通知済みです。"
        )

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",  # 速くて安いモデルを使用
            max_tokens=400,
            system=system,
            messages=messages,
        )
        reply_text = response.content[0].text
    except anthropic.APIConnectionError:
        reply_text = (
            f"申し訳ございません、只今システムの接続に問題が発生しております。"
            f"お急ぎの場合は直接{CLINIC_NAME}にお電話ください。"
        )
    except anthropic.RateLimitError:
        reply_text = (
            "只今メッセージが集中しております。"
            "少し時間をおいてから再度お送りください。"
        )
    except Exception as e:
        print(f"AI応答エラー: {e}")
        reply_text = (
            f"申し訳ございません、一時的にシステムが混み合っております。"
            f"直接{CLINIC_NAME}までご連絡いただけますでしょうか。"
        )

    return reply_text, is_emergency
