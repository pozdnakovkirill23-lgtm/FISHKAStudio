"""
FISHKA STUDIO — Telegram Mini App (with Admin Logs, Photo Broadcast, Stars Monetization & Referral System)
Python 3.10+
Install: pip install flask pyTelegramBotAPI requests
"""
import os
import io
import html
import time
import threading
import logging
import urllib.parse
import requests
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LabeledPrice, PreCheckoutQuery

# CONFIG
TOKEN = os.getenv("BOT_TOKEN") or "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udWs"
PUBLIC_URL = "https://fishkastudio.onrender.com"
ADMIN_ID = 5339449228

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# Хранилище данных в памяти (Для продакшена можно подключить SQLite/PostgreSQL)
PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100

GLOBAL_BANNER = "🚀 Добро пожаловать в Fishka Studio! Создавайте лучшие промпты для нейросетей."

USERS_DB = {}
# Структура USERS_DB[user_id]:
# {
#    "is_vip": False,
#    "bonus_generations": 0,
#    "used_today": 0,
#    "last_gen_date": "YYYY-MM-DD",
#    "invited_refs": [],
#    "referrer_id": None,
#    "created_at": datetime
# }

STATS = {
    "total_generations": 0,
    "total_stars_earned": 0,
    "recent_logs": []
}
MAX_LOGS = 50


def add_log(log_type, user_id, title, details=""):
    STATS["recent_logs"].insert(0, {
        "time": datetime.now().strftime("%d.%m %H:%M:%S"),
        "type": log_type,
        "user_id": user_id,
        "title": str(title),
        "details": str(details)
    })
    if len(STATS["recent_logs"]) > MAX_LOGS:
        STATS["recent_logs"].pop()


def get_or_create_user(user_id):
    user_id = int(user_id)
    today = datetime.now().strftime("%Y-%m-%d")
    if user_id not in USERS_DB:
        USERS_DB[user_id] = {
            "is_vip": False,
            "bonus_generations": 0,
            "used_today": 0,
            "last_gen_date": today,
            "invited_refs": [],
            "referrer_id": None,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
    else:
        if USERS_DB[user_id].get("last_gen_date") != today:
            USERS_DB[user_id]["used_today"] = 0
            USERS_DB[user_id]["last_gen_date"] = today
    return USERS_DB[user_id]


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
    --gold: #FFD700;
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
    --gold: #D4AF37;
}
* { box-sizing: border-box; }
body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: 'Inter', -apple-system, sans-serif;
    font-size: 14px; line-height: 1.5; min-height: 100vh;
    padding: 16px 16px 90px; transition: background 0.3s, color 0.3s;
}
button, textarea, select, input { font-family: inherit; }
button { cursor: pointer; border: none; background: none; color: inherit; }
.app { max-width: 480px; margin: auto; }

/* Banner Announcement */
.announcement-banner {
    background: linear-gradient(135deg, rgba(217,110,42,0.2), rgba(59,34,20,0.4));
    border: 1px solid var(--accent); border-radius: 8px; padding: 10px 14px;
    font-size: 12px; font-weight: 500; color: var(--text); margin-bottom: 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
}

/* Header */
.header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; border-bottom: 1px solid var(--border); padding-bottom: 14px; }
.logo-area { display: flex; align-items: center; gap: 12px; }
.logo-mark { width: 36px; height: 36px; background: var(--accent); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 18px; border-radius: 6px; }
.logo-text h1 { margin: 0; font-size: 18px; font-weight: 600; letter-spacing: -0.5px; }
.logo-text span { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; }
.theme-btn { padding: 6px 12px; border: 1px solid var(--border); border-radius: 4px; font-size: 12px; font-weight: 500; color: var(--text); transition: 0.2s; }
.theme-btn:hover { border-color: var(--accent); }

/* User Status Bar */
.user-status-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 8px;
    padding: 12px 16px; margin-bottom: 16px; display: flex; align-items: center; justify-content: space-between;
}
.vip-badge { font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600; background: var(--gold); color: #000; padding: 2px 6px; border-radius: 4px; text-transform: uppercase; display: inline-block; }
.regular-badge { font-size: 11px; background: var(--accent-dim); color: var(--accent); padding: 2px 6px; border-radius: 4px; display: inline-block; }

/* Panels */
.panel { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 18px; margin-bottom: 16px; }
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.section-head h2 { margin: 0; font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-muted); }
.limit-badge { font-family: 'JetBrains Mono', monospace; font-size: 11px; padding: 3px 8px; background: var(--accent-dim); color: var(--accent); border-radius: 4px; }

