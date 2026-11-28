"""
FISHKA STUDIO — Ultimate Telegram Mini App
Python 3.10+
Install: pip install flask pyTelegramBotAPI requests
"""
import os
import re
import time
import random
import threading
import logging
import urllib.parse
from datetime import datetime, timezone
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# CONFIG — сохранены исходные токен
TOKEN = os.getenv("BOT_TOKEN") or "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udWs"
PUBLIC_URL = "https://fishkastudio.onrender.com" # ЗАМЕНИ НА СВОЮ ССЫЛКУ RENDER

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# Временное хранилище галереи (сбрасывается при перезапуске сервера)
PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100

HTML_TEMPLATE = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Fishka Studio</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root {
    --bg: #090b14;
    --panel: rgba(255, 255, 255, .065);
    --line: rgba(255, 255, 255, .11);
    --muted: #929ab5;
    --text: #f7f8ff;
    --accent: linear-gradient(110deg, #8b5cf6, #5965f5 60%, #278fc9);
}
[data-theme="light"] {
    --bg: #f4f6fb;
    --panel: #ffffff;
    --line: #e2e6ef;
    --muted: #6b7280;
    --text: #1f2937;
    --accent: linear-gradient(110deg, #6366f1, #3b82f6);
}
* { box-sizing: border-box; }
body {
    margin: 0; background: var(--bg); color: var(--text);
    font: 15px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    min-height: 100vh; padding: 18px 15px 80px;
    transition: background 0.3s, color 0.3s;
}
button, textarea, select { font: inherit; }
button { cursor: pointer; border: 0; color: inherit; }
.app { max-width: 510px; margin: auto; }

/* Header */
.top { display: flex; align-items: center; justify-content: space-between; margin: 5px 2px 20px; }
.brand { display: flex; align-items: center; gap: 11px; }
.logo { width: 43px; height: 43px; border-radius: 15px; display: grid; place-items: center; background: var(--accent); font-size: 23px; color: #fff; }
.brand strong { display: block; font-size: 18px; letter-spacing: -0.4px; }
.brand small { color: var(--muted); font-size: 11px; letter-spacing: 1.6px; text-transform: uppercase; }
.theme-btn { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 8px 12px; font-size: 18px; }

/* Tabs */
.tabs { display: flex; gap: 8px; margin-bottom: 15px; background: var(--panel); padding: 5px; border-radius: 16px; }
.tab { flex: 1; padding: 10px; text-align: center; border-radius: 12px; font-size: 13px; font-weight: 600; color: var(--muted); transition: 0.2s; }
.tab.active { background: var(--bg); color: var(--text); box-shadow: 0 2px 10px rgba(0,0,0,0.1); }

/* Panels */
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: 20px; padding: 16px; margin-bottom: 14px; }
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.section-head b { font-size: 14px; }
.hint { font-size: 11px; color: var(--muted); }

/* Textarea & Chips */
textarea { width: 100%; min-height: 100px; resize: vertical; border: 1px solid var(--line); background: var(--bg); border-radius: 14px; padding: 13px; color: var(--text); outline: none; line-height: 1.5; }
textarea:focus { border-color: #8b5cf6; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.chip { padding: 7px 10px; border: 1px solid var(--line); border-radius: 30px; background: var(--panel); color: var(--text); font-size: 11px; }
.chip.active { background: #8b5cf626; border-color: #a78bfa88; color: #c4a5ff; }

/* Buttons */
.primary { width: 100%; border-radius: 14px; padding: 15px; background: var(--accent); color: #fff; font-weight: 800; margin-top: 12px; }
.primary:active { transform: scale(0.98); }
.secondary { width: 100%; border-radius: 14px; padding: 12px; background: var(--panel); border: 1px solid var(--line); color: var(--text); font-weight: 700; margin-top: 8px; }
.mic-btn { position: absolute; right: 12px; bottom: 12px; background: transparent; font-size: 20px; opacity: 0.7; }

/* Loader & Toast */
.loader { display: none; text-align: center; padding: 20px; color: var(--muted); font-size: 12px; }
.spinner { width: 24px; height: 24px; margin: 0 auto 10px; border: 3px solid var(--line); border-top-color: #8b5cf6; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.toast { position: fixed; left: 50%; bottom: 90px; transform: translate(-50%, 20px); opacity: 0; pointer-events: none; background: var(--text); color: var(--bg); padding: 11px 18px; border-radius: 30px; font-size: 12px; font-weight: 600; transition: 0.25s; z-index: 10; }
.toast.show { opacity: 1; transform: translate(-50%, 0); }

/* Gallery */
.gallery-grid { display: grid; grid-template-columns: 1fr; gap: 10px; }
.gallery-card { padding: 14px; background: var(--bg); border: 1px solid var(--line); border-radius: 14px; position: relative; }
.gallery-card .text { font-size: 13px; line-height: 1.4; margin-bottom: 8px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.gallery-card .meta { display: flex; justify-content: space-between; align-items: center; font-size: 10px; color: var(--muted); }
.gallery-card .copy-btn { background: #8b5cf620; color: #8b5cf6; padding: 5px 10px; border-radius: 8px; font-size: 11px; font-weight: 700; }

/* Bottom Nav */
.bottom-nav { position: fixed; bottom: 0; left: 0; right: 0; background: var(--panel); backdrop-filter: blur(20px); border-top: 1px solid var(--line); display: flex; justify-content: center; gap: 40px; padding: 12px 0; z-index: 100; }
.bottom-nav button { background: transparent; font-size: 12px; font-weight: 600; color: var(--muted); display: flex; flex-direction: column; align-items: center; gap: 3px; }
.bottom-nav button.active { color: var(--text); }
.bottom-nav button span { font-size: 20px; }

.foot { text-align: center; color: var(--muted); font-size: 10px; margin-top: 20px; }
</style>
</head>
<body data-theme="dark">
<div class="app">
    <header class="top">
        <div class="brand">
            <div class="logo">✦</div>
            <div><strong>Fishka Studio</strong><small>AI Prompt Lab</small></div>
        </div>
        <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">🌙</button>
    </header>

    <!-- ВКЛАДКА 1: ГЕНЕРАТОР -->
    <div id="tab-generator">
        <div class="panel">
            <div class="section-head">
                <b>01 / Твоя идея</b>
                <span class="hint" id="limit-text">25/25 осталось</span>
            </div>
            <div style="position: relative;">
                <textarea id="prompt" maxlength="1200" placeholder="Например: уютная кофейня на Луне, вид из окна на Землю…"></textarea>
                <button class="mic-btn" onclick="startVoice()" title="Голосовой ввод">🎤</button>
            </div>
            <div class="chips" id="styles">
                <button class="chip active" data-style="cinematic">🎬 Cinematic</button>
                <button class="chip" data-style="realistic">📷 Реализм</button>
                <button class="chip" data-style="anime">🌸 Anime</button>
                <button class="chip" data-style="fantasy">🪄 Fantasy</button>
                <button class="chip" data-style="3d">🧊 3D render</button>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><b>02 / Настройки</b></div>
            <select id="goal" style="width:100%; padding:12px; background:var(--bg); color:var(--text); border:1px solid var(--line); border-radius:12px; margin-bottom:10px;">
                <option value="image">Для генерации изображения</option>
                <option value="character">Дизайн персонажа</option>
                <option value="logo">Логотип / айдентика</option>
                <option value="product">Рекламный продуктовый кадр</option>
                <option value="environment">Локация / окружение</option>
            </select>
            <button class="primary" id="enhance" onclick="enhancePrompt()">✦ Улучшить нейросетью</button>
            <button class="secondary" onclick="getRandomIdea()">🎲 Случайная идея</button>
            
            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span>AI улучшает твою идею…</span>
            </div>
        </div>

        <div class="panel" id="result-panel" style="display:none;">
            <div class="section-head"><b>03 / Результат</b></div>
            <textarea id="result-text" style="min-height:140px;" readonly></textarea>
            <button class="primary" onclick="copyResult()"> Скопировать промт</button>
            <button class="secondary" onclick="shareResult()">Опубликовать в Галерею</button>
        </div>
    </div>

    <!-- ВКЛАДКА 2: ГАЛЕРЕЯ -->
    <div id="tab-gallery" style="display:none;">
        <div class="panel">
            <div class="section-head">
                <b>Публичная галерея</b>
                <button class="hint" onclick="loadGallery()" style="background:transparent; text-decoration:underline;">Обновить</button>
            </div>
            <div class="gallery-grid" id="gallery-list">
                <div class="hint" style="text-align:center; padding:20px;">Загрузка...</div>
            </div>
        </div>
    </div>

    <div class="foot">FISHKA PROMPT LAB · v2.0</div>
</div>

<!-- Нижнее меню -->
<div class="bottom-nav">
    <button class="active" id="nav-gen" onclick="switchTab('generator')"><span>✨</span>Генератор</button>
    <button id="nav-gal" onclick="switchTab('gallery')"><span>🌍</span>Галерея</button>
</div>

<div class="toast" id="toast"></div>

<script>
const tg = window.Telegram?.WebApp;
tg?.ready(); tg?.expand();

// --- ТЕМА ---
function toggleTheme() {
    const body = document.body;
    const isDark = body.getAttribute('data-theme') === 'dark';
    body.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? 'Светлая тема' : 'Темная тема';
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
}
if (localStorage.getItem('theme') === 'light') {
    document.body.setAttribute('data-theme', 'light');
    document.getElementById('theme-toggle').textContent = '☀️';
}

// --- ЛИМИТЫ (25 в день) ---
const DAILY_LIMIT = 25;
let limitData = JSON.parse(localStorage.getItem('fishka_limit') || '{}');
let today = new Date().toISOString().slice(0, 10);

if (limitData.date !== today) {
    limitData = { date: today, count: 0 };
    localStorage.setItem('fishka_limit', JSON.stringify(limitData));
}
function updateLimitUI() {
    const left = DAILY_LIMIT - limitData.count;
    document.getElementById('limit-text').textContent = left + '/' + DAILY_LIMIT + ' осталось';
    if (left <= 0) {
        document.getElementById('enhance').disabled = true;
        document.getElementById('enhance').style.opacity = '0.5';
    }
}
updateLimitUI();

// --- ВКЛАДКИ ---
function switchTab(tab) {
    document.getElementById('tab-generator').style.display = tab === 'generator' ? 'block' : 'none';
    document.getElementById('tab-gallery').style.display = tab === 'gallery' ? 'block' : 'none';
    document.getElementById('nav-gen').classList.toggle('active', tab === 'generator');
    document.getElementById('nav-gal').classList.toggle('active', tab === 'gallery');
    if (tab === 'gallery') loadGallery();
}

// --- ГОЛОСОВОЙ ВВОД ---
function startVoice() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        toast("Голосовой ввод не поддерживается в этом браузере");
        return;
    }
    const recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
    recognition.lang = 'ru-RU';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    toast("Микрофон Говори...");
    
    recognition.onresult = (event) => {
        const speechResult = event.results[0][0].transcript;
        document.getElementById('prompt').value += ' ' + speechResult;
        toast("Распознано: " + speechResult);
    };
    recognition.onerror = (event) => {
        toast("Ошибка микрофона: " + event.error);
    };
    recognition.start();
}

// --- ЛОГИКА ГЕНЕРАЦИИ ---
let selectedStyle = "cinematic";
const stylesMap = {
    cinematic: "cinematic visual storytelling, dramatic coherent lighting",
    realistic: "photorealistic, believable materials and lighting",
    anime: "polished anime illustration, expressive visual design",
    fantasy: "fantasy concept art, immersive atmosphere",
    "3d": "high-quality 3D render, physically based materials"
};

document.querySelectorAll(".chip").forEach(b => b.onclick = () => {
    document.querySelectorAll(".chip").forEach(x => x.classList.remove("active"));
    b.classList.add("active");
    selectedStyle = b.dataset.style;
});

async function enhancePrompt() {
    const prompt = document.getElementById('prompt').value.trim();
    if (!prompt) return toast("Введите идею");
    if (limitData.count >= DAILY_LIMIT) return toast("Лимит на сегодня исчерпан. Приходите завтра!");

    document.getElementById('loader').style.display = 'block';
    document.getElementById('result-panel').style.display = 'none';

    try {
        const res = await fetch('/api/enhance', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                prompt: prompt,
                style: stylesMap[selectedStyle],
                goal: document.getElementById('goal').value
            })
        });
        const data = await res.json();
        
        if (data.prompt) {
            document.getElementById('result-text').value = data.prompt;
            document.getElementById('result-panel').style.display = 'block';
            
            // Списываем лимит
            limitData.count++;
            localStorage.setItem('fishka_limit', JSON.stringify(limitData));
            updateLimitUI();
            
            toast("Промт готов! ");
        } else {
            toast("Ошибка: " + (data.error || "Неизвестно"));
        }
    } catch (e) {
        toast("Ошибка сети: " + e.message);
    } finally {
        document.getElementById('loader').style.display = 'none';
    }
}

function copyResult() {
    const text = document.getElementById('result-text').value;
    if (!text) return;
    navigator.clipboard.writeText(text);
    toast("Скопировано в буфер!");
}

async function shareResult() {
    const text = document.getElementById('result-text').value;
    if (!text) return;
    try {
        await fetch('/api/gallery', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ prompt: text })
        });
        toast("Добавлено в галерею промтов !");
    } catch (e) {
        toast("Не удалось добавить в галерею");
    }
}

