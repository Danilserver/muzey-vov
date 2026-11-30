import streamlit as st
import streamlit.components.v1 as components
import os
import base64
import json

POINTS = [
    {
        "id": "p1",
        "lat": 57.6845,
        "lon": 32.0540,
        "badge": "1. Опушка рощи",
        "title": "Рубеж атаки 1262-го стрелкового полка (декабрь 1942 г.)",
        "coords_str": "57°41'04\" с.ш. 32°03'14\" в.д.",
        "desc": (
            "Северо-западная опушка леса у урочища Цемена. В декабре 1942 года отсюда "
            "подразделения 380-й стрелковой дивизии переходили в наступление через открытую лощину. "
            "В оплывшей стрелковой ячейке на глубине 40 см поисковиками обнаружен стальной шлем СШ-40 со следами осколка."
        ),
        "images": ["museum_files/Каска.jpg"]
    },
    {
        "id": "p2",
        "lat": 57.6815,
        "lon": 32.0615,
        "badge": "2. Урочище д. Цемена",
        "title": "Линия обороны и блиндажи в низине",
        "coords_str": "57°40'53\" с.ш. 32°03'41\" в.д.",
        "desc": (
            "Центральный участок поисковых работ отряда имени Героя Советского Союза Ф.А. Колтыги. "
            "В годы войны здесь проходил передний край обороны. При расчистке засыпанного блиндажа "
            "найдены алюминиевый солдатский котелок и эмалированная кружка бойца РККА."
        ),
        "images": ["museum_files/Котелок.jpg", "museum_files/Кружка.jpg"]
    },
    {
        "id": "p3",
        "lat": 57.6788,
        "lon": 32.0680,
        "badge": "3. Ход сообщения",
        "title": "Траншея у лесной дороги",
        "coords_str": "57°40'44\" с.ш. 32°04'05\" в.д.",
        "desc": (
            "Заросшая окопная линия вдоль старой просеки. При проверке стенки траншеи металлоискателем "
            "обнаружены солдатские ложки — на одной из них сохранились выцарапанные инициалы и дата «1941 год»."
        ),
        "images": ["museum_files/Ложки.jpg"]
    },
    {
        "id": "p4",
        "lat": 57.6862,
        "lon": 32.0675,
        "badge": "4. Раскоп с медальоном",
        "title": "Место обнаружения смертного медальона РККА",
        "coords_str": "57°41'10\" с.ш. 32°04'03\" в.д.",
        "desc": (
            "Лесной массив к северо-востоку от Цемены. В ходе послойной расчистки кисточкой и совком "
            "вместе с останками бойца найден чёрный восьмигранный бакелитовый пенал смертного медальона обр. 1941 г. "
            "с сохранившимся бумажным вкладышем внутри."
        ),
        "images": ["museum_files/Медальон.jpg"]
    },
    {
        "id": "p5",
        "lat": 57.6745,
        "lon": 32.0560,
        "badge": "5. Воинский мемориал",
        "title": "Место торжественного захоронения поднятых бойцов",
        "coords_str": "57°40'28\" с.ш. 32°03'22\" в.д.",
        "desc": (
            "По завершении каждой «Вахты Памяти» останки поднятых красноармейцев со всеми воинскими "
            "и духовными почестями предаются земле на братском воинском мемориале Демянского округа."
        ),
        "images": []
    }
]

