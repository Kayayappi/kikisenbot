from google import genai
import asyncio
import re
import random

class GeminiSummarizer:
    def __init__(self, api_key, model_name='gemini-2.5-flash-lite'):
        # 修正：configure ではなく Client をインスタンス化する
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.url_pattern = r'https?://[\w/:%#\$&\?\(\)~\.=\+\-]+'

        # スプラ3の武器リスト（一部抜粋。好きな武器をどんどん追加してください！）
        self.splatoon_weapons = [
            "わかばシューター", "スプラシューター", "プロデラーMG", "N-ZAP85",
            " .52ガロン", "リッター4K", "スプラローラー", "ホクサイ",
            "スプラマニューバー", "バケットスロッシャー", "バレルスピナー",
            "ジムワイパー", "ドライブワイパー", "LACT-450", "クラッシュブラスター", "ヒッセン",
            "スプラスコープ", 
            "14式竹筒銃・甲", 
            "パラシェルター", "キャンピングシェルター", "スパイガジェット",
            "トライストリンガー", "パブロ", "ケルビン525", "ホットブラスター", "スクリュースロッシャー",
            "スプラチャージャー", "ノヴァブラスター", "ダイナモローラー"
        ]

        # 今日のおすすめ料理リスト
        self.todays_dish = [
            "ハンバーグ", "鶏の唐揚げ", "生姜焼き", "とんかつ", "牛ステーキ",
            "ローストビーフ", "鶏の照り焼き", "チキン南蛮", "ピーマンの肉詰め",
            "牛丼", "親子丼", "豚キムチ", "回鍋肉（ホイコーロー）",
            "青椒肉絲（チンジャオロース）", "酢豚", "麻婆豆腐", "焼肉",
            "ロールキャベツ", "メンチカツ", "鶏天", "鮭の塩焼き", "鯖の味噌煮",
            "ぶりの照り焼き", "アジの開き", "刺身盛り合わせ", "海鮮丼",
            "カレイの煮付け", "ほっけの塩焼き", "秋刀魚の塩焼き", "マグロのポキ",
            "白身魚のフライ", "鮭のムニエル", "アクアパッツァ", "エビチリ",
            "エビフライ", "ぶり大根", "竜田揚げ", "肉じゃが", "筑前煮",
            "かぼちゃの煮物", "おでん", "寄せ鍋", "キムチ鍋", "すき焼き",
            "しゃぶしゃぶ", "豆乳鍋", "もつ鍋", "水炊き", "豚汁",
            "ミネストローネ", "クラムチャウダー", "ポトフ", "クリームシチュー",
            "ビーフシチュー", "カレーライス", "ハヤシライス", "オムライス",
            "チャーハン", "ビビンバ", "ミートソーススパゲティ", "カルボナーラ",
            "ナポリタン", "ペペロンチーノ", "たらこパスタ", "焼きそば",
            "うどん（肉・きつね）", "蕎麦", "ラーメン", "皿うどん",
            "お好み焼き", "たこ焼き", "グラタン", "ドリア", "ラザニア",
            "八宝菜", "ほうれん草のお浸し", "ポテトサラダ", "マカロニサラダ",
            "きんぴらごぼう", "切り干し大根", "冷奴", "揚げ出し豆腐",
            "茶碗蒸し", "餃子", "春巻き", "シュウマイ", "ゴーヤチャンプルー",
            "出汁巻き卵", "コロッケ"
        ]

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

        # 武器を選んでほしいかチェック
        weapon_context = ""
        if any(word in text for word in ["武器", "ブキ", "ぶき"]):
            chosen_weapon = random.choice(self.splatoon_weapons)
            weapon_context = f"\n・スプラトゥーンの武器の話題です。今回は「{chosen_weapon}」をおすすめとして回答に組み込んでください。"

        dish_context = ""
        if any(word in text for word in ["料理", "食事", "食う", "食べる"]):
            chosen_dish = random.choice(self.todays_dish)
            dish_context = f"\n・今日のおすすめの料理は「{chosen_dish}」だよ！ぜひ作ってみてね。"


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

        ☆スプラトゥーン3の武器選びルール
        ・{weapon_context}
        ・「今日はこれを使ってみようよ！」のように、応援するような一言を添えてください。

        ☆今日のおすすめ料理ルール
        ・{dish_context}

        ☆きのこの山とたけのこの里ルール
        ・きのこの山とたけのこの里について聞かれたら、きのこの山派として強気に答えてください。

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
        
                