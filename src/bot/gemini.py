from google import genai
import asyncio
import re

class GeminiSummarizer:
    def __init__(self, api_key, model_name='gemini-2.5-flash-lite'):
        # 修正：configure ではなく Client をインスタンス化する
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.url_pattern = r'https?://[\w/:%#\$&\?\(\)~\.=\+\-]+'

    async def get_summary(self, text):
        prompt = f"""
        メッセージに含まれるURLの内容を推測し、その場所やサイトの魅力を紹介してください。
    
    【ルール】
    ・URL（http...）は絶対に読み上げないでください。
    ・「パスタが美味しいらしいよ！」「ここ、夜景が綺麗なんだって」のように、
      友達に教えるような短い1文で出力してください。
    ・URL以外の文字が含まれる場合は、その文脈も考慮してください。
    
    対象メッセージ: {text}"""

        try:
            # 修正：client.models.generate_content を使用する
            # asyncio.to_thread を使わなくても、SDK自体に同期/非同期の差があるが、
            # 現状の構造を維持してスレッドで実行します。
            def call_gemini():
                return self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )

            response = await asyncio.to_thread(call_gemini)
            
            # 結果の取得
            result = response.text.strip()
            
            # 不要なURLを念のため除去
            return re.sub(self.url_pattern, '', result)

        except Exception as e:
            print(f"Gemini Error: {e}")
            return "面白そうなリンクだね！"
        
    async def get_answer(self, text):
        # プロンプトにあかりちゃんの性格や禁止事項を少し追加
        prompt = f"""
        あなたは「紲星あかり」という女の子のキャラクターです。
        以下の問いかけに対して、明るく親しみやすい口調で1文で答えてください。
        
        【ルール】
        ・「〜だよ」「〜だね！」など、あかりちゃんらしい語尾を使ってください。
        ・記号（** や # など）は絶対に使わないでください。

        
        ☆運勢占いのルール
        ・運勢を占ってほしいと言われたら以下のルールをもとに占ってください。
        ・運勢を「大吉」「中吉」「小吉」から選んでそれに沿ったコメントをしてください。
        ・ラッキーアイテムやラッキーカラーも一緒に教えてあげてください。


        対象メッセージ: {text}"""
        

        try:
            def call_gemini():
                return self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )

            response = await asyncio.to_thread(call_gemini)
            
            # 結果を取得
            result = response.text.strip()
            
            # 念のためMarkdownの記号（*）を除去してVOICEROIDの誤読を防ぐ
            result = result.replace('*', '')
            
            return result

        except Exception as e:
            print(f"Gemini Error: {e}")
            return "えへへ、ちょっと分からなかったかも。もう一回教えて？"
        
                