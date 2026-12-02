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
        "full_history": "",
        "main_image": None,
        "gallery": [],
        "battle_path": [],
        "order_of_battle": [],
        "commanders": [],
        "awards": [],
        "heroes": [],
        "documents": [],
        "memorials": [],
        "interesting_facts": []
    })


# ---------- КАРТА ----------

def _build_route_map(points):
    if not HAS_FOLIUM or not points:
        return None

    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    center = [sum(lats) / len(lats), sum(lons) / len(lons)]

    # Esri World Topo — нейтральная топографическая карта без политических флагов,
    # стабильно работает в России. tiles=None, чтобы не было стандартного OSM-слоя.
    m = folium.Map(
        location=center,
        zoom_start=4,
        tiles=None,
        control_scale=False,
        zoom_control=True,
    )

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Topo",
        name="Топографическая карта",
        max_zoom=18,
    ).add_to(m)

    # Скрываем attribution + сепия-стиль «старая карта» + рамка попапов
    vintage_css = """
    <style>
    .leaflet-control-attribution { display: none !important; }
    .leaflet-bottom.leaflet-right { display: none !important; }
    .leaflet-tile-pane {
        filter: sepia(45%) contrast(92%) brightness(100%) saturate(75%);
    }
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

    # Автозум на маршрут: карта сама подбирает оптимальный масштаб,
    # чтобы не показывать лишние регионы при клике
    if len(points) >= 2:
        pad_lat = 1.5
        pad_lon = 1.5
        sw = [min(lats) - pad_lat, min(lons) - pad_lon]
        ne = [max(lats) + pad_lat, max(lons) + pad_lon]
        try:
            m.fit_bounds([sw, ne])
        except Exception:
            pass

    # Линия маршрута
    if len(points) >= 2:
        coords = [[p["lat"], p["lon"]] for p in points]
        folium.PolyLine(
            coords,
            color="#8B1E24",
            weight=3,
            opacity=0.85,
            dash_array="10, 6"
        ).add_to(m)

    # Маркеры с богатыми попапами
    for i, p in enumerate(points, start=1):
        popup_html = f"""
        <div style="min-width: 260px; max-width: 340px;">
            <div style="color:#C59B27;font-size:12px;font-weight:bold;
                        letter-spacing:0.6px;margin-bottom:6px;
                        text-transform:uppercase;">{p.get('date', '')}</div>
            <div style="color:#2C0B0E;font-size:17px;font-weight:bold;
                        font-family:Georgia,serif;margin-bottom:8px;
                        line-height:1.3;">{p.get('title', '')}</div>
            <div style="color:#8B1E24;font-size:12.5px;margin-bottom:10px;
                        font-weight:600;">📍 {p.get('location', '')}</div>
            <div style="color:#2B241E;font-size:13.5px;line-height:1.55;">
                {p.get('text', '')}
            </div>
        </div>
        """

        icon = folium.DivIcon(
            html=f"""
            <div style="background:#8B1E24;color:#FDFBF7;
                        border:3px solid #C59B27;border-radius:50%;
                        width:36px;height:36px;display:flex;
                        align-items:center;justify-content:center;
                        font-weight:bold;font-family:Georgia,serif;
                        font-size:16px;box-shadow:0 3px 10px rgba(0,0,0,0.55);
                        cursor:pointer;">{i}</div>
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
                    f"<div style='background:#8B1E24;color:#FDFBF7;"
                    f"border:3px solid #C59B27;border-radius:50%;"
                    f"width:52px;height:52px;display:flex;"
                    f"align-items:center;justify-content:center;"
                    f"font-size:22px;font-weight:bold;"
                    f"font-family:Georgia,serif;'>{sel_idx + 1}</div>",
                    unsafe_allow_html=True
                )
            with top_right:
                st.markdown(f"#### {p.get('title', '')}")
                st.caption(f"📅 **{p.get('date', '')}**  •  📍 {p.get('location', '')}")
            if p.get("text"):
                st.write(p["text"])
    else:
        st.caption("ℹ️ Выберите маркер на карте, чтобы увидеть подробности в этом блоке.")

    st.caption("🔴 Маркеры с номерами — этапы боевого пути в хронологическом порядке.")


