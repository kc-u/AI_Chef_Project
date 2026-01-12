import sys
import os
from typing import Optional, Dict

from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import (
    MessageEvent, TextMessage, TextSendMessage, ImageMessage
)
from dotenv import load_dotenv
import tempfile
import requests

# 取得當前腳本所在的目錄路徑
current_dir = os.path.dirname(os.path.abspath(__file__))

# --- 設定與初始化 ---

def load_environment_variables() -> None:
    """
    載入環境變數。
    嘗試從當前腳本目錄載入 .env 檔案。
    """
    env_path = os.path.join(current_dir, '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
        print(f"正在從以下路徑載入 .env: {env_path}")
    else:
        print(f"警告: 在 {env_path} 找不到 .env 檔案")

# 執行環境變數載入
load_environment_variables()

app = Flask(__name__)

# 讀取 LINE Bot 所需的金鑰
CHANNEL_ACCESS_TOKEN: Optional[str] = os.environ.get('CHANNEL_ACCESS_TOKEN')
CHANNEL_SECRET: Optional[str] = os.environ.get('CHANNEL_SECRET')

# 驗證金鑰是否存在
if CHANNEL_ACCESS_TOKEN:
    # 為了安全起見，只印出前幾個字元進行確認
    print(f"CHANNEL_ACCESS_TOKEN 已載入: {CHANNEL_ACCESS_TOKEN[:5]}...")
else:
    print("錯誤: 缺少 CHANNEL_ACCESS_TOKEN")

if CHANNEL_SECRET:
    print(f"CHANNEL_SECRET 已載入: {CHANNEL_SECRET[:5]}...")
else:
    print("錯誤: 缺少 CHANNEL_SECRET")

if not CHANNEL_ACCESS_TOKEN or not CHANNEL_SECRET:
    print("嚴重錯誤: 缺少必要的金鑰配置。程式將終止。")
    sys.exit(1)

# 初始化 LINE Bot API 與 Webhook Handler
line_bot_api = LineBotApi(CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)

# --- 狀態管理 ---

# 簡單的記憶體內狀態管理
# 格式: {user_id: "state_name"}
# 用於判斷使用者是否處於特定模式（例如：食譜模式）
user_state: Dict[str, str] = {}

class UserStateManager:
    """
    負責管理使用者狀態的輔助類別。
    """
    @staticmethod
    def set_state(user_id: str, state: str) -> None:
        user_state[user_id] = state

    @staticmethod
    def get_state(user_id: str) -> Optional[str]:
        return user_state.get(user_id)

    @staticmethod
    def clear_state(user_id: str) -> None:
        if user_id in user_state:
            del user_state[user_id]

# --- 路由與控制器 ---

@app.route("/callback", methods=['POST'])
def callback():
    """
    LINE Bot 的 Webhook 回呼接口。
    負責接收 LINE 平台傳送過來的請求並驗證簽章。
    """
    # 取得 X-Line-Signature 標頭值 (用於驗證請求來源)
    signature = request.headers['X-Line-Signature']

    # 取得請求內容 (Request Body)
    body = request.get_data(as_text=True)
    app.logger.info("收到請求內容: " + body)

    # 處理 Webhook 內容
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        print("無效的簽章。請檢查您的 Channel Access Token 與 Channel Secret。")
        abort(400)

    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event: MessageEvent):
    """
    處理文字訊息事件。
    """
    user_id = event.source.user_id
    user_text = event.message.text.strip()

    if user_text == "食譜功能":
        # 進入食譜模式
        UserStateManager.set_state(user_id, "recipe_mode")
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text="已進入食譜模式，請上傳一張食材照片！")
        )
    elif user_text == "離開":
        # 離開目前的模式
        UserStateManager.clear_state(user_id)
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text="已離開食譜模式。")
        )
    else:
        # 預設行為：回聲 (Echo)
        # 您可以在此處加入更多的關鍵字判斷邏輯
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=f"您說了: {event.message.text}")
        )

