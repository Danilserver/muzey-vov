import streamlit as st
import streamlit.components.v1 as components
import os
import json
from datetime import datetime

try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

DIVISION_FILE = "division_378.json"
DIVISION_DIR = "division_files"

os.makedirs(DIVISION_DIR, exist_ok=True)


def _load_division(load_json_fn):
    return load_json_fn(DIVISION_FILE, {
        "title": "378-я стрелковая дивизия",
        "subtitle": "",
        "formation_date": "",
        "formation_place": "",
        "short_history": "",
        "main_image": None,
        "gallery": [],
        "battle_path": [],
        "wwii_timeline": [],
        "commanders": [],
        "awards": [],
        "heroes": [],
        "documents": []
    })


def _build_route_map(points):
    if not HAS_FOLIUM or not points:
        return None

    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    center = [sum(lats) / len(lats), sum(lons) / len(lons)]

    # CartoDB Positron — чистый стиль без флагов и спорных территорий.
    # attribution_control=False и control_scale=False убирают всё снизу.
    m = folium.Map(
        location=center,
        zoom_start=4,
        tiles="CartoDB positron",
        control_scale=False,
        attribution_control=False,
        zoom_control=True,
        min_zoom=3,
        max_zoom=10
    )

    vintage_css = """
    <style>
    .leaflet-tile-pane {
        filter: sepia(55%) contrast(92%) brightness(98%) saturate(70%);
    }
    .leaflet-control-attribution { display: none !important; }
    .leaflet-bottom.leaflet-right { display: none !important; }
    .leaflet-popup-content-wrapper {
        background: #FFFDF9;
        border: 2px solid #8B1E24;
        border-radius: 12px;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
    }
    .leaflet-popup-tip {
        background: #FFFDF9;
        border-left: 2px solid #8B1E24;
        border-bottom: 2px solid #8B1E24;
    }
    .leaflet-popup-content {
        margin: 14px 16px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    .leaflet-popup-close-button {
        color: #8B1E24 !important;
        font-size: 22px !important;
        padding: 6px 8px 0 0 !important;
    }
    </style>
    """
    m.get_root().html.add_child(folium.Element(vintage_css))

    if len(points) >= 2:
        coords = [[p["lat"], p["lon"]] for p in points]
        folium.PolyLine(
            coords,
            color="#8B1E24",
            weight=3,
            opacity=0.85,
            dash_array="10, 6"
        ).add_to(m)

    for i, p in enumerate(points, start=1):
        popup_html = f"""
        <div style="min-width: 260px; max-width: 340px;">
            <div style="
                color: #C59B27;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 0.6px;
                margin-bottom: 6px;
                text-transform: uppercase;
            ">{p.get('date', '')}</div>
            <div style="
                color: #2C0B0E;
                font-size: 17px;
                font-weight: bold;
                font-family: Georgia, serif;
                margin-bottom: 8px;
                line-height: 1.3;
            ">{p.get('title', '')}</div>
            <div style="
                color: #8B1E24;
                font-size: 12.5px;
                margin-bottom: 10px;
                font-weight: 600;
            ">📍 {p.get('location', '')}</div>
            <div style="
                color: #2B241E;
                font-size: 13.5px;
                line-height: 1.55;
            ">{p.get('text', '')}</div>
        </div>
        """

        icon = folium.DivIcon(
            html=f"""
            <div style="
                background: #8B1E24;
                color: #FDFBF7;
                border: 3px solid #C59B27;
                border-radius: 50%;
                width: 36px;
                height: 36px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: bold;
                font-family: Georgia, serif;
                font-size: 16px;
                box-shadow: 0 3px 10px rgba(0,0,0,0.55);
                cursor: pointer;
                transition: transform 0.15s ease;
            ">{i}</div>
            """,
            icon_size=(36, 36),
            icon_anchor=(18, 18)
        )

        folium.Marker(
            [p["lat"], p["lon"]],
            popup=folium.Popup(popup_html, max_width=380),
            tooltip=f"⭐ {i}. {p.get('title', '')}",
            icon=icon
        ).add_to(m)

    return m


