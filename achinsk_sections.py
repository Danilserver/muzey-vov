import streamlit as st
import streamlit.components.v1 as components
import os
import io
import json
import math
import base64
import html
from PIL import Image
from datetime import datetime

REGIMENT_FILE = "immortal_regiment.json"
REGIMENT_DIR = "regiment_files"

os.makedirs(REGIMENT_DIR, exist_ok=True)

# Максимум портретов на одну звезду. Если больше — автоматически
# создаётся несколько звёзд подряд (по 60 портретов в каждой).
MAX_PER_STAR = 60


def _make_thumb_b64(img_path, size=(200, 200)):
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


def _is_inside_star(x, y):
    # Проверка попадания точки (x, y) в правильную пятиконечную звезду [0..100] x [0..100]
    cx, cy = 50.0, 52.0
    R = 48.0
    r = R * 0.382
    pts = []
    for i in range(10):
        angle = -math.pi / 2 + i * (math.pi / 5)
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def _farthest_point_sampling(pts, n):
    """
    Выбирает n точек из pts, максимизируя минимальное расстояние между выбранными.
    Гарантирует равномерное распределение по всей площади звезды —
    без «кучи в центре» и без наложений.
    """
    if n <= 0:
        return []
    if n >= len(pts):
        return list(pts)

    center = (50.0, 52.0)
    # Первая точка — ближайшая к центру звезды
    first_idx = min(
        range(len(pts)),
        key=lambda i: math.hypot(pts[i][0] - center[0], pts[i][1] - center[1])
    )
    selected_indices = {first_idx}
    selected = [pts[first_idx]]

    # min_dists[i] — расстояние от точки i до ближайшей уже выбранной
    min_dists = [
        math.hypot(p[0] - pts[first_idx][0], p[1] - pts[first_idx][1])
        for p in pts
    ]

    for _ in range(n - 1):
        best_idx = -1
        best_dist = -1.0
        for i in range(len(pts)):
            if i in selected_indices:
                continue
            if min_dists[i] > best_dist:
                best_dist = min_dists[i]
                best_idx = i
        if best_idx == -1:
            break
        selected_indices.add(best_idx)
        selected.append(pts[best_idx])
        for i in range(len(pts)):
            d = math.hypot(
                pts[i][0] - pts[best_idx][0],
                pts[i][1] - pts[best_idx][1]
            )
            if d < min_dists[i]:
                min_dists[i] = d

    return selected


def _generate_filled_star_positions(n):
    """
    Возвращает список [(x%, y%, cell_pct), ...] для n портретов внутри звезды.
    cell_pct — размер ячейки в % от ширины stage, чтобы на любом экране
    ячейки масштабировались пропорционально и не перекрывались.
    """
    if n <= 0:
        return []

    # Ищем минимальную сетку, в которую n точек влезают без наложений.
    # Чем меньше grid_dim — тем крупнее ячейки. Ограничение cell_pct <= 14%
    # не даёт ячейкам стать гигантскими при малом количестве портретов.
    for grid_dim in range(4, 45):
        margin = 6.0
        step = (100.0 - 2 * margin) / (grid_dim - 1)
        cell_pct = min(step * 0.85, 14.0)

        pts = []
        for row in range(grid_dim):
            y = margin + row * step
            # Шахматный сдвиг для более плотной и красивой укладки
            offset = (step * 0.45) if (row % 2 == 1) else 0.0
            for col in range(grid_dim):
                x = margin + col * step + offset
                if x <= 100.0 - margin and _is_inside_star(x, y):
                    pts.append((x, y))

        if len(pts) >= n:
            selected = _farthest_point_sampling(pts, n)
            return [(x, y, cell_pct) for x, y in selected]

    # Крайний случай (не должно случаться из-за разбиения на группы)
    return [(50.0, 52.0, 6.0)] * n


