import streamlit as st
import os

LOCATIONS = [
    {
        "id": "loc_1",
        "code": "Точка 1 • Опушка рощи",
        "x": 18,
        "y": 28,
        "icon": "🪖",
        "title": "Оплывшая стрелковая ячейка на опушке",
        "signal": "Глубокий гул чёрного металла на глубине 40 см",
        "story": (
            "Щуп упёрся в округлый металлический предмет. Аккуратно сняв дёрн совком и кисточкой, "
            "поисковики извлекли **стальной шлем СШ-40** со следами осколочного пробития. "
            "Рядом обнаружены фрагменты поясного ремня и пуговицы от шинели РККА."
        ),
        "images": ["museum_files/Каска.jpg"],
        "clue_name": "Шлем СШ-40 со следами осколка",
        "is_clue": True
    },
    {
        "id": "loc_2",
        "code": "Точка 2 • Лощина у ручья",
        "x": 45,
        "y": 65,
        "icon": "🍲",
        "title": "Засыпанный блиндаж в низине",
        "signal": "Чёткий цветной отклик (алюминий и сталь)",
        "story": (
            "На дне полуразрушенного блиндажа найдены элементы солдатского быта: "
            "**алюминиевый котелок** с пробоинами от осколков и **стальная эмалированная кружка**. "
            "По характерной форме котелка (обр. 1936 г.) установлено, что здесь держали оборону бойцы 380-й стрелковой дивизии."
        ),
        "images": ["museum_files/Котелок.jpg", "museum_files/Кружка.jpg"],
        "clue_name": "Котелок и эмалированная кружка РККА",
        "is_clue": True
    },
    {
        "id": "loc_3",
        "code": "Точка 3 • Ход сообщения",
        "x": 72,
        "y": 32,
        "icon": "🥄",
        "title": "Старая траншея на рубеже атаки",
        "signal": "Тонкий цветной сигнал у стенки окопа (глубина 20 см)",
        "story": (
            "При расчистке стенки траншеи обнаружены **солдатские ложки** — самый личный предмет бойца, "
            "который носили в голенище сапога или вещмешке. На алюминиевой ручке при увеличении "
            "просматриваются выцарапанные владельцем инициалы и дата **«1941 год»**!"
        ),
        "images": ["museum_files/Ложки.jpg"],
        "clue_name": "Подписная солдатская ложка (1941 г.)",
        "is_clue": True
    },
    {
        "id": "loc_4",
        "code": "Точка 4 • Болотистый край",
        "x": 28,
        "y": 78,
        "icon": "💣",
        "title": "Воронка у кромки болота",
        "signal": "Резкий перегруз катушки металлоискателя",
        "story": (
            "⚠️ **Опасная находка!** В торфяном грунте обнаружен неразорвавшийся миномётный боеприпас времён войны. "
            "По правилам техники безопасности раскоп остановлен, место огорожено сигнальной лентой, "
            "координаты переданы группе разминирования МЧС."
        ),
        "images": [],
        "clue_name": "Отметка ВОП для сапёров",
        "is_clue": False
    },
    {
        "id": "loc_5",
        "code": "Точка 5 • Высота 142.0",
        "x": 82,
        "y": 72,
        "icon": "🧭",
        "title": "Наблюдательный пункт и стрелковый настрел",
        "signal": "Множественные мелкие цветные сигналы на поверхности",
        "story": (
            "На гребне высоты собраны десятки стреляных латунных гильз от винтовки Мосина и пистолета-пулемёта ППШ. "
            "Сверили сектор обстрела с архивной картой 1262-го стрелкового полка: направление атаки "
            "вело прямо к **центральному рубежу (Точка 6)**!"
        ),
        "images": [],
        "clue_name": "Схема сектора обстрела 1262-го СП",
        "is_clue": True
    },
    {
        "id": "loc_6",
        "code": "Точка 6 • Рубеж атаки (Главный раскоп)",
        "x": 54,
        "y": 42,
        "icon": "🎖️",
        "title": "Место прорыва обороны — обнаружен смертный медальон!",
        "signal": "Смешанный сигнал снаряжения и личных вещей на глубине 45 см",
        "story": (
            "🎉 **Главная находка экспедиции!** В ходе послойной расчистки кисточкой и совком в районе нагрудного кармана гимнастёрки "
            "обнаружен **чёрный восьмигранный бакелитовый пенал смертного медальона образца 1941 года**! "
            "Крышка была плотно закручена — внутри сохранился бумажный бланк-вкладыш с данными бойца."
        ),
        "images": ["museum_files/Медальон.jpg"],
        "clue_name": "Смертный медальон (капсула) и вкладыш",
        "is_clue": True
    }
]

