# 👨‍🍳 AI Chef Project

An AI-powered LINE Bot that recognizes ingredients from images and suggests recipes using YOLOv8 and Microservices architecture.

## 🚀 Features
*   **Image Recognition**: Detects ingredients using a custom-trained YOLO model.
*   **Smart Suggestions**: Recommends recipes based on available ingredients.
*   **User-Friendly Interface**: Interact easily via LINE Messenger.
*   **Cloud Native**: Fully deployed on Google Cloud Run with auto-scaling.

## 🛠 Tech Stack
*   **Frontend**: LINE Messaging API
*   **Backend**: Python (Flask)
*   **AI Model**: YOLO (You Only Look Once) for Object Detection
*   **Database**: MySQL (Cloud SQL)
*   **DevOps**: Docker, Google Cloud Build, Google Cloud Run (Microservices)

## 🏗 Architecture
The project is split into two microservices:
1.  **LineBot Service**: Handles user interaction and database logic.
2.  **Model Service**: A dedicated API for running the heavy YOLO inference.

## 📦 Installation & Setup
### Prerequisites
*   Python 3.10+
*   MySQL Database
*   LINE Developers Account
*   Google Cloud SDK (optional)

### 1. Local Development Setup

1.  **Clone the repository** (if you haven't already):
    ```bash
    git clone https://github.com/your-username/AI_Chef_Project.git
    cd AI_Chef_Project
    ```

2.  **Create and activate a virtual environment**:
    ```bash
    python -m venv venv
    # Windows
    .\venv\Scripts\activate
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Environment Configuration**:
    Create a `.env` file in the `linebot` directory with:
    ```env
    CHANNEL_ACCESS_TOKEN=your_token
    CHANNEL_SECRET=your_secret
    DB_HOST=localhost
    DB_USER=root
    DB_PASSWORD=your_password
    DB_NAME=ai_chef_db
    MODEL_API_URL=http://localhost:5001/predict
    ```

5.  **Run the Application**:
    ```bash
    python linebot/app.py
    ```

## 📝 Usage
1.  Add the LINE Bot as a friend.
2.  Type **"食譜功能"** to enter Recipe Mode.
3.  Upload an image of ingredients.

## 📄 License
Distributed under the MIT License.
