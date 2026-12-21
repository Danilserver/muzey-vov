import os
import json
import importlib.util

YANDEX_FORM_URL = "https://forms.yandex.ru/u/6b28bc962c4f89b1c2d8b1e2"

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Ошибка чтения {path}: {e}")
    return default

def load_quiz():
    if os.path.exists("quiz_data.py"):
        try:
            spec = importlib.util.spec_from_file_location("quiz_data", "quiz_data.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return getattr(mod, "QUIZ_QUESTIONS", [])
        except Exception as e:
            print(f"Ошибка чтения quiz_data.py: {e}")
    return []

def fix_web_path(path, fallback_dir=""):
    if not path:
        return ""
    p = str(path).replace("\\", "/")
    if os.path.exists(p):
        return p
    if fallback_dir:
        alt = f"{fallback_dir}/{os.path.basename(p)}"
        if os.path.exists(alt):
            return alt
    return p

def safe_json_for_html(obj):
    raw = json.dumps(obj, ensure_ascii=False)
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")

exhibits = load_json("exhibits.json", [])
album = load_json("album.json", [])
regiment_raw = load_json("immortal_regiment.json", [])
regiment = [r for r in regiment_raw if r.get("approved", False)]
division = load_json("division_378.json", {})
stats = load_json("site_stats.json", {"candles": 142})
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

if isinstance(division, dict):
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
    "regiment_all": regiment_raw,
    "division": division,
    "quiz": quiz_questions,
    "candles": stats.get("candles", 142),
    "logo": logo_path,
    "repo": "Danilserver/muzey-vov",
    "form_url": YANDEX_FORM_URL
}

json_payload = safe_json_for_html(data_bundle)