def _render_route_map(battle_path):
    st.markdown("### 🗺️ Карта боевого пути дивизии")
    st.caption(
        "Нажмите на маркер с номером — откроется информация о событии "
        "(она также появится в блоке под картой)."
    )

    points = [
        p for p in battle_path
        if isinstance(p.get("lat"), (int, float)) and isinstance(p.get("lon"), (int, float))
    ]

    if not points:
        st.info(
            "Координаты этапов пока не заданы. Зайдите как администратор → "
            "«Редактировать этапы боевого пути» → укажите широту и долготу."
        )
        return

    if not HAS_FOLIUM:
        st.warning(
            "Библиотека folium не установлена. Добавьте в requirements.txt строки "
            "`folium` и `streamlit-folium` и перезапустите приложение. "
            "Пока показываю список точек:"
        )
        for i, p in enumerate(points, start=1):
            st.markdown(f"**{i}. {p.get('date', '')} — {p.get('title', '')}** ({p.get('location', '')})")
        return

    m = _build_route_map(points)
    if m is None:
        st.info("Не удалось построить карту.")
        return

    try:
        map_result = st_folium(
            m,
            width=None,
            height=500,
            returned_objects=["last_object_clicked"],
            key="division_route_map"
        )
    except TypeError:
        map_result = st_folium(
            m,
            width=None,
            height=500,
            returned_objects=["last_object_clicked"]
        )

    if "division_map_selected" not in st.session_state:
        st.session_state["division_map_selected"] = None

    if map_result and map_result.get("last_object_clicked"):
        clicked = map_result["last_object_clicked"]
        click_lat = clicked.get("lat")
        click_lng = clicked.get("lng")
        if click_lat is not None and click_lng is not None:
            best_idx, best_dist = None, float("inf")
            for idx, p in enumerate(points):
                dist = (p["lat"] - click_lat) ** 2 + (p["lon"] - click_lng) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_idx = idx
            if best_idx is not None and best_dist < 0.001:
                st.session_state["division_map_selected"] = best_idx

    sel_idx = st.session_state.get("division_map_selected")
    if sel_idx is not None and 0 <= sel_idx < len(points):
        p = points[sel_idx]
        with st.container(border=True):
            top_left, top_right = st.columns([0.6, 5])
            with top_left:
                st.markdown(
                    f"<div style='"
                    f"background:#8B1E24;color:#FDFBF7;"
                    f"border:3px solid #C59B27;border-radius:50%;"
                    f"width:52px;height:52px;display:flex;align-items:center;"
                    f"justify-content:center;font-size:22px;font-weight:bold;"
                    f"font-family:Georgia,serif;"
                    f"'>"
                    f"{sel_idx + 1}"
                    f"</div>",
                    unsafe_allow_html=True
                )
            with top_right:
                st.markdown(f"#### {p.get('title', '')}")
                st.caption(f"📅 **{p.get('date', '')}**  •  📍 {p.get('location', '')}")
            if p.get("text"):
                st.write(p["text"])
    else:
        st.caption("ℹ️ Выберите маркер на карте, чтобы увидеть подробности в этом блоке.")

    st.caption(
        "🔴 Маркеры с номерами — этапы боевого пути в хронологическом порядке."
    )