def _build_star_cells_html(tiles):
    positions = _generate_filled_star_positions(len(tiles))
    cells_html = ""

    for idx, t in enumerate(tiles):
        x, y, cell_pct = positions[idx]
        safe_name = html.escape(t["name"])
        safe_role = html.escape(t["role"])
        safe_desc = html.escape(t["desc"])
        safe_b64 = t["b64"] if t["b64"] else ""
        border_col = "#FFD54F" if t["is_gold"] else "#F5E1A4"

        if t["b64"]:
            inner = f'<img src="data:image/jpeg;base64,{t["b64"]}" alt="{safe_name}" />'
        else:
            initials = "".join([w[0] for w in t["name"].split()[:2]]).upper()
            inner = (
                f'<div class="no-photo">'
                f'<span>🎖️</span>'
                f'<small>{html.escape(initials)}</small>'
                f'</div>'
            )

        cells_html += (
            f'<div class="star-cell" '
            f'style="left:{x:.2f}%; top:{y:.2f}%; width:{cell_pct:.2f}%; border-color:{border_col};" '
            f'onclick="showHeroCard(this)" '
            f'data-name="{safe_name}" data-role="{safe_role}" '
            f'data-desc="{safe_desc}" data-b64="{safe_b64}">'
            f'{inner}'
            f'</div>'
        )

    return cells_html


