import streamlit as st

def render_simulator():
    st.subheader("🔎 Интерактивный симулятор «Один день на Вахте Памяти»")
    st.write(
        "Пройдите реальный путь бойца поискового отряда имени Героя Советского Союза Ф.А. Колтыги: "
        "от работы с фронтовыми картами в архиве до подъёма останков и расшифровки солдатского медальона."
    )

    if "sim_step" not in st.session_state:
        st.session_state["sim_step"] = 1
    if "sim_points" not in st.session_state:
        st.session_state["sim_points"] = 0
    if "sim_checked_spots" not in st.session_state:
        st.session_state["sim_checked_spots"] = []
    if "sim_medallion_step" not in st.session_state:
        st.session_state["sim_medallion_step"] = 0
    if "sim_user_name" not in st.session_state:
        st.session_state["sim_user_name"] = ""

    step = st.session_state["sim_step"]
    total_steps = 5

    col_prog1, col_prog2 = st.columns([3, 1])
    with col_prog1:
        st.progress(min(step / total_steps, 1.0))
    with col_prog2:
        st.markdown(f"**Этап {min(step, total_steps)} из {total_steps}** | ⭐ Опыт: **{st.session_state['sim_points']}**")

    # --- ЭТАП 1: Архивная разведка ---
    if step == 1:
        with st.container(border=True):
            st.markdown("### 📜 Этап 1. Архивная разведка перед экспедицией")
            st.write(
                "Поисковая работа никогда не начинается с лопаты — сначала отряд изучает журналы боевых действий, "
                "немецкую аэрофотосъёмку и донесения о безвозвратных потерях в архиве ЦАМО."
            )
            st.info(
                "📂 **Выписка из журнала боевых действий 380-й стрелковой дивизии (декабрь 1942 г.):**\n\n"
                "«1262-й стрелковый полк в 06:30 перешёл в атаку с исходного рубежа у западной опушки рощи, "
                "в 1,5 км северо-восточнее **д. Цемена**, преодолевая заболоченную лощину под сильным миномётным огнём противника...»"
            )
            st.markdown("**Куда направим поисковую группу для разведки местности?**")

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("🌲 В центр глубокого тылового болота (5 км от передовой)", use_container_width=True):
                    st.warning("Там находились только тыловые склады — линии фронта и активных боёв там не было. Попробуйте свериться с донесением!")
            with c2:
                if st.button("🧭 К опушке рощи и лощине в 1,5 км северо-восточнее д. Цемена", use_container_width=True):
                    st.session_state["sim_points"] += 20
                    st.session_state["sim_step"] = 2
                    st.rerun()
            with c3:
                if st.button("🏘️ На центральную площадь современного посёлка", use_container_width=True):
                    st.warning("В населённом пункте земля многократно перекапывалась после войны. Искать нужно на старом рубеже атаки из донесения!")

    # --- ЭТАП 2: Поиск на местности (Щуп и металлоискатель) ---
    elif step == 2:
        with st.container(border=True):
            st.markdown("### 📡 Этап 2. Разведка на местности: металлоискатель и поисковый щуп")
            st.write(
                "Группа вышла на рубеж у д. Цемена. В лесу видны оплывшие воронки и стрелковые ячейки 1942 года. "
                "Обследуйте 4 подозрительных участка с помощью металлоискателя и стального щупа:"
            )

            spots = {
                "spot1": ("Точка № 1: Край старой воронки", "🔊 Сигнал: резкий высокий писк на поверхности. Щуп упёрся в мелкий рваный металл — это **осколок миномётной мины**. Идём дальше."),
                "spot2": ("Точка № 2: Бруствер стрелковой ячейки", "🔊 Сигнал: цветной отклик на глубине 15 см. Аккуратно вскрыли дёрн — найдены **стреляные латунные гильзы от винтовки Мосина (7,62×54R)**. Здесь вёл бой наш стрелок!"),
                "spot3": ("Точка № 3: Заросшая стрелковая ячейка в низине", "🔊 Сигнал: глубокий объёмный гул чёрного металла на глубине 45 см! Щуп прошёл мягко и упёрся в округлый стальной предмет — **силуэт каски СШ-40**!"),
                "spot4": ("Точка № 4: Поваленная сосна", "🔊 Сигнал: слабый железный отклик — **ржавая колючая проволока** от заграждений.")
            }

            col_s1, col_s2 = st.columns(2)
            for idx, (s_key, (s_title, s_desc)) in enumerate(spots.items()):
                target_col = col_s1 if idx % 2 == 0 else col_s2
                with target_col:
                    if st.button(f"🔍 Проверить: {s_title}", key=s_key, use_container_width=True):
                        if s_key not in st.session_state["sim_checked_spots"]:
                            st.session_state["sim_checked_spots"].append(s_key)
                            st.session_state["sim_points"] += 5
                    if s_key in st.session_state["sim_checked_spots"]:
                        if s_key == "spot3":
                            st.success(s_desc)
                        else:
                            st.info(s_desc)

            if "spot3" in st.session_state["sim_checked_spots"]:
                st.divider()
                st.markdown("✅ **Место найдено!** В стрелковой ячейке № 3 на глубине 45 см обнаружен шлем СШ-40 и личные вещи бойца.")
                if st.button("Перейти к подъёму и эксгумации ➡️", key="to_step_3"):
                    st.session_state["sim_points"] += 15
                    st.session_state["sim_step"] = 3
                    st.rerun()

    # --- ЭТАП 3: Эксгумация и фиксация ---
    elif step == 3:
        with st.container(border=True):
            st.markdown("### 🖌️ Этап 3. Правила эксгумации и поиск медальона")
            st.write(
                "Мы сняли верхний слой дёрна и дошли до уровня залегания останков и снаряжения бойца. "
                "Сейчас самый ответственный момент: в кармане гимнастёрки или брюк может находиться хрупкий **смертный медальон**."
            )
            st.markdown("**Какой инструмент и порядок действий выберет командир поисковой группы?**")

            e1, e2 = st.columns(2)
            with e1:
                if st.button("⛏️ Быстро выкопать всё большой штыковой лопатой", use_container_width=True):
                    st.error("❌ Ошибка! Штыковая лопата может расколоть бакелитовый пенал медальона, повредить останки и нарушить расположение вещей в раскопе.")
            with e2:
                if st.button("🖌️ Работать совком, ножом и кисточкой, фиксируя всё в протоколе", use_container_width=True):
                    st.session_state["sim_points"] += 25
                    st.session_state["sim_step"] = 4
                    st.rerun()

    # --- ЭТАП 4: Расшифровка солдатского медальона ---
    elif step == 4:
        with st.container(border=True):
            st.markdown("### 🔬 Этап 4. Экспертиза: чтение смертного медальона")
            st.success("🎉 В нагрудном кармане истлевшей гимнастёрки найден **чёрный восьмигранный бакелитовый пенал образца 1941 года**! Крышка закручена плотно — внутри сохранился бумажный вкладыш!")
            st.write(
                "В полевых условиях вкладыш нельзя сразу разворачивать на ветру и солнце — бумага рассыплется в пыль. "
                "В лаборатории бумагу увлажняют, расправляют под стеклом и изучают под увеличительным стеклом и ультрафиолетовой лампой."
            )

            # Визуальная карточка архивного вкладыша
            st.markdown("""
            <div style="background-color: #EFE5CE; border: 2px dashed #7A6648; border-radius: 8px; padding: 16px; font-family: 'Courier New', monospace; color: #2B2118; margin: 12px 0;">
                <div style="text-align: center; font-weight: bold; border-bottom: 1px solid #7A6648; padding-bottom: 6px; margin-bottom: 10px;">
                    ВКЛАДЫШ К МЕДАЛЬОНУ ОБРАЗЦА 1941 г.
                </div>
                <div>1. Фамилия: <b>К О Н Д Р А Т Ь Е В</b></div>
                <div>2. Имя и отчество: <b>И в а н &nbsp; С е м ё н о в и ч</b></div>
                <div>3. Год рождения: <b>1 9 1 8</b> &nbsp;|&nbsp; Звание: <b>к р а с н о а р м е е ц</b></div>
                <div>4. Уроженец: <b>К р а с н о я р с к и й &nbsp; к р а й, &nbsp; А ч и н с к и й &nbsp; р - н</b></div>
                <div>5. Каким РВК призван: <b>А ч и н с к и м &nbsp; Р В К</b></div>
                <div>6. Адрес семьи: <b>с. Б е л ы й &nbsp; Я р, &nbsp; К о н д р а т ь е в о й &nbsp; М а р и и</b></div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("**Контрольный вопрос эксперта: откуда был призван этот боец согласно прочитанному вкладышу?**")
            m1, m2, m3 = st.columns(3)
            with m1:
                if st.button("Новгородским РВК", use_container_width=True):
                    st.warning("Внимательно посмотрите на 5-ю строчку вкладыша!")
            with m2:
                if st.button("Ачинским РВК (Красноярский край)", use_container_width=True):
                    st.session_state["sim_points"] += 35
                    st.session_state["sim_step"] = 5
                    st.rerun()
            with m3:
                if st.button("Московским ГВК", use_container_width=True):
                    st.warning("Посмотрите на 4-ю и 5-ю строчки бланка.")

    # --- ЭТАП 5: Итог и сертификат поисковика ---
    elif step == 5:
        with st.container(border=True):
            st.markdown("### 🎖️ Этап 5. Имя возвращено! Протокол эксгумации заполнен")
            st.success(f"🏆 **Поздравляем! Вы успешно прошли все этапы поисковой работы и набрали {st.session_state['sim_points']} из 100 баллов опыта!**")
            st.write(
                "Благодаря вашей внимательности ещё один защитник Отечества перестал числиться «пропавшим без вести». "
                "В реальных экспедициях поисковый отряд имени Героя Советского Союза Ф.А. Колтыги таким же образом "
                "уже поднял **97 бойцов РККА** и обнаружил **17 солдатских медальонов**."
            )
            st.markdown("""
            **Что происходит дальше в настоящей экспедиции:**
            1. На каждого поднятого бойца составляется **Протокол эксгумации** с точными GPS-координатами и описью находок.
            2. Останки с воинскими почестями торжественно захораниваются на воинском мемориале в Новгородской области.
            3. Поисковики находят родных солдата в Ачинске и Красноярском крае и передают им копию вкладыша и личные вещи героя.
            """)

            st.divider()
            user_fio = st.text_input("Введите ваше имя и фамилию (или класс), чтобы получить памятное свидетельство юного поисковика:", value=st.session_state["sim_user_name"])
            if user_fio.strip():
                st.session_state["sim_user_name"] = user_fio.strip()
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #FFFDF9 0%, #F4EBD9 100%); border: 3px double #8B1E24; border-radius: 12px; padding: 22px; text-align: center; margin-top: 12px;">
                    <div style="color: #8B1E24; font-family: 'Georgia', serif; font-size: 1.35rem; font-weight: bold;">
                        🎖️ СВИДЕТЕЛЬСТВО ЮНОГО ПОИСКОВИКА
                    </div>
                    <div style="color: #5C4D3C; font-size: 0.9rem; margin-top: 4px;">
                        Виртуальный музей поискового отряда им. Героя Советского Союза Ф.А. Колтыги (МБОУ «СШ № 11», г. Ачинск)
                    </div>
                    <hr style="border-color: #C59B27; margin: 14px 0;">
                    <div style="font-size: 1.05rem; color: #2B2118;">
                        Настоящим подтверждается, что <b>{st.session_state['sim_user_name']}</b> успешно прошёл(а) полевой тренажёр<br>
                        <i>«Один день на Вахте Памяти: от архивной разведки до расшифровки солдатского медальона»</i>
                    </div>
                    <div style="margin-top: 12px; font-weight: bold; color: #4A151B;">
                        Результат: {st.session_state['sim_points']} баллов • «Война не окончена, пока не похоронен последний солдат»
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.write("")
            if st.button("🔄 Пройти симулятор заново", key="restart_sim"):
                st.session_state["sim_step"] = 1
                st.session_state["sim_points"] = 0
                st.session_state["sim_checked_spots"] = []
                st.rerun()