/* Textarea & Mic */
.input-wrap { position: relative; }
textarea, input[type="text"] { width: 100%; min-height: 100px; padding: 14px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); resize: vertical; outline: none; font-size: 14px; line-height: 1.5; transition: border-color 0.2s; }
input[type="text"] { min-height: 44px; }
textarea:focus, input[type="text"]:focus { border-color: var(--accent); }
.mic-btn { position: absolute; right: 10px; bottom: 10px; padding: 6px; font-size: 14px; color: var(--text-muted); background: var(--panel); border: 1px solid var(--border); border-radius: 4px; transition: 0.2s; }
.mic-btn:hover { color: var(--accent); border-color: var(--accent); }

/* Chips */
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip { padding: 6px 12px; border: 1px solid var(--border); border-radius: 4px; font-size: 12px; font-weight: 500; color: var(--text-muted); transition: 0.2s; }
.chip:hover { border-color: var(--text-muted); }
.chip.active { border-color: var(--accent); color: var(--accent); background: var(--accent-dim); }

/* Controls */
select { width: 100%; padding: 12px 14px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); outline: none; appearance: none; font-size: 14px; margin-bottom: 14px; }
.btn-primary { width: 100%; padding: 13px; background: var(--accent); color: #fff; border-radius: 6px; font-weight: 600; font-size: 14px; transition: background 0.2s; }
.btn-primary:hover { background: var(--accent-hover); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { width: 100%; padding: 13px; background: transparent; border: 1px solid var(--border); border-radius: 6px; font-weight: 600; font-size: 14px; color: var(--text); margin-top: 10px; transition: 0.2s; }
.btn-secondary:hover { border-color: var(--accent); color: var(--accent); }
.btn-gold { width: 100%; padding: 13px; background: linear-gradient(135deg, #FFD700, #FFA500); color: #000; border-radius: 6px; font-weight: 700; font-size: 14px; transition: opacity 0.2s; margin-top: 10px; }
.btn-gold:hover { opacity: 0.9; }
.btn-danger { width: 100%; padding: 13px; background: var(--danger); color: #fff; border-radius: 6px; font-weight: 600; font-size: 14px; margin-top: 10px; }

/* File upload in Broadcast */
.file-upload-box {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--bg); border: 1px dashed var(--border); border-radius: 6px;
    padding: 10px 12px; margin-bottom: 10px; font-size: 12px; color: var(--text-muted);
}
.file-upload-btn {
    padding: 6px 12px; background: var(--accent-dim); color: var(--accent);
    border-radius: 4px; font-weight: 600; font-size: 12px; cursor: pointer;
}
.preview-img-wrap {
    display: none; position: relative; margin-bottom: 10px;
}
.preview-img-wrap img {
    width: 100%; max-height: 180px; object-fit: cover; border-radius: 6px; border: 1px solid var(--border);
}
.preview-remove-btn {
    position: absolute; top: 6px; right: 6px; background: rgba(0,0,0,0.75);
    color: #fff; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: 600;
}

/* Loader */
.loader { display: none; text-align: center; padding: 20px 0; }
.spinner { width: 20px; height: 20px; margin: 0 auto 12px; border: 2px solid var(--border); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.loader span { font-size: 12px; color: var(--text-muted); }

/* Result */
.result-panel { display: none; }
.result-text { font-family: 'JetBrains Mono', monospace; font-size: 13px; line-height: 1.6; background: var(--bg); padding: 14px; border: 1px solid var(--border); border-radius: 6px; margin-bottom: 14px; white-space: pre-wrap; word-break: break-word; }

/* Gallery & Logs */
.gallery-grid { display: grid; gap: 10px; }
.gallery-card { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 14px; }
.gallery-text { font-size: 13px; line-height: 1.5; margin-bottom: 10px; color: var(--text); word-break: break-word; }
.gallery-meta { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--text-muted); }
.gallery-btn { font-weight: 600; color: var(--accent); padding: 4px 8px; border: 1px solid var(--accent-dim); border-radius: 4px; }

.logs-container { max-height: 320px; overflow-y: auto; display: grid; gap: 8px; padding-right: 2px; }
.log-item { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 10px 12px; font-size: 12px; }
.log-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--text-muted); }
.log-type { padding: 2px 6px; border-radius: 3px; font-weight: 600; background: var(--accent-dim); color: var(--accent); }
.log-title { font-weight: 500; color: var(--text); word-break: break-word; }
.log-details { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--text-muted); margin-top: 4px; word-break: break-word; }

/* Admin Stats Cards */
.admin-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px; }
.admin-card { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 12px; text-align: center; }
.admin-card-val { font-size: 16px; font-weight: 600; color: var(--accent); font-family: 'JetBrains Mono', monospace; }
.admin-card-lbl { font-size: 10px; color: var(--text-muted); text-transform: uppercase; margin-top: 4px; }

