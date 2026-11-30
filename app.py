import streamlit as st
import streamlit.components.v1 as components
import os
import io
import json
import uuid
import base64
import urllib.request
import urllib.error
import urllib.parse
import pandas as pd
import qrcode
from PIL import Image
from datetime import datetime

try:
    from quiz_data import QUIZ_QUESTIONS
except ImportError:
    QUIZ_QUESTIONS = []

st.set_page_config(
    page_title="Виртуальный музей поискового отряда им. Ф.А. Колтыги",
    page_icon="🎖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

ADMIN_LOGIN = "admin"
ADMIN_PASSWORD = "1945"

GITHUB_REPO = "Danilserver/muzey-vov"
GITHUB_BRANCH = "main"
SITE_URL = "https://streamlit.app"

MEDIA_DIR = "museum_files"
ALBUM_DIR = "album_files"
DATA_FILE = "exhibits.json"
ALBUM_FILE = "album.json"
STATS_FILE = "site_stats.json"

os.makedirs(MEDIA_DIR, exist_ok=True)
os.makedirs(ALBUM_DIR, exist_ok=True)

st.markdown("""
<style>
    .stApp {
        background-color: #FAF8F5;
        color: #26201B;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
    }
    div[data-testid="stToolbar"],
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"],
    #MainMenu,
    footer {
        visibility: hidden !important;
        display: none !important;
    }
    .block-container {
        max-width: 1040px !important;
        padding-top: 1.2rem !important;
        padding-bottom: 3rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
    }
    section[data-testid="stSidebar"] {
        background-color: #F2ECE1 !important;
        border-right: 1px solid #E2D8C8;
    }
    .museum-banner {
        background: linear-gradient(135deg, #4A151B 0%, #2C0B0E 100%);
        padding: 24px 28px;
        border-radius: 14px;
        border-bottom: 3px solid #C59B27;
        color: #FDFBF7;
        margin-bottom: 18px;
        box-shadow: 0 4px 16px rgba(44, 11, 14, 0.14);
    }
    .museum-banner h1 {
        color: #FDFBF7 !important;
        font-family: 'Georgia', serif;
        font-size: clamp(1.3rem, 2.2vw, 1.75rem) !important;
        margin: 0 0 8px 0 !important;
        line-height: 1.3 !important;
    }
    .museum-banner p {
        color: #E8D8B5;
        font-size: 0.96rem !important;
        margin: 0 !important;
        line-height: 1.45 !important;
    }
    .stat-card {
        background-color: #FFFFFF;
        border: 1px solid #E6DEC8;
        border-top: 3px solid #8B1E24;
        border-radius: 10px;
        padding: 14px 10px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.03);
        height: 100%;
    }
    .stat-num {
        font-family: 'Georgia', serif;
        font-size: 1.65rem;
        font-weight: bold;
        color: #8B1E24;
        line-height: 1.2;
    }
    .stat-label {
        font-size: 0.84rem;
        color: #5C4D3C;
        margin-top: 4px;
        line-height: 1.3;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E5DEC9 !important;
        border-radius: 12px !important;
        padding: 18px 20px !important;
        margin-bottom: 12px !important;
        box-shadow: 0 2px 10px rgba(43, 33, 24, 0.04) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] h2,
    div[data-testid="stVerticalBlockBorderWrapper"] h3 {
        font-family: 'Georgia', serif !important;
        color: #2C0B0E !important;
        line-height: 1.35 !important;
        margin-bottom: 8px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] p,
    div[data-testid="stVerticalBlockBorderWrapper"] li {
        font-size: 1rem !important;
        line-height: 1.65 !important;
        color: #2B241E !important;
        max-width: 72ch;
    }
    button[data-baseweb="tab"] {
        padding: 8px 14px !important;
        font-size: 0.95rem !important;
        font-weight: 500 !important;
    }
    .stButton > button {
        background-color: #7A1C21;
        color: #FFFFFF;
        border: 1px solid #7A1C21;
        border-radius: 8px;
        font-weight: 500;
        font-size: 0.92rem !important;
        padding: 0.45rem 1rem !important;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        background-color: #591216;
        color: #FDFBF7;
        border-color: #C59B27;
    }
    @media (max-width: 768px) {
        .block-container {
            padding: 0.8rem 0.9rem !important;
        }
        .museum-banner {
            padding: 16px 18px;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            padding: 14px !important;
        }
    }
</style>
""", unsafe_allow_html=True)

# --- Синхронизация с GitHub и работа с файлами ---
def get_github_token():
    try:
        return st.secrets.get("GITHUB_TOKEN", None)
    except Exception:
        return None

def github_push_file(local_path, repo_path, commit_msg="Автообновление архива музея"):
    token = get_github_token()
    if not token or not os.path.exists(local_path):
        return False

    clean_repo_path = urllib.parse.quote(repo_path.replace("\\", "/"))
    url = f"https://github.com{GITHUB_REPO}/contents/{clean_repo_path}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "MuseumApp"
    }

    sha = None
    try:
        req = urllib.request.Request(f"{url}?ref={GITHUB_BRANCH}", headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            sha = res_data.get("sha")
    except Exception:
        sha = None

    with open(local_path, "rb") as f:
        content_b64 = base64.b64encode(f.read()).decode("utf-8")

    payload = {
        "message": commit_msg,
        "content": content_b64,
        "branch": GITHUB_BRANCH
    }
    if sha:
        payload["sha"] = sha

    try:
        put_req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="PUT"
        )
        with urllib.request.urlopen(put_req, timeout=30) as resp:
            return resp.status in (200, 201)
    except Exception as e:
        st.warning(f"⚠️ Ошибка сохранения на GitHub: {e}")
        return False