// --- ГАЛЕРЕЯ ---
async function loadGallery() {
    const grid = document.getElementById('gallery-list');
    grid.innerHTML = '<div class="hint" style="text-align:center; padding:20px;">Загрузка...</div>';
    try {
        const res = await fetch('/api/gallery');
        const data = await res.json();
        if (data.items && data.items.length > 0) {
            grid.innerHTML = data.items.map(item => `
                <div class="gallery-card">
                    <div class="text">${item.prompt}</div>
                    <div class="meta">
                        <span>${item.date}</span>
                        <button class="copy-btn" onclick="copyFromGallery('${item.prompt.replace(/'/g, "\\'")}')">Взять</button>
                    </div>
                </div>
            `).join('');
        } else {
            grid.innerHTML = '<div class="hint" style="text-align:center; padding:20px;">Галерея пока пуста.</div>';
        }
    } catch (e) {
        grid.innerHTML = '<div class="hint" style="text-align:center; padding:20px;">Ошибка загрузки.</div>';
    }
}

function copyFromGallery(text) {
    document.getElementById('prompt').value = text;
    switchTab('generator');
    toast("Промт перенесен в редактор!");
}

function getRandomIdea() {
    const ideas = [
        "Футуристический город, утопающий в цветущих сакурах",
        "Миниатюрный домик внутри стеклянной планеты",
        "Космический поезд мчится сквозь северное сияние",
        "Лис в длинном плаще на улочках старого Токио"
    ];
    document.getElementById('prompt').value = ideas[Math.floor(Math.random() * ideas.length)];
}