/* Bottom Nav */
.nav { position: fixed; bottom: 0; left: 0; right: 0; background: var(--panel); border-top: 1px solid var(--border); display: flex; justify-content: center; z-index: 100; }
.nav-item { flex: 1; max-width: 120px; padding: 14px 0; text-align: center; font-size: 11px; font-weight: 600; color: var(--text-muted); border-bottom: 2px solid transparent; transition: 0.2s; }
.nav-item.active { color: var(--accent); border-bottom-color: var(--accent); }

/* Toast */
.toast { position: fixed; left: 50%; bottom: 85px; transform: translate(-50%, 20px); opacity: 0; pointer-events: none; background: var(--text); color: var(--bg); padding: 10px 18px; border-radius: 4px; font-size: 13px; font-weight: 500; transition: 0.3s; z-index: 100; }
.toast.show { opacity: 1; transform: translate(-50%, 0); }
</style>
</head>
<body data-theme="dark">
<div class="app">
    <!-- Announcement Banner -->
    <div id="banner-area" class="announcement-banner" style="display:none;">
        <span id="banner-text"></span>
        <button onclick="document.getElementById('banner-area').style.display='none'" style="font-weight:bold;">✕</button>
    </div>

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

    <!-- User Profile Bar -->
    <div class="user-status-card">
        <div>
            <div style="font-size:12px; color:var(--text-muted);">Статус аккаунта</div>
            <div id="user-status-badge" class="regular-badge">Standard</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:12px; color:var(--text-muted);">Бонусы / Рефералы</div>
            <div style="font-weight:600; font-size:13px;" id="user-ref-count">0 чел. (+0 бон.)</div>
        </div>
    </div>

    <!-- TAB 1: GENERATOR -->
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

    <!-- TAB 2: GALLERY -->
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

    <!-- TAB 3: PROFILE / REFS & MONETIZATION -->
    <div id="tab-profile" style="display:none;">
        <div class="panel">
            <div class="section-head"><h2>⭐ Подписка VIP</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Получите <b>безлимитные генерации</b> без дневных ограничений и приоритетный сервер.</p>
            <button class="btn-gold" onclick="buyVipStars()">Купить VIP статус (50 Telegram Stars ⭐)</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>👥 Реферальная программа</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Приглашайте друзей и получайте <b>+5 дополнительных генераций</b> за каждого!</p>
            <input type="text" id="ref-link-input" readonly value="Загрузка ссылки..." style="margin-bottom:10px;">
            <button class="btn-primary" onclick="copyRefLink()">Скопировать реф-ссылку</button>
        </div>
    </div>

    <!-- TAB 4: ADMIN CONTROL -->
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
                    <div class="admin-card-val" id="adm-stat-stars">0 ⭐</div>
                    <div class="admin-card-lbl">Звезды</div>
                </div>
            </div>

            <button class="btn-secondary" onclick="loadAdminStats()">Обновить статистику и логи</button>
            <button class="btn-danger" onclick="adminClearGallery()">Очистить галерею</button>
        </div>

        <div class="panel">
            <div class="section-head">
                <h2>Рассылка (Текст + Фото)</h2>
            </div>
            <textarea id="broadcast-msg" style="min-height:80px; margin-bottom:10px;" placeholder="Введите текст или подпись к фото..."></textarea>

            <div class="file-upload-box">
                <span id="broadcast-file-name">Фото не выбрано</span>
                <label class="file-upload-btn">
                    📷 Выбрать фото
                    <input type="file" id="broadcast-photo" accept="image/*" style="display:none;" onchange="handlePhotoSelect(this)">
                </label>
            </div>

            <div class="preview-img-wrap" id="broadcast-preview-wrap">
                <img id="broadcast-preview-img" src="" alt="Preview">
                <button class="preview-remove-btn" onclick="clearBroadcastPhoto()">✕ Убрать фото</button>
            </div>

            <input type="text" id="broadcast-photo-url" placeholder="Или вставьте ссылку на фото (необязательно)" style="margin-bottom:10px;">
            <button class="btn-primary" id="btn-broadcast" onclick="adminBroadcast()">Отправить рассылку</button>
        </div>

        <div class="panel">
            <div class="section-head">
                <h2>Логи активности</h2>
                <button style="font-size:12px; color:var(--accent); font-weight:600;" onclick="loadAdminStats()">Обновить</button>
            </div>
            <div class="logs-container" id="admin-logs-list">
                <div style="color:var(--text-muted); font-size:12px;">Логов пока нет...</div>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Управление баннером</h2></div>
            <input type="text" id="banner-input" placeholder="Введите текст объявления..." style="margin-bottom:10px;">
            <button class="btn-primary" onclick="adminSetBanner()">Обновить баннер</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Выдать VIP по Telegram ID</h2></div>
            <input type="text" id="grant-vip-id" placeholder="Telegram ID пользователя" style="margin-bottom:10px;">
            <button class="btn-gold" onclick="adminGrantVip()">Выдать VIP</button>
        </div>
    </div>
