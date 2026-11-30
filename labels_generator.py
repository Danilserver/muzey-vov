import streamlit as st
import io
import os
import urllib.request
import qrcode
from PIL import Image, ImageDraw, ImageFont

FONT_URL = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf"
FONT_BOLD_URL = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Bold.ttf"
FONT_CACHE_DIR = ".font_cache"

def _get_cyrillic_fonts():
    os.makedirs(FONT_CACHE_DIR, exist_ok=True)
    reg_path = os.path.join(FONT_CACHE_DIR, "NotoSans-Regular.ttf")
    bold_path = os.path.join(FONT_CACHE_DIR, "NotoSans-Bold.ttf")

    for url, path in [(FONT_URL, reg_path), (FONT_BOLD_URL, bold_path)]:
        if not os.path.exists(path):
            try:
                urllib.request.urlretrieve(url, path)
            except Exception:
                pass

    # Проверка системных шрифтов Linux (DejaVuSans часто предустановлен в Streamlit Cloud)
    sys_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    sys_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    final_reg = reg_path if os.path.exists(reg_path) else (sys_reg if os.path.exists(sys_reg) else None)
    final_bold = bold_path if os.path.exists(bold_path) else (sys_bold if os.path.exists(sys_bold) else None)
    return final_reg, final_bold

def _wrap_text(draw, text, font, max_width, max_lines=3):
    words = text.replace("\n", " ").split()
    lines = []
    curr = ""
    for w in words:
        test = (curr + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            curr = test
        else:
            if curr:
                lines.append(curr)
            curr = w
            if len(lines) >= max_lines:
                break
    if curr and len(lines) < max_lines:
        lines.append(curr)
    if len(lines) == max_lines and words:
        lines[-1] = lines[-1][:max(0, len(lines[-1]) - 3)] + "..."
    return lines

def build_labels_pdf(selected_items, site_url):
    # Формат листа А4 при 150 DPI: 1240 x 1754 px (сетка 2 колонки x 4 ряда = 8 этикеток на лист)
    W, H = 1240, 1754
    margin_x, margin_y = 55, 60
    gap_x, gap_y = 30, 26
    cols, rows = 2, 4
    card_w = (W - 2 * margin_x - gap_x) // cols
    card_h = (H - 2 * margin_y - (rows - 1) * gap_y) // rows

    reg_path, bold_path = _get_cyrillic_fonts()
    if bold_path and reg_path:
        f_header = ImageFont.truetype(bold_path, 16)
        f_title = ImageFont.truetype(bold_path, 23)
        f_cat = ImageFont.truetype(reg_path, 16)
        f_desc = ImageFont.truetype(reg_path, 17)
        f_hint = ImageFont.truetype(bold_path, 15)
    else:
        f_header = f_title = f_cat = f_desc = f_hint = ImageFont.load_default()

    pages = []
    per_page = cols * rows

    for page_start in range(0, len(selected_items), per_page):
        page_items = selected_items[page_start:page_start + per_page]
        sheet = Image.new("RGB", (W, H), "#FFFFFF")
        draw = ImageDraw.Draw(sheet)

        for idx_on_page, (orig_idx, item) in enumerate(page_items):
            r = idx_on_page // cols
            c = idx_on_page % cols
            x0 = margin_x + c * (card_w + gap_x)
            y0 = margin_y + r * (card_h + gap_y)
            x1 = x0 + card_w
            y1 = y0 + card_h

            # Фон карточки и двойная музейная рамка + пунктир для вырезания
            draw.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], outline="#BBBBBB", width=1)
            draw.rectangle([x0, y0, x1, y1], fill="#FFFDF9", outline="#8B1E24", width=4)
            draw.rectangle([x0 + 7, y0 + 7, x1 - 7, y1 - 7], outline="#C59B27", width=2)

            # Бордовая шапка этикетки
            header_h = 38
            draw.rectangle([x0 + 7, y0 + 7, x1 - 7, y0 + 7 + header_h], fill="#4A151B")
            draw.text((x0 + 18, y0 + 15), "МУЗЕЙ ПОИСКОВОГО ОТРЯДА ИМ. Ф.А. КОЛТЫГИ", fill="#FDFBF7", font=f_header)

            # Генерация QR-кода справа
            item_url = f"{site_url.rstrip('/')}/?item={orig_idx}"
            qr = qrcode.QRCode(version=1, box_size=6, border=1)
            qr.add_data(item_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#2C0B0E", back_color="#FFFDF9").convert("RGB")
            qr_size = 168
            qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.NEAREST)

            qr_x = x1 - qr_size - 22
            qr_y = y0 + 62
            sheet.paste(qr_img, (qr_x, qr_y))
            draw.rectangle([qr_x - 3, qr_y - 3, qr_x + qr_size + 3, qr_y + qr_size + 3], outline="#C59B27", width=2)
            draw.text((qr_x + 6, qr_y + qr_size + 8), "Наведите камеру", fill="#8B1E24", font=f_hint)

            # Текстовая часть слева от QR-кода
            text_max_w = qr_x - (x0 + 22) - 14
            cur_y = y0 + 58

            title_lines = _wrap_text(draw, item.get("title", "Экспонат"), f_title, text_max_w, max_lines=3)
            for line in title_lines:
                draw.text((x0 + 22, cur_y), line, fill="#2C0B0E", font=f_title)
                cur_y += 28

            cur_y += 6
            cat_lines = _wrap_text(draw, f"Раздел: {item.get('category', '')}", f_cat, text_max_w, max_lines=2)
            for line in cat_lines:
                draw.text((x0 + 22, cur_y), line, fill="#8B1E24", font=f_cat)
                cur_y += 21

            cur_y += 10
            raw_desc = item.get("description", "").replace("Историческая справка:", "").replace("Звание и должность:", "").strip()
            desc_lines = _wrap_text(draw, raw_desc, f_desc, text_max_w, max_lines=5)
            for line in desc_lines:
                draw.text((x0 + 22, cur_y), line, fill="#3B3127", font=f_desc)
                cur_y += 22

            # Нижняя подпись школы
            draw.text((x0 + 22, y1 - 30), f"МБОУ «СШ № 11» г. Ачинск • Инв. № {orig_idx + 1:03d}", fill="#7A6A58", font=f_cat)

        pages.append(sheet)

    pdf_buf = io.BytesIO()
    if pages:
        pages[0].save(pdf_buf, format="PDF", resolution=150.0, save_all=True, append_images=pages[1:])
    return pdf_buf.getvalue()