function toast(t) {
    const el = document.getElementById('toast');
    el.textContent = t;
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 3000);
}
</script>
</body>
</html>
"""

# ═══════════════════════════════════════════════════════════════════
#  FLASK ROUTES
# ═══════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    """Prompt-only enhancement using anonymous AI Horde text workers."""
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "professional visual style")).strip()[:350]
    goals = {"image":"an image-generation prompt","character":"a character design prompt",
             "logo":"a logo and visual identity prompt","product":"a commercial product photography prompt",
             "environment":"an environment and location concept prompt"}
    goal = goals.get(str(data.get("goal", "image")), goals["image"])
    if not idea: return jsonify(error="Введите исходную идею"), 400
    if len(idea)>1200: return jsonify(error="Идея слишком длинная (максимум 1200 символов)"), 400
    
    instruction = (
        "You are an expert prompt engineer. Rewrite the user's idea into one excellent "
        + goal + ". Preserve the subject and intent. Add concrete visual details, composition, "
        "viewpoint, lighting, atmosphere, materials and palette where useful. Be vivid, specific "
        "and coherent; avoid filler, repetition and contradictions. Style: " + style + ". "
        "Return ONLY the final prompt, preferably in natural English for image-model compatibility. "
        "No intro, explanation, markdown or image.\n\nUSER IDEA: " + idea + "\n\nFINAL PROMPT:"
    )
    payload={"prompt":instruction,"params":{"max_length":220,"max_context_length":1024,
        "temperature":0.55,"top_p":0.9,"top_k":40,"rep_pen":1.08},"dry_run":False}
    headers={"apikey":"0000000000","Client-Agent":"FishkaPrompt:3.0:TelegramMiniApp",
             "Content-Type":"application/json"}
    try:
        submitted=requests.post("https://aihorde.net/api/v2/generate/text/async",
                               json=payload,headers=headers,timeout=30)
        if not submitted.ok:
            return jsonify(error="AI Horde: Ошибка сервера"), 502
        
        job=submitted.json()
        rid=job.get("id")
        if not rid: return jsonify(error="Не удалось создать запрос"), 502
        
        deadline=time.time()+150
        while time.time()<deadline:
            time.sleep(3)
            sr=requests.get("https://aihorde.net/api/v2/generate/text/status/"+urllib.parse.quote(str(rid),safe=""),
                             headers=headers,timeout=20)
            if not sr.ok: return jsonify(error="Ошибка очереди AI Horde"), 502
            status=sr.json()
            if status.get("done"):
                gens=status.get("generations") or []
                if not gens: return jsonify(error="Модель вернула пустой текст"), 502
                result=str(gens[0].get("text","")).strip()
                result=re.sub(r"^(FINAL PROMPT:|Prompt:|Final prompt:)\s*","",result,flags=re.I).strip().strip('"`')
                if not result: return jsonify(error="Пустой промт"), 502
                return jsonify(prompt=result, model=gens[0].get("model","AI Horde"))
        return jsonify(error="AI Horde в очереди. Попробуйте позже."), 504
    except requests.RequestException as exc:
        return jsonify(error="AI Horde временно недоступен."), 502

# НОВЫЕ ЭНДПОИНТЫ ДЛЯ ГАЛЕРЕИ
@app.route("/api/gallery", methods=["GET"])
def get_gallery():
    return jsonify(items=PUBLIC_GALLERY)

@app.route("/api/gallery", methods=["POST"])
def add_gallery():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify(error="Пустой промпт"), 400
    
    item = {
        "prompt": prompt,
        "date": datetime.now().strftime("%d.%m %H:%M")
    }
    PUBLIC_GALLERY.insert(0, item)
    if len(PUBLIC_GALLERY) > MAX_GALLERY_SIZE:
        PUBLIC_GALLERY.pop()
    return jsonify(success=True)

# ═══════════════════════════════════════════════════════════════════
#  TELEGRAM BOT
# ═══════════════════════════════════════════════════════════════════

@bot.message_handler(commands=["start"])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🚀 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в Fishka Studio ✨n\Бесплатный Промт-Генератор для изображений !"
        reply_markup=markup,
    )

def run_bot():
    logging.info("Бот запущен...")
    bot.infinity_polling(skip_pending=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    logging.info("Веб-сервер запущен на порту %s...", port)
    app.run(host="0.0.0.0", port=port)