</div>

<div class="nav">
    <button class="nav-item active" id="nav-gen" onclick="switchTab('generator')">Генератор</button>
    <button class="nav-item" id="nav-gal" onclick="switchTab('gallery')">Галерея</button>
    <button class="nav-item" id="nav-prof" onclick="switchTab('profile')">Профиль</button>
    <button class="nav-item" id="nav-adm" style="display:none;" onclick="switchTab('admin')">Админ</button>
</div>

<div class="toast" id="toast"></div>

<script>
const tg = window.Telegram?.WebApp;
tg?.ready();
tg?.expand();

const ADMIN_ID = 5339449228;
const currentUserId = tg?.initDataUnsafe?.user?.id || 0;

if (currentUserId === ADMIN_ID || window.location.search.includes('admin=1')) {
    document.getElementById('nav-adm').style.display = 'block';
}

function escapeHtml(text) {
    return String(text || '')
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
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

let isVipUser = false;
let userBonusCount = 0;
let userLimitLeft = 25;

async function loadUserData() {
    try {
        const res = await fetch(`/api/user_info?user_id=${currentUserId}`);
        const data = await res.json();

        if (data.banner) {
            document.getElementById('banner-area').style.display = 'flex';
            document.getElementById('banner-text').textContent = data.banner;
        }

        isVipUser = data.is_vip;
        userBonusCount = data.bonus_generations;

        const badge = document.getElementById('user-status-badge');
        if (isVipUser) {
            badge.className = 'vip-badge';
            badge.textContent = 'VIP UNLIMITED';
            document.getElementById('limit-text').textContent = '∞ UNLIMITED';
        } else {
            badge.className = 'regular-badge';
            badge.textContent = 'Standard';
            userLimitLeft = 25 + userBonusCount - data.used_today;
            document.getElementById('limit-text').textContent = Math.max(0, userLimitLeft) + ' / ' + (25 + userBonusCount);
        }

        document.getElementById('user-ref-count').textContent = `${data.ref_count} чел. (+${userBonusCount} бон.)`;
        document.getElementById('ref-link-input').value = `https://t.me/FishkaPromt_bot?start=ref_${currentUserId}`;
    } catch(e) {}
}
loadUserData();

function switchTab(tab) {
    document.getElementById('tab-generator').style.display = tab === 'generator' ? 'block' : 'none';
    document.getElementById('tab-gallery').style.display = tab === 'gallery' ? 'block' : 'none';
    document.getElementById('tab-profile').style.display = tab === 'profile' ? 'block' : 'none';
    document.getElementById('tab-admin').style.display = tab === 'admin' ? 'block' : 'none';

    document.getElementById('nav-gen').classList.toggle('active', tab === 'generator');
    document.getElementById('nav-gal').classList.toggle('active', tab === 'gallery');
    document.getElementById('nav-prof').classList.toggle('active', tab === 'profile');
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

        const data = await res.json();
        if (data.prompt) {
            document.getElementById('result-text').textContent = data.prompt;
            document.getElementById('result-panel').style.display = 'block';
            loadUserData();
            toast("Done");
        } else {
            toast("Ошибка: " + (data.error || "Превышен лимит"));
        }
    } catch (e) {
        toast("Ошибка выполнения запроса");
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
        body: JSON.stringify({ prompt: text, user_id: currentUserId })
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
        grid.innerHTML = data.items.map((item, idx) => `
            <div class="gallery-card">
                <div class="gallery-text">${escapeHtml(item.prompt)}</div>
                <div class="gallery-meta">
                    <span>${escapeHtml(item.date)}</span>
                    <button class="gallery-btn" onclick="copyFromGalleryIndex(${idx})">Use</button>
                </div>
            </div>
        `).join('');
        window._galleryItems = data.items;
    } catch(e) {
        grid.innerHTML = '<div style="color:var(--text-muted); font-size:13px;">Error loading</div>';
    }
}

