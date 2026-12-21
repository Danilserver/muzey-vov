import os
import json
import importlib.util

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def load_quiz():
    if os.path.exists("quiz_data.py"):
        spec = importlib.util.spec_from_file_location("quiz_data", "quiz_data.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, "QUIZ_QUESTIONS", [])
    return []

def fix_web_path(path, fallback_dir=""):
    if not path:
        return ""
    p = path.replace("\\", "/")
    if os.path.exists(p):
        return p
    if fallback_dir:
        alt = f"{fallback_dir}/{os.path.basename(p)}"
        if os.path.exists(alt):
            return alt
    return p

exhibits = load_json("exhibits.json", [])
album = load_json("album.json", [])
regiment_raw = load_json("immortal_regiment.json", [])
regiment = [r for r in regiment_raw if r.get("approved", False)]
division = load_json("division_378.json", {})
stats = load_json("site_stats.json", {"candles": 142, "guestbook": []})
quiz_questions = load_quiz()

logo_path = ""
for candidate in ["museum_files/site_logo.png", "logo.png"]:
    if os.path.exists(candidate):
        logo_path = candidate
        break

for item in exhibits:
    item["image"] = fix_web_path(item.get("image"), "museum_files")
    item["extra_images"] = [fix_web_path(x, "museum_files") for x in item.get("extra_images", []) if x]
    item["audio"] = fix_web_path(item.get("audio"), "museum_files")
    item["video"] = fix_web_path(item.get("video"), "museum_files")

for p in album:
    p["image"] = fix_web_path(p.get("image"), "album_files")

for r in regiment:
    r["image"] = fix_web_path(r.get("image"), "regiment_files")

if division.get("main_image"):
    division["main_image"] = fix_web_path(division["main_image"], "division_files")
for h in division.get("heroes", []):
    h["image"] = fix_web_path(h.get("image"), "division_files")
for m in division.get("memorials", []):
    m["image"] = fix_web_path(m.get("image"), "division_files")
for d in division.get("documents", []):
    d["image"] = fix_web_path(d.get("image"), "division_files")
division["gallery"] = [fix_web_path(g, "division_files") for g in division.get("gallery", []) if g]

data_bundle = {
    "exhibits": exhibits,
    "album": album,
    "regiment": regiment,
    "division": division,
    "quiz": quiz_questions,
    "candles": stats.get("candles", 142),
    "guestbook": stats.get("guestbook", []),
    "logo": logo_path,
    "repo": "Danilserver/muzey-vov"
}

json_payload = json.dumps(data_bundle, ensure_ascii=False)

html_template = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Виртуальный музей поискового отряда им. Ф.А. Колтыги</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #FAF8F5;
    color: #26201B;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.6;
  }}
  .container {{ max-width: 1040px; margin: 0 auto; padding: 16px; }}
  .top-bar {{
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 10px; margin-bottom: 12px; font-size: 14px; color: #5C4D3C;
  }}
  .btn {{
    background: #7A1C21; color: #fff; border: 1px solid #7A1C21;
    border-radius: 8px; padding: 9px 16px; font-size: 14px; font-weight: 500;
    cursor: pointer; transition: 0.2s; text-decoration: none; display: inline-block;
  }}
  .btn:hover {{ background: #591216; border-color: #C59B27; }}
  .btn:disabled {{ opacity: 0.7; cursor: default; }}
  .btn-outline {{
    background: #FFFDF9; color: #7A1C21; border: 1px solid #C59B27;
  }}
  .btn-outline:hover {{ background: #F2ECE1; }}
  .banner {{
    background: linear-gradient(135deg, #4A151B 0%, #2C0B0E 100%);
    padding: 24px 28px; border-radius: 14px; border-bottom: 3px solid #C59B27;
    color: #FDFBF7; margin-bottom: 18px; display: flex; align-items: center; gap: 20px; flex-wrap: wrap;
    box-shadow: 0 4px 16px rgba(44, 11, 14, 0.14);
  }}
  .banner-logo {{
    width: 84px; height: 84px; border-radius: 50%; border: 2px solid #C59B27;
    object-fit: cover; flex-shrink: 0; display: flex; align-items: center;
    justify-content: center; font-size: 38px; background: rgba(255,255,255,0.08);
  }}
  .banner h1 {{ font-family: Georgia, serif; font-size: clamp(1.25rem, 2.2vw, 1.7rem); margin: 0 0 8px 0; }}
  .banner p {{ color: #E8D8B5; margin: 0; font-size: 0.95rem; }}
  .stats-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px; margin-bottom: 18px;
  }}
  .stat-card {{
    background: #fff; border: 1px solid #E6DEC8; border-top: 3px solid #8B1E24;
    border-radius: 10px; padding: 14px; text-align: center;
  }}
  .stat-num {{ font-family: Georgia, serif; font-size: 1.65rem; font-weight: bold; color: #8B1E24; }}
  .stat-label {{ font-size: 0.85rem; color: #5C4D3C; margin-top: 4px; }}
  .nav-pills {{
    background: #F2ECE1; border: 1px solid #DFD3BC; border-radius: 12px;
    padding: 8px; display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px;
  }}
  .nav-pill {{
    background: #fff; color: #26201B; border: 1px solid #DFD3BC;
    border-radius: 8px; padding: 8px 14px; font-size: 14px; font-weight: 500; cursor: pointer;
  }}
  .nav-pill.active {{ background: #7A1C21; color: #fff; border-color: #7A1C21; }}
  .card {{
    background: #fff; border: 1px solid #E5DEC9; border-radius: 12px;
    padding: 18px 20px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(43,33,24,0.04);
  }}
  .card h2, .card h3 {{ font-family: Georgia, serif; color: #2C0B0E; margin-top: 0; }}
  .exhibit-row {{ display: grid; grid-template-columns: 240px 1fr; gap: 20px; align-items: start; }}
  .exhibit-img {{ width: 100%; border-radius: 8px; border: 1px solid #E5DEC9; object-fit: cover; }}
  .filters {{ display: grid; grid-template-columns: 1fr 1.5fr; gap: 12px; margin-bottom: 14px; }}
  input, select, textarea {{
    width: 100%; padding: 10px 12px; border: 1px solid #D5C8B0; border-radius: 8px;
    font-size: 14px; background: #fff; font-family: inherit; margin-bottom: 10px;
  }}
  .star-box {{
    background: radial-gradient(circle at center, #4A151B 0%, #1F070A 100%);
    padding: 20px; border-radius: 14px; color: #FDFBF7; margin-bottom: 18px;
  }}
  .star-stage {{
    position: relative; width: 100%; max-width: 620px; aspect-ratio: 1/1; margin: 0 auto;
  }}
  .star-cell {{
    position: absolute; transform: translate(-50%, -50%); border-radius: 50%;
    border: 2px solid #FFD54F; overflow: hidden; background: #2C0B0E; cursor: pointer;
    aspect-ratio: 1/1; transition: 0.2s;
  }}
  .star-cell:hover, .star-cell.selected {{
    transform: translate(-50%, -50%) scale(1.3); z-index: 20; border-color: #fff;
    box-shadow: 0 0 15px rgba(255,213,79,0.9);
  }}
  .star-cell img {{ width: 100%; height: 100%; object-fit: cover; }}
  .star-detail {{
    background: #FFFDF9; color: #2B2118; border-left: 6px solid #8B1E24;
    border-radius: 10px; padding: 16px; max-width: 720px; margin: 16px auto 0;
    display: flex; gap: 16px; align-items: flex-start;
  }}
  .reg-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; margin-top: 14px; }}
  .album-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }}
  .album-grid img {{ width: 100%; height: 220px; object-fit: cover; border-radius: 8px; }}
  .quiz-opts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px; }}
  #map {{ height: 420px; border-radius: 12px; border: 2px solid #C59B27; margin-bottom: 16px; }}
  .modal-bg {{
    position: fixed; inset: 0; background: rgba(0,0,0,0.65); display: none;
    align-items: center; justify-content: center; padding: 16px; z-index: 1000;
  }}
  .modal-card {{
    background: #FFFDF9; max-width: 820px; width: 100%; max-height: 90vh;
    overflow-y: auto; border-radius: 14px; padding: 24px; border: 2px solid #C59B27;
  }}
  details summary {{
    cursor: pointer; font-weight: bold; color: #7A1C21; padding: 6px 0;
  }}
  @media (max-width: 700px) {{
    .exhibit-row, .filters, .quiz-opts {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="container">
  <div class="top-bar">
    <div>🕯️ Акция «Свеча памяти» — зажжено свечей: <strong id="candle-count">142</strong></div>
    <button class="btn" id="candle-btn" onclick="lightCandle()">🕯️ Зажечь свечу памяти</button>
  </div>

  <div class="banner">
    <div id="logo-slot"></div>
    <div style="flex:1; min-width:240px;">
      <h1>Виртуальный музей поискового отряда имени Героя Советского Союза Ф.А. Колтыги</h1>
      <p>Цифровой архив памяти, находок полевых экспедиций и подвигов земляков • г. Ачинск, МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»</p>
    </div>
  </div>

  <div class="stats-grid">
    <div class="stat-card"><div class="stat-num">18</div><div class="stat-label">Героев Советского Союза г. Ачинск</div></div>
    <div class="stat-card"><div class="stat-num">97</div><div class="stat-label">Поднято и перезахоронено бойцов РККА</div></div>
    <div class="stat-card"><div class="stat-num">17</div><div class="stat-label">Найдено солдатских медальонов</div></div>
    <div class="stat-card"><div class="stat-num" id="exhibit-total">0</div><div class="stat-label">Экспонатов в цифровом архиве</div></div>
  </div>

  <div class="nav-pills" id="nav-bar">
    <button class="nav-pill active" onclick="switchTab('museum', this)">🖼️ Залы музея</button>
    <button class="nav-pill" onclick="switchTab('regiment', this)">🎖️ Бессмертный полк школы № 11</button>
    <button class="nav-pill" onclick="switchTab('division', this)">⭐ 378-я стрелковая дивизия</button>
    <button class="nav-pill" onclick="switchTab('quiz', this)">🎯 Квиз: Герои Ачинска</button>
    <button class="nav-pill" onclick="switchTab('album', this)">📸 Фотоальбом</button>
    <button class="nav-pill" onclick="switchTab('about', this)">📖 О нас и отзывы</button>
  </div>

  <div id="content-area"></div>
</div>

<div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()">
  <div class="modal-card" id="modal-body"></div>
</div>

<script>
const DB = {json_payload};

let candles = DB.candles + (localStorage.getItem('candle_lit') ? 1 : 0);
document.getElementById('candle-count').innerText = candles;
document.getElementById('exhibit-total').innerText = DB.exhibits.length;

if (localStorage.getItem('candle_lit')) {{
  const b = document.getElementById('candle-btn');
  b.innerText = '✅ Ваша свеча горит';
  b.disabled = true;
}}

const logoSlot = document.getElementById('logo-slot');
if (DB.logo) {{
  logoSlot.innerHTML = `<img src="${{DB.logo}}" class="banner-logo" alt="Эмблема">`;
}} else {{
  logoSlot.innerHTML = `<div class="banner-logo">🎖️</div>`;
}}

function lightCandle() {{
  if (!localStorage.getItem('candle_lit')) {{
    localStorage.setItem('candle_lit', '1');
    candles++;
    document.getElementById('candle-count').innerText = candles;
    const b = document.getElementById('candle-btn');
    b.innerText = '✅ Ваша свеча горит';
    b.disabled = true;
  }}
}}

function esc(s) {{
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

function switchTab(tab, btn) {{
  document.querySelectorAll('.nav-pill').forEach(p => p.classList.remove('active'));
  if (btn) btn.classList.add('active');
  if (tab === 'museum') renderMuseum();
  if (tab === 'regiment') renderRegiment();
  if (tab === 'division') renderDivision();
  if (tab === 'quiz') renderQuiz();
  if (tab === 'album') renderAlbum();
  if (tab === 'about') renderAbout();
}}

// --- 1. ЗАЛЫ МУЗЕЯ ---
function renderMuseum() {{
  const cats = ['Все залы', ...new Set(DB.exhibits.map(e => e.category).filter(Boolean))];
  const area = document.getElementById('content-area');
  area.innerHTML = `
    <div class="filters">
      <select id="cat-filter" onchange="filterExhibits()">
        ${{cats.map(c => `<option value="${{esc(c)}}">${{esc(c)}}</option>`).join('')}}
      </select>
      <input type="text" id="search-filter" placeholder="🔍 Поиск по фамилии, награде или событию..." oninput="filterExhibits()">
    </div>
    <div id="exhibits-list"></div>
  `;
  filterExhibits();
}}

function filterExhibits() {{
  const cat = document.getElementById('cat-filter').value;
  const q = document.getElementById('search-filter').value.trim().toLowerCase();
  const list = DB.exhibits.map((item, idx) => ({{item, idx}})).filter(({{item}}) => {{
    const okCat = (cat === 'Все залы' || item.category === cat);
    const okQ = !q || (item.title||'').toLowerCase().includes(q) || (item.description||'').toLowerCase().includes(q) || (item.full_story||'').toLowerCase().includes(q);
    return okCat && okQ;
  }}).reverse();

  const box = document.getElementById('exhibits-list');
  if (!list.length) {{
    box.innerHTML = `<div class="card">По вашему запросу записей не найдено.</div>`;
    return;
  }}
  box.innerHTML = list.map(({{item, idx}}) => `
    <div class="card">
      <div class="exhibit-row">
        <div>
          ${{item.image ? `<img src="${{esc(item.image)}}" class="exhibit-img" alt="${{esc(item.title)}}">` : `<div style="padding:30px;text-align:center;background:#F2ECE1;border-radius:8px;">🖼️ Фото готовится</div>`}}
        </div>
        <div>
          <h3>${{esc(item.title)}}</h3>
          <div style="font-size:13px;color:#8B1E24;margin-bottom:8px;">📍 Раздел: ${{esc(item.category)}}</div>
          <p>${{esc((item.description||'').slice(0, 260))}}${{(item.description||'').length > 260 ? '...' : ''}}</p>
          <button class="btn" onclick="openExhibit(${{idx}})">📖 Подробная информация</button>
        </div>
      </div>
    </div>
  `).join('');
}}

function openExhibit(idx) {{
  const item = DB.exhibits[idx];
  if (!item) return;
  const extras = (item.extra_images || []).map(src => `<img src="${{esc(src)}}" style="width:100%;border-radius:8px;border:1px solid #C59B27;">`).join('');
  document.getElementById('modal-body').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <span style="color:#8B1E24;font-weight:bold;">📍 ${{esc(item.category)}}</span>
      <button class="btn btn-outline" onclick="closeModal()">✖ Закрыть</button>
    </div>
    <h2 style="font-family:Georgia,serif;color:#2C0B0E;">${{esc(item.title)}}</h2>
    <div class="exhibit-row">
      <div>
        ${{item.image ? `<img src="${{esc(item.image)}}" class="exhibit-img">` : ''}}
        ${{item.audio ? `<p><b>🎧 Аудиозапись:</b></p><audio controls src="${{esc(item.audio)}}" style="width:100%"></audio>` : ''}}
        ${{item.video ? `<p><b>🎬 Видео:</b></p><video controls src="${{esc(item.video)}}" style="width:100%;border-radius:8px;"></video>` : ''}}
      </div>
      <div>
        <p style="white-space:pre-line;">${{esc(item.description)}}</p>
        ${{item.full_story ? `<hr><p style="white-space:pre-line;">${{esc(item.full_story)}}</p>` : ''}}
      </div>
    </div>
    ${{extras ? `<hr><h4>🖼️ Дополнительные фотографии</h4><div class="album-grid">${{extras}}</div>` : ''}}
  `;
  document.getElementById('modal-bg').style.display = 'flex';
}}

function closeModal() {{
  document.getElementById('modal-bg').style.display = 'none';
}}

// --- 2. БЕССМЕРТНЫЙ ПОЛК И ЗВЕЗДА ПОБЕДЫ + ФОРМА ПОДАЧИ ОТ ДЕТЕЙ ---
function submitRegimentForm(e) {{
  e.preventDefault();
  const fio = document.getElementById('reg-fio').value.trim();
  const years = document.getElementById('reg-years').value.trim();
  const rank = document.getElementById('reg-rank').value.trim();
  const story = document.getElementById('reg-story').value.trim();
  const author = document.getElementById('reg-author').value.trim();
  if (!fio || !story || !author) {{
    alert('Заполните ФИО героя, историю и укажите, кто добавил запись!');
    return;
  }}
  const title = encodeURIComponent('🎖️ Заявка в Бессмертный полк: ' + fio);
  const body = encodeURIComponent(
    `### Новая анкета в Бессмертный полк школы № 11\n\n` +
    `- **ФИО героя:** ${{fio}}\n` +
    `- **Годы жизни:** ${{years || 'не указаны'}}\n` +
    `- **Звание / род войск:** ${{rank || 'не указано'}}\n` +
    `- **Кто добавил:** ${{author}}\n\n` +
    `**Боевой путь и воспоминания:**\n${{story}}\n\n` +
    `*(Фотографию можно прикрепить прямо в это окно перетаскиванием файла)*`
  );
  window.open(`https://github.com/${{DB.repo}}/issues/new?title=${{title}}&body=${{body}}`, '_blank');
}}

function renderRegiment() {{
  const heroes = DB.exhibits.filter(e => e.category === 'Герои Советского Союза г. Ачинск').map(h => ({{
    name: h.title,
    role: '⭐ Герой Советского Союза г. Ачинск',
    desc: (h.description || '') + (h.full_story ? '\n\n' + h.full_story : ''),
    img: h.image,
    footer: '🏛️ Из основного фонда виртуального музея'
  }}));
  const reg = DB.regiment.map(r => ({{
    name: r.fio + (r.years ? ` (${{r.years}})` : ''),
    role: `🎖️ ${{r.rank || 'Участник ВОВ'}} • Бессмертный полк школы № 11`,
    desc: r.story || '',
    img: r.image,
    footer: r.author ? `✍️ Добавил(а): ${{r.author}}` : ''
  }}));
  const tiles = [...heroes, ...reg];

  function insideStar(x, y) {{
    const cx = 50, cy = 52, R = 48, r = R * 0.382;
    const pts = [];
    for (let i = 0; i < 10; i++) {{
      const a = -Math.PI / 2 + i * (Math.PI / 5);
      const rad = (i % 2 === 0) ? R : r;
      pts.push([cx + rad * Math.cos(a), cy + rad * Math.sin(a)]);
    }}
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {{
      const [xi, yi] = pts[i], [xj, yj] = pts[j];
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi)) inside = !inside;
    }}
    return inside;
  }}

  const pts = [];
  for (let row = 0; row < 12; row++) {{
    const y = 8 + row * 7.5;
    const off = (row % 2 === 1) ? 3.5 : 0;
    for (let col = 0; col < 12; col++) {{
      const x = 8 + col * 7.5 + off;
      if (x <= 92 && insideStar(x, y)) pts.push([x, y]);
    }}
  }}

  const cells = tiles.slice(0, pts.length).map((t, i) => {{
    const [x, y] = pts[i];
    return `<div class="star-cell" style="left:${{x}}%;top:${{y}}%;width:6.8%;" onclick="selectStarTile(${{i}})" id="sc-${{i}}">
      ${{t.img ? `<img src="${{esc(t.img)}}">` : `<div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:12px;">🎖️</div>`}}
    </div>`;
  }}).join('');

  window._starTiles = tiles;
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»</h3>
      <p>Единый строй Героев Советского Союза города Ачинска и родственников учеников, педагогов и жителей города.</p>

      <details class="card" style="background:#FFFDF9;">
        <summary>➕ Добавить своего героя в Бессмертный полк школы № 11 (на модерацию)</summary>
        <form onsubmit="submitRegimentForm(event)" style="margin-top:12px;">
          <input type="text" id="reg-fio" placeholder="ФИО фронтовика или труженика тыла *" required>
          <div class="filters" style="margin-bottom:0;">
            <input type="text" id="reg-years" placeholder="Годы жизни (например: 1921–1985)">
            <input type="text" id="reg-rank" placeholder="Воинское звание / род войск">
          </div>
          <textarea id="reg-story" rows="4" placeholder="Боевой путь, награды, семейные воспоминания *" required></textarea>
          <input type="text" id="reg-author" placeholder="Кто добавил (например: Иванов Арсений, 7 «А» класс) *" required>
          <button type="submit" class="btn">🎖️ Отправить анкету и прикрепить фото</button>
        </form>
      </details>

      <div class="star-box">
        <div class="star-stage">
          <svg viewBox="0 0 100 100" style="width:100%;height:100%;">
            <polygon points="50,2 61.8,36.5 98,36.5 68.7,57.8 79.9,92 50,70.8 20.1,92 31.3,57.8 2,36.5 38.2,36.5"
                     fill="rgba(197, 155, 39, 0.14)" stroke="#C59B27" stroke-width="0.9"/>
          </svg>
          ${{cells}}
        </div>
        <div class="star-detail">
          <img id="sd-img" style="width:110px;height:110px;border-radius:10px;object-fit:cover;display:none;border:2px solid #C59B27;">
          <div>
            <div id="sd-name" style="font-family:Georgia,serif;font-size:18px;font-weight:bold;color:#2C0B0E;">Нажмите на любой портрет в Звезде Победы</div>
            <div id="sd-role" style="font-size:13px;font-weight:600;color:#8B1E24;margin:4px 0 8px;">Бессмертный полк и Герои Советского Союза г. Ачинск</div>
            <div id="sd-desc" style="font-size:14px;white-space:pre-line;">Здесь откроется информация о боевом пути и подвиге выбранного героя.</div>
          </div>
        </div>
      </div>

      <div class="reg-grid">
        ${{tiles.map(t => `
          <div class="card" style="margin:0;">
            ${{t.img ? `<img src="${{esc(t.img)}}" style="width:100%;height:220px;object-fit:cover;border-radius:8px;margin-bottom:10px;">` : ''}}
            <h4>${{esc(t.name)}}</h4>
            <div style="font-size:13px;color:#8B1E24;font-weight:bold;margin-bottom:6px;">${{esc(t.role)}}</div>
            <p style="font-size:14px;">${{esc(t.desc)}}</p>
            <div style="font-size:12px;color:#5C4D3C;">${{esc(t.footer)}}</div>
          </div>
        `).join('')}}
      </div>
    </div>
  `;
}}

function selectStarTile(i) {{
  document.querySelectorAll('.star-cell').forEach(c => c.classList.remove('selected'));
  const el = document.getElementById('sc-' + i);
  if (el) el.classList.add('selected');
  const t = window._starTiles[i];
  document.getElementById('sd-name').innerText = t.name;
  document.getElementById('sd-role').innerText = t.role;
  document.getElementById('sd-desc').innerText = t.desc;
  const img = document.getElementById('sd-img');
  if (t.img) {{ img.src = t.img; img.style.display = 'block'; }} else {{ img.style.display = 'none'; }}
}}

// --- 3. 378-Я СТРЕЛКОВАЯ ДИВИЗИЯ ---
function renderDivision() {{
  const d = DB.division || {{}};
  const steps = d.battle_path || [];
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h2>⭐ ${{esc(d.title || '378-я стрелковая дивизия')}}</h2>
      <p style="color:#8B1E24;font-weight:bold;">${{esc(d.subtitle || '')}}</p>
      <p><b>📅 Сформирована:</b> ${{esc(d.formation_date)}} &nbsp;|&nbsp; <b>📍 Место:</b> ${{esc(d.formation_place)}}</p>
      <p>${{esc(d.short_history)}}</p>
      <h3>🗺️ Карта боевого пути дивизии</h3>
      <div id="map"></div>
      <h3>📖 Подробная история дивизии</h3>
      <p style="white-space:pre-line;">${{esc(d.full_history)}}</p>
      <h3>📜 Хроника боевого пути</h3>
      ${{steps.map(s => `
        <div class="card" style="background:#FFFDF9;">
          <b>${{esc(s.date)}} — ${{esc(s.title)}}</b> (${{esc(s.location)}})
          <p style="margin-bottom:0;">${{esc(s.text)}}</p>
        </div>
      `).join('')}}
      <h3>🎯 Состав дивизии</h3>
      ${{(d.order_of_battle || []).map(u => `
        <div class="card" style="background:#FFFDF9;">
          <b>${{esc(u.unit)}}</b>
          <p style="margin-bottom:0;">${{esc(u.description)}}</p>
        </div>
      `).join('')}}
      <h3>🎖️ Награды и почётные наименования</h3>
      <ul>${{(d.awards || []).map(a => `<li>${{esc(a)}}</li>`).join('')}}</ul>
    </div>
  `;

  if (steps.length && typeof L !== 'undefined') {{
    const map = L.map('map').setView([57.5, 45.0], 4);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
      attribution: ''
    }}).addTo(map);
    const latlngs = [];
    steps.forEach((s, idx) => {{
      if (s.lat && s.lon) {{
        latlngs.push([s.lat, s.lon]);
        L.marker([s.lat, s.lon]).addTo(map)
          .bindPopup(`<b>${{idx+1}}. ${{esc(s.title)}}</b><br>${{esc(s.date)}} • ${{esc(s.location)}}<br>${{esc(s.text)}}`);
      }}
    }});
    if (latlngs.length > 1) {{
      L.polyline(latlngs, {{color: '#8B1E24', weight: 3, dashArray: '8,6'}}).addTo(map);
      map.fitBounds(latlngs, {{padding: [30, 30]}});
    }}
  }}
}}

// --- 4. КВИЗ ---
let qIdx = 0, qScore = 0;
function renderQuiz() {{
  const qs = DB.quiz || [];
  const area = document.getElementById('content-area');
  if (!qs.length) {{ area.innerHTML = `<div class="card">Вопросы квиза загружаются...</div>`; return; }}
  if (qIdx >= qs.length) {{
    const pct = Math.round((qScore / qs.length) * 100);
    area.innerHTML = `
      <div class="card">
        <h3>🏆 Квиз завершён! Ваш результат: ${{qScore}} из ${{qs.length}} (${{pct}}%)</h3>
        <p>${{pct >= 80 ? '⭐ Звание: Знаток истории Ачинска и хранитель памяти!' : '🎖️ Достойный результат! Попробуйте пройти ещё раз, чтобы улучшить счёт.'}}</p>
        <button class="btn" onclick="qIdx=0;qScore=0;renderQuiz();">🔄 Пройти квиз заново</button>
      </div>
    `;
    return;
  }}
  const q = qs[qIdx];
  area.innerHTML = `
    <div class="card">
      <div style="color:#8B1E24;font-weight:bold;margin-bottom:8px;">Вопрос ${{qIdx + 1}} из ${{qs.length}} &nbsp;|&nbsp; ⭐ Звёзд: ${{qScore}}</div>
      <h3>${{esc(q.q)}}</h3>
      <div class="quiz-opts" id="q-opts">
        ${{q.options.map((opt, i) => `<button class="btn btn-outline" onclick="answerQuiz(${{i}})">${{esc(opt)}}</button>`).join('')}}
      </div>
      <div id="q-feedback" style="margin-top:14px;"></div>
    </div>
  `;
}}

function answerQuiz(optIdx) {{
  const q = DB.quiz[qIdx];
  const chosen = q.options[optIdx];
  const ok = (chosen === q.answer);
  if (ok) qScore++;
  document.querySelectorAll('#q-opts button').forEach(b => b.disabled = true);
  document.getElementById('q-feedback').innerHTML = `
    <div style="padding:12px;border-radius:8px;background:${{ok ? '#E8F5E9' : '#FFEBEE'}};margin-bottom:10px;">
      <b>${{ok ? '✅ Верно!' : '❌ Неверно. Правильный ответ: ' + esc(q.answer)}}</b>
      <p style="margin:6px 0 0;">📜 ${{esc(q.info)}}</p>
    </div>
    <button class="btn" onclick="qIdx++;renderQuiz();">${{qIdx + 1 < DB.quiz.length ? 'Следующий вопрос ➡️' : 'Посмотреть итоги 🏆'}}</button>
  `;
}}

// --- 5. ФОТОАЛЬБОМ ---
function renderAlbum() {{
  const albums = ['Все фотографии', ...new Set(DB.album.map(a => a.album).filter(Boolean))];
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>📸 Фотоальбом поискового отряда имени Ф.А. Колтыги</h3>
      <select id="alb-filter" onchange="filterAlbum()" style="max-width:420px;margin-bottom:14px;">
        ${{albums.map(a => `<option value="${{esc(a)}}">${{esc(a)}}</option>`).join('')}}
      </select>
      <div class="album-grid" id="alb-grid"></div>
    </div>
  `;
  filterAlbum();
}}

function filterAlbum() {{
  const sel = document.getElementById('alb-filter').value;
  const photos = DB.album.filter(p => sel === 'Все фотографии' || p.album === sel).reverse();
  document.getElementById('alb-grid').innerHTML = photos.map(p => `
    <div class="card" style="padding:12px;margin:0;">
      <img src="${{esc(p.image)}}" alt="${{esc(p.caption)}}" loading="lazy">
      <div style="font-weight:bold;margin-top:8px;">${{esc(p.caption)}}</div>
      <div style="font-size:12px;color:#5C4D3C;">📁 ${{esc(p.album)}} • ${{esc(p.date)}}</div>
    </div>
  `).join('');
}}

// --- 6. О НАС И КНИГА ОТЗЫВОВ ---
function submitGuestbook(e) {{
  e.preventDefault();
  const name = document.getElementById('gb-name').value.trim();
  const msg = document.getElementById('gb-msg').value.trim();
  if (!name || !msg) return;
  const title = encodeURIComponent('✍️ Запись в Книгу отзывов от: ' + name);
  const body = encodeURIComponent(`**Автор:** ${{name}}\n\n**Отзыв:**\n${{msg}}`);
  window.open(`https://github.com/${{DB.repo}}/issues/new?title=${{title}}&body=${{body}}`, '_blank');
}}

function renderAbout() {{
  const gb = DB.guestbook || [];
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>🔎 О поисковом отряде имени Героя Советского Союза Ф.А. Колтыги</h3>
      <p>Ачинский поисковый отряд имени Героя Советского Союза Фёдора Андреевича Колтыги создан в феврале 2023 года и действует на базе МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги» города Ачинска.</p>
      <p>В рамках Всероссийской акции «Вахта Памяти» бойцы отряда регулярно выезжают в полевые экспедиции на места кровопролитных боёв Великой Отечественной войны в Новгородскую область (Демянский муниципальный округ, район деревни Цемена). За время экспедиций поисковиками подняты и с воинскими почестями перезахоронены останки 97 солдат и офицеров Красной Армии, а также обнаружены 17 солдатских медальонов.</p>
      <p style="color:#8B1E24;font-style:italic;">«Война не окончена, пока не похоронен последний солдат»</p>
    </div>

    <div class="card">
      <h3>✍️ Книга отзывов и благодарностей</h3>
      <form onsubmit="submitGuestbook(event)">
        <input type="text" id="gb-name" placeholder="Ваше имя (например: Ученик 7 класса / Житель г. Ачинска)" required>
        <textarea id="gb-msg" rows="3" placeholder="Ваш отзыв или слова памяти" required></textarea>
        <button type="submit" class="btn">Оставить запись в книге отзывов</button>
      </form>
      <div style="margin-top:16px;">
        ${{gb.slice().reverse().map(g => `
          <div class="card" style="background:#FFFDF9;">
            <b>${{esc(g.name)}}</b> • <i>${{esc(g.date)}}</i>
            <p style="margin-bottom:0;">${{esc(g.message)}}</p>
          </div>
        `).join('')}}
      </div>
    </div>
  `;
}}

renderMuseum();
</script>
</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_template)

print("index.html успешно собран!")
