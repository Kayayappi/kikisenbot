"""
emotion_analyzer.py
重音テト VOICEPEAK 感情プリセット × Google Cloud Natural Language API
 
必要パッケージ:
    pip install google-cloud-language
 
認証:
    export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"
"""
 
from google.cloud import language_v2
 
 
# NL APIクライアントをシングルトンとしてキャッシュ（gRPC接続の再利用で高速化）
_cached_client: language_v2.LanguageServiceClient | None = None


def _get_client() -> language_v2.LanguageServiceClient:
    global _cached_client
    if _cached_client is None:
        _cached_client = language_v2.LanguageServiceClient()
    return _cached_client


# 閾値設定（必要に応じて調整）
SCORE_THRESHOLD = 0.25
MAGNITUDE_THRESHOLD = 0.6
 
# 感情プリセット定義
TETO_OVERACTIVE = "teto-overactive"
TETO_LOW_KEY = "teto-low-key"
TETO_WHISPER = "teto-whisper"
TETO_POWERFUL = "teto-powerful"
TETO_SWEET = "teto-sweet"
 
 
def analyze_sentiment(text: str) -> dict:
    """GCP NL API でテキストの感情スコアを取得"""
    client = _get_client()
 
    document = {
        "content": text,
        "type_": language_v2.Document.Type.PLAIN_TEXT,
        "language_code": "ja",
    }
 
    response = client.analyze_sentiment(
        request={
            "document": document,
            "encoding_type": language_v2.EncodingType.UTF8,
        }
    )
 
    sentiment = response.document_sentiment
    return {
        "score": sentiment.score,
        "magnitude": sentiment.magnitude,
    }
 
 
def map_to_teto_emotion(score: float, magnitude: float) -> str:
    """
    score × magnitude → 重音テト感情プリセット
 
    score > 0.25  & mag > 0.6  → teto-overactive (興奮)
    score > 0.25  & mag ≤ 0.6  → teto-sweet      (愛情)
    score < -0.25 & mag > 0.6  → teto-powerful   (怒り)
    score < -0.25 & mag ≤ 0.6  → teto-whisper    (悲しみ)
    -0.25 ≤ score ≤ 0.25      → teto-low-key    (中立)
    """
    if score > SCORE_THRESHOLD:
        if magnitude > MAGNITUDE_THRESHOLD:
            return TETO_OVERACTIVE
        else:
            return TETO_SWEET
    elif score < -SCORE_THRESHOLD:
        if magnitude > MAGNITUDE_THRESHOLD:
            return TETO_POWERFUL
        else:
            return TETO_WHISPER
    else:
        return TETO_LOW_KEY
 
 
def get_teto_emotion(text: str) -> str:
    """メイン関数: テキスト → 感情プリセット名"""
    result = analyze_sentiment(text)
    return map_to_teto_emotion(result["score"], result["magnitude"])
 
 
def get_teto_emotion_with_debug(text: str) -> tuple[str, dict]:
    """デバッグ用: プリセット名 + 分析結果を返す"""
    result = analyze_sentiment(text)
    emotion = map_to_teto_emotion(result["score"], result["magnitude"])
    return emotion, result