function copyFromGalleryIndex(idx) {
    const item = window._galleryItems?.[idx];
    if (!item) return;
    document.getElementById('prompt').value = item.prompt;
    switchTab('generator');
    toast("Moved to editor");
}

function copyRefLink() {
    const link = document.getElementById('ref-link-input').value;
    navigator.clipboard.writeText(link);
    toast("Реф-ссылка скопирована!");
}

async function buyVipStars() {
    try {
        const res = await fetch('/api/buy_vip', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ user_id: currentUserId })
        });
        const data = await res.json();
        if (data.invoice_url && tg?.openInvoice) {
            tg.openInvoice(data.invoice_url, function(status) {
                if (status === 'paid') {
                    toast("VIP статус активирован!");
                    loadUserData();
                }
            });
        } else if (data.sent_to_bot) {
            toast("Счет на оплату отправлен в чат с ботом!");
        } else {
            toast(data.error || "Ошибка создания счета");
        }
    } catch(e) {
        toast("Ошибка подключения");
    }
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
function handlePhotoSelect(input) {
    const file = input.files && input.files[0];
    if (!file) {
        clearBroadcastPhoto();
        return;
    }
    document.getElementById('broadcast-file-name').textContent = file.name;
    const reader = new FileReader();
    reader.onload = function(e) {
        document.getElementById('broadcast-preview-img').src = e.target.result;
        document.getElementById('broadcast-preview-wrap').style.display = 'block';
    };
    reader.readAsDataURL(file);
}

function clearBroadcastPhoto() {
    document.getElementById('broadcast-photo').value = '';
    document.getElementById('broadcast-file-name').textContent = 'Фото не выбрано';
    document.getElementById('broadcast-preview-wrap').style.display = 'none';
    document.getElementById('broadcast-preview-img').src = '';
}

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
            document.getElementById('adm-stat-stars').textContent = data.stars + ' ⭐';
        }
        const logsEl = document.getElementById('admin-logs-list');
        if (data.logs && data.logs.length > 0) {
            logsEl.innerHTML = data.logs.map(log => `
                <div class="log-item">
                    <div class="log-head">
                        <span class="log-type">${escapeHtml(log.type)}</span>
                        <span>ID: ${escapeHtml(log.user_id)} • ${escapeHtml(log.time)}</span>
                    </div>
                    <div class="log-title">${escapeHtml(log.title)}</div>
                    ${log.details ? `<div class="log-details">${escapeHtml(log.details)}</div>` : ''}
                </div>
            `).join('');
        } else {
            logsEl.innerHTML = '<div style="color:var(--text-muted); font-size:12px;">Логов пока нет...</div>';
        }
    } catch(e) {
        toast("Ошибка загрузки статистики");
    }
}

