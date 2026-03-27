"""
データベース処理
患者さんの会話履歴を保存・取得します
SQLiteという無料のデータベースを使います
"""
import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional

DB_PATH = "clinic.db"


def init_db():
    """データベースのテーブルを初期化する（初回起動時に1回だけ実行）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ユーザーテーブル（患者さんの情報を保存）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            display_name TEXT,
            last_interaction TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # メッセージテーブル（会話履歴を保存）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    conn.commit()
    conn.close()
    print("✅ データベースの初期化が完了しました")


def upsert_user(user_id: str, display_name: Optional[str] = None):
    """患者さんの情報を登録・更新する"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    now = datetime.now().isoformat()

    cursor.execute("""
        INSERT INTO users (user_id, display_name, last_interaction)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            last_interaction = ?,
            display_name = COALESCE(?, display_name)
    """, (user_id, display_name, now, now, display_name))

    conn.commit()
    conn.close()


def save_message(user_id: str, role: str, content: str):
    """
    メッセージを保存する
    role は 'user'（患者）か 'assistant'（AI）
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
        (user_id, role, content)
    )

    conn.commit()
    conn.close()


def get_recent_messages(user_id: str, limit: int = 8) -> List[dict]:
    """
    最近の会話履歴を取得する（AIに渡して文脈を覚えさせるため）
    limitで取得するメッセージ数を指定
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT role, content FROM messages
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (user_id, limit))

    rows = cursor.fetchall()
    conn.close()

    # 新しい順で取得したものを、古い順に並び替えて返す
    return [{"role": row[0], "content": row[1]} for row in reversed(rows)]


def get_users_for_reminder(days: int = 90) -> List[str]:
    """指定した日数以上来院（連絡）していない患者さんのIDを取得"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cutoff = (datetime.now() - timedelta(days=days)).isoformat()

    cursor.execute("""
        SELECT user_id FROM users
        WHERE last_interaction < ? OR last_interaction IS NULL
    """, (cutoff,))

    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def get_all_users() -> List[str]:
    """全ての登録ユーザーIDを取得（デモ用のリマインド送信に使用）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT user_id FROM users")
    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def get_user_count() -> int:
    """登録ユーザー数を取得"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count