def save_media_and_sync(uploaded_file, target_dir):
    ext = os.path.splitext(uploaded_file.name).lower()
    unique_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"

    if ext in [".jpg", ".jpeg", ".png"]:
        file_path = f"{target_dir}/{unique_name}.jpg"
        img = Image.open(uploaded_file)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.thumbnail((1600, 1600))
        img.save(file_path, format="JPEG", quality=82, optimize=True)
    else:
        file_path = f"{target_dir}/{unique_name}{ext}"
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

    github_push_file(file_path, file_path, f"Добавлен файл {os.path.basename(file_path)}")
    return file_path

def load_json(file_path, default_val):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_val

def save_json(file_path, data, sync_msg="Обновление данных музея"):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    github_push_file(file_path, file_path, sync_msg)

def fix_path(path, fallback_dir=MEDIA_DIR):
    if not path:
        return None
    clean_path = path.replace("\\", "/")
    if os.path.exists(clean_path):
        return clean_path
    alt_path = os.path.join(fallback_dir, os.path.basename(clean_path))
    if os.path.exists(alt_path):
        return alt_path
    return None

def generate_qr_png(url_str):
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(url_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#2C0B0E", back_color="#FFFDF9")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def format_museum_text(raw_text):
    if not raw_text:
        return ""
    keywords = [
        "Звание и должность:",
        "Подвиг:",
        "Награды:",
        "Историческая справка:",
        "Описание экспоната:"
    ]
    formatted = raw_text
    for kw in keywords:
        formatted = formatted.replace(kw, f"**{kw}**")
    return formatted

def get_logo_html():
    custom_logo = fix_path("logo.png", MEDIA_DIR)
    if custom_logo:
        with open(custom_logo, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f'<img src="data:image/png;base64,{b64}" alt="Эмблема отряда" style="width: 88px; height: 88px; border-radius: 50%; border: 2px solid #C59B27; box-shadow: 0 3px 10px rgba(0,0,0,0.35); flex-shrink: 0; object-fit: cover;">'
    return '<div style="width: 82px; height: 82px; border-radius: 50%; border: 2px solid #C59B27; background: rgba(255,255,255,0.08); display: flex; align-items: center; justify-content: center; font-size: 38px; flex-shrink: 0;">🎖️</div>'

def find_hero_portrait(keyword, exhibits_list):
    if not keyword:
        return None
    kw = keyword.lower()
    for item in exhibits_list:
        if kw in item.get("title", "").lower():
            img = fix_path(item.get("image"), MEDIA_DIR)
            if img:
                return img
    return None

def render_3d_viewer(glb_path):
    with open(glb_path, "rb") as f:
        glb_b64 = base64.b64encode(f.read()).decode("utf-8")
    html_code = f"""
    <script type="module" src="https://googleapis.com"></script>
