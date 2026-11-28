"""
FISHKA STUDIO — Telegram Mini App (with Admin Panel for ID 5339449228)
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
import requests
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# CONFIG
TOKEN = os.getenv("BOT_TOKEN") or "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udWs"
PUBLIC_URL = "https://fishkastudio.onrender.com" 
ADMIN_ID = 5339449228

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# Временное хранилище галереи и статистики
PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100

STATS = {
    "total_generations": 0,
    "unique_users": set()
}

HTML_TEMPLATE = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Fishka Studio</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
    --bg: #12100E;
    --panel: #1A1613;
    --border: #2E2621;
    --text: #F3EFE9;
    --text-muted: #8E8377;
    --accent: #D96E2A;
    --accent-hover: #E57B35;
    --accent-dim: #3B2214;
    --danger: #D9382A;
}
[data-theme="light"] {
    --bg: #F7F5F2;
    --panel: #FFFFFF;
    --border: #E2DDD6;
    --text: #1A1613;
    --text-muted: #756D63;
    --accent: #B85C1F;
    --accent-hover: #9E4D17;
    --accent-dim: #F4E8DF;
    --danger: #C02B1D;
}
* { box-sizing: border-box; }
body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: 'Inter', -apple-system, sans-serif;
    font-size: 14px; line-height: 1.5; min-height: 100vh;
    padding: 24px 16px 90px; transition: background 0.3s, color 0.3s;
}
button, textarea, select, input { font-family: inherit; }
button { cursor: pointer; border: none; background: none; color: inherit; }
.app { max-width: 480px; margin: auto; }

/* Header */
.header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 32px; border-bottom: 1px solid var(--border); padding-bottom: 16px; }
.logo-area { display: flex; align-items: center; gap: 12px; }
.logo-mark { width: 36px; height: 36px; background: var(--accent); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 18px; border-radius: 6px; }
.logo-text h1 { margin: 0; font-size: 18px; font-weight: 600; letter-spacing: -0.5px; }
.logo-text span { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; }
.theme-btn { padding: 8px 14px; border: 1px solid var(--border); border-radius: 4px; font-size: 12px; font-weight: 500; color: var(--text); transition: 0.2s; }
.theme-btn:hover { border-color: var(--accent); }

/* Panels */
.panel { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 20px; margin-bottom: 16px; }
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.section-head h2 { margin: 0; font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-muted); }
.limit-badge { font-family: 'JetBrains Mono', monospace; font-size: 11px; padding: 3px 8px; background: var(--accent-dim); color: var(--accent); border-radius: 4px; }

/* Textarea & Mic */
.input-wrap { position: relative; }
textarea, input[type="text"] { width: 100%; min-height: 110px; padding: 16px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); resize: vertical; outline: none; font-size: 14px; line-height: 1.5; transition: border-color 0.2s; }
input[type="text"] { min-height: 48px; }
textarea:focus, input[type="text"]:focus { border-color: var(--accent); }
.mic-btn { position: absolute; right: 12px; bottom: 12px; padding: 6px; font-size: 16px; color: var(--text-muted); background: var(--panel); border: 1px solid var(--border); border-radius: 4px; transition: 0.2s; }
.mic-btn:hover { color: var(--accent); border-color: var(--accent); }

/* Chips */
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip { padding: 6px 12px; border: 1px solid var(--border); border-radius: 4px; font-size: 12px; font-weight: 500; color: var(--text-muted); transition: 0.2s; }
.chip:hover { border-color: var(--text-muted); }
.chip.active { border-color: var(--accent); color: var(--accent); background: var(--accent-dim); }

/* Controls */
select { width: 100%; padding: 12px 16px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); outline: none; appearance: none; font-size: 14px; margin-bottom: 16px; }
.btn-primary { width: 100%; padding: 14px; background: var(--accent); color: #fff; border-radius: 6px; font-weight: 600; font-size: 14px; transition: background 0.2s; }
.btn-primary:hover { background: var(--accent-hover); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { width: 100%; padding: 14px; background: transparent; border: 1px solid var(--border); border-radius: 6px; font-weight: 600; font-size: 14px; color: var(--text); margin-top: 10px; transition: 0.2s; }
.btn-secondary:hover { border-color: var(--accent); color: var(--accent); }
.btn-danger { width: 100%; padding: 14px; background: var(--danger); color: #fff; border-radius: 6px; font-weight: 600; font-size: 14px; margin-top: 10px; transition: opacity 0.2s; }
.btn-danger:hover { opacity: 0.9; }

/* Loader */
.loader { display: none; text-align: center; padding: 20px 0; }
.spinner { width: 20px; height: 20px; margin: 0 auto 12px; border: 2px solid var(--border); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.loader span { font-size: 12px; color: var(--text-muted); }

/* Result */
.result-panel { display: none; }
.result-text { font-family: 'JetBrains Mono', monospace; font-size: 13px; line-height: 1.6; background: var(--bg); padding: 16px; border: 1px solid var(--border); border-radius: 6px; margin-bottom: 16px; white-space: pre-wrap; word-break: break-word; }

/* Gallery */
.gallery-grid { display: grid; gap: 12px; }
.gallery-card { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 16px; }
.gallery-text { font-size: 13px; line-height: 1.5; margin-bottom: 12px; color: var(--text); }
.gallery-meta { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--text-muted); }
.gallery-btn { font-weight: 600; color: var(--accent); padding: 4px 8px; border: 1px solid var(--accent-dim); border-radius: 4px; transition: 0.2s; }
.gallery-btn:hover { background: var(--accent-dim); }

/* Admin Stats Cards */
.admin-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px; }
.admin-card { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 12px; text-align: center; }
.admin-card-val { font-size: 18px; font-weight: 600; color: var(--accent); font-family: 'JetBrains Mono', monospace; }
.admin-card-lbl { font-size: 10px; color: var(--text-muted); text-transform: uppercase; margin-top: 4px; }

/* Bottom Nav */
.nav { position: fixed; bottom: 0; left: 0; right: 0; background: var(--panel); border-top: 1px solid var(--border); display: flex; justify-content: center; z-index: 100; }
.nav-item { flex: 1; max-width: 160px; padding: 16px 0; text-align: center; font-size: 12px; font-weight: 600; color: var(--text-muted); border-bottom: 2px solid transparent; transition: 0.2s; }
.nav-item.active { color: var(--accent); border-bottom-color: var(--accent); }

/* Toast */
.toast { position: fixed; left: 50%; bottom: 90px; transform: translate(-50%, 20px); opacity: 0; pointer-events: none; background: var(--text); color: var(--bg); padding: 10px 20px; border-radius: 4px; font-size: 13px; font-weight: 500; transition: 0.3s; z-index: 100; }
.toast.show { opacity: 1; transform: translate(-50%, 0); }
</style>
</head>
<body data-theme="dark">
<div class="app">
    <header class="header">
        <div class="logo-area">
            <div class="logo-mark">F</div>
            <div class="logo-text">
                <h1>FISHKA STUDIO</h1>
                <span>AI Prompt Lab</span>
            </div>
        </div>
        <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">Theme</button>
    </header>

    <div id="tab-generator">
        <div class="panel">
            <div class="section-head">
                <h2>01. Source Idea</h2>
                <span class="limit-badge" id="limit-text">25 / 25</span>
            </div>
            <div class="input-wrap">
                <textarea id="prompt" maxlength="1200" placeholder="Describe your concept..."></textarea>
                <button class="mic-btn" onclick="startVoice()">Mic</button>
            </div>
            <div class="chips" id="styles">
                <button class="chip active" data-style="cinematic">Cinematic</button>
                <button class="chip" data-style="realistic">Realistic</button>
                <button class="chip" data-style="anime">Anime</button>
                <button class="chip" data-style="fantasy">Fantasy</button>
                <button class="chip" data-style="3d">3D Render</button>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>02. Configuration</h2></div>
            <select id="goal">
                <option value="image">Image Generation Prompt</option>
                <option value="character">Character Design</option>
                <option value="logo">Logo / Branding</option>
            </select>
            <button class="btn-primary" id="enhance" onclick="enhancePrompt()">Enhance Prompt</button>
            <button class="btn-secondary" onclick="getRandomIdea()">Random Idea</button>
            
            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span>Processing...</span>
            </div>
        </div>

        <div class="panel result-panel" id="result-panel">
            <div class="section-head"><h2>03. Output</h2></div>
            <div class="result-text" id="result-text"></div>
            <button class="btn-primary" onclick="copyResult()">Copy to Clipboard</button>
            <button class="btn-secondary" onclick="shareResult()">Publish to Gallery</button>
        </div>
    </div>

    <div id="tab-gallery" style="display:none;">
        <div class="panel">
            <div class="section-head">
                <h2>Public Gallery</h2>
                <button style="font-size:12px; color:var(--accent); font-weight:600;" onclick="loadGallery()">Refresh</button>
            </div>
            <div class="gallery-grid" id="gallery-list">
                <div style="color:var(--text-muted); font-size:13px;">Loading...</div>
            </div>
        </div>
    </div>

    <!-- ADMIN TAB -->
    <div id="tab-admin" style="display:none;">
        <div class="panel">
            <div class="section-head">
                <h2>Admin Control Center</h2>
                <span class="limit-badge">ID: 5339449228</span>
            </div>
            
            <div class="admin-grid">
                <div class="admin-card">
                    <div class="admin-card-val" id="adm-stat-users">0</div>
                    <div class="admin-card-lbl">Юзеры</div>
                </div>
                <div class="admin-card">
                    <div class="admin-card-val" id="adm-stat-gens">0</div>
                    <div class="admin-card-lbl">Генерации</div>
                </div>
                <div class="admin-card">
                    <div class="admin-card-val" id="adm-stat-gal">0</div>
                    <div class="admin-card-lbl">Галерея</div>
                </div>
            </div>
            
            <button class="btn-secondary" onclick="loadAdminStats()">Обновить статистику</button>
            <button class="btn-danger" onclick="adminClearGallery()">Очистить всю галерею</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Рассылка пользователям</h2></div>
            <textarea id="broadcast-msg" style="min-height:80px; margin-bottom:12px;" placeholder="Введите текст рассылки..."></textarea>
            <button class="btn-primary" onclick="adminBroadcast()">Отправить рассылку</button>
        </div>
    </div>
</div>

<div class="nav">
    <button class="nav-item active" id="nav-gen" onclick="switchTab('generator')">Generator</button>
    <button class="nav-item" id="nav-gal" onclick="switchTab('gallery')">Gallery</button>
    <button class="nav-item" id="nav-adm" style="display:none;" onclick="switchTab('admin')">Admin</button>
</div>

<div class="toast" id="toast"></div>

<script>
const tg = window.Telegram?.WebApp; 
tg?.ready(); 
tg?.expand();

const ADMIN_ID = 5339449228;
const currentUserId = tg?.initDataUnsafe?.user?.id;

// Проверка админа
if (currentUserId === ADMIN_ID || window.location.search.includes('admin=1')) {
    document.getElementById('nav-adm').style.display = 'block';
}

function toggleTheme() {
    const b = document.body;
    const isDark = b.getAttribute('data-theme') === 'dark';
    b.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? 'Light' : 'Dark';
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
}
if (localStorage.getItem('theme') === 'light') {
    document.body.setAttribute('data-theme', 'light');
    document.getElementById('theme-toggle').textContent = 'Dark';
}

const DAILY_LIMIT = 25;
let limitData = JSON.parse(localStorage.getItem('fishka_limit') || '{}');
let today = new Date().toISOString().slice(0, 10);
if (limitData.date !== today) {
    limitData = { date: today, count: 0 };
    localStorage.setItem('fishka_limit', JSON.stringify(limitData));
}

function updateLimitUI() {
    const left = DAILY_LIMIT - limitData.count;
    document.getElementById('limit-text').textContent = left + ' / ' + DAILY_LIMIT;
    if (left <= 0) {
        document.getElementById('enhance').disabled = true;
    }
}
updateLimitUI();

function switchTab(tab) {
    document.getElementById('tab-generator').style.display = tab === 'generator' ? 'block' : 'none';
    document.getElementById('tab-gallery').style.display = tab === 'gallery' ? 'block' : 'none';
    document.getElementById('tab-admin').style.display = tab === 'admin' ? 'block' : 'none';
    
    document.getElementById('nav-gen').classList.toggle('active', tab === 'generator');
    document.getElementById('nav-gal').classList.toggle('active', tab === 'gallery');
    document.getElementById('nav-adm').classList.toggle('active', tab === 'admin');
    
    if (tab === 'gallery') loadGallery();
    if (tab === 'admin') loadAdminStats();
}

function startVoice() {
    if (!('webkitSpeechRecognition' in window)) return toast("Voice input not supported");
    const rec = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
    rec.lang = 'ru-RU';
    toast("Listening...");
    rec.onresult = (e) => {
        document.getElementById('prompt').value += ' ' + e.results[0][0].transcript;
        toast("Transcribed");
    };
    rec.start();
}

let selectedStyle = "cinematic";
const stylesMap = { cinematic: "cinematic", realistic: "photorealistic", anime: "anime style", fantasy: "fantasy art", "3d": "3D render" };
document.querySelectorAll(".chip").forEach(b => b.onclick = () => {
    document.querySelectorAll(".chip").forEach(x => x.classList.remove("active"));
    b.classList.add("active");
    selectedStyle = b.dataset.style;
});

async function enhancePrompt() {
    const prompt = document.getElementById('prompt').value.trim();
    if (!prompt) return toast("Enter your idea first");
    if (limitData.count >= DAILY_LIMIT) return toast("Daily limit reached");

    document.getElementById('loader').style.display = 'block';
    document.getElementById('result-panel').style.display = 'none';

    try {
        const res = await fetch('/api/enhance', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ 
                prompt: prompt, 
                style: stylesMap[selectedStyle], 
                goal: document.getElementById('goal').value,
                user_id: currentUserId
            })
        });
        
        const text = await res.text();
        if (text.startsWith('<!doctype') || text.startsWith('<html')) {
            throw new Error("Server error");
        }
        
        const data = JSON.parse(text);
        if (data.prompt) {
            document.getElementById('result-text').textContent = data.prompt;
            document.getElementById('result-panel').style.display = 'block';
            limitData.count++;
            localStorage.setItem('fishka_limit', JSON.stringify(limitData));
            updateLimitUI();
            toast("Done");
        } else {
            toast("Error: " + (data.error || "Unknown"));
        }
    } catch (e) {
        toast(e.message);
    } finally {
        document.getElementById('loader').style.display = 'none';
    }
}

function copyResult() {
    const text = document.getElementById('result-text').textContent;
    navigator.clipboard.writeText(text);
    toast("Copied to clipboard");
}

async function shareResult() {
    const text = document.getElementById('result-text').textContent;
    if (!text) return;
    await fetch('/api/gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ prompt: text })
    });
    toast("Published");
}

async function loadGallery() {
    const grid = document.getElementById('gallery-list');
    try {
        const res = await fetch('/api/gallery');
        const data = await res.json();
        if (data.items.length === 0) {
            grid.innerHTML = '<div style="color:var(--text-muted); font-size:13px;">Gallery is empty</div>';
            return;
        }
        grid.innerHTML = data.items.map(item => `
            <div class="gallery-card">
                <div class="gallery-text">${item.prompt}</div>
                <div class="gallery-meta">
                    <span>${item.date}</span>
                    <button class="gallery-btn" onclick="copyFromGallery('${item.prompt.replace(/'/g, "\\'")}')">Use</button>
                </div>
            </div>
        `).join('');
    } catch(e) {
        grid.innerHTML = '<div style="color:var(--text-muted); font-size:13px;">Error loading</div>';
    }
}

function copyFromGallery(text) {
    document.getElementById('prompt').value = text;
    switchTab('generator');
    toast("Moved to editor");
}

function getRandomIdea() {
    const ideas = [
        "Futuristic city overgrown with cherry blossoms",
        "Miniature house inside a glass planet",
        "Space train speeding through aurora borealis",
        "Fox in a trench coat on the streets of old Tokyo"
    ];
    document.getElementById('prompt').value = ideas[Math.floor(Math.random() * ideas.length)];
}

/* ADMIN FUNCTIONS */
async function loadAdminStats() {
    try {
        const res = await fetch('/api/admin/stats', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
        });
        const data = await res.json();
        if (data.users !== undefined) {
            document.getElementById('adm-stat-users').textContent = data.users;
            document.getElementById('adm-stat-gens').textContent = data.generations;
            document.getElementById('adm-stat-gal').textContent = data.gallery_count;
        }
    } catch(e) {
        toast("Ошибка загрузки статистики");
    }
}

async function adminClearGallery() {
    if (!confirm("Очистить всю галерею?")) return;
    try {
        const res = await fetch('/api/admin/clear_gallery', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
        });
        const data = await res.json();
        if (data.success) {
            toast("Галерея очищена");
            loadAdminStats();
        }
    } catch(e) {
        toast("Ошибка выполнения");
    }
}

async function adminBroadcast() {
    const txt = document.getElementById('broadcast-msg').value.trim();
    if (!txt) return toast("Введите текст");
    try {
        const res = await fetch('/api/admin/broadcast', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, text: txt })
        });
        const data = await res.json();
        if (data.success) {
            toast("Рассылка отправлена (" + data.sent + " чел)");
            document.getElementById('broadcast-msg').value = '';
        } else {
            toast(data.error || "Ошибка рассылки");
        }
    } catch(e) {
        toast("Ошибка сети");
    }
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

@app.route("/")
def index(): 
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "cinematic")).strip()
    user_id = data.get("user_id")
    
    if user_id:
        STATS["unique_users"].add(user_id)

    if not idea: return jsonify(error="Empty idea"), 400
    
    system_prompt = f"You are an expert AI prompt engineer. Rewrite the user's idea into a highly detailed English prompt. Style: {style}. Return ONLY the final prompt, no explanations."
    encoded_system = urllib.parse.quote(system_prompt)
    encoded_idea = urllib.parse.quote(idea)
    
    api_url = f"https://text.pollinations.ai/{encoded_idea}?model=openai&system={encoded_system}"
    
    try:
        resp = requests.get(api_url, timeout=20)
        if resp.status_code == 200:
            enhanced = resp.text.strip().replace('"', '').replace("'", "")
            STATS["total_generations"] += 1
            return jsonify(prompt=enhanced)
        return jsonify(error=f"API Error: {resp.status_code}"), 502
    except Exception as e:
        return jsonify(error=f"Network Error: {str(e)}"), 502

@app.route("/api/gallery", methods=["GET"])
def get_gallery(): 
    return jsonify(items=PUBLIC_GALLERY)

@app.route("/api/gallery", methods=["POST"])
def add_gallery():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if prompt:
        PUBLIC_GALLERY.insert(0, {"prompt": prompt, "date": datetime.now().strftime("%d.%m %H:%M")})
        if len(PUBLIC_GALLERY) > MAX_GALLERY_SIZE: PUBLIC_GALLERY.pop()
    return jsonify(success=True)

# ADMIN API ENDPOINTS
@app.route("/api/admin/stats", methods=["POST"])
def admin_stats():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    return jsonify(
        users=len(STATS["unique_users"]),
        generations=STATS["total_generations"],
        gallery_count=len(PUBLIC_GALLERY)
    )

@app.route("/api/admin/clear_gallery", methods=["POST"])
def admin_clear_gallery():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    PUBLIC_GALLERY.clear()
    return jsonify(success=True)

@app.route("/api/admin/broadcast", methods=["POST"])
def admin_broadcast():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify(error="Empty text"), 400
    
    sent = 0
    for uid in list(STATS["unique_users"]):
        try:
            bot.send_message(uid, f"📢 **Сообщение от администрации:**\n\n{text}", parse_mode="Markdown")
            sent += 1
        except Exception:
            pass
    return jsonify(success=True, sent=sent)

# TELEGRAM BOT HANDLERS
@bot.message_handler(commands=["start"])
def send_welcome(message):
    STATS["unique_users"].add(message.from_user.id)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Open Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(message.chat.id, "Welcome to Fishka Studio", reply_markup=markup)

@bot.message_handler(commands=["admin"])
def admin_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ Доступ запрещен!")
        return
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"))
    markup.add(InlineKeyboardButton("🗑 Очистить галерею", callback_data="admin_clear_gal"))
    markup.add(InlineKeyboardButton("🚀 Открыть WebApp (Админ)", web_app=WebAppInfo(url=f"{PUBLIC_URL}?admin=1")))
    bot.send_message(message.chat.id, "👑 **Панель Администратора**\nВыберите действие:", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_callback(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "⛔ Отказано в доступе", show_alert=True)
        return
    
    if call.data == "admin_stats":
        msg = f"📊 **Статистика Fishka Studio**\n\n" \
              f"👥 Пользователей в базе: {len(STATS['unique_users'])}\n" \
              f"⚡ Всего генераций: {STATS['total_generations']}\n" \
              f"🖼 Элементов в галерее: {len(PUBLIC_GALLERY)}"
        bot.send_message(call.message.chat.id, msg, parse_mode="Markdown")
        bot.answer_callback_query(call.id)
    elif call.data == "admin_clear_gal":
        PUBLIC_GALLERY.clear()
        bot.send_message(call.message.chat.id, "✅ Галерея очищена!")
        bot.answer_callback_query(call.id)

def run_bot():
    bot.infinity_polling(skip_pending=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