def render_labels_generator(exhibits, site_url):
    st.markdown("### 🖨️ Генератор музейных этикеток с QR-кодами для витрин (PDF)")
    st.write(
        "Выберите экспонаты или Героев Советского Союза — система автоматически сформирует лист формата **А4** "
        "с вырезными табличками в рамке, инвентарным номером и индивидуальным QR-кодом (по 8 этикеток на лист)."
    )

    if not exhibits:
        st.info("В архиве пока нет записей для печати этикеток.")
        return

    col_sel1, col_sel2 = st.columns([1.2, 2])
    with col_sel1:
        filter_cat = st.selectbox(
            "Фильтр по залу для быстрого выбора:",
            ["Все записи", "Только предметы и находки (без Героев)", "Только Герои Советского Союза г. Ачинск"],
            key="lbl_cat_filter"
        )

    candidates = []
    for idx, item in enumerate(exhibits):
        is_hero = (item.get("category") == "Герои Советского Союза г. Ачинск")
        if filter_cat == "Только предметы и находки (без Героев)" and is_hero:
            continue
        if filter_cat == "Только Герои Советского Союза г. Ачинск" and not is_hero:
            continue
        candidates.append((idx, item))

    options_map = {f"№ {idx + 1:03d} — {item['title']} ({item['category']})": (idx, item) for idx, item in candidates}
    all_keys = list(options_map.keys())

    select_all = st.checkbox("Выбрать все отфильтрованные записи сразу", value=True, key="lbl_sel_all")
    default_selection = all_keys if select_all else all_keys[:4]

    chosen_labels = st.multiselect(
        "Какие этикетки включить в PDF-лист для печати:",
        options=all_keys,
        default=default_selection,
        key="lbl_multiselect"
    )

    if chosen_labels:
        selected_pairs = [options_map[k] for k in chosen_labels]
        if st.button(f"📄 Сформировать PDF-файл ({len(selected_pairs)} шт.)", key="btn_make_pdf", use_container_width=True):
            with st.spinner("Генерируем макеты этикеток с QR-кодами на листе А4..."):
                pdf_bytes = build_labels_pdf(selected_pairs, site_url)
                st.session_state["ready_labels_pdf"] = pdf_bytes
                st.session_state["ready_labels_count"] = len(selected_pairs)

        if "ready_labels_pdf" in st.session_state and st.session_state["ready_labels_pdf"]:
            st.success(f"✅ Готово! Сформировано этикеток: **{st.session_state['ready_labels_count']}** (разложены по 8 штук на лист А4).")
            st.download_button(
                label="⬇️ Скачать готовый PDF для печати на принтере",
                data=st.session_state["ready_labels_pdf"],
                file_name="museum_qr_labels_A4.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="dl_labels_pdf_btn"
            )
    else:
        st.warning("Выберите хотя бы один экспонат из списка выше.")