async function adminSetBanner() {
    const banner = document.getElementById('banner-input').value;
    await fetch('/api/admin/set_banner', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, banner: banner })
    });
    toast("Баннер обновлен!");
    loadUserData();
}

async function adminGrantVip() {
    const uid = document.getElementById('grant-vip-id').value;
    if (!uid) return toast("Введите Telegram ID");
    await fetch('/api/admin/grant_vip', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, target_id: uid })
    });
    toast("VIP выдан пользователю " + uid);
    loadAdminStats();
}

async function adminClearGallery() {
    if (!confirm("Очистить всю галерею?")) return;
    await fetch('/api/admin/clear_gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
    });
    toast("Галерея очищена");
    loadAdminStats();
}

async function adminBroadcast() {
    const txt = document.getElementById('broadcast-msg').value.trim();
    const photoInput = document.getElementById('broadcast-photo');
    const photoFile = photoInput.files && photoInput.files[0];
    const photoUrl = document.getElementById('broadcast-photo-url').value.trim();

    if (!txt && !photoFile && !photoUrl) {
        return toast("Введите текст или прикрепите фото");
    }

    const btn = document.getElementById('btn-broadcast');
    btn.disabled = true;
    btn.textContent = "Отправка...";

    try {
        const formData = new FormData();
        formData.append('admin_id', currentUserId || ADMIN_ID);
        formData.append('text', txt);
        formData.append('photo_url', photoUrl);
        if (photoFile) {
            formData.append('photo', photoFile);
        }

        const res = await fetch('/api/admin/broadcast', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data.success) {
            toast(`Рассылка отправлена (${data.sent} чел.)`);
            document.getElementById('broadcast-msg').value = '';
            document.getElementById('broadcast-photo-url').value = '';
            clearBroadcastPhoto();
            loadAdminStats();
        } else {
            toast(data.error || "Ошибка рассылки");
        }
    } catch(e) {
        toast("Ошибка отправки рассылки");
    } finally {
        btn.disabled = false;
        btn.textContent = "Отправить рассылку";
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


@app.route("/api/user_info", methods=["GET"])
def get_user_info():
    uid = request.args.get("user_id", 0)
    u = get_or_create_user(uid)
    return jsonify(
        is_vip=u["is_vip"],
        bonus_generations=u["bonus_generations"],
        ref_count=len(u["invited_refs"]),
        banner=GLOBAL_BANNER,
        used_today=u["used_today"]
    )


@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "cinematic")).strip()
    user_id = int(data.get("user_id") or 0)

    u = get_or_create_user(user_id)
    if not idea:
        return jsonify(error="Empty idea"), 400

    daily_limit = 25 + u["bonus_generations"]
    if not u["is_vip"] and u["used_today"] >= daily_limit:
        return jsonify(error="Дневной лимит исчерпан. Пригласите друзей или купите VIP!"), 403

    system_prompt = f"You are an expert AI prompt engineer. Rewrite the user's idea into a highly detailed English prompt. Style: {style}. Return ONLY the final prompt, no explanations."
    encoded_system = urllib.parse.quote(system_prompt)
    encoded_idea = urllib.parse.quote(idea)

    api_url = f"https://text.pollinations.ai/{encoded_idea}?model=openai&system={encoded_system}"

    try:
        resp = requests.get(api_url, timeout=20)
        if resp.status_code == 200:
            enhanced = resp.text.strip().replace('"', '').replace("'", "")
            STATS["total_generations"] += 1
            u["used_today"] += 1
            add_log("GEN", user_id, f"[{style}] Идея: {idea[:80]}", f"Промпт: {enhanced[:120]}")
            return jsonify(prompt=enhanced)
        add_log("ERR", user_id, f"API Error {resp.status_code}", idea[:80])
        return jsonify(error=f"API Error: {resp.status_code}"), 502
    except Exception as e:
        add_log("ERR", user_id, "Network Error", str(e)[:100])
        return jsonify(error=f"Network Error: {str(e)}"), 502


@app.route("/api/gallery", methods=["GET"])
def get_gallery():
    return jsonify(items=PUBLIC_GALLERY)


