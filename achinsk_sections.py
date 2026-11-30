import streamlit as st
import streamlit.components.v1 as components
import os
import json
from datetime import datetime

ACHINSK_MAP_FILE = "achinsk_map.json"
REGIMENT_FILE = "immortal_regiment.json"
REGIMENT_DIR = "regiment_files"

os.makedirs(REGIMENT_DIR, exist_ok=True)

DEFAULT_ACHINSK_PLACES = [
    {
        "type": "Улица Героя",
        "name": "Проспект имени Героя Советского Союза И.А. Лапенкова",
        "hero": "Лапенков Иван Адамович",
        "lat": 56.2568,
        "lon": 90.4912,
        "desc": "Одна из центральных магистралей Ачинска (бывшая ул. Абаканская), переименована в 1980 году к 35-летию Победы в честь гвардии старшего лейтенанта И.А. Лапенкова, отличившегося при форсировании Западного Буга и Вислы."
    },
    {
        "type": "Улица Героя",
        "name": "Улица имени Героя Советского Союза В.И. Манкевича",
        "hero": "Манкевич Валентин Ипполитович",
        "lat": 56.2635,
        "lon": 90.5065,
        "desc": "Названа в честь уроженца Ачинска, командира артиллерийской батареи гвардии лейтенанта В.И. Манкевича, вызвавшего в августе 1944 года огонь артиллерии на себя на Сандомирском плацдарме."
    },
    {
        "type": "Улица Героя",
        "name": "Улица имени Героя Советского Союза Н.Ф. Лебеденко",
        "hero": "Лебеденко Никита Федотович",
        "lat": 56.2762,
        "lon": 90.4980,
        "desc": "Названа в честь гвардии генерал-лейтенанта Н.Ф. Лебеденко, командовавшего перед войной сформированной в Ачинске 91-й стрелковой дивизией и прославившегося в боях на Сандомирском плацдарме."
    },
    {
        "type": "Школа им. Героя",
        "name": "МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»",
        "hero": "Колтыга Фёдор Андреевич",
        "lat": 56.2694,
        "lon": 90.4993,
        "desc": "Школа носит имя земляка, гвардии старшего сержанта Фёдора Андреевича Колтыги, подбившего в Курской битве 5 танков и 4 самоходных орудия врага. На базе школы действует поисковый отряд имени Героя."
    },
    {
        "type": "Памятное место",
        "name": "Аллея Героев в Парке Победы г. Ачинска",
        "hero": "18 Героев Советского Союза и 2 полных кавалера ордена Славы",
        "lat": 56.2681,
        "lon": 90.5028,
        "desc": "Мемориальный комплекс, где установлены 20 памятных стел в честь уроженцев и жителей Ачинска и Ачинского района, удостоенных высших наград Родины в годы Великой Отечественной войны."
    },
    {
        "type": "Школа им. Героя",
        "name": "МБОУ «Белоярская СШ имени Героя Советского Союза С.В. Астраханцева»",
        "hero": "Астраханцев Сергей Васильевич",
        "lat": 56.2385,
        "lon": 90.3650,
        "desc": "Школа в селе Белый Яр Ачинского муниципального округа носит имя своего земляка — старшего лейтенанта Сергея Васильевича Астраханцева, погибшего смертью храбрых в боях на Воронежском фронте в августе 1943 года."
    },
    {
        "type": "Школа им. Героя",
        "name": "МБОУ «Тарутинская СШ имени Героя Советского Союза М.Л. Ивченко»",
        "hero": "Ивченко Михаил Лаврентьевич",
        "lat": 56.2240,
        "lon": 90.8120,
        "desc": "Школа Ачинского муниципального округа носит имя прославленного снайпера-земляка (уроженца д. Тимонино) Михаила Лаврентьевича Ивченко, закрывшего своим телом амбразуру вражеского дзота в Заполярье 7 октября 1944 года."
    }
]

