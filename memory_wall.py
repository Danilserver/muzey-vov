import streamlit as st
import streamlit.components.v1 as components
import os
import io
import base64
import html
from PIL import Image

def make_thumb_b64(img_path, size=(160, 160)):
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

def render_memory_wall(exhibits, load_json_fn, fix_path_fn):
    st.subheader("🧱 Стена Памяти: живая фотомозаика Героев и защитников Отечества")
    st.write(
        "Единое интерактивное панно из портретов Героев Советского Союза города Ачинска и участников "
        "Бессмертного полка МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги». "
        "Наведите курсор или нажмите на любую ячейку мозаики, чтобы увидеть имя и подвиг героя."
    )

    regiment_entries = load_json_fn("immortal_regiment.json", [])
    approved_regiment = [e for e in regiment_entries if e.get("approved", False)]

    tiles = []

    for item in exhibits:
        if item.get("category") == "Герои Советского Союза г. Ачинск":
            img_p = fix_path_fn(item.get("image"), "museum_files")
            b64 = make_thumb_b64(img_p) if img_p else None
            short_desc = item.get("description", "").split("\n")[0][:140]
            tiles.append({
                "name": item.get("title", "Герой Советского Союза"),
                "role": "Герой Советского Союза г. Ачинск",
                "desc": short_desc,
                "b64": b64,
                "is_gold": True
            })

    for reg in approved_regiment:
        img_p = fix_path_fn(reg.get("image"), "regiment_files")
        b64 = make_thumb_b64(img_p) if img_p else None
        years = f" ({reg['years']})" if reg.get("years") else ""
        tiles.append({
            "name": f"{reg.get('fio', '')}{years}",
            "role": reg.get("rank", "Бессмертный полк школы № 11") or "Бессмертный полк школы № 11",
            "desc": reg.get("story", "")[:140],
            "b64": b64,
            "is_gold": False
        })

    if not tiles:
        st.info("Пока нет добавленных героев для построения Стены Памяти.")
        return

    c_info1, c_info2, c_info3 = st.columns([1.2, 1.2, 1.4])
    with c_info1:
        st.metric("🎖️ Всего портретов на Стене", len(tiles))
    with c_info2:
        with_photos = sum(1 for t in tiles if t["b64"])
        st.metric("🖼️ С архивными фото", f"{with_photos} из {len(tiles)}")
    with c_info3:
        shape_mode = st.selectbox(
            "Форма панно:",
            ["⭐ Звезда Победы (Мозаика)", "🏛️ Единая Стена Памяти (Панно)"]
        )

    # Формируем матрицу для фигуры Звезды или сплошной Стены
    if shape_mode.startswith("⭐"):
        # Матрица 11x11 в форме пятиконечной звезды (53 активные ячейки)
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
        grid_style = f"grid-template-columns: repeat({cols_count}, minmax(0, 1fr)); max-width: 780px; margin: 0 auto;"
        iframe_h = 840
    else:
        cols_count = 6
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
        grid_style = f"grid-template-columns: repeat(auto-fill, minmax(125px, 1fr));"
        rows_est = (len(tiles) // 6) + 2
        iframe_h = min(950, max(420, rows_est * 155 + 160))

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
                font-size: 18px;
                font-weight: bold;
                color: #FFD54F;
                letter-spacing: 0.5px;
            }}
            .wall-sub {{
                font-size: 12px;
                color: #E8D8B5;
                margin-top: 3px;
            }}
            .mosaic-grid {{
                display: grid;
                gap: 5px;
                {grid_style}
            }}
            .mosaic-cell {{
                aspect-ratio: 1 / 1;
                border-radius: 6px;
                overflow: hidden;
                position: relative;
            }}
            .empty-cell {{
                background: transparent;
            }}
            .active-cell {{
                border: 2px solid #C59B27;
                background: #4A151B;
                cursor: pointer;
                transition: transform 0.2s ease, box-shadow 0.2s ease, z-index 0.1s;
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
                font-size: 16px;
            }}
            .no-photo small {{
                font-size: 11px;
                font-weight: bold;
                margin-top: 2px;
                color: #FDFBF7;
            }}
            .cell-caption {{
                position: absolute;
                bottom: 0;
                left: 0;
                right: 0;
                background: rgba(25, 6, 8, 0.82);
                color: #FDFBF7;
                font-size: 9px;
                padding: 2px 3px;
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
                max-width: 780px;
                margin-left: auto;
                margin-right: auto;
                box-shadow: 0 4px 12px rgba(0,0,0,0.35);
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
            <div class="wall-sub">Нажмите на любой портрет в мозаике, чтобы прочитать о подвиге земляка</div>
        </div>

        <div class="mosaic-grid">
            {cells_html}
        </div>

        <div class="info-banner" id="hero-card">
            <div class="info-name" id="card-name">Выберите портрет на Стене Памяти</div>
            <div class="info-role" id="card-role">18 Героев Советского Союза г. Ачинск и участники Бессмертного полка школы № 11</div>
            <div class="info-desc" id="card-desc">Каждая ячейка этой мозаики — судьба и подвиг защитника нашей Родины. По мере добавления новых фотографий в архив музея и Бессмертный полк Стена Памяти автоматически пополняется.</div>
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