def img_to_b64_uri(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"

def render_simulator():
    st.subheader("🗺️ Интерактивная карта поисковых работ: район д. Цемена")
    st.write(
        "Настоящая спутниковая и топографическая карта Демянского муниципального округа Новгородской области. "
        "**Нажимайте на красные маркеры прямо на карте**, чтобы открыть координаты раскопа, описание боёв и фотографии находок отряда."
    )

    # Готовим данные точек со встроенными миниатюрами для всплывающих окон прямо на карте
    map_points_payload = []
    for p in POINTS:
        thumbs = []
        for img_p in p["images"]:
            uri = img_to_b64_uri(img_p)
            if uri:
                thumbs.append(uri)
        map_points_payload.append({
            "lat": p["lat"],
            "lon": p["lon"],
            "badge": p["badge"],
            "title": p["title"],
            "coords": p["coords_str"],
            "desc": p["desc"],
            "thumbs": thumbs
        })

    points_json = json.dumps(map_points_payload, ensure_ascii=False)

    leaflet_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
        <style>
            body {{ margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
            #map {{ width: 100%; height: 520px; border-radius: 12px; border: 2px solid #C59B27; }}
            .custom-pin {{
                background: #8B1E24;
                color: #FFFFFF;
                border: 2px solid #FFD54F;
                border-radius: 16px;
                padding: 4px 10px;
                font-size: 12px;
                font-weight: bold;
                white-space: nowrap;
                box-shadow: 0 3px 8px rgba(0,0,0,0.45);
                cursor: pointer;
            }}
            .custom-pin:hover {{ background: #B71C1C; transform: scale(1.06); }}
            .popup-card {{ max-width: 290px; }}
            .popup-badge {{ color: #8B1E24; font-weight: bold; font-size: 11px; text-transform: uppercase; }}
            .popup-title {{ font-family: Georgia, serif; font-size: 15px; font-weight: bold; color: #2C0B0E; margin: 3px 0; }}
            .popup-coords {{ font-size: 11px; color: #6E5D41; margin-bottom: 6px; }}
            .popup-desc {{ font-size: 12.5px; line-height: 1.45; color: #2B2118; margin-bottom: 8px; }}
            .popup-imgs {{ display: flex; gap: 6px; overflow-x: auto; }}
            .popup-imgs img {{ width: 100%; max-height: 145px; object-fit: cover; border-radius: 6px; border: 1px solid #D8CBB3; }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        <script>
            var map = L.map('map').setView([57.6815, 32.0610], 14);

            var osmLayer = L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                maxZoom: 18,
                attribution: '© OpenStreetMap'
            }});

            var satLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
                maxZoom: 18,
                attribution: '© Esri Satellite'
            }});

            var topoLayer = L.tileLayer('https://{{s}}.tile.opentopomap.org/{{z}}/{{x}}/{{y}}.png', {{
                maxZoom: 17,
                attribution: '© OpenTopoMap'
            }});

            satLayer.addTo(map);

            L.control.layers({{
                "🛰️ Спутник (лес и местность)": satLayer,
                "🗺️ Схема дорог и урочищ": osmLayer,
                "⛰️ Топографическая карта высот": topoLayer
            }}, null, {{ collapsed: false }}).addTo(map);

            // Линия рубежа обороны 1942 года
            var frontLine = [
                [57.6875, 32.0510],
                [57.6845, 32.0540],
                [57.6815, 32.0615],
                [57.6788, 32.0680],
                [57.6760, 32.0730]
            ];
            L.polyline(frontLine, {{
                color: '#FFD54F',
                weight: 3,
                dashArray: '8, 8',
                opacity: 0.85
            }}).addTo(map).bindTooltip("Рубеж боёв 380-й стрелковой дивизии (1942–1943 гг.)");

            var points = {points_json};

            points.forEach(function(pt) {{
                var icon = L.divIcon({{
                    className: '',
                    html: '<div class="custom-pin">' + pt.badge + '</div>',
                    iconSize: [130, 28],
                    iconAnchor: [65, 14]
                }});

                var imgsHtml = '';
                if (pt.thumbs && pt.thumbs.length > 0) {{
                    imgsHtml = '<div class="popup-imgs">';
                    pt.thumbs.forEach(function(src) {{
                        imgsHtml += '<img src="' + src + '" />';
                    }});
                    imgsHtml += '</div>';
                }}

                var popupHtml =
                    '<div class="popup-card">' +
                        '<div class="popup-badge">' + pt.badge + '</div>' +
                        '<div class="popup-title">' + pt.title + '</div>' +
                        '<div class="popup-coords">📍 ' + pt.coords + '</div>' +
                        '<div class="popup-desc">' + pt.desc + '</div>' +
                        imgsHtml +
                    '</div>';

                L.marker([pt.lat, pt.lon], {{ icon: icon }})
                    .addTo(map)
                    .bindPopup(popupHtml, {{ maxWidth: 310 }});
            }});
        </script>
    </body>
    </html>
    """

    components.html(leaflet_html, height=535)

    st.caption("💡 В правом верхнем углу карты можно переключать слои: **Спутник**, **Схема местности** и **Топографическая карта**.")
    st.divider()

    st.markdown("### 📸 Подробный фотоотчёт по точкам экспедиции")
    for p in POINTS:
        with st.expander(f"📍 {p['badge']} — {p['title']} ({p['coords_str']})"):
            valid_imgs = [img for img in p["images"] if os.path.exists(img)]
            if valid_imgs:
                c1, c2 = st.columns([1.4, 1])
                with c1:
                    st.write(p["desc"])
                with c2:
                    for img_p in valid_imgs:
                        st.image(img_p, use_container_width=True)
            else:
                st.write(p["desc"])
