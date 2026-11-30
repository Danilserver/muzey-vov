import streamlit as st
import streamlit.components.v1 as components
import os
import io
import json
import base64
import html
import math
from PIL import Image
from datetime import datetime

REGIMENT_FILE = "immortal_regiment.json"
REGIMENT_DIR = "regiment_files"

os.makedirs(REGIMENT_DIR, exist_ok=True)

def _make_thumb_b64(img_path, size=(180, 180)):
    try:
        img = Image.open(img_path)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        w, h = img.size
        min_side = min(w, h)
        left = (w - min_side) // 2
        top = (h - min_side) // 2
        img = img.crop((left, top, left + min_side, top + min_side))
        img = img.resize(size, Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception:
        return None

def _build_exact_star_positions(n):
    if n <= 0:
        return []
    if n == 1:
        return [(50.0, 50.0)]

    # Вершины 5-конечной звезды (внешние и внутренние радиусы)
    R_out = 43.0
    R_in = 17.5
    vertices = []
    for i in range(10):
        angle = -math.pi / 2 + i * (math.pi / 5)
        r = R_out if i % 2 == 0 else R_in
        x = 50.0 + r * math.cos(angle)
        y = 52.0 + r * math.sin(angle)
        vertices.append((x, y))

    # Размещаем все N портретов равномерно по контуру звезды (и внутрь, если > 25)
    positions = []
    perimeter_count = min(n, 25)
    total_segs = 10
    for k in range(perimeter_count):
        t = (k / perimeter_count) * total_segs
        seg_idx = int(t) % total_segs
        frac = t - int(t)
        x1, y1 = vertices[seg_idx]
        x2, y2 = vertices[(seg_idx + 1) % total_segs]
        x = x1 + (x2 - x1) * frac
        y = y1 + (y2 - y1) * frac
        positions.append((round(x, 2), round(y, 2)))

    # Если героев больше 25, оставшихся размещаем во внутреннем пятиугольнике звезды без повторов
    rem = n - perimeter_count
    if rem > 0:
        r_inner_ring = 11.5
        for k in range(rem):
            angle = -math.pi / 2 + k * (2 * math.pi / rem)
            x = 50.0 + r_inner_ring * math.cos(angle)
            y = 52.0 + r_inner_ring * math.sin(angle)
            positions.append((round(x, 2), round(y, 2)))

    return positions

def render_star_wall(tiles):
    if not tiles:
        return

    # Убираем любые возможные дубликаты по имени
    unique_tiles = []
    seen_names = set()
    for t in tiles:
        key_name = t["name"].strip().lower()
        if key_name not in seen_names:
            seen_names.add(key_name)
            unique_tiles.append(t)

    n = len(unique_tiles)
    positions = _build_exact_star_positions(n)

    if n <= 12:
        tile_px = 68
    elif n <= 22:
        tile_px = 58
    elif n <= 35:
        tile_px = 48
    else:
        tile_px = 40

    cells_html = ""
    for idx, t in enumerate(unique_tiles):
        px, py = positions[idx]
        safe_name = html.escape(t["name"])
        safe_role = html.escape(t["role"])
        safe_desc = html.escape(t["desc"])
        safe_b64 = t["b64"] if t["b64"] else ""
        border_col = "#FFD54F" if t["is_gold"] else "#E8D8B5"

        if safe_b64:
            inner = f'<img src="data:image/jpeg;base64,{safe_b64}" alt="{safe_name}" />'
        else:
            initials = "".join([w[0] for w in t["name"].split()[:2]]).upper()
            inner = f'<div class="no-photo"><span>🎖️</span><small>{html.escape(initials)}</small></div>'

        short_label = html.escape(t["name"].split("(")[0].split()[0])
        cells_html += (
            f'<div class="star-node" style="left:{px}%; top:{py}%; width:{tile_px}px; height:{tile_px}px; border-color:{border_col};" '
            f'onclick="selectHero(this)" '
            f'data-name="{safe_name}" data-role="{safe_role}" data-desc="{safe_desc}" data-img="{safe_b64}">'
            f'{inner}'
            f'<div class="node-label">{short_label}</div>'
            f'</div>'
        )

    wall_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                padding: 14px;
                background: radial-gradient(circle at 50% 42%, #421218 0%, #1C0609 100%);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                color: #FDFBF7;
                border-radius: 14px;
            }}
            .star-stage {{
                position: relative;
                width: 100%;
                max-width: 680px;
                height: 620px;
                margin: 0 auto;
            }}
            .star-bg-svg {{
                position: absolute;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                pointer-events: none;
            }}
            .star-node {{
                position: absolute;
                transform: translate(-50%, -50%);
                border-radius: 50%;
                border: 2.5px solid #FFD54F;
                overflow: hidden;
                background: #4A151B;
                cursor: pointer;
                box-shadow: 0 4px 12px rgba(0,0,0,0.65);
                transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
                z-index: 5;
            }}
            .star-node:hover {{
                transform: translate(-50%, -50%) scale(1.26);
                z-index: 30;
                border-color: #FFFFFF !important;
                box-shadow: 0 6px 20px rgba(255, 213, 79, 0.65);
            }}
            .star-node.selected {{
                transform: translate(-50%, -50%) scale(1.28);
                z-index: 25;
                border: 3px solid #00E5FF !important;
                box-shadow: 0 0 22px rgba(0, 229, 255, 0.85);
            }}
            .star-node img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                display: block;
            }}
            .no-photo {{
                width: 100%;
                height: 100%;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                background: linear-gradient(135deg, #611A22 0%, #2C0B0E 100%);
                color: #FFD54F;
                font-size: 14px;
            }}
            .no-photo small {{
                font-size: 9px;
                font-weight: bold;
                color: #FDFBF7;
            }}
            .node-label {{
                position: absolute;
                bottom: 0;
                left: 0;
                right: 0;
                background: rgba(20, 4, 6, 0.85);
                color: #FDFBF7;
                font-size: 8.5px;
                padding: 1px 2px;
                text-align: center;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .detail-panel {{
                margin: 14px auto 4px auto;
                max-width: 760px;
                background: #FFFDF9;
                color: #2B2118;
                border: 2px solid #C59B27;
                border-left: 6px solid #8B1E24;
                border-radius: 12px;
                padding: 16px 18px;
                display: flex;
                gap: 16px;
                align-items: flex-start;
                box-shadow: 0 6px 20px rgba(0,0,0,0.45);
            }}
            .detail-photo {{
                width: 130px;
                height: 130px;
                border-radius: 10px;
                border: 2px solid #C59B27;
                object-fit: cover;
                flex-shrink: 0;
                background: #4A151B;
                display: flex;
                align-items: center;
                justify-content: center;
                color: #FFD54F;
                font-size: 36px;
            }}
            .detail-body {{
                flex: 1;
                min-width: 0;
            }}
            .detail-title {{
                font-family: 'Georgia', serif;
                font-size: 18px;
                font-weight: bold;
                color: #2C0B0E;
                margin-bottom: 4px;
            }}
            .detail-role {{
                font-size: 13px;
                font-weight: 700;
                color: #8B1E24;
                margin-bottom: 8px;
            }}
            .detail-text {{
                font-size: 14px;
                line-height: 1.55;
                color: #2B2118;
                white-space: pre-line;
            }}
            @media (max-width: 600px) {{
                .star-stage {{ height: 460px; }}
                .detail-panel {{ flex-direction: column; align-items: center; text-align: center; }}
            }}
        </style>
    </head>
    <body>
        <div class="star-stage">
            <svg class="star-bg-svg" viewBox="0 0 100 100" preserveAspectRatio="none">
                <polygon points="50,9 60.3,37.8 90.9,38.7 66.6,57.4 75.3,86.8 50,69.5 24.7,86.8 33.4,57.4 9.1,38.7 39.7,37.8"
                         fill="rgba(197, 155, 39, 0.12)" stroke="#C59B27" stroke-width="0.6" stroke-dasharray="1.5,1" />
            </svg>
            {cells_html}
        </div>

        <div class="detail-panel" id="detail-box">
            <div id="detail-img-wrap" class="detail-photo">🎖️</div>
            <div class="detail-body">
                <div class="detail-title" id="d-name">Нажмите на любой портрет в Звезде Победы</div>
                <div class="detail-role" id="d-role">Бессмертный полк и Герои Советского Союза г. Ачинск</div>
                <div class="detail-text" id="d-desc">Выберите любую фотографию на звезде выше, чтобы открыть полную биографию и описание подвига героя.</div>
            </div>
        </div>

        <script>
            function selectHero(el) {{
                document.querySelectorAll('.star-node').forEach(n => n.classList.remove('selected'));
                el.classList.add('selected');

                document.getElementById('d-name').innerText = el.getAttribute('data-name');
                document.getElementById('d-role').innerText = el.getAttribute('data-role');
                document.getElementById('d-desc').innerText = el.getAttribute('data-desc');

                const b64 = el.getAttribute('data-img');
                const imgWrap = document.getElementById('detail-img-wrap');
                if (b64) {{
                    imgWrap.innerHTML = '<img src="data:image/jpeg;base64,' + b64 + '" style="width:100%;height:100%;object-fit:cover;border-radius:8px;" />';
                }} else {{
                    imgWrap.innerHTML = '🎖️';
                }}

                document.getElementById('detail-box').scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
            }}
        </script>
    </body>
    </html>
    """
    components.html(wall_html, height=960, scrolling=True)

def render_immortal_regiment(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    st.subheader("🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»")

    entries = load_json_fn(REGIMENT_FILE, [])
    approved = [(i, e) for i, e in enumerate(entries) if e.get("approved", False)]
    pending = [(i, e) for i, e in enumerate(entries) if not e.get("approved", False)]

    # Кнопка добавления героя наверху страницы
    if "show_add_regiment" not in st.session_state:
        st.session_state["show_add_regiment"] = False

    if st.button("➕ Добавить своего героя в Бессмертный полк", key="top_toggle_add_reg", use_container_width=True):
        st.session_state["show_add_regiment"] = not st.session_state["show_add_regiment"]
        st.rerun()

    if st.session_state["show_add_regiment"]:
        with st.container(border=True):
            st.markdown("#### ✍️ Анкета участника Бессмертного полка")
            st.caption("После отправки анкета появится на сайте после проверки хранителем музея (если вы вошли как администратор — публикуется сразу).")
            with st.form("add_regiment_form", clear_on_submit=True):
                r_fio = st.text_input("ФИО фронтовика или труженика тыла *")
                col_r1, col_r2 = st.columns(2)
                with col_r1:
                    r_years = st.text_input("Годы жизни (например: 1921–1985)", placeholder="19...–...")
                with col_r2:
                    r_rank = st.text_input("Воинское звание / род войск / место работы в тылу", placeholder="Например: гвардии сержант, артиллерист")
                r_story = st.text_area("Боевой путь, награды, семейные воспоминания *")
                r_author = st.text_input("Кто добавил (например: Иванов Арсений, 7 «А» класс) *")
                r_photo = st.file_uploader("Фотография героя (если сохранилась в семейном архиве)", type=["jpg", "jpeg", "png"])

                if st.form_submit_button("🎖️ Отправить на модерацию"):
                    if not r_fio.strip() or not r_story.strip() or not r_author.strip():
                        st.error("Заполните ФИО героя, историю и укажите, кто добавил запись!")
                    else:
                        with st.spinner("Сохраняем карточку в архив..."):
                            photo_path = None
                            if r_photo is not None:
                                photo_path = save_media_fn(r_photo, REGIMENT_DIR)
                            entries.append({
                                "fio": r_fio.strip(),
                                "years": r_years.strip(),
                                "rank": r_rank.strip(),
                                "story": r_story.strip(),
                                "author": r_author.strip(),
                                "image": photo_path,
                                "approved": True if is_admin else False,
                                "date": datetime.now().strftime("%d.%m.%Y")
                            })
                            save_json_fn(REGIMENT_FILE, entries, f"Новая запись в Бессмертный полк: {r_fio.strip()}")
                        st.session_state["show_add_regiment"] = False
                        if is_admin:
                            st.success("Карточка сразу опубликована в Бессмертном полку!")
                        else:
                            st.success("Спасибо! Анкета отправлена на проверку администратору музея и скоро появится на странице.")
                        st.rerun()

    if is_admin and pending:
        st.warning(f"📬 Новых анкет на проверке у администратора: **{len(pending)}**")
        with st.expander("🛡️ Модерация новых анкет Бессмертного полка", expanded=True):
            for orig_idx, item in pending:
                with st.container(border=True):
                    mc1, mc2 = st.columns([1, 2.2])
                    with mc1:
                        img_p = fix_path_fn(item.get("image"), REGIMENT_DIR)
                        if img_p:
                            st.image(img_p, use_container_width=True)
                        else:
                            st.info("Без фото")
                    with mc2:
                        st.markdown(f"#### {item.get('fio', '')} ({item.get('years', '')})")
                        st.caption(f"Звание / род войск: **{item.get('rank', '')}** • Добавил(а): **{item.get('author', '')}**")
                        st.write(item.get("story", ""))
                        b_ok, b_no = st.columns(2)
                        with b_ok:
                            if st.button("✅ Опубликовать на сайте", key=f"app_reg_{orig_idx}", use_container_width=True):
                                entries[orig_idx]["approved"] = True
                                save_json_fn(REGIMENT_FILE, entries, f"Опубликован боец Бессмертного полка: {item.get('fio')}")
                                st.rerun()
                        with b_no:
                            if st.button("❌ Отклонить и удалить", key=f"rej_reg_{orig_idx}", use_container_width=True):
                                entries.pop(orig_idx)
                                save_json_fn(REGIMENT_FILE, entries, "Удалена заявка Бессмертного полка")
                                st.rerun()

    exhibits_data = load_json_fn("exhibits.json", [])
    heroes_achinsk = [
        item for item in exhibits_data
        if item.get("category") == "Герои Советского Союза г. Ачинск"
    ]

    tiles = []
    for h in heroes_achinsk:
        img_p = fix_path_fn(h.get("image"), "museum_files")
        b64 = _make_thumb_b64(img_p) if img_p else None
        full_info = h.get("description", "")
        if h.get("full_story", "").strip():
            full_info += "\n\n" + h["full_story"].strip()
        tiles.append({
            "name": h.get("title", "Герой Советского Союза"),
            "role": "⭐ Герой Советского Союза г. Ачинск",
            "desc": full_info,
            "b64": b64,
            "is_gold": True
        })

    for _, reg in approved:
        img_p = fix_path_fn(reg.get("image"), REGIMENT_DIR)
        b64 = _make_thumb_b64(img_p) if img_p else None
        years = f" ({reg['years']})" if reg.get("years") else ""
        tiles.append({
            "name": f"{reg.get('fio', '')}{years}",
            "role": reg.get("rank", "Бессмертный полк школы № 11") or "Бессмертный полк школы № 11",
            "desc": reg.get("story", ""),
            "b64": b64,
            "is_gold": False
        })

    # Сразу выводим Звезду Победы без лишних заголовков, счётчиков и переключений на полотно
    render_star_wall(tiles)
    st.divider()

    search_reg = st.text_input("🔍 Поиск в Бессмертном полку по фамилии:", placeholder="Введите фамилию Героя или участника...")
    q = search_reg.strip().lower()

    unified_cards = []
    for orig_idx, item in reversed(approved):
        if not q or q in item.get("fio", "").lower() or q in item.get("author", "").lower() or q in item.get("story", "").lower():
            unified_cards.append({
                "type": "regiment",
                "orig_idx": orig_idx,
                "title": item.get("fio", ""),
                "subtitle": f"Годы жизни: {item['years']} • {item.get('rank', '')}" if item.get("years") else item.get("rank", ""),
                "story": item.get("story", ""),
                "footer": f"✍️ Добавил(а): {item.get('author', '')}",
                "image": fix_path_fn(item.get("image"), REGIMENT_DIR)
            })

    for h in heroes_achinsk:
        if not q or q in h.get("title", "").lower() or q in h.get("description", "").lower():
            unified_cards.append({
                "type": "hero",
                "orig_idx": None,
                "title": h.get("title", ""),
                "subtitle": "⭐ Герой Советского Союза г. Ачинск",
                "story": h.get("description", ""),
                "footer": "🏛️ Из основного фонда виртуального музея",
                "image": fix_path_fn(h.get("image"), "museum_files")
            })

    st.caption(f"Всего в строю Бессмертного полка: **{len(unified_cards)}**")
    for row_i in range(0, len(unified_cards), 2):
        cols = st.columns(2)
        for c_i in range(2):
            if row_i + c_i < len(unified_cards):
                card = unified_cards[row_i + c_i]
                with cols[c_i]:
                    with st.container(border=True):
                        if card["image"]:
                            st.image(card["image"], use_container_width=True)
                        st.markdown(f"### {card['title']}")
                        if card["subtitle"]:
                            st.caption(f"**{card['subtitle']}**")
                        st.write(card["story"])
                        st.caption(card["footer"])
                        if is_admin and card["type"] == "regiment":
                            if st.button("🗑️ Удалить карточку", key=f"del_reg_{card['orig_idx']}", use_container_width=True):
                                entries.pop(card["orig_idx"])
                                save_json_fn(REGIMENT_FILE, entries, "Удалена карточка Бессмертного полка")
                                st.rerun()
