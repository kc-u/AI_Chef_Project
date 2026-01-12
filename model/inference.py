from ultralytics import YOLO
import os
from typing import List, Optional

# 獲取當前腳本所在的目錄路徑
# 確保無論從何處執行腳本，都能正確定位到模型檔案
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "0107_best.pt")

class ModelLoader:
    """
    負責載入 YOLO 模型並進行推論的單例類別 (Singleton-like behavior via module level instance)。
    """
    _model: Optional[YOLO] = None

    @classmethod
    def get_model(cls) -> YOLO:
        """
        獲取已載入的模型實例。如果尚未載入，則進行載入。
        
        Returns:
            YOLO: 已載入的 YOLO 模型物件。
            
        Raises:
            Exception: 如果模型載入失敗，將拋出異常。
        """
        if cls._model is None:
            try:
                print(f"正在從以下路徑載入模型: {MODEL_PATH}...")
                cls._model = YOLO(MODEL_PATH)
                print("模型載入成功。")
            except Exception as e:
                print(f"載入自訂模型時發生錯誤: {e}")
                # 這裡可以根據需求決定是否要重新拋出異常或進行其他錯誤處理
                raise e
        return cls._model

def predict_image(image_path: str) -> List[str]:
    """
    對指定的圖片路徑進行推論，並回傳偵測到的物件類別名稱。

    Args:
        image_path (str): 圖片的檔案路徑。

    Returns:
        List[str]: 偵測到的物件類別名稱列表（去除重複）。
    """
    # 確保模型已載入
    model = ModelLoader.get_model()
    
    # 執行推論
    results = model(image_path, conf=0.15)
    
    detected_items = []
    
    # 解析推論結果
    print(f"推論完成，結果數量: {len(results)}")
    for result in results:
        # result.boxes.cls 包含所有偵測到的類別 ID
        # result.names 是類別 ID 對應到名稱的字典
        if result.boxes:
            print(f"偵測到的物件數量: {len(result.boxes)}")
            for box in result.boxes:
                class_id = int(box.cls)
                conf = float(box.conf)
                class_name = result.names[class_id]
                print(f"  - 類別: {class_name}, 信賴度: {conf:.2f}")
                detected_items.append(class_name)
        else:
            print("未偵測到任何邊界框 (Bounding Boxes)。")
    
    # 去除重複的偵測結果，並轉換為列表回傳
    result_list = list(set(detected_items))
    print(f"最終回傳的食材列表: {result_list}")
    return result_list

if __name__ == "__main__":
    # 測試邏輯
    # 當直接執行此檔案時，會嘗試載入模型以驗證功能
    try:
        ModelLoader.get_model()
        print("模組測試完成：模型可正常載入。")
    except Exception as e:
        print(f"模組測試失敗：{e}")
