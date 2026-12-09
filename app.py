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

from achinsk_sections import render_immortal_regiment

st.set_page_config(
    page_title="Виртуальный музей поискового отряда им. Ф.А. Колтыги",
    page_icon="🎖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

def _get_secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default

ADMIN_LOGIN = _get_secret("ADMIN_LOGIN", "")
ADMIN_PASSWORD = _get_secret("ADMIN_PASSWORD", "")
ADMIN_CONFIGURED = bool(ADMIN_LOGIN and ADMIN_PASSWORD)

GITHUB_REPO = "Danilserver/muzey-vov"
GITHUB_BRANCH = "main"
SITE_URL = "https://muzey-vov-poisk24.streamlit.app/"

MEDIA_DIR = "museum_files"
ALBUM_DIR = "album_files"
DATA_FILE = "exhibits.json"
ALBUM_FILE = "album.json"
STATS_FILE = "site_stats.json"
MENU_FILE = "menu_config.json"
CUSTOM_LOGO_PATH = "museum_files/site_logo.png"

os.makedirs(MEDIA_DIR, exist_ok=True)
os.makedirs(ALBUM_DIR, exist_ok=True)

DEFAULT_MENU_ITEMS = [
    {"id": "museum", "label": "🖼️ Залы музея", "visible": True, "custom": False, "content": ""},
    {"id": "regiment", "label": "🎖️ Бессмертный полк школы № 11", "visible": True, "custom": False, "content": ""},
    {"id": "quiz", "label": "🎯 Квиз: Герои Ачинска", "visible": True, "custom": False, "content": ""},
    {"id": "album", "label": "📸 Фотоальбом", "visible": True, "custom": False, "content": ""},
    {"id": "about", "label": "📖 О нас и отзывы", "visible": True, "custom": False, "content": ""}
]

st.markdown("""
<style>
    .stApp {
        background-color: #FAF8F5;
        color: #26201B;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    div[data-testid="stToolbar"],
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"],
    #MainMenu,
    footer {
        visibility: hidden !important;
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }
    .block-container {
        max-width: 1040px !important;
        padding-top: 1.4rem !important;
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
    /* Улучшенные кнопки-пилюли горизонтального меню (st.pills) */
    div[data-testid="stPills"] {
        background-color: #F2ECE1;
        border: 1px solid #DFD3BC;
        border-radius: 12px;
        padding: 8px 10px;
        margin-bottom: 14px;
    }
    div[data-testid="stPills"] button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.94rem !important;
        padding: 6px 14px !important;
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
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{clean_repo_path}"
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
    ext = os.path.splitext(uploaded_file.name)[1].lower()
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

def save_custom_logo(uploaded_logo):
    img = Image.open(uploaded_logo)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img.thumbnail((400, 400))
    img.save(CUSTOM_LOGO_PATH, format="PNG", optimize=True)
    return github_push_file(CUSTOM_LOGO_PATH, CUSTOM_LOGO_PATH, "Обновлена эмблема музея")

def load_json(file_path, default_val):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_val

def save_json(file_path, data, sync_msg="Обновление данных музея"):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    return github_push_file(file_path, file_path, sync_msg)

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
    custom_logo = fix_path(CUSTOM_LOGO_PATH, MEDIA_DIR) or fix_path("logo.png", MEDIA_DIR)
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
    html_code = (
        '<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.4.0/model-viewer.min.js"></script>'
        '<div style="background: radial-gradient(circle, #38332B 0%, #1C1915 100%); border: 2px solid #C59B27; border-radius: 10px; padding: 8px; text-align: center;">'
        f'<model-viewer src="data:model/gltf-binary;base64,{glb_b64}" alt="3D-модель экспоната" auto-rotate camera-controls shadow-intensity="1" style="width: 100%; height: 400px; background-color: transparent;"></model-viewer>'
        '<div style="color: #E8D8B5; font-family: sans-serif; font-size: 13px; margin-top: 6px;">🖱️ Удерживайте левую кнопку мыши (или палец на телефоне), чтобы вращать 3D-экспонат на 360° • Колёсико — приближение</div>'
        '</div>'
    )
    components.html(html_code, height=445)

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False
if "candle_lit" not in st.session_state:
    st.session_state["candle_lit"] = False
if "show_login_box" not in st.session_state:
    st.session_state["show_login_box"] = False
if "selected_exhibit_idx" not in st.session_state:
    st.session_state["selected_exhibit_idx"] = None

if "item" in st.query_params:
    st.session_state["selected_exhibit_idx"] = str(st.query_params["item"])

if "quiz_idx" not in st.session_state:
    st.session_state["quiz_idx"] = 0
if "quiz_score" not in st.session_state:
    st.session_state["quiz_score"] = 0
if "quiz_answered" not in st.session_state:
    st.session_state["quiz_answered"] = False
if "quiz_last_correct" not in st.session_state:
    st.session_state["quiz_last_correct"] = None
if "quiz_selected_opt" not in st.session_state:
    st.session_state["quiz_selected_opt"] = None

stats = load_json(STATS_FILE, {"candles": 142, "guestbook": []})
stats.setdefault("total_visits", 0)
stats.setdefault("daily_visits", {})
stats.setdefault("exhibit_views", {})
stats.setdefault("quiz_completions", 0)
stats.setdefault("quiz_total_score", 0)
stats.setdefault("quiz_total_questions", 0)

if "visit_counted" not in st.session_state:
    st.session_state["visit_counted"] = True
    today_str = datetime.now().strftime("%Y-%m-%d")
    stats["total_visits"] += 1
    stats["daily_visits"][today_str] = stats["daily_visits"].get(today_str, 0) + 1
    if stats["total_visits"] % 5 == 0:
        save_json(STATS_FILE, stats, "Обновление статистики посещений")
    else:
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=4)

exhibits = load_json(DATA_FILE, [])
_needs_id_save = False
for _i, _ex in enumerate(exhibits):
    if not _ex.get("id"):
        _ex["id"] = uuid.uuid4().hex[:8]
        _needs_id_save = True
if _needs_id_save:
    save_json(DATA_FILE, exhibits, "Добавлены стабильные ID карточек экспонатов")
album_photos = load_json(ALBUM_FILE, [])
raw_menu_items = load_json(MENU_FILE, DEFAULT_MENU_ITEMS)
menu_items = [m for m in raw_menu_items if m.get("id") != "achinsk_map"]
if not menu_items:
    menu_items = DEFAULT_MENU_ITEMS

with st.sidebar:
    st.markdown("### 🕯️ Акция «Свеча памяти»")
    st.write(f"Зажжено свечей в память о героях-земляках: **{stats['candles']}**")
    if st.session_state["candle_lit"]:
        st.success("Ваша свеча памяти горит. Спасибо!")

    st.divider()
    st.markdown("### 🔐 Кабинет хранителя")
    if not st.session_state["is_admin"]:
        if not ADMIN_CONFIGURED:
            st.warning("⚠️ Вход администратора не настроен: добавьте ADMIN_LOGIN и ADMIN_PASSWORD в Secrets.")
        with st.form("sidebar_login_form"):
            login_input = st.text_input("Логин")
            password_input = st.text_input("Пароль", type="password")
            login_btn = st.form_submit_button("Войти", use_container_width=True)
            if login_btn:
                if ADMIN_CONFIGURED and login_input.strip() == ADMIN_LOGIN and password_input.strip() == ADMIN_PASSWORD:
                    st.session_state["is_admin"] = True
                    st.session_state["show_login_box"] = False
                    st.rerun()
                else:
                    st.error("Неверный логин или пароль")
    else:
        st.success("✅ Режим администратора")
        if get_github_token():
            st.caption("☁️ Автосохранение на GitHub активно")
        else:
            st.warning("⚠️ Добавьте GITHUB_TOKEN в Secrets на Streamlit Cloud для вечного сохранения.")
        if st.button("🚪 Выйти", key="sb_logout", use_container_width=True):
            st.session_state["is_admin"] = False
            st.rerun()

is_admin = st.session_state["is_admin"]

top_col1, top_col2, top_col3 = st.columns([2.2, 1.3, 1.1])
with top_col1:
    st.caption(f"🕯️ Акция «Свеча памяти» — зажжено свечей: **{stats['candles']}**")
with top_col2:
    if not st.session_state["candle_lit"]:
        if st.button("🕯️ Зажечь свечу памяти", key="top_candle", use_container_width=True):
            stats["candles"] += 1
            save_json(STATS_FILE, stats, "Зажжена свеча памяти")
            st.session_state["candle_lit"] = True
            st.rerun()
    else:
        st.caption("✅ Ваша свеча горит")
with top_col3:
    if not is_admin:
        if st.button("🔐 Вход для админа", key="top_login_toggle", use_container_width=True):
            st.session_state["show_login_box"] = not st.session_state["show_login_box"]
            st.rerun()
    else:
        if st.button("🚪 Выйти (Админ)", key="top_logout", use_container_width=True):
            st.session_state["is_admin"] = False
            st.rerun()

if st.session_state["show_login_box"] and not is_admin:
    with st.container(border=True):
        st.markdown("#### 🔐 Авторизация администратора музея")
        with st.form("main_login_form"):
            l_col1, l_col2, l_col3 = st.columns([1.5, 1.5, 1])
            with l_col1:
                m_login = st.text_input("Логин", placeholder="Введите логин")
            with l_col2:
                m_pass = st.text_input("Пароль", type="password", placeholder="Введите пароль")
            with l_col3:
                st.write("")
                st.write("")
                m_submit = st.form_submit_button("Войти", use_container_width=True)
            if m_submit:
                if ADMIN_CONFIGURED and m_login.strip() == ADMIN_LOGIN and m_pass.strip() == ADMIN_PASSWORD:
                    st.session_state["is_admin"] = True
                    st.session_state["show_login_box"] = False
                    st.rerun()
                else:
                    st.error("Неверный логин или пароль!")

logo_html = get_logo_html()
st.markdown(f"""
<div class="museum-banner" style="display: flex; align-items: center; gap: 20px; flex-wrap: wrap;">
    {logo_html}
    <div style="flex: 1; min-width: 240px;">
        <h1>Виртуальный музей поискового отряда имени Героя Советского Союза Ф.А. Колтыги</h1>
        <p>Цифровой архив памяти, находок полевых экспедиций и подвигов земляков • г. Ачинск, МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»</p>
    </div>
</div>
""", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown('<div class="stat-card"><div class="stat-num">18</div><div class="stat-label">Героев Советского Союза г. Ачинск</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="stat-card"><div class="stat-num">97</div><div class="stat-label">Поднято и перезахоронено бойцов РККА</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="stat-card"><div class="stat-num">17</div><div class="stat-label">Найдено солдатских медальонов</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="stat-card"><div class="stat-num">{len(exhibits)}</div><div class="stat-label">Экспонатов в цифровом архиве</div></div>', unsafe_allow_html=True)

st.write("")

HEROES_CATEGORY = "Герои Советского Союза г. Ачинск"

CATEGORIES = [
    HEROES_CATEGORY,
    "Личные вещи солдат и офицеров РККА",
    "Вооружение",
    "Находки поисковых экспедиций",
    "Фронтовые письма и документы",
    "Тыл — фронту"
]

ALBUM_ALBUMS = [
    "Вахта Памяти (д. Цемена, Новгородская обл.)",
    "Будни и сборы поискового отряда",
    "Уроки мужества и работа в школьном музее",
    "Торжественные мероприятия и перезахоронения"
]

def find_exhibit_index(exhibit_id):
    if exhibit_id is None:
        return -1
    for _i, _it in enumerate(exhibits):
        if str(_it.get("id", _i)) == str(exhibit_id):
            return _i
    s = str(exhibit_id)
    if s.isdigit():
        _i = int(s)
        if 0 <= _i < len(exhibits):
            return _i
    return -1

def show_exhibit_detail(exhibit_id):
    orig_idx = find_exhibit_index(exhibit_id)
    if orig_idx < 0 or orig_idx >= len(exhibits):
        st.session_state["selected_exhibit_idx"] = None
        st.query_params.clear()
        st.rerun()
        return

    item = exhibits[orig_idx]
    is_hero = (item.get("category") == HEROES_CATEGORY)

    view_key = f"viewed_ex_{exhibit_id}"
    if view_key not in st.session_state:
        st.session_state[view_key] = True
        title_key = item.get("title", f"Экспонат #{orig_idx}")
        stats["exhibit_views"][title_key] = stats["exhibit_views"].get(title_key, 0) + 1
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=4)

    back_btn_text = "⬅️ Вернуться к списку Героев" if is_hero else "⬅️ Вернуться ко всем экспонатам зала"
    if st.button(back_btn_text, key="back_to_hall"):
        st.session_state["selected_exhibit_idx"] = None
        st.query_params.clear()
        st.rerun()

    with st.container(border=True):
        st.markdown(f"## {item['title']}")
        views_cnt = stats["exhibit_views"].get(item.get("title", ""), 1)
        st.caption(f"📍 Раздел: **{item['category']}** • 👁️ Просмотров: **{views_cnt}**")
        st.divider()

        col_left, col_right = st.columns([1.1, 1.4])
        with col_left:
            img_path = fix_path(item.get("image"), MEDIA_DIR)
            if img_path:
                img_caption = "Портрет Героя" if is_hero else "Изображение экспоната"
                st.image(img_path, caption=img_caption, use_container_width=True)
            else:
                st.info("🖼️ Портрет / фото готовится к публикации")

            aud_path = fix_path(item.get("audio"), MEDIA_DIR)
            if aud_path:
                aud_label = "**🎧 Аудиорассказ о Герое:**" if is_hero else "**🎧 Аудиоэкскурсия по экспонату:**"
                st.markdown(aud_label)
                st.audio(aud_path)

            vid_path = fix_path(item.get("video"), MEDIA_DIR)
            if vid_path:
                st.markdown("**🎬 Видеоматериал:**")
                st.video(vid_path)

        with col_right:
            short_title = "### 🎖️ Подвиг и боевые награды" if is_hero else "### 📜 Историческая справка"
            st.markdown(short_title)
            st.markdown(format_museum_text(item["description"]))

            full_story = item.get("full_story", "").strip()
            if full_story:
                full_title = "### 📖 Подробная биография и боевой путь" if is_hero else "### 📖 Подробная история находки"
                st.markdown(full_title)
                st.markdown(format_museum_text(full_story))

        model_path = fix_path(item.get("model_3d"), MEDIA_DIR)
        if model_path:
            st.divider()
            st.markdown("### 🧊 Интерактивная 3D-модель оцифрованного экспоната")
            render_3d_viewer(model_path)

        extra_imgs = item.get("extra_images", [])
        valid_extra = [fix_path(p, MEDIA_DIR) for p in extra_imgs if fix_path(p, MEDIA_DIR)]
        if valid_extra:
            st.divider()
            gallery_title = f"### 🖼️ Архивные фотографии и наградные документы ({len(valid_extra)})" if is_hero else f"### 🖼️ Дополнительные фотографии и ракурсы ({len(valid_extra)})"
            st.markdown(gallery_title)
            for row_i in range(0, len(valid_extra), 3):
                g_cols = st.columns(3)
                for c_i in range(3):
                    if row_i + c_i < len(valid_extra):
                        with g_cols[c_i]:
                            st.image(valid_extra[row_i + c_i], use_container_width=True)

        if is_admin:
            st.divider()
            item_url = f"{SITE_URL}?item={exhibit_id}"
            qr_png = generate_qr_png(item_url)
            q_c1, q_c2 = st.columns([1, 2.5])
            with q_c1:
                st.image(qr_png, caption="QR-код карточки", width=150)
            with q_c2:
                st.markdown("#### 🏷️ QR-табличка для витрины (только для администратора)")
                st.caption(f"Прямая ссылка: `{item_url}`")
                st.download_button(
                    label="⬇️ Скачать QR-код (PNG)",
                    data=qr_png,
                    file_name=f"qr_item_{orig_idx}.png",
                    mime="image/png",
                    key=f"dl_qr_{orig_idx}"
                )

            st.write("")
            edit_expander_label = "✏️ Редактировать информацию о Герое / добавить фото" if is_hero else "✏️ Редактировать экспонат / добавить фото или 3D-модель (.glb)"
            with st.expander(edit_expander_label):
                with st.form(f"detail_edit_form_{orig_idx}"):
                    new_title = st.text_input("ФИО Героя / Название экспоната", value=item["title"])
                    cat_index = CATEGORIES.index(item["category"]) if item.get("category") in CATEGORIES else 0
                    new_cat = st.selectbox("Зал / раздел музея", CATEGORIES, index=cat_index)
                    new_desc = st.text_area("Основное описание (подвиг, награды / краткая справка)", value=item["description"], height=110)
                    new_full = st.text_area("Подробная биография / расширенная информация", value=item.get("full_story", ""), height=180)

                    new_img = st.file_uploader("Заменить главное фото (JPG, PNG)", type=["jpg", "jpeg", "png"])
                    new_extra = st.file_uploader("Добавить дополнительные фото / документы (можно несколько)", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
                    new_3d = st.file_uploader("Загрузить 3D-модель оцифрованного экспоната (формат .glb)", type=["glb"])
                    new_vid = st.file_uploader("Прикрепить / заменить видео (MP4)", type=["mp4", "mov"])
                    new_aud = st.file_uploader("Прикрепить / заменить аудиозапись (MP3, WAV)", type=["mp3", "wav"])

                    if st.form_submit_button("💾 Сохранить изменения"):
                        with st.spinner("Сжимаем и сохраняем данные в архив..."):
                            exhibits[orig_idx]["title"] = new_title
                            exhibits[orig_idx]["category"] = new_cat
                            exhibits[orig_idx]["description"] = new_desc
                            exhibits[orig_idx]["full_story"] = new_full

                            if new_img is not None:
                                exhibits[orig_idx]["image"] = save_media_and_sync(new_img, MEDIA_DIR)

                            if new_extra:
                                curr_extra = exhibits[orig_idx].get("extra_images", [])
                                for ex_file in new_extra:
                                    p = save_media_and_sync(ex_file, MEDIA_DIR)
                                    if p not in curr_extra:
                                        curr_extra.append(p)
                                exhibits[orig_idx]["extra_images"] = curr_extra

                            if new_3d is not None:
                                exhibits[orig_idx]["model_3d"] = save_media_and_sync(new_3d, MEDIA_DIR)

                            if new_vid is not None:
                                exhibits[orig_idx]["video"] = save_media_and_sync(new_vid, MEDIA_DIR)

                            if new_aud is not None:
                                exhibits[orig_idx]["audio"] = save_media_and_sync(new_aud, MEDIA_DIR)

                            save_json(DATA_FILE, exhibits, f"Обновлена карточка: {new_title}")
                        st.success("Изменения сохранены!")
                        st.rerun()

                if valid_extra:
                    if st.button("🧹 Очистить все дополнительные фото", key=f"clr_ex_{orig_idx}"):
                        exhibits[orig_idx]["extra_images"] = []
                        save_json(DATA_FILE, exhibits, f"Очищены доп. фото: {item['title']}")
                        st.rerun()

def show_museum():
    if st.session_state["selected_exhibit_idx"] is not None:
        show_exhibit_detail(st.session_state["selected_exhibit_idx"])
        return

    col_filter, col_search = st.columns([1, 1.4])
    with col_filter:
        selected_cat = st.selectbox("🏛️ Выберите зал музея:", ["Все залы"] + CATEGORIES)
    with col_search:
        search_query = st.text_input("🔍 Поиск по фамилии, награде или событию:", placeholder="Например: Манкевич, Курская битва, За отвагу...")

    filtered_exhibits = []
    for idx, item in enumerate(exhibits):
        cat_match = (selected_cat == "Все залы" or item.get("category") == selected_cat)
        q = search_query.strip().lower()
        text_match = (
            not q
            or q in item.get("title", "").lower()
            or q in item.get("description", "").lower()
            or q in item.get("full_story", "").lower()
        )
        if cat_match and text_match:
            filtered_exhibits.append((idx, item))

    st.caption(f"Найдено записей: **{len(filtered_exhibits)}**")

    if not filtered_exhibits:
        st.info("По вашему запросу записей не найдено. Попробуйте выбрать другой зал или изменить текст поиска.")
    else:
        _filter_sig = f"{selected_cat}|{search_query.strip()}"
        if st.session_state.get("museum_filter_sig") != _filter_sig:
            st.session_state["museum_filter_sig"] = _filter_sig
            st.session_state["museum_page_size"] = 8
        _page_size = st.session_state.get("museum_page_size", 8)
        _visible = list(reversed(filtered_exhibits))[:_page_size]
        for orig_idx, item in _visible:
            is_hero = (item.get("category") == HEROES_CATEGORY)
            with st.container(border=True):
                col1, col2 = st.columns([1, 1.5])
                with col1:
                    img_path = fix_path(item.get("image"), MEDIA_DIR)
                    if img_path:
                        st.image(img_path, use_container_width=True)
                    else:
                        st.info("🖼️ Фотография / портрет готовится к публикации")
                with col2:
                    badges = []
                    if fix_path(item.get("model_3d"), MEDIA_DIR):
                        badges.append("🧊 3D-модель")
                    if item.get("extra_images"):
                        badges.append(f"🖼️ +{len(item['extra_images'])} фото")
                    if fix_path(item.get("audio"), MEDIA_DIR):
                        badges.append("🎧 Аудио")
                    badge_str = (" • " + " | ".join(badges)) if badges else ""

                    st.subheader(item["title"])
                    st.caption(f"📍 Раздел: {item['category']}{badge_str}")

                    desc_text = item.get("description", "").strip()
                    short_preview = desc_text[:230] + "..." if len(desc_text) > 230 else desc_text
                    st.write(short_preview)

                    btn_label = "📖 Подробная информация" if is_hero else "🔍 Подробнее об экспонате"
                    btn_c1, btn_c2 = st.columns([1.3, 1])
                    with btn_c1:
                        if st.button(btn_label, key=f"open_det_{orig_idx}", use_container_width=True):
                            st.session_state["selected_exhibit_idx"] = item.get("id", orig_idx)
                            st.rerun()
                    if is_admin:
                        with btn_c2:
                            if st.button("🗑️ Удалить", key=f"del_{orig_idx}", use_container_width=True):
                                removed_title = exhibits[orig_idx].get("title", "экспонат")
                                exhibits.pop(orig_idx)
                                save_json(DATA_FILE, exhibits, f"Удалена карточка: {removed_title}")
                                st.rerun()

        if len(filtered_exhibits) > _page_size:
            st.write("")
            _left = len(filtered_exhibits) - _page_size
            if st.button(f"📚 Показать ещё ({min(8, _left)} из оставшихся {_left})", key="show_more_exhibits", use_container_width=True):
                st.session_state["museum_page_size"] = _page_size + 8
                st.rerun()

def show_quiz():
    st.subheader("🎯 Патриотический квиз «Правнуки Победы: Бессмертие подвига»")
    st.write("Проверьте свои знания о Героях Советского Союза и полных кавалерах ордена Славы города Ачинска и Ачинского района!")

    if not QUIZ_QUESTIONS:
        st.warning("Файл с вопросами квиза (quiz_data.py) не найден в репозитории.")
        return

    total_q = len(QUIZ_QUESTIONS)

    quiz_answers = None
    try:
        quiz_answers = list(st.secrets.get("QUIZ_ANSWERS", []))
    except Exception:
        quiz_answers = None

    def get_quiz_answer(i, qd):
        if quiz_answers and len(quiz_answers) == total_q:
            return quiz_answers[i]
        return qd.get("answer", "")

    if not any(get_quiz_answer(i, q) for i, q in enumerate(QUIZ_QUESTIONS)):
        st.warning("⚠️ Ответы квиза не настроены. Добавьте список QUIZ_ANSWERS в Secrets Streamlit Cloud (шаблон — в secrets.toml.example).")
        return

    curr = st.session_state["quiz_idx"]

    if curr >= total_q:
        score = st.session_state["quiz_score"]
        percent = int((score / total_q) * 100)

        if "quiz_saved_this_run" not in st.session_state:
            st.session_state["quiz_saved_this_run"] = True
            stats["quiz_completions"] += 1
            stats["quiz_total_score"] += score
            stats["quiz_total_questions"] += total_q
            save_json(STATS_FILE, stats, "Завершено прохождение квиза")

        with st.container(border=True):
            st.markdown(f"### 🏆 Квиз завершён! Ваш результат: **{score} из {total_q}** ({percent}%)")
            if percent >= 85:
                st.success("⭐ **Звание: Знаток истории Ачинска и хранитель памяти!** Вы блестяще знаете подвиги наших земляков!")
            elif percent >= 60:
                st.info("🎖️ **Звание: Достойный правнук Победы!** Отличный результат, вы хорошо знакомы с историей родного края.")
            else:
                st.warning("📖 **Звание: Юный исследователь!** Рекомендуем заглянуть в зал «Герои Советского Союза г. Ачинск» и попробовать снова.")
            
            if st.button("🔄 Пройти квиз заново", key="restart_quiz"):
                st.session_state["quiz_idx"] = 0
                st.session_state["quiz_score"] = 0
                st.session_state["quiz_answered"] = False
                st.session_state["quiz_last_correct"] = None
                st.session_state["quiz_selected_opt"] = None
                if "quiz_saved_this_run" in st.session_state:
                    del st.session_state["quiz_saved_this_run"]
                st.rerun()
        return

    col_p1, col_p2 = st.columns([3, 1])
    with col_p1:
        st.progress(curr / total_q)
    with col_p2:
        st.markdown(f"**Вопрос {curr + 1} из {total_q}** | ⭐ Звёзд: **{st.session_state['quiz_score']}**")

    q_data = QUIZ_QUESTIONS[curr]
    hero_img = find_hero_portrait(q_data.get("hero_keyword"), exhibits)

    with st.container(border=True):
        if hero_img:
            q_col1, q_col2 = st.columns([1, 2.3])
            with q_col1:
                st.image(hero_img, use_container_width=True)
            with q_col2:
                st.markdown(f"#### {q_data['q']}")
        else:
            st.markdown(f"#### {q_data['q']}")

        st.write("")

        if not st.session_state["quiz_answered"]:
            opt_cols1 = st.columns(2)
            opt_cols2 = st.columns(2)
            all_cols = [opt_cols1[0], opt_cols1[1], opt_cols2[0], opt_cols2[1]]
            
            for i, opt_text in enumerate(q_data["options"]):
                with all_cols[i]:
                    if st.button(opt_text, key=f"q_{curr}_opt_{i}", use_container_width=True):
                        st.session_state["quiz_answered"] = True
                        st.session_state["quiz_selected_opt"] = opt_text
                        if opt_text == get_quiz_answer(curr, q_data):
                            st.session_state["quiz_score"] += 1
                            st.session_state["quiz_last_correct"] = True
                        else:
                            st.session_state["quiz_last_correct"] = False
                        st.rerun()
        else:
            if st.session_state["quiz_last_correct"]:
                st.success(f"✅ **Верно!** Ваш ответ: *{st.session_state['quiz_selected_opt']}* (+1 звезда)")
            else:
                st.error(f"❌ **Неверно.** Вы выбрали: *{st.session_state['quiz_selected_opt']}*. Правильный ответ: **{get_quiz_answer(curr, q_data)}**")
            
            st.info(f"📜 **Историческая справка:** {q_data['info']}")
            
            btn_label = "Следующий вопрос ➡️" if curr + 1 < total_q else "Посмотреть итоги 🏆"
            if st.button(btn_label, key=f"next_q_{curr}"):
                st.session_state["quiz_idx"] += 1
                st.session_state["quiz_answered"] = False
                st.session_state["quiz_last_correct"] = None
                st.session_state["quiz_selected_opt"] = None
                st.rerun()

def show_photo_album():
    st.subheader("📸 Фотоальбом поискового отряда имени Ф.А. Колтыги")
    st.write("Фотохроника полевых экспедиций «Вахта Памяти», тренировочных сборов, уроков мужества и работы бойцов отряда.")

    if is_admin:
        with st.expander("➕ Загрузить фотографии в фотоальбом отряда", expanded=False):
            with st.form("add_album_form", clear_on_submit=True):
                alb_cat = st.selectbox("Выберите раздел альбома", ALBUM_ALBUMS)
                alb_caption = st.text_input("Общая подпись или событие (например: Экспедиция в д. Цемена, май 2025)")
                alb_date = st.text_input("Дата / год съемки", value=datetime.now().strftime("%Y г."))
                uploaded_photos = st.file_uploader(
                    "Выберите одну или сразу несколько фотографий (JPG, PNG)",
                    type=["jpg", "jpeg", "png"],
                    accept_multiple_files=True
                )
                if st.form_submit_button("📸 Опубликовать в фотоальбом"):
                    if not uploaded_photos:
                        st.error("Выберите хотя бы одну фотографию!")
                    else:
                        with st.spinner("Сжимаем и загружаем фотографии в архив..."):
                            for photo_file in uploaded_photos:
                                save_p = save_media_and_sync(photo_file, ALBUM_DIR)
                                album_photos.append({
                                    "image": save_p,
                                    "album": alb_cat,
                                    "caption": alb_caption.strip() if alb_caption.strip() else "Фотоархив поискового отряда",
                                    "date": alb_date.strip()
                                })
                            save_json(ALBUM_FILE, album_photos, "Обновлён фотоальбом отряда")
                        st.success(f"Загружено фотографий: {len(uploaded_photos)}!")
                        st.rerun()

    selected_album = st.selectbox("📂 Фильтр по разделам фотоальбома:", ["Все фотографии"] + ALBUM_ALBUMS)
    
    filtered_photos = [
        (i, p) for i, p in enumerate(album_photos)
        if selected_album == "Все фотографии" or p.get("album") == selected_album
    ]

    if not filtered_photos:
        st.info("В этом разделе фотоальбома пока нет фотографий. Администратор отряда может загрузить снимки с экспедиций и мероприятий в личном кабинете.")
    else:
        st.caption(f"Фотографий в подборке: **{len(filtered_photos)}**")
        reversed_photos = list(reversed(filtered_photos))
        for row_start in range(0, len(reversed_photos), 3):
            cols = st.columns(3)
            for col_idx in range(3):
                if row_start + col_idx < len(reversed_photos):
                    orig_idx, photo = reversed_photos[row_start + col_idx]
                    with cols[col_idx]:
                        with st.container(border=True):
                            p_path = fix_path(photo.get("image"), ALBUM_DIR)
                            if p_path:
                                st.image(p_path, use_container_width=True)
                            st.markdown(f"**{photo.get('caption', '')}**")
                            st.caption(f"📁 {photo.get('album', '')} • {photo.get('date', '')}")
                            if is_admin:
                                if st.button("🗑️ Удалить фото", key=f"del_alb_{orig_idx}", use_container_width=True):
                                    album_photos.pop(orig_idx)
                                    save_json(ALBUM_FILE, album_photos, "Удалено фото из альбома")
                                    st.rerun()

def show_about_and_guestbook():
    with st.container(border=True):
        st.subheader("🔎 О поисковом отряде имени Героя Советского Союза Ф.А. Колтыги")
        st.write(
            "Ачинский поисковый отряд имени Героя Советского Союза Фёдора Андреевича Колтыги создан в феврале 2023 года "
            "и действует на базе МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги» города Ачинска. "
            "Это единственное поисковое объединение Ачинского округа, которое ведёт работу по увековечению памяти погибших защитников Отечества."
        )
        st.write(
            "В рамках Всероссийской акции «Вахта Памяти» бойцы отряда регулярно выезжают в полевые экспедиции на места кровопролитных боёв "
            "Великой Отечественной войны в Новгородскую область (Демянский муниципальный округ, район деревни Цемена). За время экспедиций поисковиками подняты и с воинскими почестями перезахоронены "
            "останки 97 солдат и офицеров Красной Армии, а также обнаружены 17 солдатских медальонов, позволяющих вернуть имена павшим героям."
        )
        st.caption("«Война не окончена, пока не похоронен последний солдат»")

    st.subheader("✍️ Книга отзывов и благодарностей")
    with st.form("guestbook_form", clear_on_submit=True):
        g_name = st.text_input("Ваше имя (например: Ученик 7 класса / Житель г. Ачинска)")
        g_msg = st.text_area("Ваш отзыв или слова памяти")
        if st.form_submit_button("Оставить запись в книге отзывов"):
            if g_name.strip() and g_msg.strip():
                stats["guestbook"].append({
                    "name": g_name.strip(),
                    "message": g_msg.strip(),
                    "date": datetime.now().strftime("%d.%m.%Y"),
                    "approved": is_admin
                })
                save_json(STATS_FILE, stats, "Новый отзыв в книге отзывов")
                if is_admin:
                    st.success("Запись опубликована в Книге отзывов.")
                else:
                    st.success("Спасибо! Ваша запись отправлена на проверку хранителем музея и появится после модерации.")
                st.rerun()
            else:
                st.warning("Пожалуйста, заполните имя и текст сообщения.")

    approved_gb = [e for e in stats["guestbook"] if e.get("approved", False)]
    pending_gb = [e for e in stats["guestbook"] if not e.get("approved", False)]

    if is_admin and pending_gb:
        st.warning(f"📬 Новых отзывов на модерации: **{len(pending_gb)}**")
        for entry in pending_gb:
            real_idx = stats["guestbook"].index(entry)
            with st.container(border=True):
                st.markdown(f"**{entry['name']}** • *{entry.get('date', '')}*")
                st.write(entry["message"])
                b_ap, b_de = st.columns(2)
                with b_ap:
                    if st.button("✅ Опубликовать", key=f"ap_gb_{real_idx}", use_container_width=True):
                        stats["guestbook"][real_idx]["approved"] = True
                        save_json(STATS_FILE, stats, "Опубликован отзыв из книги отзывов")
                        st.rerun()
                with b_de:
                    if st.button("🗑️ Удалить", key=f"rej_gb_{real_idx}", use_container_width=True):
                        stats["guestbook"].pop(real_idx)
                        save_json(STATS_FILE, stats, "Удалён отзыв на модерации")
                        st.rerun()

    if not approved_gb:
        st.info("В Книге отзывов пока нет записей. Станьте первым!")
    else:
        for entry in reversed(approved_gb):
            with st.container(border=True):
                st.markdown(f"**{entry['name']}** • *{entry['date']}*")
                st.write(entry["message"])
                if is_admin:
                    real_idx = stats["guestbook"].index(entry)
                    if st.button("🗑️ Удалить отзыв", key=f"del_gb_{real_idx}"):
                        stats["guestbook"].pop(real_idx)
                        save_json(STATS_FILE, stats, "Удалён отзыв")
                        st.rerun()

def show_admin_panel():
    st.subheader("⚙️ Управление сайтом, меню и архивом")

    with st.expander("🧭 Настройка пунктов меню сайта (переименовать, скрыть, добавить свой раздел)", expanded=True):
        st.caption("Здесь вы можете изменить названия разделов, временно скрыть любой пункт от посетителей или создать новую страницу с текстом.")
        updated_menu = []
        for idx_m, m_item in enumerate(menu_items):
            with st.container(border=True):
                mc1, mc2, mc3 = st.columns([2.5, 1, 0.8])
                with mc1:
                    new_lbl = st.text_input("Название пункта меню", value=m_item["label"], key=f"m_lbl_{idx_m}")
                with mc2:
                    st.write("")
                    st.write("")
                    is_vis = st.checkbox("Показывать", value=m_item.get("visible", True), key=f"m_vis_{idx_m}")
                with mc3:
                    st.write("")
                    st.write("")
                    del_custom = False
                    if m_item.get("custom", False):
                        if st.button("🗑️", key=f"m_del_{idx_m}", help="Удалить созданный раздел"):
                            del_custom = True

                new_custom_content = m_item.get("content", "")
                if m_item.get("custom", False) and not del_custom:
                    new_custom_content = st.text_area("Текст страницы раздела", value=new_custom_content, key=f"m_cnt_{idx_m}", height=120)

                if not del_custom:
                    updated_menu.append({
                        "id": m_item["id"],
                        "label": new_lbl.strip() if new_lbl.strip() else m_item["label"],
                        "visible": is_vis,
                        "custom": m_item.get("custom", False),
                        "content": new_custom_content
                    })

        if st.button("💾 Сохранить настройки меню", key="save_menu_btn"):
            save_json(MENU_FILE, updated_menu, "Обновлена структура меню музея")
            st.success("Меню сайта обновлено!")
            st.rerun()

        st.divider()
        st.markdown("**➕ Добавить новый пользовательский раздел в меню:**")
        with st.form("add_custom_menu_form", clear_on_submit=True):
            cm_title = st.text_input("Название нового раздела (например: 📜 История школы № 11)")
            cm_text = st.text_area("Содержимое страницы (текст, ссылки, информация)")
            if st.form_submit_button("Добавить раздел в меню"):
                if not cm_title.strip() or not cm_text.strip():
                    st.error("Заполните название и текст нового раздела!")
                else:
                    menu_items.append({
                        "id": f"custom_{uuid.uuid4().hex[:6]}",
                        "label": cm_title.strip(),
                        "visible": True,
                        "custom": True,
                        "content": cm_text.strip()
                    })
                    save_json(MENU_FILE, menu_items, f"Добавлен раздел: {cm_title.strip()}")
                    st.success("Новый раздел добавлен в меню!")
                    st.rerun()

    with st.expander("🛡️ Эмблема виртуального музея"):
        st.write("Загрузите логотип или эмблему поискового отряда (PNG или JPG) — она сразу обновится в шапке сайта и сохранится в архиве.")
        with st.form("logo_upload_form", clear_on_submit=True):
            new_logo_file = st.file_uploader("Выберите файл новой эмблемы", type=["png", "jpg", "jpeg"])
            if st.form_submit_button("🖼️ Установить новую эмблему"):
                if new_logo_file is None:
                    st.error("Сначала выберите картинку с эмблемой!")
                else:
                    with st.spinner("Обновляем эмблему в шапке музея..."):
                        save_custom_logo(new_logo_file)
                    st.success("Новая эмблема успешно установлена!")
                    st.rerun()

    with st.expander("➕ Добавление новой записи / экспоната в цифровой архив", expanded=False):
        with st.form("add_exhibit_form", clear_on_submit=True):
            title = st.text_input("ФИО Героя или название экспоната *")
            category = st.selectbox("Выберите зал / раздел музея", CATEGORIES)
            description = st.text_area("Основное описание (подвиг, награды / историческая справка) *")
            full_story = st.text_area("Подробная биография / расширенная история (откроется при нажатии)")
            
            img_file = st.file_uploader("Главное фото / портрет (JPG, PNG)", type=["jpg", "jpeg", "png"])
            extra_files = st.file_uploader("Дополнительные фото и документы (можно выбрать несколько)", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
            model_file = st.file_uploader("3D-модель оцифрованного экспоната (формат .glb)", type=["glb"])
            vid_file = st.file_uploader("Видеохроника или видеорассказ (MP4)", type=["mp4", "mov"])
            aud_file = st.file_uploader("Аудиогид (запись голоса, MP3, WAV)", type=["mp3", "wav"])
            
            submitted = st.form_submit_button("Сохранить в архив музея")
            
            if submitted:
                if not title or not description:
                    st.error("Заполните название и основное описание!")
                else:
                    with st.spinner("Сжимаем фото и сохраняем карточку в архив..."):
                        new_item = {
                            "id": uuid.uuid4().hex[:8],
                            "title": title,
                            "category": category,
                            "description": description,
                            "full_story": full_story,
                            "image": None,
                            "extra_images": [],
                            "model_3d": None,
                            "video": None,
                            "audio": None
                        }
                        for file_obj, key in [(img_file, "image"), (model_file, "model_3d"), (vid_file, "video"), (aud_file, "audio")]:
                            if file_obj is not None:
                                new_item[key] = save_media_and_sync(file_obj, MEDIA_DIR)
                        
                        if extra_files:
                            for ex_f in extra_files:
                                ex_path = save_media_and_sync(ex_f, MEDIA_DIR)
                                new_item["extra_images"].append(ex_path)
                        
                        exhibits.append(new_item)
                        save_json(DATA_FILE, exhibits, f"Добавлена карточка: {title}")
                    st.success(f"Запись «{title}» добавлена в раздел «{category}»!")

def show_admin_stats():
    st.subheader("📊 Статистика посещаемости и работы виртуального музея")
    st.caption("Раздел доступен только администратору сайта.")

    today_str = datetime.now().strftime("%Y-%m-%d")
    today_visits = stats["daily_visits"].get(today_str, 0)
    quiz_done = stats.get("quiz_completions", 0)
    avg_quiz = 0
    if stats.get("quiz_total_questions", 0) > 0:
        avg_quiz = int((stats["quiz_total_score"] / stats["quiz_total_questions"]) * 100)

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{stats["total_visits"]}</div><div class="stat-label">Всего посещений сайта</div></div>', unsafe_allow_html=True)
    with s2:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{today_visits}</div><div class="stat-label">Посещений за сегодня</div></div>', unsafe_allow_html=True)
    with s3:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{stats["candles"]}</div><div class="stat-label">Зажжено свечей памяти</div></div>', unsafe_allow_html=True)
    with s4:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{quiz_done} ({avg_quiz}%)</div><div class="stat-label">Прохождений квиза (ср. балл)</div></div>', unsafe_allow_html=True)

    st.write("")

    with st.container(border=True):
        st.markdown("#### 📈 Динамика посещений по дням")
        daily = stats.get("daily_visits", {})
        if daily:
            df_daily = pd.DataFrame(
                [{"Дата": d, "Посещения": cnt} for d, cnt in sorted(daily.items())[-60:]]
            ).set_index("Дата")
            st.bar_chart(df_daily)
        else:
            st.info("Данных по дням пока недостаточно.")

    col_st1, col_st2 = st.columns([1.3, 1])

    with col_st1:
        with st.container(border=True):
            st.markdown("#### 👁️ Самые популярные карточки (Топ-10)")
            views_dict = stats.get("exhibit_views", {})
            if views_dict:
                sorted_views = sorted(views_dict.items(), key=lambda x: x[1], reverse=True)[:10]
                df_views = pd.DataFrame(sorted_views, columns=["Название карточки", "Просмотры"])
                st.dataframe(df_views, use_container_width=True, hide_index=True)
            else:
                st.info("Пока нет зафиксированных открытий карточек.")

    with col_st2:
        with st.container(border=True):
            st.markdown("#### 🏛️ Наполненность архива")
            cat_counts = {}
            with_photo = 0
            with_3d = 0
            with_audio = 0
            for item in exhibits:
                cat = item.get("category", "Без категории")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                if item.get("image"):
                    with_photo += 1
                if item.get("model_3d"):
                    with_3d += 1
                if item.get("audio"):
                    with_audio += 1

            st.write(f"• Всего карточек в базе: **{len(exhibits)}**")
            st.write(f"• С фотографиями: **{with_photo}** из {len(exhibits)}")
            st.write(f"• С 3D-моделями: **{with_3d}**")
            st.write(f"• С аудиогидом: **{with_audio}**")
            st.write(f"• Фото в альбоме отряда: **{len(album_photos)}**")
            st.write(f"• Записей в книге отзывов: **{len(stats.get('guestbook', []))}**")

            st.divider()
            for c_name, c_cnt in cat_counts.items():
                st.caption(f"📁 {c_name}: **{c_cnt}**")

    if st.button("☁️ Принудительно сохранить статистику на GitHub", key="sync_stats_now"):
        if save_json(STATS_FILE, stats, "Ручная синхронизация статистики"):
            st.success("Статистика сохранена в репозиторий GitHub!")

# --- Удобная горизонтальная навигация кнопками-пилюлями ---
visible_menu = [m for m in menu_items if m.get("visible", True) or is_admin]
if not visible_menu:
    visible_menu = [DEFAULT_MENU_ITEMS[0]]

nav_options = []
nav_map = {}

for m in visible_menu:
    suffix = " (скрыт)" if (is_admin and not m.get("visible", True)) else ""
    display_label = f"{m['label']}{suffix}"
    nav_options.append(display_label)
    nav_map[display_label] = m

if is_admin:
    admin_manage_lbl = "⚙️ Управление"
    admin_stats_lbl = "📊 Статистика"
    nav_options.extend([admin_manage_lbl, admin_stats_lbl])
    nav_map[admin_manage_lbl] = {"id": "admin_manage"}
    nav_map[admin_stats_lbl] = {"id": "admin_stats"}

if st.session_state["selected_exhibit_idx"] is not None:
    selected_nav = nav_options[0]
else:
    selected_nav = st.pills(
        "Разделы музея:",
        nav_options,
        default=nav_options[0],
        selection_mode="single",
        label_visibility="collapsed"
    )
    if not selected_nav:
        selected_nav = nav_options[0]

active_section = nav_map[selected_nav]
sec_id = active_section["id"]

if sec_id == "museum":
    show_museum()
elif sec_id == "regiment":
    render_immortal_regiment(is_admin, load_json, save_json, save_media_and_sync, fix_path)
elif sec_id == "quiz":
    show_quiz()
elif sec_id == "album":
    show_photo_album()
elif sec_id == "about":
    show_about_and_guestbook()
elif sec_id == "admin_manage" and is_admin:
    show_admin_panel()
elif sec_id == "admin_stats" and is_admin:
    show_admin_stats()
elif active_section.get("custom", False):
    with st.container(border=True):
        st.subheader(active_section["label"])
        st.markdown(active_section.get("content", ""))