# ---------- КОНТЕНТ ----------

def _render_full_history(full_history):
    if not full_history:
        return
    st.markdown("### 📖 Подробная история дивизии")
    with st.container(border=True):
        for para in full_history.split("\n\n"):
            if para.strip():
                st.write(para.strip())


def _render_battle_path(battle_path):
    if not battle_path:
        return
    st.markdown("### 📜 Хроника боевого пути")
    for step in battle_path:
        with st.container(border=True):
            c1, c2 = st.columns([1, 4])
            with c1:
                st.markdown(f"**{step.get('date', '')}**")
                if step.get("location"):
                    st.caption(step["location"])
            with c2:
                st.markdown(f"#### {step.get('title', '')}")
                st.write(step.get("text", ""))


def _render_order_of_battle(order_of_battle):
    if not order_of_battle:
        return
    st.markdown("### 🎯 Состав дивизии")
    st.caption("Полки и подразделения, входившие в состав 378-й стрелковой дивизии.")
    for unit in order_of_battle:
        with st.container(border=True):
            st.markdown(f"#### {unit.get('unit', '')}")
            if unit.get("description"):
                st.write(unit["description"])


def _render_awards(awards):
    if not awards:
        return
    st.markdown("### 🎖️ Награды и почётные наименования")
    with st.container(border=True):
        for award in awards:
            st.markdown(f"- {award}")


def _render_commanders(commanders):
    if not commanders:
        return
    st.markdown("### 👤 Командиры дивизии")
    for cmd in commanders:
        with st.container(border=True):
            st.markdown(f"#### {cmd.get('name', '')}")
            caption_parts = []
            if cmd.get("rank"):
                caption_parts.append(cmd["rank"])
            if cmd.get("years"):
                caption_parts.append(cmd["years"])
            if caption_parts:
                st.caption(" • ".join(caption_parts))


def _render_heroes(heroes, fix_path_fn):
    if not heroes:
        return
    st.markdown("### ⭐ Герои дивизии")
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
                        st.markdown(f"#### {hero.get('name', '')}")
                        st.caption(hero.get("title", ""))
                        st.write(hero.get("description", ""))


def _render_memorials(memorials, fix_path_fn):
    if not memorials:
        return
    st.markdown("### 🕯️ Памятные места")
    st.caption("Памятники и мемориалы, связанные с боевым путём дивизии.")
    for mem in memorials:
        with st.container(border=True):
            col_img, col_text = st.columns([1, 2])
            img = fix_path_fn(mem.get("image"), DIVISION_DIR)
            with col_img:
                if img:
                    st.image(img, use_container_width=True)
            with col_text:
                st.markdown(f"#### {mem.get('title', '')}")
                st.write(mem.get("description", ""))


def _render_facts(facts):
    if not facts:
        return
    st.markdown("### 💡 Интересные факты")
    with st.container(border=True):
        for fact in facts:
            st.markdown(f"- {fact}")


def _render_documents(documents, fix_path_fn):
    if not documents:
        return
    st.markdown("### 📄 Документы и материалы")
    for doc in documents:
        img = fix_path_fn(doc.get("image"), DIVISION_DIR)
        with st.container(border=True):
            col_img, col_text = st.columns([1, 2])
            with col_img:
                if img:
                    st.image(img, use_container_width=True)
            with col_text:
                st.markdown(f"#### {doc.get('title', '')}")
                st.write(doc.get("description", ""))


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


# ---------- ГЛАВНАЯ ФУНКЦИЯ ----------

