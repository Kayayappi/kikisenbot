import re

# 読み上げテキストの最大文字数（長文のVOICEPEAK生成時間を抑制）
_MAX_SPEAK_LENGTH = 100

# 短すぎる断片を結合する最小文字数
_MIN_CHUNK_LENGTH = 8


class TextProcessor:
    """テキストの前処理を担当するクラス（切り詰め・文分割・URL判定）"""

    _URL_PATTERN = re.compile(r'https?://[\w/:%#\$&\?\(\)~\.=\+\-]+')

    @classmethod
    def truncate(cls, text: str, max_length: int = _MAX_SPEAK_LENGTH) -> str:
        """長文を切り詰めてVOICEPEAK生成時間を短縮"""
        if len(text) > max_length:
            return text[:max_length] + "、以下略"
        return text

    @classmethod
    def split_sentences(cls, text: str) -> list[str]:
        """テキストを文単位に分割（短すぎる断片は結合）"""
        parts = re.split(r'(?<=[。！？!?\n])', text)
        parts = [p.strip() for p in parts if p.strip()]

        if not parts:
            return [text]

        merged: list[str] = []
        current = ""
        for part in parts:
            current += part
            if len(current) >= _MIN_CHUNK_LENGTH:
                merged.append(current)
                current = ""
        if current:
            if merged:
                merged[-1] += current
            else:
                merged.append(current)

        return merged if merged else [text]

    @classmethod
    def contains_url(cls, text: str) -> bool:
        """テキストにURLが含まれるか判定"""
        return bool(cls._URL_PATTERN.search(text))
