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
    # А4 при 150 DPI: 1240 x 1754 px, сетка 2 колонки x 4 ряда = 8 этикеток на лист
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

            # Пунктирная рамка для вырезания
            draw.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], outline="#BBBBBB", width=1)
            # Карточка
            draw.rectangle([x0, y0, x1, y1], fill="#FFFDF9", outline="#8B1E24", width=4)
            # Внутренняя тонкая рамка
            draw.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], outline="#C59B27", width=1)

            pad = 16
            inner_x0 = x0 + pad
            inner_x1 = x1 - pad
            inner_w = inner_x1 - inner_x0

            # Заголовок
            header_text = "ВИРТУАЛЬНЫЙ МУЗЕЙ • г. АЧИНСК"
            hb = draw.textbbox((0, 0), header_text, font=f_header)
            hw = hb[2] - hb[0]
            draw.text(((x0 + x1 - hw) / 2, y0 + 14), header_text, font=f_header, fill="#8B1E24")

            # Разделитель
            draw.line([(inner_x0, y0 + 38), (inner_x1, y0 + 38)], fill="#C59B27", width=1)

            # Название
            title_lines = _wrap_text(draw, item.get("title", ""), f_title, inner_w, max_lines=2)
            ty = y0 + 48
            for line in title_lines:
                draw.text((inner_x0, ty), line, font=f_title, fill="#2C0B0E")
                ty += 28

            # Категория
            cat_text = item.get("category", "")
            draw.text((inner_x0, ty + 4), cat_text, font=f_cat, fill="#8B1E24")
            ty += 26

            # QR-код
            qr_size = 130
            qr_x = x1 - pad - qr_size
            qr_y = y1 - pad - qr_size - 22

            qr_url = f"{site_url}?item={orig_idx}"
            qr = qrcode.QRCode(version=1, box_size=10, border=1)
            qr.add_data(qr_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#2C0B0E", back_color="#FFFDF9").convert("RGB")
            qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)
            sheet.paste(qr_img, (qr_x, qr_y))

            # Рамка вокруг QR
            draw.rectangle([qr_x - 2, qr_y - 2, qr_x + qr_size + 2, qr_y + qr_size + 2], outline="#C59B27", width=1)

            # Подпись под QR
            hint = "Наведите камеру телефона"
            hb = draw.textbbox((0, 0), hint, font=f_hint)
            hw = hb[2] - hb[0]
            draw.text((qr_x + (qr_size - hw) / 2, qr_y + qr_size + 6), hint, font=f_hint, fill="#5C4D3C")

            # Описание (слева от QR)
            desc_w = inner_w - qr_size - 20
            desc_lines = _wrap_text(draw, item.get("description", ""), f_desc, desc_w, max_lines=5)
            dy = ty + 4
            for line in desc_lines:
                draw.text((inner_x0, dy), line, font=f_desc, fill="#2B241E")
                dy += 22

        pages.append(sheet)

    if not pages:
        return None

    pdf_buf = io.BytesIO()
    pages[0].save(pdf_buf, format="PDF", save_all=True, append_images=pages[1:], resolution=150)
    return pdf_buf.getvalue()


def render_labels_generator(exhibits, site_url):
    st.markdown("#### 🏷️ Генератор музейных этикеток с QR-кодами")
    st.caption(
        "Выберите экспонаты или Героев, для которых нужно напечатать этикетки. "
        "На листе А4 размещается 8 этикеток с QR-кодами для быстрого перехода на карточку в виртуальном музее."
    )

    if not exhibits:
        st.info("В архиве пока нет экспонатов для печати этикеток.")
        return

    options = []
    for idx, item in enumerate(exhibits):
        label = f"{idx + 1}. {item.get('title', 'Без названия')} — {item.get('category', '')}"
        options.append((idx, label))

    selected_labels = st.multiselect(
        "Выберите записи для печати:",
        options=[label for _, label in options],
        default=[label for _, label in options[: min(8, len(options))]],
        key="labels_multiselect",
    )

    selected_indices = [idx for idx, label in options if label in selected_labels]

    if not selected_indices:
        st.info("Выберите хотя бы одну запись для печати.")
        return

    if st.button("🖨️ Сгенерировать PDF с этикетками", key="gen_labels_pdf"):
        with st.spinner("Готовим PDF с этикетками и QR-кодами..."):
            selected_items = [(idx, exhibits[idx]) for idx in selected_indices]
            pdf_bytes = build_labels_pdf(selected_items, site_url)
            if pdf_bytes:
                st.success(f"Готово! Этикеток: {len(selected_items)}. Файл можно скачать ниже.")
                st.download_button(
                    label="⬇️ Скачать PDF с этикетками",
                    data=pdf_bytes,
                    file_name=f"museum_labels_{len(selected_items)}.pdf",
                    mime="application/pdf",
                    key="dl_labels_pdf",
                )
            else:
                st.error("Не удалось сформировать PDF. Проверьте выбранные записи.")
