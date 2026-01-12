import os
import mysql.connector
from mysql.connector import Error
from typing import List, Dict, Optional
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()

def get_db_connection():
    """建立並回傳資料庫連線"""
    try:
        if os.environ.get('INSTANCE_CONNECTION_NAME'):
            # Cloud SQL Connection via Unix Socket
            connection = mysql.connector.connect(
                unix_socket=f"/cloudsql/{os.environ.get('INSTANCE_CONNECTION_NAME')}",
                user=os.environ.get('DB_USER'),
                password=os.environ.get('DB_PASSWORD'),
                database=os.environ.get('DB_NAME')
            )
        else:
            # Local Connection
            connection = mysql.connector.connect(
                host=os.environ.get('DB_HOST'),
                user=os.environ.get('DB_USER'),
                password=os.environ.get('DB_PASSWORD'),
                database=os.environ.get('DB_NAME')
            )
        return connection
    except Error as e:
        print(f"資料庫連線失敗: {e}")
        return None

def get_recipes_by_ingredients(ingredients: List[str]) -> List[Dict]:
    """
    根據食材列表搜尋食譜。
    目前的邏輯是：只要食譜包含其中一種食材，就會被列入搜尋結果。
    可以根據需求修改為「包含所有食材」或「依照匹配數量排序」。
    """
    if not ingredients:
        return []

    connection = get_db_connection()
    if not connection:
        return []

    recipes = []
    try:
        cursor = connection.cursor(dictionary=True)

        # 1. 先找出這些食材對應的 ID
        # 使用 YOLO 標籤 (yolo_label) 或 中文名稱 (name/alias) 進行匹配
        # 這裡假設傳入的是中文名稱 (因為 inference.py 回傳的是 class_name，通常也是中文)
        # 如果 inference.py 回傳英文，需調整 SQL 查詢 yolo_label
        
        # 動態產生 SQL 參數佔位符 (%s)
        placeholders = ', '.join(['%s'] * len(ingredients))
        
        # 這裡假設 ingredients 是中文名稱，我們查詢 name 欄位
        # 如果需要更精確的匹配（例如別名），查詢會更複雜
        # 簡單起見，先查 name
        
        # 為了更強大的搜尋，我們通常會先查出 Ingredient IDs
        # 這裡直接用 JOIN 查詢食譜
        
        sql = f"""
            SELECT DISTINCT r.id, r.title, r.image_url, r.steps
            FROM RECIPES r
            JOIN RECIPE_MATERIALS rm ON r.id = rm.recipe_id
            JOIN INGREDIENTS i ON rm.ingredient_id = i.id
            WHERE i.yolo_label IN ({placeholders}) OR i.name IN ({placeholders})
            ORDER BY RAND()
            LIMIT 2;
        """
        
        print(f"[DEBUG] 執行 SQL 查詢: {sql}")
        print(f"[DEBUG] 參數: {ingredients}")
        
        cursor.execute(sql, ingredients * 2) 
        recipes = cursor.fetchall()
        
        # 為每個食譜查詢詳細食材清單
        for recipe in recipes:
            recipe_id = recipe['id']
            # 查詢該食譜所需的所有食材與數量
            ing_sql = """
                SELECT i.name, rm.amount 
                FROM RECIPE_MATERIALS rm
                JOIN INGREDIENTS i ON rm.ingredient_id = i.id
                WHERE rm.recipe_id = %s
            """
            cursor.execute(ing_sql, (recipe_id,))
            recipe_ingredients = cursor.fetchall()
            recipe['ingredients'] = recipe_ingredients

        print(f"[DEBUG] 查詢結果數量: {len(recipes)}")
        for r in recipes:
            print(f"  - {r['title']}")
            print(f"    食材: {r['ingredients']}")

    except Error as e:
        print(f"查詢食譜時發生錯誤: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            
    return recipes