def render_achinsk_map(is_admin, load_json_fn, save_json_fn, fix_path_fn):
    st.subheader("🗺️ Ачинск и Ачинский округ в годы Великой Отечественной войны")
    st.write(
        "Интерактивная карта памяти: **улицы города Ачинска**, названные именами земляков-героев, "
        "**школы Ачинского муниципального округа**, носящие имена Героев Советского Союза, и мемориальные места."
    )

    places = load_json_fn(ACHINSK_MAP_FILE, DEFAULT_ACHINSK_PLACES)

    type_filter = st.radio(
        "Показать на карте:",
        ["Все объекты", "Улица Героя", "Школа им. Героя", "Памятное место"],
        horizontal=True
    )

    filtered = [
        (i, p) for i, p in enumerate(places)
        if type_filter == "Все объекты" or p.get("type") == type_filter
    ]

    markers_js = []
    for _, p in filtered:
        ptype = p.get("type", "Памятное место")
        color = "#8B1E24" if ptype == "Улица Героя" else ("#1B5E20" if ptype == "Школа им. Героя" else "#B27A00")
        icon_sym = "🛣️" if ptype == "Улица Героя" else ("🏫" if ptype == "Школа им. Героя" else "🎖️")
        markers_js.append({
            "lat": p["lat"],
            "lon": p["lon"],
            "type": ptype,
            "name": p["name"],
            "hero": p.get("hero", ""),
            "desc": p.get("desc", ""),
            "color": color,
            "icon": icon_sym
        })

    markers_json = json.dumps(markers_js, ensure_ascii=False)

    map_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
        <style>
            body {{ margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
            #achinsk_map {{ width: 100%; height: 470px; border-radius: 12px; border: 2px solid #C59B27; }}
            .pin-badge {{
                color: #FFFFFF;
                border: 2px solid #FFD54F;
                border-radius: 14px;
                padding: 3px 9px;
                font-size: 12px;
                font-weight: bold;
                white-space: nowrap;
                box-shadow: 0 2px 6px rgba(0,0,0,0.4);
            }}
        </style>
    </head>
    <body>
        <div id="achinsk_map"></div>
        <script>
            var map = L.map('achinsk_map').setView([56.2650, 90.5100], 11);
            L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                maxZoom: 18,
                attribution: '© OpenStreetMap'
            }}).addTo(map);

            var items = {markers_json};
            items.forEach(function(pt) {{
                var icon = L.divIcon({{
                    className: '',
                    html: '<div class="pin-badge" style="background:' + pt.color + ';">' + pt.icon + ' ' + pt.type + '</div>',
                    iconSize: [120, 26],
                    iconAnchor: [60, 13]
                }});
                var popup = '<div style="max-width:270px;">' +
                    '<div style="font-size:11px;font-weight:bold;color:' + pt.color + ';">' + pt.icon + ' ' + pt.type + '</div>' +
                    '<div style="font-family:Georgia,serif;font-size:14px;font-weight:bold;margin:3px 0;color:#2C0B0E;">' + pt.name + '</div>' +
                    '<div style="font-size:12px;font-weight:600;color:#5C4D3C;margin-bottom:5px;">Герой: ' + pt.hero + '</div>' +
                    '<div style="font-size:12.5px;line-height:1.45;color:#2B2118;">' + pt.desc + '</div>' +
                    '</div>';
                L.marker([pt.lat, pt.lon], {{ icon: icon }}).addTo(map).bindPopup(popup);
            }});
        </script>
    </body>
    </html>
    """
    components.html(map_html, height=485)

    st.caption("🔴 Улицы Героев • 🟢 Школы Ачинского МО им. Героев Советского Союза • 🟡 Памятные места и мемориалы")
    st.write("")

    for orig_idx, p in filtered:
        ptype = p.get("type", "Памятное место")
        icon_sym = "🛣️" if ptype == "Улица Героя" else ("🏫" if ptype == "Школа им. Героя" else "🎖️")
        with st.container(border=True):
            c_info, c_del = st.columns([4, 1]) if is_admin else (st.container(), None)
            with c_info:
                st.markdown(f"#### {icon_sym} {p['name']}")
                st.caption(f"Категория: **{ptype}** • В честь Героя: **{p.get('hero', '')}**")
                st.write(p.get("desc", ""))
            if is_admin and c_del is not None:
                with c_del:
                    if st.button("🗑️ Удалить", key=f"del_ach_place_{orig_idx}", use_container_width=True):
                        places.pop(orig_idx)
                        save_json_fn(ACHINSK_MAP_FILE, places, "Удалён объект с карты Ачинска")
                        st.rerun()

    if is_admin:
        st.divider()
        with st.expander("➕ Добавить улицу Героя, школу или памятное место на карту Ачинского МО"):
            with st.form("add_achinsk_place_form", clear_on_submit=True):
                p_type = st.selectbox("Тип объекта", ["Улица Героя", "Школа им. Героя", "Памятное место"])
                p_name = st.text_input("Название улицы, школы или мемориала *")
                p_hero = st.text_input("ФИО Героя Советского Союза *")
                col_ll1, col_ll2 = st.columns(2)
                with col_ll1:
                    p_lat = st.number_input("Широта (например: 56.2694)", value=56.2694, format="%.4f")
                with col_ll2:
                    p_lon = st.number_input("Долгота (например: 90.4993)", value=90.4993, format="%.4f")
                p_desc = st.text_area("Историческая справка об объекте и подвиге Героя *")

                if st.form_submit_button("💾 Добавить на карту"):
                    if not p_name.strip() or not p_hero.strip() or not p_desc.strip():
                        st.error("Заполните название, ФИО Героя и описание!")
                    else:
                        places.append({
                            "type": p_type,
                            "name": p_name.strip(),
                            "hero": p_hero.strip(),
                            "lat": float(p_lat),
                            "lon": float(p_lon),
                            "desc": p_desc.strip()
                        })
                        save_json_fn(ACHINSK_MAP_FILE, places, f"Добавлен объект на карту: {p_name.strip()}")
                        st.success("Объект добавлен на карту!")
                        st.rerun()


def render_immortal_regiment(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    st.subheader("🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»")
    st.write(
        "Страница памяти родственников учеников, педагогов и жителей города Ачинска — участников Великой Отечественной войны и тружеников тыла. "
        "Каждый ученик и житель может добавить историю своего прадеда в школьный Бессмертный полк."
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

    with st.expander("➕ Добавить своего героя в Бессмертный полк школы № 11"):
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

            if st.form_submit_button("🎖️ Отправить в Бессмертный полк"):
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
                        st.success("Карточка сразу опубликована в Бессмертном полку!")
                    else:
                        st.success("Спасибо! Анкета отправлена на проверку администратору музея и скоро появится на странице.")
                    st.rerun()

    st.write("")
    search_reg = st.text_input("🔍 Поиск по фамилии героя или ученика:", placeholder="Введите фамилию...")

    filtered_reg = [
        (i, e) for i, e in reversed(approved)
        if not search_reg.strip()
        or search_reg.strip().lower() in e.get("fio", "").lower()
        or search_reg.strip().lower() in e.get("author", "").lower()
        or search_reg.strip().lower() in e.get("story", "").lower()
    ]

    if not filtered_reg:
        st.info("В Бессмертном полку школы № 11 пока нет опубликованных записей. Нажмите кнопку выше, чтобы добавить первого героя своей семьи!")
    else:
        st.caption(f"В строю Бессмертного полка школы: **{len(filtered_reg)}**")
        for row_i in range(0, len(filtered_reg), 2):
            cols = st.columns(2)
            for c_i in range(2):
                if row_i + c_i < len(filtered_reg):
                    orig_idx, item = filtered_reg[row_i + c_i]
                    with cols[c_i]:
                        with st.container(border=True):
                            img_p = fix_path_fn(item.get("image"), REGIMENT_DIR)
                            if img_p:
                                st.image(img_p, use_container_width=True)
                            st.markdown(f"### {item.get('fio', '')}")
                            if item.get("years"):
                                st.caption(f"Годы жизни: **{item['years']}** • {item.get('rank', '')}")
                            elif item.get("rank"):
                                st.caption(item["rank"])
                            st.write(item.get("story", ""))
                            st.caption(f"✍️ Добавил(а): {item.get('author', '')}")
                            if is_admin:
                                if st.button("🗑️ Удалить карточку", key=f"del_reg_{orig_idx}", use_container_width=True):
                                    entries.pop(orig_idx)
                                    save_json_fn(REGIMENT_FILE, entries, "Удалена карточка Бессмертного полка")
                                    st.rerun()