@app.route("/api/gallery", methods=["POST"])
def add_gallery():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    user_id = data.get("user_id", 0)
    if prompt:
        PUBLIC_GALLERY.insert(0, {"prompt": prompt, "date": datetime.now().strftime("%d.%m %H:%M")})
        if len(PUBLIC_GALLERY) > MAX_GALLERY_SIZE:
            PUBLIC_GALLERY.pop()
        add_log("GAL", user_id, "Публикация в галерею", prompt[:100])
    return jsonify(success=True)


@app.route("/api/buy_vip", methods=["POST"])
def api_buy_vip():
    data = request.get_json(silent=True) or {}
    user_id = int(data.get("user_id") or 0)
    if not user_id:
        return jsonify(error="Откройте приложение через Telegram"), 400

    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/createInvoiceLink",
            json={
                "title": "Fishka Studio VIP Access",
                "description": "Бессрочный доступ к безлимитной генерации промптов в Fishka Studio",
                "payload": f"fishka_vip_{user_id}",
                "provider_token": "",
                "currency": "XTR",
                "prices": [{"label": "VIP Unlimited Access", "amount": 50}]
            },
            timeout=10
        ).json()
        if resp.get("ok") and resp.get("result"):
            return jsonify(invoice_url=resp["result"])
    except Exception:
        pass

    try:
        prices = [LabeledPrice(label="VIP Unlimited Access", amount=50)]
        bot.send_invoice(
            user_id,
            title="Fishka Studio VIP Access",
            description="Бессрочный доступ к безлимитной генерации промптов в Fishka Studio",
            invoice_payload=f"fishka_vip_{user_id}",
            provider_token="",
            currency="XTR",
            prices=prices
        )
        return jsonify(sent_to_bot=True)
    except Exception as e:
        return jsonify(error=str(e)), 500


# ADMIN ENDPOINTS
@app.route("/api/admin/stats", methods=["POST"])
def admin_stats():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    return jsonify(
        users=len(USERS_DB),
        generations=STATS["total_generations"],
        stars=STATS["total_stars_earned"],
        logs=STATS["recent_logs"]
    )


@app.route("/api/admin/set_banner", methods=["POST"])
def admin_set_banner():
    global GLOBAL_BANNER
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    GLOBAL_BANNER = str(data.get("banner", "")).strip()
    add_log("ADMIN", ADMIN_ID, "Обновлен баннер", GLOBAL_BANNER or "(удален)")
    return jsonify(success=True)


@app.route("/api/admin/grant_vip", methods=["POST"])
def admin_grant_vip():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    target_id = int(data.get("target_id", 0))
    u = get_or_create_user(target_id)
    u["is_vip"] = True
    add_log("VIP", target_id, "VIP выдан администратором")
    return jsonify(success=True)


@app.route("/api/admin/clear_gallery", methods=["POST"])
def admin_clear_gallery():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    PUBLIC_GALLERY.clear()
    add_log("ADMIN", ADMIN_ID, "Галерея очищена")
    return jsonify(success=True)


@app.route("/api/admin/broadcast", methods=["POST"])
def admin_broadcast():
    if request.content_type and "multipart/form-data" in request.content_type:
        admin_id = int(request.form.get("admin_id", 0))
        text = str(request.form.get("text", "")).strip()
        photo_url = str(request.form.get("photo_url", "")).strip()
        photo_file = request.files.get("photo")
    else:
        data = request.get_json(silent=True) or {}
        admin_id = int(data.get("admin_id", 0))
        text = str(data.get("text", "")).strip()
        photo_url = str(data.get("photo_url", "")).strip()
        photo_file = None

    if admin_id != ADMIN_ID:
        return jsonify(error="Access denied"), 403

    photo_bytes = None
    photo_name = "photo.jpg"
    if photo_file and photo_file.filename:
        photo_bytes = photo_file.read()
        photo_name = photo_file.filename

    if not text and not photo_bytes and not photo_url:
        return jsonify(error="Пустая рассылка"), 400

    formatted_html = f"<b>📢 Сообщение от администрации:</b>\n\n{html.escape(text)}" if text else None

    sent = 0
    failed = 0
    for uid in list(USERS_DB.keys()):
        try:
            if photo_bytes:
                bio = io.BytesIO(photo_bytes)
                bio.name = photo_name
                bot.send_photo(uid, bio, caption=formatted_html, parse_mode="HTML" if formatted_html else None)
            elif photo_url:
                bot.send_photo(uid, photo_url, caption=formatted_html, parse_mode="HTML" if formatted_html else None)
            else:
                bot.send_message(uid, formatted_html, parse_mode="HTML")
            sent += 1
        except Exception:
            failed += 1

    add_log(
        "BCAST",
        ADMIN_ID,
        f"Рассылка: отправлено {sent}, ошибок {failed}",
        f"Фото: {'да' if (photo_bytes or photo_url) else 'нет'} | Текст: {text[:60]}"
    )
    return jsonify(success=True, sent=sent, failed=failed)