def render_simulator():
    st.subheader("🗺️ Интерактивная карта разведки: д. Цемена (Вахта Памяти)")
    st.write(
        "Исследуйте тактическую схему района боевых действий 380-й стрелковой дивизии в Новгородской области. "
        "Нажимайте на точки на карте, обследуйте местность прибором, изучайте реальные фотографии находок из нашего архива и соберите все улики!"
    )

    if "map_selected_loc" not in st.session_state:
        st.session_state["map_selected_loc"] = None
    if "map_visited" not in st.session_state:
        st.session_state["map_visited"] = set()
    if "map_medallion_decoded" not in st.session_state:
        st.session_state["map_medallion_decoded"] = False

    visited = st.session_state["map_visited"]
    clues_found = [loc for loc in LOCATIONS if loc["id"] in visited and loc["is_clue"]]

    col_stat1, col_stat2, col_stat3 = st.columns([1.3, 1.3, 1])
    with col_stat1:
        st.metric("📍 Обследовано точек на карте", f"{len(visited)} из {len(LOCATIONS)}")
    with col_stat2:
        st.metric("🎒 Улик в полевом планшете", f"{len(clues_found)} из 5")
    with col_stat3:
        st.write("")
        if st.button("🔄 Сбросить карту разведки", key="reset_map_sim", use_container_width=True):
            st.session_state["map_selected_loc"] = None
            st.session_state["map_visited"] = set()
            st.session_state["map_medallion_decoded"] = False
            st.rerun()

    # --- Визуальная тактическая карта-схема с маркерами ---
    markers_html = ""
    for loc in LOCATIONS:
        is_vis = loc["id"] in visited
        is_sel = st.session_state["map_selected_loc"] == loc["id"]
        bg_color = "#2E7D32" if is_vis else "#8B1E24"
        border_color = "#FFD54F" if is_sel else "#FFFFFF"
        scale = "transform: translate(-50%, -50%) scale(1.15);" if is_sel else "transform: translate(-50%, -50%);"
        check_mark = "✓ " if is_vis else ""

        markers_html += f"""
        <div style="position: absolute; left: {loc['x']}%; top: {loc['y']}%; {scale}
                    background: {bg_color}; color: #FFFFFF; border: 2px solid {border_color};
                    border-radius: 20px; padding: 4px 10px; font-size: 12px; font-weight: bold;
                    box-shadow: 0 3px 8px rgba(0,0,0,0.45); white-space: nowrap; z-index: 2;">
            {check_mark}{loc['icon']} {loc['code'].split('•')[0].strip()}
        </div>
        """

    map_html = f"""
    <div style="position: relative; width: 100%; height: 320px; border-radius: 12px; border: 2px solid #8C7A5B;
                background:
                    radial-gradient(circle at 20% 30%, rgba(76, 115, 64, 0.38) 0%, transparent 40%),
                    radial-gradient(circle at 75% 35%, rgba(65, 102, 56, 0.35) 0%, transparent 45%),
                    radial-gradient(circle at 30% 80%, rgba(58, 95, 110, 0.35) 0%, transparent 38%),
                    linear-gradient(135deg, #D9CEB2 0%, #C7B893 50%, #B8A77E 100%);
                overflow: hidden; margin-bottom: 10px; font-family: sans-serif;">
        <svg width="100%" height="100%" style="position: absolute; top: 0; left: 0; opacity: 0.45;">
            <defs>
                <pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse">
                    <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#5C4D3C" stroke-width="0.7"/>
                </pattern>
            </defs>
            <rect width="100%" height="100%" fill="url(#grid)" />
            <path d="M 0 190 Q 250 160, 480 220 T 950 240" fill="none" stroke="#3B7A9E" stroke-width="6" opacity="0.65"/>
            <path d="M 120 70 Q 320 120, 560 95 T 880 130" fill="none" stroke="#8B1E24" stroke-width="2.5" stroke-dasharray="8,6"/>
            <ellipse cx="780" cy="225" rx="95" ry="45" fill="none" stroke="#6E5D41" stroke-width="1.2" stroke-dasharray="4,4"/>
            <ellipse cx="220" cy="95" rx="110" ry="50" fill="none" stroke="#6E5D41" stroke-width="1.2" stroke-dasharray="4,4"/>
        </svg>
        <div style="position: absolute; top: 10px; left: 14px; background: rgba(44,11,14,0.85); color: #FDFBF7;
                    padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: bold;">
            🗺️ КВАДРАТ ПОИСКА: ур. д. Цемена (Сектор 380-й СД)
        </div>
        <div style="position: absolute; bottom: 10px; right: 14px; background: rgba(255,253,249,0.88); color: #2B2118;
                    padding: 4px 10px; border-radius: 6px; font-size: 11px; border: 1px solid #8C7A5B;">
            🔴 Не проверено &nbsp;|&nbsp; 🟢 Обследовано &nbsp;|&nbsp; ┄ Линия обороны 1942 г.
        </div>
        {markers_html}
    </div>
    """
    st.markdown(map_html, unsafe_allow_html=True)

    # --- Кнопки выбора точек под картой (по 3 в ряд) ---
    st.markdown("**Выберите точку на карте, чтобы выйти на место с прибором и щупом:**")
    btn_row1 = st.columns(3)
    btn_row2 = st.columns(3)
    all_btn_cols = [btn_row1[0], btn_row1[1], btn_row1[2], btn_row2[0], btn_row2[1], btn_row2[2]]

    for i, loc in enumerate(LOCATIONS):
        with all_btn_cols[i]:
            is_locked = (loc["id"] == "loc_6" and len(clues_found) < 3 and "loc_6" not in visited)
            if is_locked:
                st.button(f"🔒 {loc['code']}", key=f"btn_{loc['id']}", disabled=True, use_container_width=True, help="Сначала найдите минимум 3 улики в других точках карты!")
            else:
                prefix = "✅ " if loc["id"] in visited else f"{loc['icon']} "
                if st.button(f"{prefix}{loc['code']}", key=f"btn_{loc['id']}", use_container_width=True):