@handler.add(MessageEvent, message=ImageMessage)
def handle_image(event: MessageEvent):
    """
    處理圖片訊息事件。
    主要用於食譜模式下的食材辨識。
    """
    user_id = event.source.user_id
    
    # 檢查使用者是否處於 '食譜模式'
    if UserStateManager.get_state(user_id) == "recipe_mode":
        try:
            # 取得圖片內容
            message_content = line_bot_api.get_message_content(event.message.id)
            
            # 將圖片內容寫入暫存檔案
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tf:
                for chunk in message_content.iter_content():
                    tf.write(chunk)
                temp_file_path = tf.name

            # 呼叫模型 API 進行推論
            base_url = os.environ.get('MODEL_API_URL', 'http://localhost:5001/predict').rstrip('/')
            if not base_url.endswith('/predict'):
                model_api_url = f"{base_url}/predict"
            else:
                model_api_url = base_url
                
            print(f"正在呼叫模型 API: {model_api_url}")
            
            detected_ingredients = []
            try:
                with open(temp_file_path, 'rb') as img_file:
                    response = requests.post(model_api_url, files={'image': img_file})
                
                if response.status_code == 200:
                    result = response.json()
                    detected_ingredients = result.get('detected_ingredients', [])
                    print(f"API 回傳結果: {detected_ingredients}")
                else:
                    print(f"模型 API 錯誤: {response.status_code} - {response.text}")
            except Exception as e:
                print(f"呼叫模型 API 失敗: {e}")

            # 清理暫存檔案
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

            # 根據偵測結果構建回覆
            if detected_ingredients:
                ingredients_str = ", ".join(detected_ingredients)
                
                # 從資料庫搜尋食譜
                
                # 注意：由於 app.py 是入口腳本，不能使用相對匯入 (from .database)
                # 這裡嘗試使用 absolute import，依賴 sys.path 包含專案根目錄
                try:
                    from linebot.database import get_recipes_by_ingredients
                except ImportError:
                     # Fallback if linebot package is not found, try direct import
                    from database import get_recipes_by_ingredients

                recipes = get_recipes_by_ingredients(detected_ingredients)
                
                if recipes:
                    reply_text = f"偵測到的食材有：{ingredients_str}\n\n為您推薦以下食譜：\n"
                    separator = "-" * 20 + "\n"
                    
                    for recipe in recipes:
                        reply_text += separator
                        reply_text += f"🍳 {recipe['title']}\n"
                        
                        # 顯示所需食材
                        reply_text += "\n🥕 所需食材：\n"
                        ing_list = []
                        for ing in recipe.get('ingredients', []):
                            amount_str = f" {ing['amount']}" if ing['amount'] else ""
                            ing_list.append(f"{ing['name']}{amount_str}")
                        reply_text += "、".join(ing_list) + "\n"
                        
                        # 顯示步驟
                        reply_text += "\n📝 步驟：\n"
                        steps_data = recipe.get('steps', '無步驟說明')
                        
                        try:
                            # 嘗試解析 JSON 格式的步驟
                            import json
                            steps_list = json.loads(steps_data)
                            if isinstance(steps_list, list):
                                for step in steps_list:
                                    # 提取步驟編號和內容
                                    num = step.get('step_number', '')
                                    content = step.get('content', '').strip()
                                    if num and content:
                                        reply_text += f"{num}. {content}\n"
                            else:
                                # 如果不是 list，直接顯示 (可能是舊格式或純文字)
                                reply_text += f"{steps_data}\n"
                        except (json.JSONDecodeError, TypeError):
                            # 解析失敗，當作一般字串顯示
                            reply_text += f"{steps_data}\n"
                        
                    reply_text += separator
                else:
                    reply_text = f"偵測到的食材有：{ingredients_str}\n\n但在資料庫中找不到相關的食譜。"
            else:
                reply_text = "未能偵測到任何食材，請再試一次。"

            # 回覆使用者
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=reply_text)
            )
            
        except Exception as e:
            print(f"處理圖片時發生錯誤: {e}")
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text="處理照片時發生錯誤，請稍後再試。")
            )

if __name__ == "__main__":
    # 啟動 Flask 應用程式
    app.run(port=5000)