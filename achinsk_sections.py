import streamlit as st
import streamlit.components.v1 as components
import os
import io
import json
import base64
import html
from PIL import Image
from datetime import datetime

REGIMENT_FILE = "immortal_regiment.json"
REGIMENT_DIR = "regiment_files"

os.makedirs(REGIMENT_DIR, exist_ok=True)

def _make_thumb_b64(img_path, size=(160, 160)):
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
        img.save(buf, format="JPEG", quality=75, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception:
        return None

def render_star_wall(tiles):
    st.markdown("### ⭐ Стена Памяти: живая фотомозаика Героев и защитников Отечества")
    st.caption("Нажмите на любую ячейку в Звезде Победы, чтобы увидеть имя и подвиг земляка.")

    if not tiles:
        st.info("Нет данных для построения Стены Памяти.")
        return

    c_info1, c_info2, c_info3 = st.columns([1.2, 1.2, 1.4])
    with c_info1:
        st.metric("🎖️ Всего героев в мозаике", len(tiles))
    with c_info2:
        with_photos = sum(1 for t in tiles if t["b64"])
        st.metric("🖼️ С портретами", f"{with_photos} из {len(tiles)}")
    with c_info3:
        shape_mode = st.selectbox(
            "Вид панно:",
            ["⭐ Звезда Победы (Мозаика)", "🏛️ Единая Стена Памяти (Панно)"],
            key="wall_shape_mode"
        )

    if shape_mode.startswith("⭐"):
        star_mask = [
            [0,0,0,0,0,1,0,0,0,0,0],
            [0,0,0,0,1,1,1,0,0,0,0],
            [0,0,0,0,1,1,1,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1],
            [0,1,1,1,1,1,1,1,1,1,0],
            [0,0,1,1,1,1,1,1,1,0,0],
            [0,0,1,1,1,1,1,1,1,0,0],
            [0,1,1,1,1,1,1,1,1,1,0],
            [0,1,1,1,0,0,0,1,1,1,0],
            [1,1,0,0,0,0,0,0,0,1,1],
            [1,0,0,0,0,0,0,0,0,0,1]
        ]
        cols_count = 11
        cells_html = ""
        tile_ptr = 0
        for r in range(len(star_mask)):
            for c in range(cols_count):
                if star_mask[r][c] == 1:
                    t = tiles[tile_ptr % len(tiles)]
                    tile_ptr += 1
                    safe_name = html.escape(t["name"])
                    safe_role = html.escape(t["role"])
                    safe_desc = html.escape(t["desc"])
                    border_col = "#FFD54F" if t["is_gold"] else "#E8D8B5"
                    if t["b64"]:
                        inner = f'<img src="data:image/jpeg;base64,{t["b64"]}" alt="{safe_name}" />'
                    else:
                        initials = "".join([w[0] for w in t["name"].split()[:2]]).upper()
                        inner = f'<div class="no-photo"><span>🎖️</span><small>{html.escape(initials)}</small></div>'
                    cells_html += (
                        f'<div class="mosaic-cell active-cell" style="border-color:{border_col};" '
                        f'onclick="showHeroCard(this)" data-name="{safe_name}" data-role="{safe_role}" data-desc="{safe_desc}">'
                        f'{inner}'
                        f'<div class="cell-caption">{safe_name.split("(")[0].strip()}</div>'
                        f'</div>'
                    )
                else:
                    cells_html += '<div class="mosaic-cell empty-cell"></div>'
        grid_style = "grid-template-columns: repeat(11, minmax(0, 1fr)); max-width: 720px; margin: 0 auto;"
        iframe_h = 820
    else:
        cells_html = ""
        for t in tiles:
            safe_name = html.escape(t["name"])
            safe_role = html.escape(t["role"])
            safe_desc = html.escape(t["desc"])
            border_col = "#C59B27" if t["is_gold"] else "#8B1E24"
            if t["b64"]:
                inner = f'<img src="data:image/jpeg;base64,{t["b64"]}" alt="{safe_name}" />'
            else:
                initials = "".join([w[0] for w in t["name"].split()[:2]]).upper()
                inner = f'<div class="no-photo"><span>🎖️</span><small>{html.escape(initials)}</small></div>'
            cells_html += (
                f'<div class="mosaic-cell active-cell" style="border-color:{border_col};" '
                f'onclick="showHeroCard(this)" data-name="{safe_name}" data-role="{safe_role}" data-desc="{safe_desc}">'
                f'{inner}'
                f'<div class="cell-caption">{safe_name.split("(")[0].strip()}</div>'
                f'</div>'
            )
        grid_style = "grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));"
        rows_est = (len(tiles) // 6) + 2
        iframe_h = min(920, max(420, rows_est * 150 + 160))

    wall_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            body {{
                margin: 0;
                padding: 14px;
                background: radial-gradient(circle at center, #3A1015 0%, #1E070A 100%);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                color: #FDFBF7;
                border-radius: 14px;
            }}
            .wall-header {{
                text-align: center;
                margin-bottom: 12px;
            }}
            .wall-title {{
                font-family: 'Georgia', serif;
                font-size: 17px;
                font-weight: bold;
                color: #FFD54F;
            }}
            .mosaic-grid {{
                display: grid;
                gap: 4px;
                {grid_style}
            }}
            .mosaic-cell {{
                aspect-ratio: 1 / 1;
                border-radius: 6px;
                overflow: hidden;
                position: relative;
            }}
            .empty-cell {{ background: transparent; }}
            .active-cell {{
                border: 2px solid #C59B27;
                background: #4A151B;
                cursor: pointer;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }}
            .active-cell:hover {{
                transform: scale(1.22);
                z-index: 20;
                box-shadow: 0 6px 18px rgba(0,0,0,0.75);
                border-color: #FFFFFF !important;
            }}
            .active-cell img {{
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
                background: linear-gradient(135deg, #5C1920 0%, #2C0B0E 100%);
                color: #FFD54F;
                font-size: 15px;
            }}
            .no-photo small {{
                font-size: 10px;
                font-weight: bold;
                color: #FDFBF7;
            }}
            .cell-caption {{
                position: absolute;
                bottom: 0; left: 0; right: 0;
                background: rgba(25, 6, 8, 0.85);
                color: #FDFBF7;
                font-size: 9px;
                padding: 2px;
                text-align: center;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .info-banner {{
                margin-top: 14px;
                background: rgba(255, 253, 249, 0.96);
                color: #2B2118;
                border-left: 5px solid #C59B27;
                border-radius: 8px;
                padding: 12px 16px;
                max-width: 720px;
                margin-left: auto;
                margin-right: auto;
            }}
            .info-name {{
                font-family: 'Georgia', serif;
                font-size: 16px;
                font-weight: bold;
                color: #4A151B;
            }}
            .info-role {{
                font-size: 12px;
                font-weight: 600;
                color: #8B1E24;
                margin: 2px 0 6px 0;
            }}
            .info-desc {{
                font-size: 13px;
                line-height: 1.45;
            }}
        </style>
    </head>
    <body>
        <div class="wall-header">
            <div class="wall-title">★ БЕССМЕРТНАЯ СТЕНА ПАМЯТИ ГЕРОЕВ АЧИНСКА ★</div>
        </div>
        <div class="mosaic-grid">{cells_html}</div>
        <div class="info-banner">
            <div class="info-name" id="card-name">Нажмите на портрет в Звезде Победы</div>
            <div class="info-role" id="card-role">18 Героев Советского Союза г. Ачинск и участники Бессмертного полка школы № 11</div>
            <div class="info-desc" id="card-desc">Выберите любую ячейку выше, чтобы увидеть информацию о герое.</div>
        </div>
        <script>
            function showHeroCard(el) {{
                document.getElementById('card-name').innerText = el.getAttribute('data-name');
                document.getElementById('card-role').innerText = el.getAttribute('data-role');
                document.getElementById('card-desc').innerText = el.getAttribute('data-desc');
            }}
        </script>
    </body>
    </html>
    """
    components.html(wall_html, height=iframe_h)

def render_immortal_regiment(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    st.subheader("🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»")
    st.write(
        "Единый строй Героев Советского Союза города Ачинска и родственников учеников, педагогов и жителей города — "
        "участников Великой Отечественной войны и тружеников тыла."
    )

    if "show_add_regiment_form" not in st.session_state:
        st.session_state["show_add_regiment_form"] = False

    exhibits_data = load_json_fn("exhibits.json", [])
    heroes_achinsk = [
        item for item in exhibits_data
        if item.get("category") == "Герои Советского Союза г. Ачинск"
    ]

    entries = load_json_fn(REGIMENT_FILE, [])
    approved = [(i, e) for i, e in enumerate(entries) if e.get("approved", False)]
    pending = [(i, e) for i, e in enumerate(entries) if not e.get("approved", False)]

    # 1. Мозаика "Звезда Победы" сразу в начале раздела Бессмертный полк
    tiles = []
    for h in heroes_achinsk:
        img_p = fix_path_fn(h.get("image"), "museum_files")
        b64 = _make_thumb_b64(img_p) if img_p else None
        short_desc = h.get("description", "").split("\n")[0][:150]
        tiles.append({
            "name": h.get("title", "Герой Советского Союза"),
            "role": "⭐ Герой Советского Союза г. Ачинск",
            "desc": short_desc,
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
            "desc": reg.get("story", "")[:150],
            "b64": b64,
            "is_gold": False
        })

    render_star_wall(tiles)
    st.divider()

    # 2. Блок модерации для администратора (если есть новые анкеты от учеников)
    if is_admin and pending:
        st.warning(f"📬 Новых анкет на модерации у администратора: **{len(pending)}**")
        with st.expander("🛡️ Проверить и опубликовать новые анкеты учеников", expanded=True):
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

    # 3. Поиск и общая лента карточек Бессмертного полка (ученики + 18 Героев Ачинска)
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

    # 4. Внизу страницы: яркая кнопка для учеников «Добавить своего героя на модерацию»
    st.divider()
    if st.button("➕ Добавить своего героя в Бессмертный полк (на модерацию)", key="bottom_add_reg_btn", use_container_width=True):
        st.session_state["show_add_regiment_form"] = not st.session_state["show_add_regiment_form"]
        st.rerun()

    if st.session_state["show_add_regiment_form"]:
        with st.container(border=True):
            st.markdown("### 📝 Анкета участника Бессмертного полка школы № 11")
            st.caption("После отправки анкета поступит на проверку (модерацию) хранителю музея и после одобрения появится на Стене Памяти и в общем строю.")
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

                if st.form_submit_button("🎖️ Отправить анкету на модерацию"):
                    if not r_fio.strip() or not r_story.strip() or not r_author.strip():
                        st.error("Заполните ФИО героя, историю и укажите, кто добавил запись!")
                    else:
                        with st.spinner("Отправляем анкету в архив музея..."):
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
                            save_json_fn(REGIMENT_FILE, entries, f"Новая заявка в Бессмертный полк: {r_fio.strip()}")
                        st.session_state["show_add_regiment_form"] = False
                        if is_admin:
                            st.success("Карточка сразу опубликована в Бессмертном полку!")
                        else:
                            st.success("Спасибо! Ваша анкета отправлена на модерацию администратору музея и скоро появится на сайте.")
                        st.rerun()
