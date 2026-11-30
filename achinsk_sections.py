import streamlit as st
import streamlit.components.v1 as components
import os
import json
from datetime import datetime

try:
    from memory_wall import render_memory_wall
except ImportError:
    render_memory_wall = None

ACHINSK_MAP_FILE = "achinsk_map.json"
REGIMENT_FILE = "immortal_regiment.json"
REGIMENT_DIR = "regiment_files"

os.makedirs(REGIMENT_DIR, exist_ok=True)

def render_immortal_regiment(is_admin, load_json_fn, save_json_fn, save_media_fn, fix_path_fn):
    st.subheader("🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»")
    st.write(
        "Страница памяти родственников учеников, педагогов и жителей города Ачинска — участников Великой Отечественной войны и тружеников тыла. "
        "Каждый ученик и житель может добавить историю своего прадеда в школьный Бессмертный полк."
    )

    entries = load_json_fn(REGIMENT_FILE, [])
    approved = [(i, e) for i, e in enumerate(entries) if e.get("approved", False)]
    pending = [(i, e) for i, e in enumerate(entries) if not e.get("approved", False)]

    if render_memory_wall is not None:
        with st.expander("⭐ Стена Памяти: живая фотомозаика Героев и участников Бессмертного полка", expanded=True):
            exhibits_data = load_json_fn("exhibits.json", [])
            render_memory_wall(exhibits_data, load_json_fn, fix_path_fn)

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
