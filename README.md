# 歯科・クリニック向け LINE AI問診＆再診リマインドBot

患者さんがLINEでメッセージを送ると、AIが自動で問診・返答してくれるシステムです。

---

## できること

| 機能 | 内容 |
|---|---|
| 🤖 AI自動問診 | 患者さんの症状をAIが自動でヒアリング・返答 |
| 🚨 緊急通知 | 「激痛」「血が止まらない」などのワードを検知してスタッフに即通知 |
| 📅 再診リマインド | 90日間来院がない患者さんへ自動でリマインドメッセージを送信 |
| 💾 会話履歴保存 | 過去の会話を記録し、文脈を覚えた返答ができる |

---

## 使う前に必要なもの

### 1. LINE公式アカウントの作成
- [LINE Developers](https://developers.line.biz) でアカウントを作成
- Messaging APIチャネルを作成
- **チャンネルシークレット** と **チャンネルアクセストークン** を取得

### 2. Claude AIのAPIキー
- [Anthropic Console](https://console.anthropic.com) でAPIキーを取得

### 3. Python 3.10以上がインストール済みであること

---

## インストール方法

```bash
# 1. ライブラリをインストール
pip install -r requirements.txt

# 2. 設定ファイルを作成
cp .env.example .env

# 3. .envファイルを開いて、APIキーを入力する
# （テキストエディタで開いてください）

# 4. サーバーを起動
uvicorn main:app --reload
```

---

## 設定ファイル（.env）の書き方

`.env.example` をコピーして `.env` という名前のファイルを作り、
以下の情報を入力してください。

```
LINE_CHANNEL_SECRET=LINEから取得したシークレット
LINE_CHANNEL_ACCESS_TOKEN=LINEから取得したアクセストークン
ANTHROPIC_API_KEY=AnthropicのAPIキー
STAFF_LINE_USER_ID=スタッフのLINEユーザーID（緊急通知先）
CLINIC_NAME=あなたのクリニック名
```

---

## WebhookのURLをLINEに設定する

サーバーを起動したら、以下のURLをLINE DevelopersのWebhook URLに設定してください。

```
https://あなたのサーバーURL/webhook
```

Railwayを使う場合は、RailwayのダッシュボードでURLが確認できます。

---

## 管理者向け機能（API）

ブラウザやPOSTリクエストで使える管理機能です。

| URL | 機能 |
|---|---|
| `GET /` | 動作確認・登録ユーザー数の確認 |
| `GET /admin/stats` | 統計情報の確認 |
| `POST /admin/reminders/inactive?days=90` | 90日以上来院なしの患者にリマインド送信 |
| `POST /admin/reminders/all` | 全ユーザーにリマインド送信（デモ用） |

---

## Railwayへのデプロイ（インターネット公開）方法

1. [Railway](https://railway.app) にGitHubアカウントでログイン
2. 「New Project」→「Deploy from GitHub repo」を選択
3. このリポジトリを選択
4. 環境変数（.envの内容）をRailwayのダッシュボードで設定
5. デプロイ完了後に表示されるURLをLINEのWebhookに設定

---

## ファイル構成

```
clinic-line-ai/
├── main.py           ← メインプログラム（ここから動く）
├── ai_handler.py     ← Claude AIで返答を生成する処理
├── database.py       ← 会話履歴の保存・取得
├── reminder.py       ← リマインドメッセージの送信
├── clinic_config.py  ← クリニックの設定（ここを変えてカスタマイズ）
├── requirements.txt  ← 必要なライブラリのリスト
├── Procfile          ← Railwayへのデプロイ設定
└── .env.example      ← 設定ファイルのひな形
```

---

## カスタマイズ方法

`clinic_config.py` を編集するだけで、
どのクリニックにも対応できます。

- `CLINIC_NAME`: クリニック名
- `SYSTEM_PROMPT`: AIの話し方・キャラクター
- `EMERGENCY_KEYWORDS`: 緊急と判断するワード
- `REMINDER_MESSAGE`: リマインドメッセージの文章

---

## お問い合わせ・サポート

このシステムの導入・カスタマイズについてのご相談は
担当営業までお気軽にご連絡ください。

---

**開発・営業：kimochiichiba-netizen**