def _render_wwii_timeline(timeline):
    st.markdown("### 📅 Хронология Великой Отечественной войны")
    st.caption(
        "Ключевые события 1941–1945 годов и то, как они отразились на Ачинске "
        "и бойцах 378-й стрелковой дивизии."
    )

    if not timeline:
        st.info("Хронология пока не заполнена.")
        return

    items_html = ""
    for ev in timeline:
        date = ev.get("date", "")
        title = ev.get("title", "")
        text = ev.get("text", "")
        note = ev.get("local_note", "")

        note_html = ""
        if note:
            note_html = f"""
            <div class="wwii-note">
                <span class="wwii-note-label">⭐ Ачинск и дивизия:</span>
                <span>{note}</span>
            </div>
            """

        items_html += f"""
        <div class="wwii-item">
            <div class="wwii-dot"></div>
            <div class="wwii-card">
                <div class="wwii-date">{date}</div>
                <div class="wwii-title">{title}</div>
                <div class="wwii-text">{text}</div>
                {note_html}
            </div>
        </div>
        """

    timeline_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                padding: 12px 4px 20px 4px;
                background: transparent;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                color: #2B241E;
            }}
            .wwii-timeline {{
                position: relative;
                max-width: 820px;
                margin: 0 auto;
                padding-left: 32px;
            }}
            .wwii-timeline::before {{
                content: "";
                position: absolute;
                left: 11px;
                top: 10px;
                bottom: 10px;
                width: 3px;
                background: linear-gradient(to bottom, #C59B27, #8B1E24);
                border-radius: 2px;
            }}
            .wwii-item {{
                position: relative;
                margin-bottom: 18px;
            }}
            .wwii-dot {{
                position: absolute;
                left: -28px;
                top: 18px;
                width: 20px;
                height: 20px;
                border-radius: 50%;
                background: #8B1E24;
                border: 3px solid #C59B27;
                box-shadow: 0 2px 8px rgba(0,0,0,0.25);
                z-index: 2;
            }}
            .wwii-card {{
                background: #FFFDF9;
                border: 1px solid #E5DEC9;
                border-left: 4px solid #8B1E24;
                border-radius: 10px;
                padding: 14px 18px;
                box-shadow: 0 2px 10px rgba(43, 33, 24, 0.06);
            }}
            .wwii-date {{
                font-family: 'Georgia', serif;
                color: #8B1E24;
                font-size: 15px;
                font-weight: bold;
                margin-bottom: 4px;
            }}
            .wwii-title {{
                font-family: 'Georgia', serif;
                color: #2C0B0E;
                font-size: 18px;
                font-weight: bold;
                margin-bottom: 8px;
                line-height: 1.3;
            }}
            .wwii-text {{
                font-size: 14.5px;
                line-height: 1.6;
                color: #2B241E;
                margin-bottom: 8px;
            }}
            .wwii-note {{
                background: #FBF3E0;
                border-left: 3px solid #C59B27;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13.5px;
                line-height: 1.55;
                color: #5C4D3C;
            }}
            .wwii-note-label {{
                font-weight: bold;
                color: #8B1E24;
                margin-right: 4px;
            }}
            @media (max-width: 560px) {{
                .wwii-timeline {{ padding-left: 26px; }}
                .wwii-title {{ font-size: 16px; }}
                .wwii-text {{ font-size: 13.5px; }}
            }}
        </style>
    </head>
    <body>
        <div class="wwii-timeline">
            {items_html}
        </div>
    </body>
    </html>
    """

    height = 120 + len(timeline) * 150
    components.html(timeline_html, height=min(height, 2000), scrolling=True)


def _render_timeline(items):
    if not items:
        st.info("Хронология боевого пути пока не заполнена.")
        return
    for step in items:
        with st.container(border=True):
            c1, c2 = st.columns([1, 4])
            with c1:
                st.markdown(f"**{step.get('date', '')}**")
                if step.get("location"):
                    st.caption(step["location"])
            with c2:
                st.markdown(f"#### {step.get('title', '')}")
                st.write(step.get("text", ""))


def _render_heroes(heroes, fix_path_fn):
    if not heroes:
        st.info("Информация о героях дивизии пока не добавлена.")
        return
    for row_i in range(0, len(heroes), 2):
        cols = st.columns(2)
        for c_i in range(2):
            if row_i + c_i < len(heroes):
                hero = heroes[row_i + c_i]
                with cols[c_i]:
                    with st.container(border=True):
                        img = fix_path_fn(hero.get("image"), DIVISION_DIR)
                        if img:
                            st.image(img, use_container_width=True)
                        st.markdown(f"### {hero.get('name', '')}")
                        st.caption(hero.get("title", ""))
                        st.write(hero.get("description", ""))


def _render_gallery(gallery, fix_path_fn):
    if not gallery:
        return
    st.markdown("### 🖼️ Фотогалерея")
    valid = [fix_path_fn(p, DIVISION_DIR) for p in gallery if fix_path_fn(p, DIVISION_DIR)]
    for row_i in range(0, len(valid), 3):
        cols = st.columns(3)
        for c_i in range(3):
            if row_i + c_i < len(valid):
                with cols[c_i]:
                    st.image(valid[row_i + c_i], use_container_width=True)


def render_division_378(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    data = _load_division(load_json_fn)

    st.subheader(f"⭐ {data.get('title', '378-я стрелковая дивизия')}")
    if data.get("subtitle"):
        st.caption(data["subtitle"])

    main_img = fix_path_fn(data.get("main_image"), DIVISION_DIR)
    if main_img:
        st.image(main_img, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        if data.get("formation_date"):
            st.markdown(f"**📅 Сформирована:** {data['formation_date']}")
    with col2:
        if data.get("formation_place"):
            st.markdown(f"**📍 Место формирования:** {data['formation_place']}")

    if data.get("short_history"):
        st.write(data["short_history"])

    st.divider()

    _render_route_map(data.get("battle_path", []))

    st.divider()

    st.markdown("### 📜 Боевой путь дивизии")
    _render_timeline(data.get("battle_path", []))

    st.divider()

    _render_wwii_timeline(data.get("wwii_timeline", []))

    st.divider()

    if data.get("awards"):
        st.markdown("### 🎖️ Награды дивизии")
        for award in data["awards"]:
            st.markdown(f"- {award}")

    if data.get("commanders"):
        st.markdown("### 👤 Командиры дивизии")
        for cmd in data["commanders"]:
            st.markdown(f"- **{cmd.get('name', '')}** — {cmd.get('rank', '')} ({cmd.get('years', '')})")

    if data.get("heroes"):
        st.markdown("### ⭐ Герои дивизии")
        _render_heroes(data["heroes"], fix_path_fn)

    if data.get("documents"):
        st.markdown("### 📄 Документы и материалы")
        for doc in data["documents"]:
            img = fix_path_fn(doc.get("image"), DIVISION_DIR)
            with st.container(border=True):
                if img:
                    st.image(img, use_container_width=True)
                st.markdown(f"**{doc.get('title', '')}**")
                st.write(doc.get("description", ""))

    _render_gallery(data.get("gallery", []), fix_path_fn)

    if not is_admin:
        return

    st.divider()
    st.markdown("## 🛠️ Редактирование раздела (только для администратора)")

    with st.expander("✏️ Основная информация", expanded=False):
        with st.form("div_main_form"):
            new_title = st.text_input("Название раздела", value=data.get("title", ""))
            new_subtitle = st.text_input("Подзаголовок", value=data.get("subtitle", ""))
            new_date = st.text_input("Дата формирования", value=data.get("formation_date", ""))
            new_place = st.text_input("Место формирования", value=data.get("formation_place", ""))
            new_history = st.text_area("Краткая история", value=data.get("short_history", ""), height=150)
            new_main_img = st.file_uploader("Главное фото раздела", type=["jpg", "jpeg", "png"])
            if st.form_submit_button("💾 Сохранить основную информацию"):
                data["title"] = new_title
                data["subtitle"] = new_subtitle
                data["formation_date"] = new_date
                data["formation_place"] = new_place
                data["short_history"] = new_history
                if new_main_img is not None:
                    data["main_image"] = save_media_fn(new_main_img, DIVISION_DIR)
                save_json_fn(DIVISION_FILE, data, "Обновлена основная информация 378-й дивизии")
                st.success("Сохранено!")
                st.rerun()

    with st.expander("🗺️ Редактировать этапы боевого пути (и координаты на карте)", expanded=False):
        st.caption(
            "Укажите широту и долготу, чтобы этап появился на карте. "
            "Координаты можно взять на Яндекс.Картах: правый клик по точке → «Что здесь?» → внизу покажутся числа."
        )
        bp = data.get("battle_path", [])
        if not bp:
            st.info("Этапов пока нет — добавьте через форму ниже.")
        else:
            for idx_bp, step in enumerate(bp):
                with st.container(border=True):
                    st.markdown(f"**Этап {idx_bp + 1}**")
                    c_d, c_t = st.columns([1, 2])
                    with c_d:
                        e_date = st.text_input("Дата / период", value=step.get("date", ""), key=f"bp_date_{idx_bp}")
                    with c_t:
                        e_title = st.text_input("Название", value=step.get("title", ""), key=f"bp_title_{idx_bp}")

                    e_text = st.text_area("Описание", value=step.get("text", ""), height=80, key=f"bp_text_{idx_bp}")

                    c_loc, c_lat, c_lon = st.columns([2, 1, 1])
                    with c_loc:
                        e_loc = st.text_input("Место", value=step.get("location", ""), key=f"bp_loc_{idx_bp}")
                    with c_lat:
                        e_lat = st.text_input(
                            "Широта (lat)",
                            value=str(step.get("lat", "")) if step.get("lat") is not None else "",
                            key=f"bp_lat_{idx_bp}",
                            placeholder="56.2694"
                        )
                    with c_lon:
                        e_lon = st.text_input(
                            "Долгота (lon)",
                            value=str(step.get("lon", "")) if step.get("lon") is not None else "",
                            key=f"bp_lon_{idx_bp}",
                            placeholder="90.4993"
                        )

                    c_save, c_del = st.columns([1, 1])
                    with c_save:
                        if st.button("💾 Сохранить этап", key=f"bp_save_{idx_bp}", use_container_width=True):
                            bp[idx_bp]["date"] = e_date
                            bp[idx_bp]["title"] = e_title
                            bp[idx_bp]["text"] = e_text
                            bp[idx_bp]["location"] = e_loc
                            try:
                                bp[idx_bp]["lat"] = float(e_lat) if e_lat.strip() else None
                            except ValueError:
                                bp[idx_bp]["lat"] = None
                            try:
                                bp[idx_bp]["lon"] = float(e_lon) if e_lon.strip() else None
                            except ValueError:
                                bp[idx_bp]["lon"] = None
                            data["battle_path"] = bp
                            save_json_fn(DIVISION_FILE, data, f"Обновлён этап: {e_title}")
                            st.success("Этап сохранён!")
                            st.rerun()
                    with c_del:
                        if st.button("🗑️ Удалить", key=f"bp_del_{idx_bp}", use_container_width=True):
                            bp.pop(idx_bp)
                            data["battle_path"] = bp
                            save_json_fn(DIVISION_FILE, data, "Удалён этап боевого пути")
                            st.rerun()

    with st.expander("➕ Добавить новый этап боевого пути", expanded=False):
        with st.form("div_path_form", clear_on_submit=True):
            p_date = st.text_input("Дата / период", placeholder="Например: 1943")
            p_title = st.text_input("Название этапа", placeholder="Например: Бои на Северо-Западном фронте")
            p_text = st.text_area("Описание", height=120)
            c_loc, c_lat, c_lon = st.columns([2, 1, 1])
            with c_loc:
                p_loc = st.text_input("Место", placeholder="Например: г. Старая Русса")
            with c_lat:
                p_lat = st.text_input("Широта", placeholder="57.9944")
            with c_lon:
                p_lon = st.text_input("Долгота", placeholder="31.3544")
            if st.form_submit_button("Добавить этап"):
                if not p_date.strip() or not p_title.strip():
                    st.error("Заполните дату и название этапа!")
                else:
                    try:
                        lat_val = float(p_lat) if p_lat.strip() else None
                    except ValueError:
                        lat_val = None
                    try:
                        lon_val = float(p_lon) if p_lon.strip() else None
                    except ValueError:
                        lon_val = None
                    data.setdefault("battle_path", []).append({
                        "date": p_date.strip(),
                        "title": p_title.strip(),
                        "text": p_text.strip(),
                        "location": p_loc.strip(),
                        "lat": lat_val,
                        "lon": lon_val
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлен этап боевого пути 378-й дивизии")
                    st.success("Этап добавлен!")
                    st.rerun()

    with st.expander("📅 Редактировать хронологию Великой Отечественной войны", expanded=False):
        tl = data.get("wwii_timeline", [])
        if not tl:
            st.info("Событий пока нет — добавьте через форму ниже.")
        else:
            for idx_tl, ev in enumerate(tl):
                with st.container(border=True):
                    st.markdown(f"**Событие {idx_tl + 1}**")
                    c_d, c_t = st.columns([1, 2])
                    with c_d:
                        et_date = st.text_input("Дата", value=ev.get("date", ""), key=f"tl_date_{idx_tl}")
                    with c_t:
                        et_title = st.text_input("Название", value=ev.get("title", ""), key=f"tl_title_{idx_tl}")
                    et_text = st.text_area("Описание события", value=ev.get("text", ""), height=80, key=f"tl_text_{idx_tl}")
                    et_note = st.text_area(
                        "Связь с Ачинском / 378-й дивизией (необязательно)",
                        value=ev.get("local_note", ""),
                        height=70,
                        key=f"tl_note_{idx_tl}"
                    )
                    c_save, c_del = st.columns([1, 1])
                    with c_save:
                        if st.button("💾 Сохранить", key=f"tl_save_{idx_tl}", use_container_width=True):
                            tl[idx_tl]["date"] = et_date
                            tl[idx_tl]["title"] = et_title
                            tl[idx_tl]["text"] = et_text
                            tl[idx_tl]["local_note"] = et_note
                            data["wwii_timeline"] = tl
                            save_json_fn(DIVISION_FILE, data, f"Обновлено событие: {et_title}")
                            st.success("Сохранено!")
                            st.rerun()
                    with c_del:
                        if st.button("🗑️ Удалить", key=f"tl_del_{idx_tl}", use_container_width=True):
                            tl.pop(idx_tl)
                            data["wwii_timeline"] = tl
                            save_json_fn(DIVISION_FILE, data, "Удалено событие хронологии")
                            st.rerun()

        with st.form("div_timeline_add", clear_on_submit=True):
            st.markdown("**Добавить новое событие:**")
            c_d, c_t = st.columns([1, 2])
            with c_d:
                n_date = st.text_input("Дата", placeholder="Например: 9 мая 1945")
            with c_t:
                n_title = st.text_input("Название", placeholder="Например: День Победы")
            n_text = st.text_area("Описание события", height=80)
            n_note = st.text_area("Связь с Ачинском / 378-й дивизией (необязательно)", height=70)
            if st.form_submit_button("Добавить событие"):
                if not n_date.strip() or not n_title.strip():
                    st.error("Заполните дату и название события!")
                else:
                    data.setdefault("wwii_timeline", []).append({
                        "date": n_date.strip(),
                        "title": n_title.strip(),
                        "text": n_text.strip(),
                        "local_note": n_note.strip()
                    })
                    save_json_fn(DIVISION_FILE, data, f"Добавлено событие: {n_title.strip()}")
                    st.success("Событие добавлено!")
                    st.rerun()

    with st.expander("👤 Добавить командира", expanded=False):
        with st.form("div_cmd_form", clear_on_submit=True):
            c_name = st.text_input("ФИО командира")
            c_rank = st.text_input("Звание")
            c_years = st.text_input("Годы командования")
            if st.form_submit_button("Добавить командира"):
                if not c_name.strip():
                    st.error("Введите ФИО командира!")
                else:
                    data.setdefault("commanders", []).append({
                        "name": c_name.strip(),
                        "rank": c_rank.strip(),
                        "years": c_years.strip()
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлен командир 378-й дивизии")
                    st.success("Командир добавлен!")
                    st.rerun()

    with st.expander("⭐ Добавить героя дивизии", expanded=False):
        with st.form("div_hero_form", clear_on_submit=True):
            h_name = st.text_input("ФИО героя")
            h_title = st.text_input("Звание / должность")
            h_desc = st.text_area("Описание подвига", height=120)
            h_img = st.file_uploader("Фото героя", type=["jpg", "jpeg", "png"])
            if st.form_submit_button("Добавить героя"):
                if not h_name.strip():
                    st.error("Введите ФИО героя!")
                else:
                    img_path = save_media_fn(h_img, DIVISION_DIR) if h_img else None
                    data.setdefault("heroes", []).append({
                        "name": h_name.strip(),
                        "title": h_title.strip(),
                        "description": h_desc.strip(),
                        "image": img_path
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлен герой 378-й дивизии")
                    st.success("Герой добавлен!")
                    st.rerun()

    with st.expander("📄 Добавить документ", expanded=False):
        with st.form("div_doc_form", clear_on_submit=True):
            d_title = st.text_input("Название документа")
            d_desc = st.text_area("Описание", height=100)
            d_img = st.file_uploader("Скан / фото документа", type=["jpg", "jpeg", "png"])
            if st.form_submit_button("Добавить документ"):
                if not d_title.strip():
                    st.error("Введите название документа!")
                else:
                    img_path = save_media_fn(d_img, DIVISION_DIR) if d_img else None
                    data.setdefault("documents", []).append({
                        "title": d_title.strip(),
                        "description": d_desc.strip(),
                        "image": img_path
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлен документ 378-й дивизии")
                    st.success("Документ добавлен!")
                    st.rerun()

    with st.expander("🖼️ Загрузить фото в галерею", expanded=False):
        with st.form("div_gallery_form", clear_on_submit=True):
            g_files = st.file_uploader(
                "Выберите одну или несколько фотографий",
                type=["jpg", "jpeg", "png"],
                accept_multiple_files=True
            )
            if st.form_submit_button("Загрузить в галерею"):
                if not g_files:
                    st.error("Выберите хотя бы одну фотографию!")
                else:
                    for f in g_files:
                        p = save_media_fn(f, DIVISION_DIR)
                        data.setdefault("gallery", []).append(p)
                    save_json_fn(DIVISION_FILE, data, "Обновлена галерея 378-й дивизии")
                    st.success(f"Загружено фото: {len(g_files)}")
                    st.rerun()