def render_division_378(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    data = _load_division(load_json_fn)

    # Шапка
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

    # Карта
    _render_route_map(data.get("battle_path", []))
    st.divider()

    # Подробная история
    _render_full_history(data.get("full_history", ""))

    # Боевой путь
    _render_battle_path(data.get("battle_path", []))

    # Состав
    _render_order_of_battle(data.get("order_of_battle", []))

    # Награды
    _render_awards(data.get("awards", []))

    # Командиры
    _render_commanders(data.get("commanders", []))

    # Герои
    _render_heroes(data.get("heroes", []), fix_path_fn)

    # Памятные места
    _render_memorials(data.get("memorials", []), fix_path_fn)

    # Интересные факты
    _render_facts(data.get("interesting_facts", []))

    # Документы
    _render_documents(data.get("documents", []), fix_path_fn)

    # Галерея
    _render_gallery(data.get("gallery", []), fix_path_fn)

    # ---------- АДМИНКА ----------
    if not is_admin:
        return

    st.divider()
    st.markdown("## 🛠️ Редактирование раздела (только для администратора)")

    with st.expander("✏️ Основная информация и подробная история", expanded=False):
        with st.form("div_main_form"):
            new_title = st.text_input("Название раздела", value=data.get("title", ""))
            new_subtitle = st.text_input("Подзаголовок", value=data.get("subtitle", ""))
            new_date = st.text_input("Дата формирования", value=data.get("formation_date", ""))
            new_place = st.text_input("Место формирования", value=data.get("formation_place", ""))
            new_short = st.text_area("Краткая история", value=data.get("short_history", ""), height=120)
            new_full = st.text_area(
                "Подробная история (абзацы разделяйте пустой строкой)",
                value=data.get("full_history", ""),
                height=280
            )
            new_main_img = st.file_uploader("Главное фото раздела", type=["jpg", "jpeg", "png"])
            if st.form_submit_button("💾 Сохранить основную информацию"):
                data["title"] = new_title
                data["subtitle"] = new_subtitle
                data["formation_date"] = new_date
                data["formation_place"] = new_place
                data["short_history"] = new_short
                data["full_history"] = new_full
                if new_main_img is not None:
                    data["main_image"] = save_media_fn(new_main_img, DIVISION_DIR)
                save_json_fn(DIVISION_FILE, data, "Обновлена информация 378-й дивизии")
                st.success("Сохранено!")
                st.rerun()

    # --- Редактирование этапов боевого пути ---
    with st.expander("🗺️ Редактировать этапы боевого пути (и координаты на карте)", expanded=False):
        st.caption(
            "Укажите широту и долготу, чтобы этап появился на карте. "
            "Координаты можно взять на Яндекс.Картах: правый клик по точке → «Что здесь?»."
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
                    save_json_fn(DIVISION_FILE, data, "Добавлен этап боевого пути")
                    st.success("Этап добавлен!")
                    st.rerun()

    # --- Состав дивизии ---
    with st.expander("🎯 Состав дивизии (полки и подразделения)", expanded=False):
        ob = data.get("order_of_battle", [])
        if not ob:
            st.info("Состав пока не заполнен — добавьте через форму ниже.")
        else:
            for idx_ob, unit in enumerate(ob):
                with st.container(border=True):
                    c_u, c_d = st.columns([2, 1])
                    with c_u:
                        ed_unit = st.text_input("Название подразделения", value=unit.get("unit", ""), key=f"ob_unit_{idx_ob}")
                    with c_d:
                        st.write("")
                        st.write("")
                        if st.button("🗑️ Удалить", key=f"ob_del_{idx_ob}", use_container_width=True):
                            ob.pop(idx_ob)
                            data["order_of_battle"] = ob
                            save_json_fn(DIVISION_FILE, data, "Удалено подразделение")
                            st.rerun()
                    ed_desc = st.text_area("Описание", value=unit.get("description", ""), height=70, key=f"ob_desc_{idx_ob}")
                    if st.button("💾 Сохранить", key=f"ob_save_{idx_ob}"):
                        ob[idx_ob]["unit"] = ed_unit
                        ob[idx_ob]["description"] = ed_desc
                        data["order_of_battle"] = ob
                        save_json_fn(DIVISION_FILE, data, "Обновлён состав дивизии")
                        st.success("Сохранено!")
                        st.rerun()

        with st.form("div_ob_add", clear_on_submit=True):
            st.markdown("**Добавить подразделение:**")
            n_unit = st.text_input("Название", placeholder="Например: 1286-й стрелковый полк")
            n_desc = st.text_area("Описание", height=80)
            if st.form_submit_button("Добавить в состав"):
                if not n_unit.strip():
                    st.error("Введите название подразделения!")
                else:
                    data.setdefault("order_of_battle", []).append({
                        "unit": n_unit.strip(),
                        "description": n_desc.strip()
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлено подразделение")
                    st.success("Добавлено!")
                    st.rerun()

    # --- Награды ---
    with st.expander("🎖️ Награды и почётные наименования", expanded=False):
        aw = data.get("awards", [])
        if not aw:
            st.info("Награды пока не добавлены.")
        else:
            for idx_aw, award in enumerate(aw):
                with st.container(border=True):
                    c_a, c_d = st.columns([4, 1])
                    with c_a:
                        ea = st.text_input("Награда", value=award, key=f"aw_txt_{idx_aw}")
                    with c_d:
                        st.write("")
                        st.write("")
                        if st.button("🗑️", key=f"aw_del_{idx_aw}", use_container_width=True):
                            aw.pop(idx_aw)
                            data["awards"] = aw
                            save_json_fn(DIVISION_FILE, data, "Удалена награда")
                            st.rerun()
                    if st.button("💾 Сохранить", key=f"aw_save_{idx_aw}"):
                        aw[idx_aw] = ea
                        data["awards"] = aw
                        save_json_fn(DIVISION_FILE, data, "Обновлена награда")
                        st.success("Сохранено!")
                        st.rerun()

        with st.form("div_aw_add", clear_on_submit=True):
            st.markdown("**Добавить награду:**")
            n_aw = st.text_input("Текст награды", placeholder="Например: Орден Красного Знамени (1944)")
            if st.form_submit_button("Добавить награду"):
                if not n_aw.strip():
                    st.error("Введите текст награды!")
                else:
                    data.setdefault("awards", []).append(n_aw.strip())
                    save_json_fn(DIVISION_FILE, data, "Добавлена награда")
                    st.success("Добавлено!")
                    st.rerun()

    # --- Командиры ---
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
                    save_json_fn(DIVISION_FILE, data, "Добавлен командир")
                    st.success("Командир добавлен!")
                    st.rerun()

    if data.get("commanders"):
        with st.expander("🗑️ Удалить командира", expanded=False):
            for idx_cmd, cmd in enumerate(data["commanders"]):
                c_n, c_d = st.columns([4, 1])
                with c_n:
                    st.caption(f"{cmd.get('name', '')} — {cmd.get('rank', '')} ({cmd.get('years', '')})")
                with c_d:
                    if st.button("🗑️", key=f"cmd_del_{idx_cmd}"):
                        data["commanders"].pop(idx_cmd)
                        save_json_fn(DIVISION_FILE, data, "Удалён командир")
                        st.rerun()

    # --- Герои ---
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
                    save_json_fn(DIVISION_FILE, data, "Добавлен герой дивизии")
                    st.success("Герой добавлен!")
                    st.rerun()

    if data.get("heroes"):
        with st.expander("🗑️ Удалить героя", expanded=False):
            for idx_h, hero in enumerate(data["heroes"]):
                c_n, c_d = st.columns([4, 1])
                with c_n:
                    st.caption(hero.get("name", ""))
                with c_d:
                    if st.button("🗑️", key=f"hero_del_{idx_h}"):
                        data["heroes"].pop(idx_h)
                        save_json_fn(DIVISION_FILE, data, "Удалён герой")
                        st.rerun()

    # --- Памятные места ---
    with st.expander("🕯️ Памятные места", expanded=False):
        mem = data.get("memorials", [])
        if not mem:
            st.info("Памятных мест пока нет — добавьте через форму ниже.")
        else:
            for idx_mem, m in enumerate(mem):
                with st.container(border=True):
                    st.markdown(f"**{m.get('title', '')}**")
                    st.caption(m.get("description", ""))
                    if st.button("🗑️ Удалить", key=f"mem_del_{idx_mem}"):
                        mem.pop(idx_mem)
                        data["memorials"] = mem
                        save_json_fn(DIVISION_FILE, data, "Удалено памятное место")
                        st.rerun()

        with st.form("div_mem_add", clear_on_submit=True):
            st.markdown("**Добавить памятное место:**")
            nm_title = st.text_input("Название", placeholder="Например: Мемориал в Великом Новгороде")
            nm_desc = st.text_area("Описание", height=100)
            nm_img = st.file_uploader("Фото", type=["jpg", "jpeg", "png"])
            if st.form_submit_button("Добавить памятное место"):
                if not nm_title.strip():
                    st.error("Введите название!")
                else:
                    img_path = save_media_fn(nm_img, DIVISION_DIR) if nm_img else None
                    data.setdefault("memorials", []).append({
                        "title": nm_title.strip(),
                        "description": nm_desc.strip(),
                        "image": img_path
                    })
                    save_json_fn(DIVISION_FILE, data, "Добавлено памятное место")
                    st.success("Добавлено!")
                    st.rerun()

    # --- Интересные факты ---
    with st.expander("💡 Интересные факты", expanded=False):
        facts = data.get("interesting_facts", [])
        if not facts:
            st.info("Фактов пока нет — добавьте через форму ниже.")
        else:
            for idx_f, fact in enumerate(facts):
                c_f, c_d = st.columns([4, 1])
                with c_f:
                    st.caption(fact)
                with c_d:
                    if st.button("🗑️", key=f"fact_del_{idx_f}"):
                        facts.pop(idx_f)
                        data["interesting_facts"] = facts
                        save_json_fn(DIVISION_FILE, data, "Удалён факт")
                        st.rerun()

        with st.form("div_fact_add", clear_on_submit=True):
            st.markdown("**Добавить факт:**")
            n_fact = st.text_area("Текст факта", height=80)
            if st.form_submit_button("Добавить факт"):
                if not n_fact.strip():
                    st.error("Введите текст факта!")
                else:
                    data.setdefault("interesting_facts", []).append(n_fact.strip())
                    save_json_fn(DIVISION_FILE, data, "Добавлен интересный факт")
                    st.success("Добавлено!")
                    st.rerun()

    # --- Документы ---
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
                    save_json_fn(DIVISION_FILE, data, "Добавлен документ")
                    st.success("Документ добавлен!")
                    st.rerun()

    if data.get("documents"):
        with st.expander("🗑️ Удалить документ", expanded=False):
            for idx_doc, d in enumerate(data["documents"]):
                c_n, c_d = st.columns([4, 1])
                with c_n:
                    st.caption(d.get("title", ""))
                with c_d:
                    if st.button("🗑️", key=f"doc_del_{idx_doc}"):
                        data["documents"].pop(idx_doc)
                        save_json_fn(DIVISION_FILE, data, "Удалён документ")
                        st.rerun()

    # --- Галерея ---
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

    if data.get("gallery"):
        with st.expander("🗑️ Удалить фото из галереи", expanded=False):
            for idx_g, path in enumerate(data["gallery"]):
                c_n, c_d = st.columns([4, 1])
                with c_n:
                    st.caption(os.path.basename(path))
                with c_d:
                    if st.button("🗑️", key=f"gal_del_{idx_g}"):
                        data["gallery"].pop(idx_g)
                        save_json_fn(DIVISION_FILE, data, "Удалено фото из галереи")
                        st.rerun()