# TELEGRAM BOT HANDLERS & STARS PAYMENT
@bot.message_handler(commands=["start"])
def send_welcome(message):
    uid = message.from_user.id
    user = get_or_create_user(uid)

    # Реферальная система
    args = message.text.split()
    ref_info = ""
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            ref_id = int(args[1].replace("ref_", ""))
            if ref_id != uid and user["referrer_id"] is None:
                user["referrer_id"] = ref_id
                referrer = get_or_create_user(ref_id)
                referrer["invited_refs"].append(uid)
                referrer["bonus_generations"] += 5
                ref_info = f" (по реф-ссылке {ref_id})"
                bot.send_message(
                    ref_id,
                    "🎉 По вашей ссылке зарегистрировался новый пользователь!\nВам начислено **+5 бонусных генераций**!",
                    parse_mode="Markdown"
                )
        except Exception:
            pass

    add_log("START", uid, f"Запуск бота @{message.from_user.username or 'без_ника'}{ref_info}")

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Open Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        f"👋 Добро пожаловать в **Fishka Studio**!\n\nВаш ID: `{uid}`",
        reply_markup=markup,
        parse_mode="Markdown"
    )


@bot.callback_query_handler(func=lambda call: call.data == "buy_vip")
def send_vip_invoice(call):
    prices = [LabeledPrice(label="VIP Unlimited Access", amount=50)]
    bot.send_invoice(
        call.message.chat.id,
        title="Fishka Studio VIP Access",
        description="Бессрочный доступ к безлимитной генерации промптов в Fishka Studio",
        invoice_payload="fishka_vip_payload",
        provider_token="",
        currency="XTR",
        prices=prices
    )


@bot.pre_checkout_query_handler(func=lambda query: True)
def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@bot.message_handler(content_types=['successful_payment'])
def process_successful_payment(message):
    uid = message.from_user.id
    u = get_or_create_user(uid)
    u["is_vip"] = True
    STATS["total_stars_earned"] += 50
    add_log("VIP", uid, "Оплатил VIP за 50 Stars ⭐")
    bot.send_message(
        message.chat.id,
        "🎉 Поздравляем! Вам успешно активирован **VIP доступ** с безлимитными генерациями!",
        parse_mode="Markdown"
    )


@bot.message_handler(commands=["admin"])
def admin_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ Доступ запрещен!")
        return

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"))
    markup.add(InlineKeyboardButton("🚀 Открыть WebApp (Админ)", web_app=WebAppInfo(url=f"{PUBLIC_URL}?admin=1")))
    bot.send_message(message.chat.id, "👑 **Панель Администратора**\nВыберите действие:", reply_markup=markup, parse_mode="Markdown")


@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_callback(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "⛔ Отказано в доступе", show_alert=True)
        return

    if call.data == "admin_stats":
        msg = (
            f"📊 **Статистика Fishka Studio**\n\n"
            f"👥 Пользователей: {len(USERS_DB)}\n"
            f"⚡ Всего генераций: {STATS['total_generations']}\n"
            f"⭐ Заработано звезд: {STATS['total_stars_earned']} XTR\n"
            f"🖼 Элементов в галерее: {len(PUBLIC_GALLERY)}"
        )
        bot.send_message(call.message.chat.id, msg, parse_mode="Markdown")
        bot.answer_callback_query(call.id)


def run_bot():
    while True:
        try:
            bot.infinity_polling(timeout=20, long_polling_timeout=20, skip_pending=True)
        except Exception as e:
            logging.error(f"Polling error: {e}")
            time.sleep(3)


if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