def render_star_wall(tiles):
    if not tiles:
        return

    # Разбиваем портреты на группы по MAX_PER_STAR.
    # Для 60 и меньше — одна звезда, для 61–120 — две и т.д.
    groups = [tiles[i:i + MAX_PER_STAR] for i in range(0, len(tiles), MAX_PER_STAR)]

    stars_html = ""
    for g_idx, group in enumerate(groups):
        if g_idx > 0:
            stars_html += '<div class="star-separator"></div>'
        cells_html = _build_star_cells_html(group)
        stars_html += f'''
        <div class="star-stage">
            <svg class="star-bg" viewBox="0 0 100 100" preserveAspectRatio="none">
                <polygon points="50,2 61.8,36.5 98,36.5 68.7,57.8 79.9,92 50,70.8 20.1,92 31.3,57.8 2,36.5 38.2,36.5"
                         fill="rgba(197, 155, 39, 0.14)" stroke="#C59B27" stroke-width="0.9" stroke-linejoin="round"/>
            </svg>
            {cells_html}
        </div>
        '''

    # Высота iframe: 200 px под карточку + 760 px на каждую звезду
    iframe_height = 200 + len(groups) * 760

    wall_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                padding: 16px;
                background: radial-gradient(circle at center, #4A151B 0%, #1F070A 100%);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                color: #FDFBF7;
                border-radius: 14px;
            }}
            .star-stage {{
                position: relative;
                width: 100%;
                max-width: 680px;
                aspect-ratio: 1 / 1;
                margin: 0 auto;
            }}
            .star-separator {{
                height: 24px;
            }}
            .star-bg {{
                position: absolute;
                inset: 0;
                width: 100%;
                height: 100%;
                pointer-events: none;
            }}
            .star-cell {{
                position: absolute;
                transform: translate(-50%, -50%);
                border-radius: 50%;
                border: 2px solid #FFD54F;
                overflow: hidden;
                background: #2C0B0E;
                cursor: pointer;
                box-shadow: 0 4px 12px rgba(0,0,0,0.65);
                transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
                z-index: 2;
                aspect-ratio: 1 / 1;
            }}
            .star-cell:hover, .star-cell.selected {{
                transform: translate(-50%, -50%) scale(1.32);
                z-index: 30;
                border-color: #FFFFFF !important;
                box-shadow: 0 0 18px rgba(255, 213, 79, 0.95);
            }}
            .star-cell img {{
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
                background: linear-gradient(135deg, #6E1C24 0%, #2C0B0E 100%);
                color: #FFD54F;
                font-size: 14px;
                line-height: 1.1;
            }}
            .no-photo small {{
                font-weight: bold;
                color: #FDFBF7;
                font-size: 11px;
            }}
            .detail-card {{
                margin-top: 18px;
                background: #FFFDF9;
                color: #2B2118;
                border: 1px solid #C59B27;
                border-left: 6px solid #8B1E24;
                border-radius: 10px;
                padding: 16px 18px;
                max-width: 760px;
                margin-left: auto;
                margin-right: auto;
                display: flex;
                gap: 16px;
                align-items: flex-start;
                box-shadow: 0 6px 20px rgba(0,0,0,0.45);
            }}
            .detail-photo {{
                width: 135px;
                height: 135px;
                border-radius: 10px;
                object-fit: cover;
                border: 2px solid #C59B27;
                flex-shrink: 0;
                display: none;
            }}
            .detail-body {{
                flex: 1;
                min-width: 0;
            }}
            .detail-name {{
                font-family: 'Georgia', serif;
                font-size: 18px;
                font-weight: bold;
                color: #2C0B0E;
                margin-bottom: 4px;
            }}
            .detail-role {{
                font-size: 13px;
                font-weight: 600;
                color: #8B1E24;
                margin-bottom: 8px;
            }}
            .detail-desc {{
                font-size: 14px;
                line-height: 1.55;
                color: #2B2118;
                white-space: pre-line;
            }}
            @media (max-width: 560px) {{
                .detail-card {{
                    flex-direction: column;
                }}
                .detail-photo {{
                    width: 110px;
                    height: 110px;
                }}
            }}
        </style>
    </head>
    <body>
        {stars_html}

        <div class="detail-card" id="detail-box">
            <img id="card-img" class="detail-photo" src="" alt="Портрет" />
            <div class="detail-body">
                <div class="detail-name" id="card-name">Нажмите на любой портрет в Звезде Победы</div>
                <div class="detail-role" id="card-role">Бессмертный полк и Герои Советского Союза г. Ачинск</div>
                <div class="detail-desc" id="card-desc">Здесь откроется полная информация о боевом пути, наградах и подвиге выбранного героя.</div>
            </div>
        </div>

        <script>
            function showHeroCard(el) {{
                document.querySelectorAll('.star-cell').forEach(c => c.classList.remove('selected'));
                el.classList.add('selected');

                document.getElementById('card-name').innerText = el.getAttribute('data-name');
                document.getElementById('card-role').innerText = el.getAttribute('data-role');
                document.getElementById('card-desc').innerText = el.getAttribute('data-desc');

                const b64 = el.getAttribute('data-b64');
                const imgEl = document.getElementById('card-img');
                if (b64 && b64.length > 10) {{
                    imgEl.src = 'data:image/jpeg;base64,' + b64;
                    imgEl.style.display = 'block';
                }} else {{
                    imgEl.style.display = 'none';
                }}

                const box = document.getElementById('detail-box');
                box.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
            }}
        </script>
    </body>
    </html>
    """
    components.html(wall_html, height=iframe_height, scrolling=True)


def render_immortal_regiment(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    st.subheader("🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»")
    st.write(
        "Единый строй Героев Советского Союза города Ачинска и родственников учеников, педагогов и жителей города — "
        "участников Великой Отечественной войны и тружеников тыла."
    )

    entries = load_json_fn(REGIMENT_FILE, [])
    approved = [(i, e) for i, e in enumerate(entries) if e.get("approved", False)]
    pending = [(i, e) for i, e in enumerate(entries) if not e.get("approved", False)]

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

    with st.expander("➕ Добавить своего героя в Бессмертный полк школы № 11 (на модерацию)", expanded=False):
        st.caption("После отправки анкета появится в Звезде Победы и в общем строю после проверки хранителем музея (если вы вошли как администратор — публикуется сразу).")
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

            if st.form_submit_button("🎖️ Отправить на проверку и публикацию", use_container_width=True):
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
                    if is_admin:
                        st.success("Карточка сразу опубликована в Звезде Победы и Бессмертном полку!")
                    else:
                        st.success("Спасибо! Анкета отправлена на проверку администратору музея.")
                    st.rerun()

    st.write("")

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
        if h.get("full_story"):
            full_info += "\n\n" + h.get("full_story", "")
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
        rank_txt = reg.get("rank", "") or "Участник Великой Отечественной войны"
        author_txt = f"\n\nДобавил(а): {reg.get('author', '')}" if reg.get("author") else ""
        tiles.append({
            "name": f"{reg.get('fio', '')}{years}",
            "role": f"🎖️ {rank_txt} • Бессмертный полк школы № 11",
            "desc": reg.get("story", "") + author_txt,
            "b64": b64,
            "is_gold": False
        })

    # Звезда Победы — автоматически разбивается на несколько звёзд при >60 портретов
    total = len(tiles)
    if total > MAX_PER_STAR:
        star_count = (total + MAX_PER_STAR - 1) // MAX_PER_STAR
        st.caption(f"⭐ В строю **{total}** героев — они размещены на **{star_count}** звёздах Победы.")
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
