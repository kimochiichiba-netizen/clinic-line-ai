"""
メインプログラム
LINE Botのサーバーとして動きます
患者さんからのメッセージを受け取り、AIが返答します
"""
import os
from dotenv import load_dotenv

# 環境変数を.envファイルから読み込む（最初に実行する必要があります）
load_dotenv()

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    PushMessageRequest,
    TextMessage,
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent

from database import (
    init_db,
    upsert_user,
    save_message,
    get_recent_messages,
    get_user_count,
)
from ai_handler import get_ai_response
from reminder import send_reminders_to_inactive, send_reminders_to_all
from clinic_config import CLINIC_NAME

# 環境変数の読み込み
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
STAFF_LINE_USER_ID = os.environ.get("STAFF_LINE_USER_ID", "")

# 設定チェック
if not LINE_CHANNEL_SECRET:
    print("⚠️  警告: LINE_CHANNEL_SECRET が設定されていません")
if not LINE_CHANNEL_ACCESS_TOKEN:
    print("⚠️  警告: LINE_CHANNEL_ACCESS_TOKEN が設定されていません")
if not os.environ.get("ANTHROPIC_API_KEY"):
    print("⚠️  警告: ANTHROPIC_API_KEY が設定されていません")

# FastAPIアプリの初期化
app = FastAPI(
    title=f"{CLINIC_NAME} LINE Bot",
    description="歯科・クリニック向けLINE AI問診・再診リマインドシステム",
    version="1.0.0",
)

# データベースの初期化（起動時に1回実行）
init_db()

# LINE設定
handler = WebhookHandler(LINE_CHANNEL_SECRET)
line_config = Configuration(access_token=LINE_CHANNEL_ACCESS_TOKEN)


# ==================== エンドポイント定義 ====================

@app.get("/")
async def root():
    """動作確認用のエンドポイント"""
    user_count = get_user_count()
    return {
        "status": "running",
        "clinic": CLINIC_NAME,
        "registered_users": user_count,
        "message": f"{CLINIC_NAME} LINE Botが正常に動作しています！",
    }


@app.get("/health")
async def health_check():
    """Railway等のサービスがサーバーの生存確認に使うエンドポイント"""
    return {"status": "healthy"}


@app.post("/webhook")
async def webhook(
    request: Request,
    x_line_signature: str = Header(None),
):
    """
    LINEからのメッセージを受け取るエンドポイント
    LINEがここにメッセージを送ってきます
    """
    body = await request.body()
    body_text = body.decode("utf-8")

    try:
        handler.handle(body_text, x_line_signature)
    except InvalidSignatureError:
        # 署名が不正（偽のリクエストを弾く）
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception as e:
        print(f"Webhookエラー: {e}")
        # LINEには200を返す（エラーでも200を返さないとLINEが再送し続ける）
        return JSONResponse(content={"status": "error", "detail": str(e)})

    return JSONResponse(content={"status": "ok"})


# ==================== LINE メッセージ処理 ====================

@handler.add(MessageEvent, message=TextMessageContent)
def handle_text_message(event: MessageEvent):
    """
    患者さんからテキストメッセージが届いたときの処理
    1. 会話履歴を取得
    2. AIで返答を生成
    3. LINEで返信
    4. 緊急ワードがあればスタッフに通知
    """
    user_id = event.source.user_id
    user_message = event.message.text

    print(f"📩 メッセージ受信 from {user_id[:8]}...: {user_message[:30]}...")

    # ユーザー情報を更新（または新規登録）
    upsert_user(user_id)

    # 過去の会話履歴を取得（AIが文脈を覚えるため）
    history = get_recent_messages(user_id, limit=8)

    # 現在のメッセージをデータベースに保存
    save_message(user_id, "user", user_message)

    # Claude AIで返答を生成
    ai_reply, is_emergency = get_ai_response(user_message, history)

    # AIの返答もデータベースに保存
    save_message(user_id, "assistant", ai_reply)

    # 緊急ワードが含まれていたらスタッフに通知
    if is_emergency and STAFF_LINE_USER_ID:
        _notify_staff_emergency(user_id, user_message)

    # 患者さんにLINEで返信
    with ApiClient(line_config) as api_client:
        messaging_api = MessagingApi(api_client)
        messaging_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(type="text", text=ai_reply)],
            )
        )

    print(f"✅ 返信送信完了 to {user_id[:8]}...")


def _notify_staff_emergency(patient_user_id: str, emergency_message: str):
    """
    緊急ワードを検知したときにスタッフのLINEに通知を送る
    """
    if not STAFF_LINE_USER_ID:
        return

    notification_text = (
        f"⚠️【緊急対応が必要です】⚠️\n\n"
        f"患者ID: ...{patient_user_id[-6:]}\n"
        f"内容: {emergency_message[:100]}\n\n"
        f"至急ご確認・ご対応をお願いします。"
    )

    try:
        with ApiClient(line_config) as api_client:
            messaging_api = MessagingApi(api_client)
            messaging_api.push_message(
                PushMessageRequest(
                    to=STAFF_LINE_USER_ID,
                    messages=[TextMessage(type="text", text=notification_text)],
                )
            )
        print(f"🚨 スタッフへ緊急通知を送信しました")
    except Exception as e:
        print(f"❌ スタッフ通知エラー: {e}")


# ==================== 管理用エンドポイント ====================

@app.post("/admin/reminders/inactive")
async def send_reminders_inactive(days: int = 90):
    """
    [管理者用] 指定日数以上来院がない患者さんにリマインドを送る
    例: /admin/reminders/inactive?days=90
    """
    result = send_reminders_to_inactive(days)
    return {"status": "completed", "result": result}


@app.post("/admin/reminders/all")
async def send_reminders_all_users():
    """
    [管理者用・デモ用] 全ての登録ユーザーにリマインドを送る
    営業デモで使用します
    """
    result = send_reminders_to_all()
    return {"status": "completed", "result": result}


@app.get("/admin/stats")
async def get_stats():
    """
    [管理者用] 登録ユーザー数などの統計情報を表示
    """
    return {
        "clinic": CLINIC_NAME,
        "registered_users": get_user_count(),
    }