html_template = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Виртуальный музей поискового отряда им. Ф.А. Колтыги</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: #FAF8F5;
    color: #26201B;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.6;
  }
  .container { max-width: 1040px; margin: 0 auto; padding: 16px; }
  .top-bar {
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 10px; margin-bottom: 12px; font-size: 14px; color: #5C4D3C;
  }
  .btn {
    background: #7A1C21; color: #fff; border: 1px solid #7A1C21;
    border-radius: 8px; padding: 8px 16px; font-size: 14px; font-weight: 500;
    cursor: pointer; transition: 0.2s; text-decoration: none; display: inline-block;
  }
  .btn:hover { background: #591216; border-color: #C59B27; }
  .btn:disabled { opacity: 0.7; cursor: default; }
  .btn-outline {
    background: #FFFDF9; color: #7A1C21; border: 1px solid #C59B27;
  }
  .btn-outline:hover { background: #F2ECE1; }
  .btn-danger {
    background: #B71C1C; color: #fff; border: 1px solid #B71C1C; padding: 6px 12px; font-size: 13px;
  }
  .banner {
    background: linear-gradient(135deg, #4A151B 0%, #2C0B0E 100%);
    padding: 24px 28px; border-radius: 14px; border-bottom: 3px solid #C59B27;
    color: #FDFBF7; margin-bottom: 18px; display: flex; align-items: center; gap: 20px; flex-wrap: wrap;
    box-shadow: 0 4px 16px rgba(44, 11, 14, 0.14);
  }
  .banner-logo {
    width: 84px; height: 84px; border-radius: 50%; border: 2px solid #C59B27;
    object-fit: cover; flex-shrink: 0; display: flex; align-items: center;
    justify-content: center; font-size: 38px; background: rgba(255,255,255,0.08);
  }
  .banner h1 { font-family: Georgia, serif; font-size: clamp(1.25rem, 2.2vw, 1.7rem); margin: 0 0 8px 0; }
  .banner p { color: #E8D8B5; margin: 0; font-size: 0.95rem; }
  .stats-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px; margin-bottom: 18px;
  }
  .stat-card {
    background: #fff; border: 1px solid #E6DEC8; border-top: 3px solid #8B1E24;
    border-radius: 10px; padding: 14px; text-align: center;
  }
  .stat-num { font-family: Georgia, serif; font-size: 1.65rem; font-weight: bold; color: #8B1E24; }
  .stat-label { font-size: 0.85rem; color: #5C4D3C; margin-top: 4px; }
  .nav-pills {
    background: #F2ECE1; border: 1px solid #DFD3BC; border-radius: 12px;
    padding: 8px; display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px;
  }
  .nav-pill {
    background: #fff; color: #26201B; border: 1px solid #DFD3BC;
    border-radius: 8px; padding: 8px 14px; font-size: 14px; font-weight: 500; cursor: pointer;
  }
  .nav-pill.active { background: #7A1C21; color: #fff; border-color: #7A1C21; }
  .card {
    background: #fff; border: 1px solid #E5DEC9; border-radius: 12px;
    padding: 18px 20px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(43,33,24,0.04);
  }
  .card h2, .card h3 { font-family: Georgia, serif; color: #2C0B0E; margin-top: 0; }
  .exhibit-row { display: grid; grid-template-columns: 240px 1fr; gap: 20px; align-items: start; }
  .exhibit-img { width: 100%; border-radius: 8px; border: 1px solid #E5DEC9; object-fit: cover; }
  .filters { display: grid; grid-template-columns: 1fr 1.5fr; gap: 12px; margin-bottom: 14px; }
  input, select, textarea {
    width: 100%; padding: 10px 12px; border: 1px solid #D5C8B0; border-radius: 8px;
    font-size: 14px; background: #fff; font-family: inherit;
  }
  .star-box {
    background: radial-gradient(circle at center, #4A151B 0%, #1F070A 100%);
    padding: 20px; border-radius: 14px; color: #FDFBF7; margin-bottom: 18px;
  }
  .star-stage {
    position: relative; width: 100%; max-width: 620px; aspect-ratio: 1/1; margin: 0 auto;
  }
  .star-cell {
    position: absolute; transform: translate(-50%, -50%); border-radius: 50%;
    border: 2px solid #FFD54F; overflow: hidden; background: #2C0B0E; cursor: pointer;
    aspect-ratio: 1/1; transition: 0.2s;
  }
  .star-cell:hover, .star-cell.selected {
    transform: translate(-50%, -50%) scale(1.3); z-index: 20; border-color: #fff;
    box-shadow: 0 0 15px rgba(255,213,79,0.9);
  }
  .star-cell img { width: 100%; height: 100%; object-fit: cover; }
  .star-detail {
    background: #FFFDF9; color: #2B2118; border-left: 6px solid #8B1E24;
    border-radius: 10px; padding: 16px; max-width: 720px; margin: 16px auto 0;
    display: flex; gap: 16px; align-items: flex-start;
  }
  .album-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }
  .album-grid img { width: 100%; height: 220px; object-fit: cover; border-radius: 8px; }
  .quiz-opts { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px; }
  .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
  .modal-bg {
    position: fixed; inset: 0; background: rgba(0,0,0,0.65); display: none;
    align-items: center; justify-content: center; padding: 16px; z-index: 1000;
  }
  .modal-card {
    background: #FFFDF9; max-width: 860px; width: 100%; max-height: 90vh;
    overflow-y: auto; border-radius: 14px; padding: 24px; border: 2px solid #C59B27;
  }
  .admin-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; border-bottom: 1px solid #E5DEC9; padding-bottom: 10px; }
  .admin-status { padding: 10px 14px; border-radius: 8px; margin-top: 10px; font-size: 14px; display: none; }
  .cta-box {
    background: #FFF8E7; border: 1px solid #E2C675; border-left: 5px solid #8B1E24;
    border-radius: 10px; padding: 16px 20px; display: flex; justify-content: space-between;
    align-items: center; flex-wrap: wrap; gap: 14px;
  }
  @media (max-width: 700px) {
    .exhibit-row, .filters, .quiz-opts, .form-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="container">
  <div class="top-bar">
    <div>🕯️ Акция «Свеча памяти» — зажжено свечей: <strong id="candle-count">142</strong></div>
    <div style="display:flex; gap:8px; flex-wrap:wrap;">
      <button class="btn" id="candle-btn" type="button" onclick="lightCandle()">🕯️ Зажечь свечу памяти</button>
      <button class="btn btn-outline" id="admin-open-btn" type="button" onclick="openAdminModal()">🔐 Вход для админа</button>
    </div>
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
    <button class="nav-pill active" type="button" onclick="switchTab('museum', this)">🖼️ Залы музея</button>
    <button class="nav-pill" type="button" onclick="switchTab('regiment', this)">🎖️ Бессмертный полк школы № 11</button>
    <button class="nav-pill" type="button" onclick="switchTab('division', this)">⭐ 378-я стрелковая дивизия</button>
    <button class="nav-pill" type="button" onclick="switchTab('quiz', this)">🎯 Квиз: Герои Ачинска</button>
    <button class="nav-pill" type="button" onclick="switchTab('album', this)">📸 Фотоальбом</button>
    <button class="nav-pill" type="button" onclick="switchTab('about', this)">📖 О поисковом отряде и отзывы</button>
  </div>

  <div id="content-area"></div>
</div>

<div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()">
  <div class="modal-card" id="modal-body"></div>
</div>

<script id="museum-data" type="application/json">__JSON_PAYLOAD__</script>
<script>
const DB = JSON.parse(document.getElementById('museum-data').textContent);

let candles = (DB.candles || 142) + (localStorage.getItem('candle_lit') ? 1 : 0);
document.getElementById('candle-count').innerText = candles;
document.getElementById('exhibit-total').innerText = (DB.exhibits || []).length;

if (localStorage.getItem('candle_lit')) {
  const b = document.getElementById('candle-btn');
  b.innerText = '✅ Ваша свеча горит';
  b.disabled = true;
}

if (localStorage.getItem('gh_admin_token')) {
  document.getElementById('admin-open-btn').innerText = '⚙️ Панель админа';
}

const logoSlot = document.getElementById('logo-slot');
if (DB.logo) {
  logoSlot.innerHTML = `<img src="${DB.logo}" class="banner-logo" alt="Эмблема">`;
} else {
  logoSlot.innerHTML = `<div class="banner-logo">🎖️</div>`;
}

function lightCandle() {
  if (!localStorage.getItem('candle_lit')) {
    localStorage.setItem('candle_lit', '1');
    candles++;
    document.getElementById('candle-count').innerText = candles;
    const b = document.getElementById('candle-btn');
    b.innerText = '✅ Ваша свеча горит';
    b.disabled = true;
  }
}

function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function switchTab(tab, btn) {
  document.querySelectorAll('.nav-pill').forEach(p => p.classList.remove('active'));
  if (btn) btn.classList.add('active');
  if (tab === 'museum') renderMuseum();
  if (tab === 'regiment') renderRegiment();
  if (tab === 'division') renderDivision();
  if (tab === 'quiz') renderQuiz();
  if (tab === 'album') renderAlbum();
  if (tab === 'about') renderAbout();
}

function renderMuseum() {
  const exhibits = DB.exhibits || [];
  const cats = ['Все залы', ...new Set(exhibits.map(e => e.category).filter(Boolean))];
  const area = document.getElementById('content-area');
  area.innerHTML = `
    <div class="filters">
      <select id="cat-filter" onchange="filterExhibits()">
        ${cats.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('')}
      </select>
      <input type="text" id="search-filter" placeholder="🔍 Поиск по фамилии, награде или событию..." oninput="filterExhibits()">
    </div>
    <div id="exhibits-list"></div>
  `;
  filterExhibits();
}

function filterExhibits() {
  const exhibits = DB.exhibits || [];
  const cat = document.getElementById('cat-filter').value;
  const q = document.getElementById('search-filter').value.trim().toLowerCase();
  const list = exhibits.map((item, idx) => ({item, idx})).filter(({item}) => {
    const okCat = (cat === 'Все залы' || item.category === cat);
    const okQ = !q || (item.title||'').toLowerCase().includes(q) || (item.description||'').toLowerCase().includes(q) || (item.full_story||'').toLowerCase().includes(q);
    return okCat && okQ;
  }).reverse();

  const box = document.getElementById('exhibits-list');
  if (!list.length) {
    box.innerHTML = `<div class="card">По вашему запросу записей не найдено.</div>`;
    return;
  }
  box.innerHTML = list.map(({item, idx}) => `
    <div class="card">
      <div class="exhibit-row">
        <div>
          ${item.image ? `<img src="${esc(item.image)}" class="exhibit-img" alt="${esc(item.title)}">` : `<div style="padding:30px;text-align:center;background:#F2ECE1;border-radius:8px;">🖼️ Фото готовится</div>`}
        </div>
        <div>
          <h3>${esc(item.title)}</h3>
          <div style="font-size:13px;color:#8B1E24;margin-bottom:8px;">📍 Раздел: ${esc(item.category)}</div>
          <p>${esc((item.description||'').slice(0, 260))}${(item.description||'').length > 260 ? '...' : ''}</p>
          <button class="btn" type="button" onclick="openExhibit(${idx})">📖 Подробная информация</button>
        </div>
      </div>
    </div>
  `).join('');
}

function openExhibit(idx) {
  const item = (DB.exhibits || [])[idx];
  if (!item) return;
  const extras = (item.extra_images || []).map(src => `<img src="${esc(src)}" style="width:100%;border-radius:8px;border:1px solid #C59B27;">`).join('');
  document.getElementById('modal-body').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <span style="color:#8B1E24;font-weight:bold;">📍 ${esc(item.category)}</span>
      <button class="btn btn-outline" type="button" onclick="closeModal()">✖ Закрыть</button>
    </div>
    <h2 style="font-family:Georgia,serif;color:#2C0B0E;">${esc(item.title)}</h2>
    <div class="exhibit-row">
      <div>
        ${item.image ? `<img src="${esc(item.image)}" class="exhibit-img">` : ''}
        ${item.audio ? `<p><b>🎧 Аудиозапись:</b></p><audio controls src="${esc(item.audio)}" style="width:100%"></audio>` : ''}
        ${item.video ? `<p><b>🎬 Видео:</b></p><video controls src="${esc(item.video)}" style="width:100%;border-radius:8px;"></video>` : ''}
      </div>
      <div>
        <p style="white-space:pre-line;">${esc(item.description)}</p>
        ${item.full_story ? `<hr><p style="white-space:pre-line;">${esc(item.full_story)}</p>` : ''}
      </div>
    </div>
    ${extras ? `<hr><h4>🖼️ Дополнительные фотографии</h4><div class="album-grid">${extras}</div>` : ''}
  `;
  document.getElementById('modal-bg').style.display = 'flex';
}

function closeModal() {
  document.getElementById('modal-bg').style.display = 'none';
}

function renderRegiment() {
  const heroes = (DB.exhibits || []).filter(e => e.category === 'Герои Советского Союза г. Ачинск').map(h => ({
    name: h.title,
    role: '⭐ Герой Советского Союза г. Ачинск',
    desc: (h.description || '') + (h.full_story ? '\n\n' + h.full_story : ''),
    img: h.image
  }));
  const reg = (DB.regiment || []).map(r => ({
    name: r.fio + (r.years ? ` (${r.years})` : ''),
    role: `🎖️ ${r.rank || 'Участник ВОВ'} • Бессмертный полк школы № 11`,
    desc: (r.story || '') + (r.author ? `\n\nДобавил(а): ${r.author}` : ''),
    img: r.image
  }));
  const tiles = [...heroes, ...reg];

  function insideStar(x, y) {
    const cx = 50, cy = 52, R = 48, r = R * 0.382;
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + i * (Math.PI / 5);
      const rad = (i % 2 === 0) ? R : r;
      pts.push([cx + rad * Math.cos(a), cy + rad * Math.sin(a)]);
    }
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const [xi, yi] = pts[i], [xj, yj] = pts[j];
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi)) inside = !inside;
    }
    return inside;
  }

  const pts = [];
  for (let row = 0; row < 12; row++) {
    const y = 8 + row * 7.5;
    const off = (row % 2 === 1) ? 3.5 : 0;
    for (let col = 0; col < 12; col++) {
      const x = 8 + col * 7.5 + off;
      if (x <= 92 && insideStar(x, y)) pts.push([x, y]);
    }
  }

  const cells = tiles.slice(0, pts.length).map((t, i) => {
    const [x, y] = pts[i];
    return `<div class="star-cell" style="left:${x}%;top:${y}%;width:6.8%;" onclick="selectStarTile(${i})" id="sc-${i}">
      ${t.img ? `<img src="${esc(t.img)}">` : `<div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:12px;">🎖️</div>`}
    </div>`;
  }).join('');

  window._starTiles = tiles;
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>🎖️ Бессмертный полк МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги»</h3>
      <p>Единый строй Героев Советского Союза города Ачинска и родственников учеников, педагогов и жителей города. Нажмите на любой портрет в Звезде Победы:</p>
      <div class="star-box">
        <div class="star-stage">
          <svg viewBox="0 0 100 100" style="width:100%;height:100%;">
            <polygon points="50,2 61.8,36.5 98,36.5 68.7,57.8 79.9,92 50,70.8 20.1,92 31.3,57.8 2,36.5 38.2,36.5"
                     fill="rgba(197, 155, 39, 0.14)" stroke="#C59B27" stroke-width="0.9"/>
          </svg>
          ${cells}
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

      <div class="cta-box">
        <div style="flex:1;min-width:240px;">
          <h4 style="margin:0 0 4px 0;font-family:Georgia,serif;color:#2C0B0E;">➕ Добавить своего героя в Бессмертный полк</h4>
          <p style="margin:0;font-size:14px;color:#5C4D3C;">Заполните анкету вашего родственника (участника ВОВ или труженика тыла) и прикрепите фотографию. После проверки руководителем музея герой появится в Звезде Победы.</p>
        </div>
        <a href="${esc(DB.form_url)}" target="_blank" rel="noopener" class="btn">📨 Заполнить анкету героя</a>
      </div>
    </div>
  `;
}

function selectStarTile(i) {
  document.querySelectorAll('.star-cell').forEach(c => c.classList.remove('selected'));
  const el = document.getElementById('sc-' + i);
  if (el) el.classList.add('selected');
  const t = window._starTiles[i];
  document.getElementById('sd-name').innerText = t.name;
  document.getElementById('sd-role').innerText = t.role;
  document.getElementById('sd-desc').innerText = t.desc;
  const img = document.getElementById('sd-img');
  if (t.img) { img.src = t.img; img.style.display = 'block'; } else { img.style.display = 'none'; }
}

function renderDivision() {
  const d = DB.division || {};
  const steps = d.battle_path || [];
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h2>⭐ ${esc(d.title || '378-я стрелковая дивизия')}</h2>
      <p style="color:#8B1E24;font-weight:bold;">${esc(d.subtitle || '')}</p>
      <p><b>📅 Сформирована:</b> ${esc(d.formation_date)} &nbsp;|&nbsp; <b>📍 Место:</b> ${esc(d.formation_place)}</p>
      <p>${esc(d.short_history)}</p>
      <h3>🗺️ Основные этапы боевого пути (от Ачинска до Прибалтики)</h3>
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(260px, 1fr));gap:10px;margin-bottom:16px;">
        ${steps.map((s, idx) => `
          <div class="card" style="background:#FFFDF9;margin:0;border-left:4px solid #8B1E24;">
            <div style="font-size:12px;color:#8B1E24;font-weight:bold;">Этап ${idx + 1} • ${esc(s.date)}</div>
            <div style="font-weight:bold;margin:4px 0;">${esc(s.title)}</div>
            <div style="font-size:13px;color:#5C4D3C;margin-bottom:6px;">📍 ${esc(s.location)}</div>
            <div style="font-size:13px;">${esc(s.text)}</div>
          </div>
        `).join('')}
      </div>
      <h3>📖 Подробная история дивизии</h3>
      <p style="white-space:pre-line;">${esc(d.full_history)}</p>
      <h3>🎖️ Награды и почётные наименования</h3>
      <ul>${(d.awards || []).map(a => `<li>${esc(a)}</li>`).join('')}</ul>
    </div>
  `;
}

let qIdx = 0, qScore = 0;
function renderQuiz() {
  const qs = DB.quiz || [];
  const area = document.getElementById('content-area');
  if (!qs.length) { area.innerHTML = `<div class="card">Вопросы квиза загружаются...</div>`; return; }
  if (qIdx >= qs.length) {
    const pct = Math.round((qScore / qs.length) * 100);
    area.innerHTML = `
      <div class="card">
        <h3>🏆 Квиз завершён! Ваш результат: ${qScore} из ${qs.length} (${pct}%)</h3>
        <p>${pct >= 80 ? '⭐ Звание: Знаток истории Ачинска и хранитель памяти!' : '🎖️ Достойный результат! Попробуйте пройти ещё раз, чтобы улучшить счёт.'}</p>
        <button class="btn" type="button" onclick="qIdx=0;qScore=0;renderQuiz();">🔄 Пройти квиз заново</button>
      </div>
    `;
    return;
  }
  const q = qs[qIdx];
  area.innerHTML = `
    <div class="card">
      <div style="color:#8B1E24;font-weight:bold;margin-bottom:8px;">Вопрос ${qIdx + 1} из ${qs.length} &nbsp;|&nbsp; ⭐ Звёзд: ${qScore}</div>
      <h3>${esc(q.q)}</h3>
      <div class="quiz-opts" id="q-opts">
        ${q.options.map((opt, i) => `<button class="btn btn-outline" type="button" onclick="answerQuiz(${i})">${esc(opt)}</button>`).join('')}
      </div>
      <div id="q-feedback" style="margin-top:14px;"></div>
    </div>
  `;
}

function answerQuiz(optIdx) {
  const q = DB.quiz[qIdx];
  const chosen = q.options[optIdx];
  const ok = (chosen === q.answer);
  if (ok) qScore++;
  document.querySelectorAll('#q-opts button').forEach(b => b.disabled = true);
  document.getElementById('q-feedback').innerHTML = `
    <div style="padding:12px;border-radius:8px;background:${ok ? '#E8F5E9' : '#FFEBEE'};margin-bottom:10px;">
      <b>${ok ? '✅ Верно!' : '❌ Неверно. Правильный ответ: ' + esc(q.answer)}</b>
      <p style="margin:6px 0 0;">📜 ${esc(q.info)}</p>
    </div>
    <button class="btn" type="button" onclick="qIdx++;renderQuiz();">${qIdx + 1 < DB.quiz.length ? 'Следующий вопрос ➡️' : 'Посмотреть итоги 🏆'}</button>
  `;
}

function renderAlbum() {
  const album = DB.album || [];
  const albums = ['Все фотографии', ...new Set(album.map(a => a.album).filter(Boolean))];
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>📸 Фотоальбом поискового отряда имени Ф.А. Колтыги</h3>
      <select id="alb-filter" onchange="filterAlbum()" style="max-width:420px;margin-bottom:14px;">
        ${albums.map(a => `<option value="${esc(a)}">${esc(a)}</option>`).join('')}
      </select>
      <div class="album-grid" id="alb-grid"></div>
    </div>
  `;
  filterAlbum();
}

function filterAlbum() {
  const album = DB.album || [];
  const sel = document.getElementById('alb-filter').value;
  const photos = album.filter(p => sel === 'Все фотографии' || p.album === sel).reverse();
  document.getElementById('alb-grid').innerHTML = photos.map(p => `
    <div class="card" style="padding:12px;margin:0;">
      <img src="${esc(p.image)}" alt="${esc(p.caption)}" loading="lazy">
      <div style="font-weight:bold;margin-top:8px;">${esc(p.caption)}</div>
      <div style="font-size:12px;color:#5C4D3C;">📁 ${esc(p.album)} • ${esc(p.date)}</div>
    </div>
  `).join('');
}

function renderAbout() {
  document.getElementById('content-area').innerHTML = `
    <div class="card">
      <h3>🔎 О поисковом отряде имени Героя Советского Союза Ф.А. Колтыги</h3>
      <p>Ачинский поисковый отряд имени Героя Советского Союза Фёдора Андреевича Колтыги создан в феврале 2023 года и действует на базе МБОУ «СШ № 11 имени Героя Советского Союза Ф.А. Колтыги» города Ачинска.</p>
      <p>В рамках Всероссийской акции «Вахта Памяти» бойцы отряда регулярно выезжают в полевые экспедиции на места кровопролитных боёв Великой Отечественной войны в Новгородскую область (Демянский муниципальный округ, район деревни Цемена). За время экспедиций поисковиками подняты и с воинскими почестями перезахоронены останки 97 солдат и офицеров Красной Армии, а также обнаружены 17 солдатских медальонов.</p>
      <p style="color:#8B1E24;font-style:italic;">«Война не окончена, пока не похоронен последний солдат»</p>

      <div class="cta-box" style="margin-top:16px;">
        <div style="flex:1;min-width:240px;">
          <h4 style="margin:0 0 4px 0;font-family:Georgia,serif;color:#2C0B0E;">✍️ Обратная связь и предложения</h4>
          <p style="margin:0;font-size:14px;color:#5C4D3C;">Вы можете отправить отзыв о работе виртуального музея или предложить материалы для экспозиции.</p>
        </div>
        <a href="${esc(DB.form_url)}" target="_blank" rel="noopener" class="btn btn-outline">📨 Написать в музей</a>
      </div>
    </div>
  `;
}

// --- ВСТРОЕННАЯ ПАНЕЛЬ АДМИНИСТРАТОРА (GITHUB API) ---
function getAdminToken() {
  return localStorage.getItem('gh_admin_token') || '';
}

function showAdminStatus(msg, isError) {
  const el = document.getElementById('admin-status');
  if (!el) return;
  el.style.display = 'block';
  el.style.background = isError ? '#FFEBEE' : '#E8F5E9';
  el.style.color = isError ? '#B71C1C' : '#1B5E20';
  el.innerText = msg;
}

function openAdminModal() {
  const token = getAdminToken();
  const body = document.getElementById('modal-body');
  if (!token) {
    body.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <h2 style="margin:0;font-family:Georgia,serif;color:#2C0B0E;">🔐 Вход для администратора музея</h2>
        <button class="btn btn-outline" type="button" onclick="closeModal()">✖ Закрыть</button>
      </div>
      <p style="font-size:14px;">Введите ваш персональный токен GitHub, чтобы управлять экспонатами, Бессмертным полком и фотоальбомом прямо на сайте:</p>
      <input type="password" id="admin-token-input" placeholder="ghp_... или github_pat_..." style="margin-bottom:12px;">
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
        <button class="btn" type="button" onclick="saveAdminToken()">Войти в панель управления</button>
        <a href="https://github.com/settings/tokens/new?description=MuzeyVOV&scopes=repo" target="_blank" style="font-size:13px;color:#7A1C21;">Создать новый токен на GitHub ↗</a>
      </div>
      <div id="admin-status" class="admin-status"></div>
    `;
  } else {
    renderAdminPanel('exhibits');
  }
  document.getElementById('modal-bg').style.display = 'flex';
}

async function saveAdminToken() {
  const val = document.getElementById('admin-token-input').value.trim();
  if (!val) { showAdminStatus('Введите токен GitHub.', true); return; }
  showAdminStatus('Проверяем доступ к репозиторию...', false);
  try {
    const res = await fetch(`https://api.github.com/repos/${DB.repo}`, {
      headers: { 'Authorization': `token ${val}`, 'Accept': 'application/vnd.github.v3+json' }
    });
    const info = await res.json();
    if (res.ok && info.permissions && info.permissions.push) {
      localStorage.setItem('gh_admin_token', val);
      document.getElementById('admin-open-btn').innerText = '⚙️ Панель админа';
      renderAdminPanel('exhibits');
    } else {
      showAdminStatus('Ошибка: токен неверный или у него нет прав на запись (scope: repo).', true);
    }
  } catch (e) {
    showAdminStatus('Ошибка сети при проверке токена: ' + e.message, true);
  }
}

function logoutAdmin() {
  localStorage.removeItem('gh_admin_token');
  document.getElementById('admin-open-btn').innerText = '🔐 Вход для админа';
  closeModal();
}

function renderAdminPanel(tab) {
  const body = document.getElementById('modal-body');
  body.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
      <h2 style="margin:0;font-family:Georgia,serif;color:#2C0B0E;">⚙️ Управление музеем</h2>
      <div>
        <a href="https://forms.yandex.ru/admin/" target="_blank" class="btn btn-outline" style="margin-right:6px;">📋 Анкеты в Яндекс Формах ↗</a>
        <button class="btn btn-outline" type="button" onclick="logoutAdmin()" style="margin-right:6px;">Выйти</button>
        <button class="btn btn-outline" type="button" onclick="closeModal()">✖ Закрыть</button>
      </div>
    </div>
    <div class="admin-tabs">
      <button class="btn ${tab==='exhibits'?'':'btn-outline'}" type="button" onclick="renderAdminPanel('exhibits')">🖼️ Экспонаты и Герои</button>
      <button class="btn ${tab==='regiment'?'':'btn-outline'}" type="button" onclick="renderAdminPanel('regiment')">🎖️ Бессмертный полк</button>
      <button class="btn ${tab==='album'?'':'btn-outline'}" type="button" onclick="renderAdminPanel('album')">📸 Фотоальбом</button>
      <button class="btn ${tab==='manage'?'':'btn-outline'}" type="button" onclick="renderAdminPanel('manage')">🗑️ Удаление записей</button>
    </div>
    <div id="admin-tab-content"></div>
    <div id="admin-status" class="admin-status"></div>
  `;

  const box = document.getElementById('admin-tab-content');
  if (tab === 'exhibits') {
    box.innerHTML = `
      <h4>➕ Добавить новый экспонат или Героя</h4>
      <div class="form-grid">
        <div>
          <label style="font-size:13px;">Раздел (зал музея) *</label>
          <select id="adm-ex-cat">
            <option>Герои Советского Союза г. Ачинск</option>
            <option>Фронтовые реликвии и медальоны</option>
            <option>Полевые экспедиции (Вахта Памяти)</option>
            <option>Документы и письма с фронта</option>
            <option>Труженики тыла и дети войны</option>
          </select>
        </div>
        <div><label style="font-size:13px;">Заголовок / ФИО Героя *</label><input type="text" id="adm-ex-title" placeholder="Например: Колтыга Фёдор Андреевич"></div>
      </div>
      <div style="margin-bottom:10px;"><label style="font-size:13px;">Краткое описание *</label><textarea id="adm-ex-desc" rows="3"></textarea></div>
      <div style="margin-bottom:10px;"><label style="font-size:13px;">Подробная биография / история</label><textarea id="adm-ex-story" rows="4"></textarea></div>
      <div style="margin-bottom:12px;"><label style="font-size:13px;">Фотография (JPG/PNG)</label><input type="file" id="adm-ex-file" accept="image/*"></div>
      <button class="btn" type="button" onclick="adminAddExhibit()">💾 Сохранить в музей</button>
    `;
  } else if (tab === 'regiment') {
    box.innerHTML = `
      <h4>➕ Добавить бойца в Бессмертный полк школы № 11</h4>
      <div class="form-grid">
        <div><label style="font-size:13px;">ФИО бойца *</label><input type="text" id="adm-reg-fio"></div>
        <div><label style="font-size:13px;">Годы жизни</label><input type="text" id="adm-reg-years" placeholder="1920 — 1995"></div>
        <div><label style="font-size:13px;">Звание / род войск</label><input type="text" id="adm-reg-rank" placeholder="Сержант"></div>
        <div><label style="font-size:13px;">Кто добавил</label><input type="text" id="adm-reg-author" placeholder="Ученик 8А класса..."></div>
      </div>
      <div style="margin-bottom:10px;"><label style="font-size:13px;">История боевого пути *</label><textarea id="adm-reg-story" rows="3"></textarea></div>
      <div style="margin-bottom:12px;"><label style="font-size:13px;">Портрет (JPG/PNG)</label><input type="file" id="adm-reg-file" accept="image/*"></div>
      <button class="btn" type="button" onclick="adminAddRegiment()">💾 Опубликовать в Звезде Победы</button>
    `;
  } else if (tab === 'album') {
    box.innerHTML = `
      <h4>📸 Загрузить фото в Фотоальбом отряда</h4>
      <div class="form-grid">
        <div><label style="font-size:13px;">Название альбома / экспедиции *</label><input type="text" id="adm-alb-name" value="Вахта Памяти (Новгородская область)"></div>
        <div><label style="font-size:13px;">Дата</label><input type="text" id="adm-alb-date" value="2026"></div>
      </div>
      <div style="margin-bottom:10px;"><label style="font-size:13px;">Подпись к фотографии *</label><input type="text" id="adm-alb-cap" placeholder="Например: Поисковики отряда на месте раскопок"></div>
      <div style="margin-bottom:12px;"><label style="font-size:13px;">Выберите файл фотографии *</label><input type="file" id="adm-alb-file" accept="image/*"></div>
      <button class="btn" type="button" onclick="adminAddAlbum()">💾 Добавить фото в альбом</button>
    `;
  } else if (tab === 'manage') {
    const exList = (DB.exhibits || []).map((e, i) => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #EEE;">
        <span><b>${esc(e.title)}</b> <small>(${esc(e.category)})</small></span>
        <button class="btn btn-danger" type="button" onclick="adminDeleteItem('exhibits.json', ${i})">Удалить</button>
      </div>
    `).join('');
    const regList = (DB.regiment_all || []).map((r, i) => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #EEE;">
        <span><b>${esc(r.fio)}</b> <small>(Бессмертный полк)</small></span>
        <button class="btn btn-danger" type="button" onclick="adminDeleteItem('immortal_regiment.json', ${i})">Удалить</button>
      </div>
    `).join('');
    box.innerHTML = `
      <h4>🗑️ Удаление записей из музея</h4>
      <p style="font-size:13px;color:#5C4D3C;">После удаления сайт автоматически пересоберётся через 30 секунд.</p>
      <h5>Экспонаты и Герои:</h5>
      ${exList || '<p>Список пуст</p>'}
      <h5 style="margin-top:16px;">Бессмертный полк:</h5>
      ${regList || '<p>Список пуст</p>'}
    `;
  }
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

async function ghGetFile(path) {
  const token = getAdminToken();
  const res = await fetch(`https://api.github.com/repos/${DB.repo}/contents/${path}?t=${Date.now()}`, {
    headers: { 'Authorization': `token ${token}`, 'Accept': 'application/vnd.github.v3+json' }
  });
  if (!res.ok) return null;
  return await res.json();
}

async function ghPutBinary(path, base64Content, message) {
  const token = getAdminToken();
  const existing = await ghGetFile(path);
  const body = { message, content: base64Content };
  if (existing && existing.sha) body.sha = existing.sha;
  const res = await fetch(`https://api.github.com/repos/${DB.repo}/contents/${path}`, {
    method: 'PUT',
    headers: { 'Authorization': `token ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  if (!res.ok) throw new Error('Не удалось загрузить файл ' + path);
}

async function ghUpdateJson(path, mutatorFn, message) {
  const existing = await ghGetFile(path);
  let arr = [];
  if (existing && existing.content) {
    const decoded = decodeURIComponent(escape(atob(existing.content.replace(/\n/g, ''))));
    arr = JSON.parse(decoded);
  }
  arr = mutatorFn(arr);
  const newJson = JSON.stringify(arr, null, 2);
  const b64 = btoa(unescape(encodeURIComponent(newJson)));
  await ghPutBinary(path, b64, message);
}

async function adminAddExhibit() {
  const cat = document.getElementById('adm-ex-cat').value;
  const title = document.getElementById('adm-ex-title').value.trim();
  const desc = document.getElementById('adm-ex-desc').value.trim();
  const story = document.getElementById('adm-ex-story').value.trim();
  const fileInput = document.getElementById('adm-ex-file');
  if (!title || !desc) { showAdminStatus('Заполните заголовок и описание.', true); return; }
  try {
    showAdminStatus('Сохраняем экспонат на GitHub...', false);
    let imgPath = '';
    if (fileInput.files && fileInput.files[0]) {
      const f = fileInput.files[0];
      const ext = f.name.split('.').pop() || 'jpg';
      imgPath = `museum_files/ex_${Date.now()}.${ext}`;
      const b64 = await fileToBase64(f);
      await ghPutBinary(imgPath, b64, `Добавлено фото ${imgPath}`);
    }
    await ghUpdateJson('exhibits.json', (arr) => {
      arr.push({ title, category: cat, description: desc, full_story: story, image: imgPath, extra_images: [] });
      return arr;
    }, `Добавлен экспонат: ${title}`);
    showAdminStatus('✅ Успешно сохранено! Через 30–40 секунд запись появится на сайте (обновите страницу Ctrl+F5).', false);
  } catch (e) {
    showAdminStatus('Ошибка: ' + e.message, true);
  }
}

async function adminAddRegiment() {
  const fio = document.getElementById('adm-reg-fio').value.trim();
  const years = document.getElementById('adm-reg-years').value.trim();
  const rank = document.getElementById('adm-reg-rank').value.trim();
  const author = document.getElementById('adm-reg-author').value.trim();
  const story = document.getElementById('adm-reg-story').value.trim();
  const fileInput = document.getElementById('adm-reg-file');
  if (!fio || !story) { showAdminStatus('Заполните ФИО и историю бойца.', true); return; }
  try {
    showAdminStatus('Сохраняем карточку в Бессмертный полк...', false);
    let imgPath = '';
    if (fileInput.files && fileInput.files[0]) {
      const f = fileInput.files[0];
      const ext = f.name.split('.').pop() || 'jpg';
      imgPath = `regiment_files/reg_${Date.now()}.${ext}`;
      const b64 = await fileToBase64(f);
      await ghPutBinary(imgPath, b64, `Фото Бессмертный полк: ${fio}`);
    }
    await ghUpdateJson('immortal_regiment.json', (arr) => {
      arr.push({ fio, years, rank, author, story, image: imgPath, approved: true });
      return arr;
    }, `Добавлен в Бессмертный полк: ${fio}`);
    showAdminStatus('✅ Успешно добавлено! Через 30–40 секунд портрет появится в Звезде Победы.', false);
  } catch (e) {
    showAdminStatus('Ошибка: ' + e.message, true);
  }
}

async function adminAddAlbum() {
  const albumName = document.getElementById('adm-alb-name').value.trim();
  const dateStr = document.getElementById('adm-alb-date').value.trim();
  const caption = document.getElementById('adm-alb-cap').value.trim();
  const fileInput = document.getElementById('adm-alb-file');
  if (!albumName || !caption || !fileInput.files || !fileInput.files[0]) {
    showAdminStatus('Укажите альбом, подпись и выберите файл фото.', true); return;
  }
  try {
    showAdminStatus('Загружаем фотографию в альбом...', false);
    const f = fileInput.files[0];
    const ext = f.name.split('.').pop() || 'jpg';
    const imgPath = `album_files/alb_${Date.now()}.${ext}`;
    const b64 = await fileToBase64(f);
    await ghPutBinary(imgPath, b64, `Фото в альбом: ${caption}`);
    await ghUpdateJson('album.json', (arr) => {
      arr.push({ album: albumName, caption, date: dateStr, image: imgPath });
      return arr;
    }, `Добавлено фото в альбом: ${caption}`);
    showAdminStatus('✅ Фотография загружена! Через 30–40 секунд она появится в Фотоальбоме.', false);
  } catch (e) {
    showAdminStatus('Ошибка: ' + e.message, true);
  }
}

async function adminDeleteItem(jsonPath, idx) {
  if (!confirm('Удалить эту запись из музея?')) return;
  try {
    showAdminStatus('Удаляем запись...', false);
    await ghUpdateJson(jsonPath, (arr) => {
      arr.splice(idx, 1);
      return arr;
    }, `Удалена запись из ${jsonPath}`);
    showAdminStatus('✅ Запись удалена! Обновите страницу через 30 секунд.', false);
  } catch (e) {
    showAdminStatus('Ошибка при удалении: ' + e.message, true);
  }
}

renderMuseum();
</script>
</body>
</html>
""".replace("__JSON_PAYLOAD__", json_payload)

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_template)

print("index.html успешно собран!")
