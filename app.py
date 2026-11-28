"""
FISHKA STUDIO — Telegram Mini App (with Admin, Stars Monetization & Referral System)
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
#    "invited_refs": [],
#    "referrer_id": None,
#    "created_at": datetime
# }

STATS = {
    "total_generations": 0,
    "total_stars_earned": 0,
    "recent_logs": []
}

def get_or_create_user(user_id):
    user_id = int(user_id)
    if user_id not in USERS_DB:
        USERS_DB[user_id] = {
            "is_vip": False,
            "bonus_generations": 0,
            "invited_refs": [],
            "referrer_id": None,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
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
.vip-badge { font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600; background: var(--gold); color: #000; padding: 2px 6px; border-radius: 4px; text-transform: uppercase; }
.regular-badge { font-size: 11px; background: var(--accent-dim); color: var(--accent); padding: 2px 6px; border-radius: 4px; }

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

/* Loader */
.loader { display: none; text-align: center; padding: 20px 0; }
.spinner { width: 20px; height: 20px; margin: 0 auto 12px; border: 2px solid var(--border); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.loader span { font-size: 12px; color: var(--text-muted); }

/* Result */
.result-panel { display: none; }
.result-text { font-family: 'JetBrains Mono', monospace; font-size: 13px; line-height: 1.6; background: var(--bg); padding: 14px; border: 1px solid var(--border); border-radius: 6px; margin-bottom: 14px; white-space: pre-wrap; word-break: break-word; }

/* Gallery & Logs */
.gallery-grid { display: grid; gap: 12px; }
.gallery-card { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 14px; }
.gallery-text { font-size: 13px; line-height: 1.5; margin-bottom: 10px; color: var(--text); }
.gallery-meta { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--text-muted); }
.gallery-btn { font-weight: 600; color: var(--accent); padding: 4px 8px; border: 1px solid var(--accent-dim); border-radius: 4px; }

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
            <div style="font-weight:600; font-size:13px;" id="user-ref-count">0 чел. (+0 бонусов)</div>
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
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Получите **безлимитные генерации** без дневных ограничений и приоритетный сервер.</p>
            <button class="btn-gold" onclick="buyVipStars()">Купить VIP статус (50 Telegram Stars ⭐)</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>👥 Реферальная программа</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Приглашайте друзей и получайте **+5 дополнительных генераций** за каждого!</p>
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
            
            <button class="btn-secondary" onclick="loadAdminStats()">Обновить статистику</button>
            <button class="btn-danger" onclick="adminClearGallery()">Очистить галерею</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Управление баннером</h2></div>
            <input type="text" id="banner-input" placeholder="Введите текст объявлений..." style="margin-bottom:10px;">
            <button class="btn-primary" onclick="adminSetBanner()">Обновить баннер</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Выдать VIP по Telegram ID</h2></div>
            <input type="text" id="grant-vip-id" placeholder="Telegram ID пользователя" style="margin-bottom:10px;">
            <button class="btn-gold" onclick="adminGrantVip()">Выдать VIP</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Рассылка пользователям</h2></div>
            <textarea id="broadcast-msg" style="min-height:70px; margin-bottom:10px;" placeholder="Текст сообщения..."></textarea>
            <button class="btn-primary" onclick="adminBroadcast()">Отправить рассылку</button>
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

function toggleTheme() {
    const b = document.body;
    const isDark = b.getAttribute('data-theme') === 'dark';
    b.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? 'Light' : 'Dark';
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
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

function copyRefLink() {
    const link = document.getElementById('ref-link-input').value;
    navigator.clipboard.writeText(link);
    toast("Реф-ссылка скопирована!");
}

function buyVipStars() {
    tg?.sendData(JSON.stringify({ action: "buy_vip" }));
    toast("Запрос на покупку отправлен в бот!");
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
            document.getElementById('adm-stat-stars').textContent = data.stars + ' ⭐';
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
}

async function adminClearGallery() {
    if (!confirm("Очистить всю галерею?")) return;
    await fetch('/api/admin/clear_gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
    });
    toast("Галерея очищена");
}

async function adminBroadcast() {
    const txt = document.getElementById('broadcast-msg').value.trim();
    if (!txt) return toast("Введите текст");
    const res = await fetch('/api/admin/broadcast', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, text: txt })
    });
    const data = await res.json();
    if (data.success) {
        toast("Рассылка отправлена (" + data.sent + " чел)");
        document.getElementById('broadcast-msg').value = '';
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
        used_today=0
    )

@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "cinematic")).strip()
    user_id = data.get("user_id", 0)
    
    u = get_or_create_user(user_id)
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
            STATS["recent_logs"].insert(0, {"user": user_id, "prompt": enhanced[:50] + "..."})
            if len(STATS["recent_logs"]) > 20: STATS["recent_logs"].pop()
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

# ADMIN ENDPOINTS
@app.route("/api/admin/stats", methods=["POST"])
def admin_stats():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    return jsonify(
        users=len(USERS_DB),
        generations=STATS["total_generations"],
        stars=STATS["total_stars_earned"]
    )

@app.route("/api/admin/set_banner", methods=["POST"])
def admin_set_banner():
    global GLOBAL_BANNER
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    GLOBAL_BANNER = str(data.get("banner", "")).strip()
    return jsonify(success=True)

@app.route("/api/admin/grant_vip", methods=["POST"])
def admin_grant_vip():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    target_id = int(data.get("target_id", 0))
    u = get_or_create_user(target_id)
    u["is_vip"] = True
    return jsonify(success=True)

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
    sent = 0
    for uid in USERS_DB:
        try:
            bot.send_message(uid, f"📢 **Сообщение от администрации:**\n\n{text}", parse_mode="Markdown")
            sent += 1
        except Exception:
            pass
    return jsonify(success=True, sent=sent)

# TELEGRAM BOT HANDLERS & STARS PAYMENT
@bot.message_handler(commands=["start"])
def send_welcome(message):
    uid = message.from_user.id
    user = get_or_create_user(uid)
    
    # Реферальная система
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            ref_id = int(args[1].replace("ref_", ""))
            if ref_id != uid and user["referrer_id"] is None:
                user["referrer_id"] = ref_id
                referrer = get_or_create_user(ref_id)
                referrer["invited_refs"].append(uid)
                referrer["bonus_generations"] += 5
                bot.send_message(ref_id, f"🎉 По вашей ссылке зарегистрировался новый пользователь!\nВам начислено **+5 бонусных генераций**!", parse_mode="Markdown")
        except Exception:
            pass

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Open Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    markup.add(InlineKeyboardButton("⭐ Купить VIP (50 Stars)", callback_data="buy_vip"))
    bot.send_message(message.chat.id, f"👋 Добро пожаловать в **Fishka Studio**!\n\nВаш ID: `{uid}`", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data == "buy_vip")
def send_vip_invoice(call):
    prices = [LabeledPrice(label="VIP Unlimited Access", amount=50)]
    bot.send_invoice(
        call.message.chat.id,
        title="Fishka Studio VIP Access",
        description="Бессрочный доступ к безлимитной генерации промптов в Fishka Studio",
        invoice_payload="fishka_vip_payload",
        provider_token="", # Для Telegram Stars оставляется пустым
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
    bot.send_message(message.chat.id, "🎉 Поздравляем! Вам успешно активирован **VIP доступ** с безлимитными генерациями!", parse_mode="Markdown")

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
        msg = f"📊 **Статистика Fishka Studio**\n\n" \
              f"👥 Пользователей: {len(USERS_DB)}\n" \
              f"⚡ Всего генераций: {STATS['total_generations']}\n" \
              f"⭐ Заработано звезд: {STATS['total_stars_earned']} XTR\n" \
              f"🖼 Элементов в галерее: {len(PUBLIC_GALLERY)}"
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
