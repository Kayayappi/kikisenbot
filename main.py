import sys
import os
import logging
# プロジェクトのルート（kikisenbot）と src フォルダを検索パスに強制登録
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)
    sys.path.append(os.path.join(current_dir, "src"))
from src.bot.core import MyBot  # 先ほど作成したBotクラス
from dotenv import load_dotenv


if __name__ == "__main__":
    # ログ設定
    logging.basicConfig(
        level=logging.INFO,
        format='[%(asctime)s] [%(levelname)-8s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # .envファイルから環境変数をロード
    load_dotenv()

    # Botのインスタンスを作成して起動
    bot = MyBot()
    bot.run(os.getenv("DISCORD_BOT_TOKEN"))