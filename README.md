# kikisenbot

Discord のテキストチャットを、**メッセージの感情に合わせた声色**で読み上げる「聞き専」向けボイスチャット Bot です。
VOICEPEAK（重音テト）で音声を合成し、Google Cloud Natural Language API で感情を分析、Gemini でメンションへの応答や URL の紹介文を生成します。

> 「通話は聞くだけ、発言はテキスト」という聞き専メンバーも会話に参加しやすくするために作りました。

## 主な機能

| 機能 | 内容 |
| --- | --- |
| テキスト読み上げ | Bot が参加しているボイスチャンネルで、テキストチャンネルの発言を読み上げ |
| 感情に応じた声色 | 感情分析のスコアから 5 種類の感情プリセット（元気・落ち着き・ささやき・力強い・甘い）を自動で選択 |
| メンション応答 | Bot にメンションすると、聞き返し → Gemini が生成した回答をキャラクター口調で発話 |
| URL の紹介 | URL を含むメッセージは URL を読み上げず、Gemini が「友達に教えるような 1 文」に要約 |
| 長文対策 | 100 文字を超える発言は省略して読み上げ |

## 処理の流れ

```mermaid
flowchart LR
    A[Discord メッセージ] --> B{メンション?}
    B -- Yes --> C[Gemini で回答生成]
    B -- No --> D{URL を含む?}
    D -- Yes --> E[感情分析 + Gemini 要約<br/>を並列実行]
    D -- No --> F[感情分析<br/>Cloud Natural Language API]
    C --> Q[(音声キュー)]
    E --> Q
    F --> Q
    Q --> W[ワーカー: 文単位に分割]
    W --> V[VOICEPEAK で WAV 生成]
    V --> P[ffmpeg でボイスチャンネルに再生]
```

## 工夫した点

- **文単位のパイプライン再生**
  長文を文ごとに分割し、1 文目を再生している間に 2 文目の音声をバックグラウンドで生成します。音声合成の待ち時間が体感で短くなります（`src/bot/core.py` の `_generate_and_play`）。
- **古いメッセージのスキップ**
  音声キューに新しいメッセージが溜まっていれば古いものを捨て、会話の流れから遅れないようにしています。
- **API 呼び出しの並列化**
  URL を含むメッセージでは、感情分析と Gemini による要約を `asyncio.gather` で同時に実行します。
- **イベント駆動の再生待ち**
  再生完了をポーリングせず、ffmpeg の完了コールバックで `asyncio.Event` を立てて待機します。
- **感情スコアから声色へのマッピング**
  Natural Language API の `score`（ポジ/ネガ）と `magnitude`（感情の強さ）の 2 軸で 5 つのプリセットに振り分けています（`src/bot/emotion_analyzer.py`）。

| | magnitude ≤ 0.6 | magnitude > 0.6 |
| --- | --- | --- |
| score > 0.2 | sweet（甘い） | overactive（元気） |
| -0.2 ≤ score ≤ 0.2 | low-key（落ち着き） | low-key（落ち着き） |
| score < -0.2 | whisper（ささやき） | powerful（力強い） |

## 使用技術

- Python 3.11
- [discord.py](https://github.com/Rapptz/discord.py)（スラッシュコマンド、ボイス接続）
- Google Gemini API（`google-genai`、モデル: `gemini-2.5-flash-lite`）
- Google Cloud Natural Language API（感情分析）
- VOICEPEAK 重音テト（音声合成、CLI から呼び出し）
- ffmpeg（音声再生）

## ディレクトリ構成

```
kikisenbot/
├── main.py                     # エントリーポイント
├── kikisen.bat                 # Windows 用の起動スクリプト
├── requirements.txt
├── .env.example                # 環境変数のサンプル
└── src/
    ├── bot/
    │   ├── core.py             # Bot 本体（イベント処理・音声キュー・再生）
    │   ├── gemini.py           # Gemini による応答・URL 要約
    │   └── emotion_analyzer.py # 感情分析と声色プリセットの選択
    └── controllers/
        └── voiceroid.py        # VOICEPEAK CLI のラッパー
```

## セットアップ

### 必要なもの

- Windows（VOICEPEAK が Windows 版のため）
- Python 3.11 以上
- [VOICEPEAK 重音テト](https://www.ah-soft.com/)（製品版のライセンスが必要）
- [ffmpeg](https://ffmpeg.org/)
- Discord Bot のトークン（Developer Portal で **Message Content Intent** を有効化）
- Gemini API キー
- Cloud Natural Language API を有効にした Google Cloud プロジェクトとサービスアカウント鍵

### 手順

```powershell
git clone https://github.com/Kayayappi/kikisenbot.git
cd kikisenbot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # 中身を自分の値に書き換える
python main.py
```

`kikisen.bat` をダブルクリックしても起動できます。

### 環境変数

| 変数名 | 必須 | 説明 |
| --- | --- | --- |
| `DISCORD_BOT_TOKEN` | ✓ | Discord Bot のトークン |
| `GEMINI_API_KEY` | ✓ | Gemini API キー |
| `GOOGLE_APPLICATION_CREDENTIALS` | ✓ | サービスアカウント鍵（JSON）のパス |
| `GUILD_ID` | | スラッシュコマンドを即時同期するサーバー ID。未指定ならグローバル同期 |
| `FFMPEG_PATH` | | ffmpeg のパス。未指定なら PATH 上の `ffmpeg` |
| `VOICEPEAK_PATH` | | VOICEPEAK のパス。未指定なら `C:\Program Files\VOICEPEAK\voicepeak.exe` |

## 使い方

1. ボイスチャンネルに入った状態で `/join` を実行
2. Bot が接続したら、そのサーバーのテキストチャンネルへの発言が読み上げられます
3. `@kikisenbot 今日のおすすめの料理は？` のようにメンションすると、キャラクターとして返事をします（運勢占い・スプラトゥーン 3 のブキ選びなどにも対応）

## 今後やりたいこと

- `/leave` コマンドと、誰もいなくなったときの自動切断
- 読み上げ対象チャンネルの指定
- 合成エンジンの差し替え（VOICEVOX など無料エンジンへの対応）
- ユニットテストの追加

## クレジット

- 音声合成: VOICEPEAK 重音テト（AHS）
- 本リポジトリは非公式の個人制作物であり、各キャラクター・製品の権利者とは関係ありません。
