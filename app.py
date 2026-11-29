"""
FISHKA STUDIO — Winter Edition Engine (Parallax Snow, Music, Dual Prompt & Promo System)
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
import json
import requests
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string, send_from_directory
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LabeledPrice, PreCheckoutQuery

# CONFIG
TOKEN = os.getenv("BOT_TOKEN") or "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udW"  # Set BOT_TOKEN in hosting environment
PUBLIC_URL = "https://fishkastudio.onrender.com"
ADMIN_ID = 5339449228
VIP_PRICE_STARS = 10

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_IMAGE_MIMES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}

# DATA STORES
PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100
GLOBAL_BANNER = ""
BANNED_USERS = set()
PROMO_CODES = {}
USERS_DB = {}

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
            "used_promos": [],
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
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Playfair+Display:wght@600;700&display=swap" rel="stylesheet">
<style>
:root {
    --bg-dark: #070B14;
    --bg-panel: rgba(16, 24, 42, 0.75);
    --border-color: rgba(212, 175, 55, 0.15);
    --border-glow: rgba(212, 175, 55, 0.4);
    --text-main: #F1F5F9;
    --text-muted: #64748B;
    --gold: #D4AF37;
    --gold-bright: #F59E0B;
    --danger: #DC2626;
}
* { box-sizing: border-box; }
body {
    margin: 0; background: var(--bg-dark); color: var(--text-main);
    font-family: 'Inter', sans-serif; font-size: 14px;
    min-height: 100vh; padding: 20px 16px 100px;
    overflow-x: hidden; position: relative;
}

/* PARALLAX SNOW & AMBIENT BG */
#snow-canvas {
    position: fixed; inset: 0; width: 100%; height: 100%;
    pointer-events: none; z-index: 0; opacity: 0.75;
}
.parallax-ambient {
    position: fixed; inset: -40px;
    background: 
        radial-gradient(circle at calc(30% + var(--px, 0px)) calc(20% + var(--py, 0px)), rgba(212, 175, 55, 0.07) 0%, transparent 45%),
        radial-gradient(circle at calc(70% - var(--px, 0px)) calc(80% - var(--py, 0px)), rgba(30, 58, 138, 0.15) 0%, transparent 50%);
    pointer-events: none; z-index: -1; transition: transform 0.1s ease-out;
}

.app {
    max-width: 480px; margin: auto; position: relative; z-index: 1;
}

/* HEADER */
.header {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid rgba(255,255,255,0.06);
}
.logo-area { display: flex; align-items: center; gap: 12px; }
.logo-mark {
    width: 38px; height: 38px; background: linear-gradient(135deg, #1E293B, #0F172A);
    border: 1px solid var(--gold); border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Playfair Display', serif; font-weight: 700; color: var(--gold);
    font-size: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.5);
}
.logo-text h1 { margin: 0; font-size: 17px; font-weight: 700; font-family: 'Playfair Display', serif; letter-spacing: 0.5px; }
.logo-text span { font-size: 9px; color: var(--gold); text-transform: uppercase; letter-spacing: 2.5px; font-weight: 600; }

.header-btn {
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 8px; padding: 6px 12px; font-size: 11px; font-weight: 600;
    color: var(--text-main); cursor: pointer; transition: all 0.2s; display: flex; align-items: center; gap: 6px;
}
.header-btn.active { border-color: var(--gold); color: var(--gold); background: rgba(212, 175, 55, 0.1); }

/* USER STATUS CARD */
.user-status-card {
    background: var(--bg-panel); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.08); border-radius: 16px;
    padding: 16px 20px; margin-bottom: 20px; display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3); animation: fadeInUp 0.5s ease forwards;
}
.vip-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 10px; font-weight: 700;
    background: linear-gradient(135deg, #F59E0B, #D4AF37); color: #000;
    padding: 4px 10px; border-radius: 6px; text-transform: uppercase; letter-spacing: 1px;
}
.regular-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 10px; font-weight: 600;
    background: rgba(255,255,255,0.08); color: #94A3B8; padding: 4px 10px; border-radius: 6px; text-transform: uppercase;
}

/* PANELS & ANIMATIONS */
.panel {
    background: var(--bg-panel); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.08); border-radius: 16px;
    padding: 20px; margin-bottom: 16px; position: relative; overflow: hidden;
    box-shadow: 0 10px 30px rgba(0,0,0,0.3); animation: fadeInUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
.panel::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, var(--border-glow), transparent);
}
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.section-head h2 { margin: 0; font-size: 11px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1.5px; }
.limit-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600;
    background: rgba(212, 175, 55, 0.1); color: var(--gold); padding: 4px 10px; border-radius: 20px; border: 1px solid rgba(212, 175, 55, 0.2);
}

@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
}

/* INPUTS & TEXTAREAS */
textarea, input[type="text"], select {
    width: 100%; padding: 14px 16px; background: rgba(0,0,0,0.4); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px; color: var(--text-main); outline: none; font-size: 14px; font-family: 'Inter', sans-serif;
    transition: all 0.2s ease;
}
textarea:focus, input[type="text"]:focus, select:focus {
    border-color: var(--gold); background: rgba(0,0,0,0.6); box-shadow: 0 0 0 3px rgba(212, 175, 55, 0.1);
}
textarea { min-height: 100px; line-height: 1.6; resize: none; }
select { appearance: none; cursor: pointer; }

/* MIC BUTTON */
.input-wrap { position: relative; }
.mic-btn {
    position: absolute; right: 10px; bottom: 10px; width: 34px; height: 34px;
    background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 8px; display: flex; align-items: center; justify-content: center;
    cursor: pointer; transition: all 0.2s; color: var(--text-muted);
}
.mic-btn:hover, .mic-btn.active { color: var(--gold); border-color: var(--gold); background: rgba(212, 175, 55, 0.15); }
.mic-btn.active { animation: pulseMic 1.2s infinite alternate; }
@keyframes pulseMic { 0% { transform: scale(1); } 100% { transform: scale(1.08); } }

/* CHIPS & RATIOS */
.chips-label { font-size: 11px; color: var(--text-muted); margin-bottom: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
.chips { display: flex; gap: 8px; margin-bottom: 14px; overflow-x: auto; padding-bottom: 4px; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chip {
    white-space: nowrap; padding: 8px 14px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.1);
    background: rgba(255,255,255,0.03); font-size: 12px; font-weight: 500; color: var(--text-muted); transition: all 0.2s; cursor: pointer;
}
.chip.active { background: var(--gold); color: #000; border-color: var(--gold); font-weight: 700; box-shadow: 0 4px 15px rgba(212, 175, 55, 0.3); }

/* BUTTONS */
.btn-primary {
    width: 100%; padding: 15px; background: linear-gradient(135deg, #1E293B, #0F172A);
    border: 1px solid var(--gold); color: var(--gold); border-radius: 12px;
    font-weight: 600; font-size: 14px; letter-spacing: 0.5px; transition: all 0.2s; cursor: pointer;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
}
.btn-primary:active { transform: scale(0.98); }
.btn-secondary {
    width: 100%; padding: 14px; background: transparent; border: 1px solid rgba(255,255,255,0.1);
    color: var(--text-main); border-radius: 12px; font-weight: 500; font-size: 14px; margin-top: 10px; transition: all 0.2s; cursor: pointer;
}
.btn-secondary:active { background: rgba(255,255,255,0.05); }
.btn-gold {
    width: 100%; padding: 15px; background: linear-gradient(135deg, #F59E0B, #D4AF37);
    border: none; color: #000; border-radius: 12px; font-weight: 700; font-size: 14px; margin-top: 10px; cursor: pointer;
    box-shadow: 0 6px 20px rgba(245, 158, 11, 0.3); transition: all 0.2s;
}
.btn-gold:active { transform: scale(0.98); }
.btn-danger {
    width: 100%; padding: 14px; background: rgba(220, 38, 38, 0.15); border: 1px solid var(--danger);
    color: #EF4444; border-radius: 12px; font-weight: 600; font-size: 14px; margin-top: 10px; cursor: pointer;
}

/* DYNAMIC NAV BAR WITH SLIDER */
.nav-wrap {
    position: fixed; bottom: 0; left: 0; right: 0; background: rgba(7, 11, 20, 0.92);
    backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
    border-top: 1px solid rgba(255,255,255,0.08); z-index: 100; padding-bottom: env(safe-area-inset-bottom);
}
.nav { display: flex; justify-content: center; max-width: 480px; margin: auto; position: relative; }
.nav-slider {
    position: absolute; bottom: 0; height: 3px; background: var(--gold);
    border-radius: 3px 3px 0 0; transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    box-shadow: 0 0 12px var(--gold);
}
.nav-item {
    flex: 1; padding: 16px 0; text-align: center; font-size: 12px; font-weight: 600;
    color: var(--text-muted); transition: color 0.2s; cursor: pointer; border: none; background: none;
}
.nav-item.active { color: var(--gold); }

/* OUTPUT DUAL DISPLAY */
.output-box {
    background: rgba(0,0,0,0.4); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px;
    padding: 16px; margin-bottom: 12px;
}
.output-title { font-size: 10px; font-weight: 700; color: var(--gold); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }
.output-content { font-family: 'JetBrains Mono', monospace; font-size: 13px; line-height: 1.6; word-break: break-word; color: #E2E8F0; }

/* LOADERS & TOAST */
.loader { display: none; text-align: center; padding: 20px 0; }
.spinner { width: 24px; height: 24px; margin: 0 auto 12px; border: 2px solid rgba(255,255,255,0.1); border-top-color: var(--gold); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.toast {
    position: fixed; bottom: 85px; left: 50%; transform: translate(-50%, 20px);
    background: #1E293B; border: 1px solid rgba(255,255,255,0.15); color: #F8FAFC;
    padding: 10px 20px; border-radius: 30px; font-size: 12px; font-weight: 500;
    opacity: 0; pointer-events: none; transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1); z-index: 1000;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}
.toast.show { opacity: 1; transform: translate(-50%, 0); }

.icon { width: 16px; height: 16px; fill: currentColor; vertical-align: middle; }

.image-preview { margin:10px 0; padding:8px; border:1px solid rgba(255,255,255,.12); border-radius:12px; }
.image-preview img { display:block; max-width:100%; max-height:220px; margin:auto; border-radius:8px; object-fit:contain; }
#snow-canvas { transform: translateZ(0); }
@media (prefers-reduced-motion: reduce) { .parallax-ambient { transition:none; } }
.hidden { display: none !important; }
</style>
</head>
<body data-theme="dark">

<div class="parallax-ambient" id="parallax"></div>
<canvas id="snow-canvas"></canvas>

<div class="app">
    <!-- HEADER -->
    <header class="header">
        <div class="logo-area">
            <div class="logo-mark">F</div>
            <div class="logo-text">
                <h1>FISHKA STUDIO</h1>
                <span>WINTER ENGINE</span>
            </div>
        </div>
        <div style="display:flex; gap:8px;">
            <button class="header-btn" id="lang-btn" onclick="toggleLanguage()">RU</button>
            <button class="header-btn" id="music-btn" onclick="toggleMusic()">
                <svg class="icon" viewBox="0 0 24 24"><path d="M12 3v10.55c-.59-.34-1.27-.55-2-.55-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4V7h4V3h-6z"/></svg>
                <span>MUSIC</span>
            </button>
            <div id="ban-indicator" class="hidden" style="font-size:10px; font-weight:700; color:var(--danger); border:1px solid var(--danger); padding:4px 8px; border-radius:6px;">BANNED</div>
        </div>
    </header>

    <!-- STATUS CARD -->
    <div class="user-status-card">
        <div>
            <div style="font-size:11px; color:var(--text-muted); margin-bottom:4px; font-weight:600; text-transform:uppercase;">Account Status</div>
            <div id="user-status-badge" class="regular-badge">Standard</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:11px; color:var(--text-muted); margin-bottom:4px; font-weight:600; text-transform:uppercase;">Referrals / Bonus</div>
            <div style="font-weight:700; font-size:13px; font-family:'JetBrains Mono', monospace;" id="user-ref-count">0 (0 bonus)</div>
        </div>
    </div>

    <!-- TAB 1: GENERATOR -->
    <div id="tab-generator">
        <div class="panel">
            <div class="section-head">
                <h2>Source Concept</h2>
                <span class="limit-badge" id="limit-text">25 / 25</span>
            </div>
            <div class="input-wrap">
                <textarea id="prompt" maxlength="1200" placeholder="Type your idea or describe a scene..."></textarea>
                <button class="mic-btn" id="mic-btn" onclick="toggleVoiceInput()" title="Voice Input">
                    <svg class="icon" viewBox="0 0 24 24"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/><path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/></svg>
                </button>
            </div>

            <div style="margin-top:14px;">
                <div class="chips-label">Visual Style</div>
                <div class="chips" id="styles">
                    <div class="chip active" data-style="cinematic">Cinematic</div>
                    <div class="chip" data-style="photorealistic">Realistic</div>
                    <div class="chip" data-style="anime">Anime</div>
                    <div class="chip" data-style="fantasy">Fantasy</div>
                    <div class="chip" data-style="3d">3D Render</div>
                </div>
            </div>

            <div>
                <div class="chips-label">Aspect Ratio</div>
                <div class="chips" id="ratios">
                    <div class="chip active" data-ratio="1:1">1:1</div>
                    <div class="chip" data-ratio="9:16">9:16</div>
                    <div class="chip" data-ratio="16:9">16:9</div>
                    <div class="chip" data-ratio="4:5">4:5</div>
                    <div class="chip" data-ratio="21:9">21:9</div>
                </div>
            </div>
        </div>

        <!-- IMAGE TO PROMPT -->
        <div class="panel">
            <div class="section-head"><h2>Image to Prompt</h2></div>
            <p style="font-size:12px; color:var(--text-muted); margin-top:0;">Upload an image to reverse engineer its prompt details.</p>
            <input type="file" id="generator-image-file" accept="image/jpeg,image/png,image/webp,image/gif" hidden onchange="previewSelectedImage('generator-image-file','generator-image-preview')">
            <button class="btn-secondary" type="button" onclick="document.getElementById('generator-image-file').click()">Choose photo from device</button>
            <div id="generator-image-preview" class="image-preview hidden"></div>
            <input type="text" id="img-url-input" placeholder="Or paste Image URL..." style="margin:10px 0;">
            <button class="btn-secondary" onclick="generateFromImage()">Analyze Image & Generate Prompt</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Execution Config</h2></div>
            <select id="goal" style="margin-bottom:14px;">
                <option value="image">Image Generation Prompt</option>
                <option value="character">Character Concept Sheet</option>
                <option value="logo">Logo & Branding Design</option>
            </select>
            <button class="btn-primary" id="btn-enhance" onclick="enhancePrompt()">Generate Prompt Engine</button>
            <button class="btn-secondary" onclick="getRandomIdea()">Random Idea Preset</button>

            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span style="font-size:12px; color:var(--text-muted);">Constructing Dual Prompt...</span>
            </div>
        </div>

        <!-- DUAL OUTPUT DISPLAY -->
        <div class="panel hidden" id="result-panel">
            <div class="section-head"><h2>Generated Outputs</h2></div>
            
            <div class="output-box">
                <div class="output-title">English Prompt (Ready for AI)</div>
                <div class="output-content" id="result-text-en"></div>
            </div>

            <div class="output-box">
                <div class="output-title">Russian Translation & Details</div>
                <div class="output-content" id="result-text-ru"></div>
            </div>

            <button class="btn-primary" onclick="copyEnglishResult()">Copy English Prompt</button>
            <button class="btn-secondary" onclick="shareResult()">Publish to Public Gallery</button>
        </div>
    </div>

    <!-- TAB 2: GALLERY -->
    <div id="tab-gallery" class="hidden">
        <div class="panel">
            <div class="section-head">
                <h2>Public Gallery</h2>
                <button style="font-size:11px; color:var(--gold); background:none; border:none; font-weight:700; cursor:pointer;" onclick="loadGallery()">Refresh</button>
            </div>
            <div class="gallery-grid" id="gallery-list" style="display:grid; gap:12px;"></div>
        </div>
    </div>

    <!-- TAB 3: PROFILE -->
    <div id="tab-profile" class="hidden">
        <div class="panel">
            <div class="section-head"><h2>VIP Unlimited Access</h2></div>
            <p style="font-size:12px; color:var(--text-muted); margin-top:0; line-height:1.6;">Unlock <b>unlimited generations</b> without daily limits and priority server processing speed.</p>
            <button class="btn-gold" onclick="buyVipStars()">Purchase VIP Status (10 Stars)</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Redeem Promo Code</h2></div>
            <input type="text" id="promo-input" placeholder="Enter promo code..." style="margin-bottom:10px; text-transform:uppercase;">
            <button class="btn-primary" onclick="redeemPromo()">Activate Code</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Referral Program</h2></div>
            <p style="font-size:12px; color:var(--text-muted); margin-top:0; line-height:1.6;">Invite users and receive <b>+5 bonus generations</b> for each user!</p>
            <input type="text" id="ref-link-input" readonly value="Loading Link..." style="margin-bottom:10px;">
            <button class="btn-secondary" onclick="copyRefLink()">Copy Referral Link</button>
        </div>
    </div>

    <!-- TAB 4: ADMIN CONTROL (ID 5339449228 ONLY) -->
    <div id="tab-admin" class="hidden">
        <div class="panel">
            <div class="section-head">
                <h2>Admin Control Center</h2>
                <span class="limit-badge">ID: 5339449228</span>
            </div>
            
            <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; margin-bottom:16px;">
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:10px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold); font-family:'JetBrains Mono';" id="adm-stat-users">0</div>
                    <div style="font-size:9px; color:var(--text-muted); text-transform:uppercase;">Users</div>
                </div>
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:10px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold); font-family:'JetBrains Mono';" id="adm-stat-gens">0</div>
                    <div style="font-size:9px; color:var(--text-muted); text-transform:uppercase;">Generations</div>
                </div>
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:10px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold); font-family:'JetBrains Mono';" id="adm-stat-stars">0</div>
                    <div style="font-size:9px; color:var(--text-muted); text-transform:uppercase;">Stars</div>
                </div>
            </div>

            <button class="btn-secondary" onclick="loadAdminStats()">Refresh Admin Stats</button>
            <button class="btn-danger" onclick="adminClearGallery()">Clear Public Gallery</button>
        </div>

        <!-- PROMO CREATOR -->
        <div class="panel">
            <div class="section-head"><h2>Create Promo Code</h2></div>
            <input type="text" id="adm-promo-code" placeholder="PROMO CODE NAME" style="margin-bottom:10px; text-transform:uppercase;">
            <select id="adm-promo-type" style="margin-bottom:10px;">
                <option value="bonus">Bonus Generations (+Gens)</option>
                <option value="vip">VIP Status Grant</option>
            </select>
            <input type="text" id="adm-promo-val" placeholder="Reward Value (e.g. 10)" style="margin-bottom:10px;">
            <input type="text" id="adm-promo-uses" placeholder="Max Activations Count (e.g. 50)" style="margin-bottom:10px;">
            <button class="btn-primary" onclick="adminCreatePromo()">Create Promo Code</button>
        </div>

        <!-- BAN SYSTEM -->
        <div class="panel">
            <div class="section-head"><h2>User Ban System</h2></div>
            <input type="text" id="adm-ban-id" placeholder="Telegram User ID" style="margin-bottom:10px;">
            <div style="display:flex; gap:8px;">
                <button class="btn-danger" style="margin-top:0;" onclick="adminBanUser(true)">Ban User</button>
                <button class="btn-secondary" style="margin-top:0;" onclick="adminBanUser(false)">Unban User</button>
            </div>
        </div>

        <!-- GRANT VIP BY ID -->
        <div class="panel">
            <div class="section-head"><h2>Grant VIP Status</h2></div>
            <input type="text" id="grant-vip-id" placeholder="Telegram User ID" style="margin-bottom:10px;">
            <button class="btn-gold" onclick="adminGrantVip()">Grant VIP Status</button>
        </div>

        <!-- BROADCAST -->
        <div class="panel">
            <div class="section-head"><h2>Broadcast Message</h2></div>
            <textarea id="broadcast-msg" style="min-height:80px; margin-bottom:10px;" placeholder="Message text..."></textarea>
            <input type="file" id="broadcast-photo-file" accept="image/jpeg,image/png,image/webp,image/gif" hidden onchange="previewSelectedImage('broadcast-photo-file','broadcast-photo-preview')">
            <button class="btn-secondary" type="button" onclick="document.getElementById('broadcast-photo-file').click()">Choose notification photo</button>
            <div id="broadcast-photo-preview" class="image-preview hidden"></div>
            <input type="text" id="broadcast-photo-url" placeholder="Or optional Photo URL" style="margin:10px 0;">
            <button class="btn-primary" onclick="adminBroadcast()">Send Broadcast</button>
        </div>

        <!-- LOGS -->
        <div class="panel">
            <div class="section-head"><h2>Activity Logs</h2></div>
            <div class="logs-container" id="admin-logs-list" style="max-height:280px; overflow-y:auto; font-size:11px;"></div>
        </div>
    </div>
</div>

<!-- DYNAMIC NAV BAR -->
<div class="nav-wrap">
    <div class="nav">
        <div class="nav-slider" id="nav-slider"></div>
        <button class="nav-item active" id="nav-gen" onclick="switchTab('generator', 0)">Engine</button>
        <button class="nav-item" id="nav-gal" onclick="switchTab('gallery', 1)">Gallery</button>
        <button class="nav-item" id="nav-prof" onclick="switchTab('profile', 2)">Profile</button>
        <button class="nav-item hidden" id="nav-adm" onclick="switchTab('admin', 3)">Admin</button>
    </div>
</div>

<div class="toast" id="toast"></div>

<script>
const tg = window.Telegram?.WebApp;
tg?.ready(); tg?.expand();

const ADMIN_ID = 5339449228;
const currentUserId = tg?.initDataUnsafe?.user?.id || 0;

if (currentUserId === ADMIN_ID || window.location.search.includes('admin=1')) {
    document.getElementById('nav-adm').classList.remove('hidden');
}

/* MULTI-LAYER PARALLAX SNOW */
let mouseX = 0, mouseY = 0, targetX = 0, targetY = 0;
function moveParallax(clientX, clientY) {
    targetX = (clientX / window.innerWidth - .5) * 42;
    targetY = (clientY / window.innerHeight - .5) * 42;
}
window.addEventListener('mousemove', e => moveParallax(e.clientX, e.clientY), {passive:true});
window.addEventListener('touchmove', e => {
    if (e.touches[0]) moveParallax(e.touches[0].clientX, e.touches[0].clientY);
}, {passive:true});

const canvas = document.getElementById('snow-canvas');
const ctx = canvas.getContext('2d');
let flakes = [];
function resizeCanvas() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(window.innerWidth * dpr);
    canvas.height = Math.floor(window.innerHeight * dpr);
    canvas.style.width = window.innerWidth + 'px';
    canvas.style.height = window.innerHeight + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    initFlakes();
}
function initFlakes() {
    flakes = [];
    const count = Math.min(150, Math.floor(window.innerWidth / 5));
    for (let i=0; i<count; i++) {
        const depth = Math.random();
        flakes.push({
            x:Math.random()*window.innerWidth, y:Math.random()*window.innerHeight,
            r:.6 + depth*2.6, speed:.35 + depth*1.65,
            drift:(Math.random()-.5)*.55, depth,
            opacity:.18 + depth*.62, phase:Math.random()*Math.PI*2
        });
    }
}
function drawSnow() {
    const w=window.innerWidth, h=window.innerHeight;
    mouseX += (targetX-mouseX)*.045; mouseY += (targetY-mouseY)*.045;
    ctx.clearRect(0,0,w,h);
    const ambient=document.getElementById('parallax');
    ambient.style.setProperty('--px', mouseX*.35+'px');
    ambient.style.setProperty('--py', mouseY*.35+'px');
    for (const f of flakes) {
        const parallax=f.depth*1.15;
        const x=f.x + mouseX*parallax;
        const y=f.y + mouseY*parallax*.45;
        ctx.beginPath(); ctx.arc(x,y,f.r,0,Math.PI*2);
        ctx.fillStyle=`rgba(235,245,255,${f.opacity})`; ctx.fill();
        f.y += f.speed; f.x += f.drift + Math.sin(f.phase += .008)*.12;
        if(f.y>h+8){f.y=-8;f.x=Math.random()*w;}
        if(f.x>w+10)f.x=-10; else if(f.x<-10)f.x=w+10;
    }
    requestAnimationFrame(drawSnow);
}
resizeCanvas(); window.addEventListener('resize',resizeCanvas,{passive:true});
drawSnow();

/* FULL UI LANGUAGE SWITCH */
let currentLanguage = localStorage.getItem('fishka_language') || 'ru';
const translations = {
 ru: {
  'lang-btn':'EN','music-label':'МУЗЫКА','ban':'ЗАБЛОКИРОВАН',
  'account':'Статус аккаунта','referrals':'Рефералы / Бонус','standard':'Обычный',
  'style':'Стиль изображения','ratio':'Формат изображения','source':'Идея','source-placeholder':'Опиши свою идею или сцену...','style':'Визуальный стиль','ratio':'Соотношение сторон',
  'image-title':'Фото в промпт','image-help':'Загрузи изображение, чтобы создать описание для генерации.',
  'choose-image':'Выбрать фото','image-url':'Или вставить ссылку на фото...','analyze-image':'Анализировать фото и создать промпт',
  'config':'Настройки генерации','goal-image':'Промпт для генерации изображения','goal-character':'Концепт персонажа','goal-logo':'Логотип и брендинг',
  'generate':'Создать промпт','random':'Случайная идея','loading':'Создаём два варианта промпта...',
  'outputs':'Результат генерации','copy':'Копировать английский промпт','publish':'Опубликовать в галерее',
  'gallery':'Галерея','refresh':'Обновить','profile':'Профиль','vip':'Безлимитный VIP-доступ',
  'vip-desc':'Безлимитная генерация без дневных ограничений и приоритетная обработка.',
  'buy-vip':'Купить VIP (10 звёзд)','promo':'Активировать промокод','promo-placeholder':'Введи промокод...',
  'activate':'Активировать','ref-program':'Реферальная программа','ref-desc':'Приглашай пользователей и получай +5 генераций за каждого!',
  'copy-ref':'Копировать ссылку','admin':'Админ-панель','admin-title':'Центр управления',
  'users':'Пользователи','generations':'Генерации','stars':'Звёзды','refresh-stats':'Обновить статистику',
  'clear-gallery':'Очистить галерею','create-promo':'Создать промокод','promo-name':'НАЗВАНИЕ ПРОМОКОДА',
  'bonus-option':'Бонусные генерации (+)','vip-option':'Выдать VIP','reward':'Размер награды (например, 10)',
  'max-uses':'Максимум активаций (например, 50)','create':'Создать промокод','ban-system':'Блокировка пользователей',
  'telegram-id':'Telegram ID пользователя','ban-user':'Заблокировать','unban-user':'Разблокировать',
  'grant-vip':'Выдать VIP','broadcast':'Рассылка уведомлений','message':'Текст сообщения...',
  'choose-broadcast-photo':'Выбрать фото для уведомления','photo-url':'Или ссылка на фото (необязательно)',
  'send-broadcast':'Отправить рассылку','logs':'Журнал действий','engine':'Генератор'
 },
 en: {
  'lang-btn':'RU','music-label':'MUSIC','ban':'BANNED',
  'account':'Account Status','referrals':'Referrals / Bonus','standard':'Standard',
  'style':'Visual Style','ratio':'Aspect Ratio','source':'Source Concept','source-placeholder':'Type your idea or describe a scene...','style':'Visual Style','ratio':'Aspect Ratio',
  'image-title':'Image to Prompt','image-help':'Upload an image to create a detailed generation prompt.',
  'choose-image':'Choose photo','image-url':'Or paste Image URL...','analyze-image':'Analyze Image & Generate Prompt',
  'config':'Execution Config','goal-image':'Image Generation Prompt','goal-character':'Character Concept Sheet','goal-logo':'Logo & Branding Design',
  'generate':'Generate Prompt Engine','random':'Random Idea Preset','loading':'Constructing Dual Prompt...',
  'outputs':'Generated Outputs','copy':'Copy English Prompt','publish':'Publish to Public Gallery',
  'gallery':'Public Gallery','refresh':'Refresh','profile':'Profile','vip':'VIP Unlimited Access',
  'vip-desc':'Unlock unlimited generations without daily limits and priority server processing.',
  'buy-vip':'Purchase VIP Status (10 Stars)','promo':'Redeem Promo Code','promo-placeholder':'Enter promo code...',
  'activate':'Activate Code','ref-program':'Referral Program','ref-desc':'Invite users and receive +5 bonus generations for each user!',
  'copy-ref':'Copy Referral Link','admin':'Admin','admin-title':'Admin Control Center',
  'users':'Users','generations':'Generations','stars':'Stars','refresh-stats':'Refresh Admin Stats',
  'clear-gallery':'Clear Public Gallery','create-promo':'Create Promo Code','promo-name':'PROMO CODE NAME',
  'bonus-option':'Bonus Generations (+Gens)','vip-option':'VIP Status Grant','reward':'Reward Value (e.g. 10)',
  'max-uses':'Max Activations Count (e.g. 50)','create':'Create Promo Code','ban-system':'User Ban System',
  'telegram-id':'Telegram User ID','ban-user':'Ban User','unban-user':'Unban User',
  'grant-vip':'Grant VIP Status','broadcast':'Broadcast Message','message':'Message text...',
  'choose-broadcast-photo':'Choose notification photo','photo-url':'Or optional Photo URL',
  'send-broadcast':'Send Broadcast','logs':'Activity Logs','engine':'Engine'
 }
};
function applyLanguage() {
 const d=translations[currentLanguage];
 const set=(sel,key)=>{const el=document.querySelector(sel);if(el&&d[key])el.textContent=d[key];};
 set('#lang-btn','lang-btn'); set('#music-btn span','music-label'); set('#ban-indicator','ban');
 set('.user-status-card > div:first-child > div:first-child','account');
 set('.user-status-card > div:last-child > div:first-child','referrals');
 set('#user-status-badge','standard');
 set('#tab-generator .panel:nth-child(1) .section-head h2','source');
 document.getElementById('prompt').placeholder=d['source-placeholder'];
 set('#tab-generator .panel:nth-child(2) .section-head h2','image-title');
 set('#tab-generator .panel:nth-child(2) p','image-help');
 set('#tab-generator .panel:nth-child(2) button:first-of-type','choose-image');
 document.getElementById('img-url-input').placeholder=d['image-url'];
 set('#tab-generator .panel:nth-child(2) button:last-of-type','analyze-image');
 set('#tab-generator .panel:nth-child(3) .section-head h2','config');
 const goals=document.querySelectorAll('#goal option'); ['goal-image','goal-character','goal-logo'].forEach((k,i)=>{if(goals[i])goals[i].textContent=d[k];});
 set('#btn-enhance','generate'); set('#tab-generator .panel:nth-child(3) button.btn-secondary','random');
 set('#loader span','loading'); set('#result-panel .section-head h2','outputs');
 set('#result-panel .btn-primary','copy'); set('#result-panel .btn-secondary','publish');
 set('#tab-gallery .section-head h2','gallery'); set('#tab-gallery .section-head button','refresh');
 set('#tab-profile .panel:nth-child(1) .section-head h2','vip'); set('#tab-profile .panel:nth-child(1) p','vip-desc');
 set('#tab-profile .panel:nth-child(1) button','buy-vip'); set('#tab-profile .panel:nth-child(2) .section-head h2','promo');
 document.getElementById('promo-input').placeholder=d['promo-placeholder']; set('#tab-profile .panel:nth-child(2) button','activate');
 set('#tab-profile .panel:nth-child(3) .section-head h2','ref-program'); set('#tab-profile .panel:nth-child(3) p','ref-desc');
 set('#tab-profile .panel:nth-child(3) button','copy-ref');
 set('#tab-admin .panel:nth-child(1) .section-head h2','admin-title');
 const statLabels=document.querySelectorAll('#tab-admin .panel:nth-child(1) [style*="text-transform:uppercase"]');
 ['users','generations','stars'].forEach((k,i)=>{if(statLabels[i])statLabels[i].textContent=d[k];});
 set('#tab-admin .panel:nth-child(1) .btn-secondary','refresh-stats'); set('#tab-admin .panel:nth-child(1) .btn-danger','clear-gallery');
 set('#tab-admin .panel:nth-child(2) .section-head h2','create-promo');
 document.getElementById('adm-promo-code').placeholder=d['promo-name'];
 document.querySelector('#adm-promo-type option[value="bonus"]').textContent=d['bonus-option'];
 document.querySelector('#adm-promo-type option[value="vip"]').textContent=d['vip-option'];
 document.getElementById('adm-promo-val').placeholder=d['reward']; document.getElementById('adm-promo-uses').placeholder=d['max-uses'];
 set('#tab-admin .panel:nth-child(2) button','create');
 set('#tab-admin .panel:nth-child(3) .section-head h2','ban-system'); document.getElementById('adm-ban-id').placeholder=d['telegram-id'];
 document.querySelector('#tab-admin .panel:nth-child(3) .btn-danger').textContent=d['ban-user'];
 document.querySelector('#tab-admin .panel:nth-child(3) .btn-secondary').textContent=d['unban-user'];
 set('#tab-admin .panel:nth-child(4) .section-head h2','grant-vip'); document.getElementById('grant-vip-id').placeholder=d['telegram-id'];
 set('#tab-admin .panel:nth-child(4) button','grant-vip');
 set('#tab-admin .panel:nth-child(5) .section-head h2','broadcast'); document.getElementById('broadcast-msg').placeholder=d['message'];
 set('#tab-admin .panel:nth-child(5) button:first-of-type','choose-broadcast-photo');
 document.getElementById('broadcast-photo-url').placeholder=d['photo-url'];
 set('#tab-admin .panel:nth-child(5) button:last-of-type','send-broadcast');
 set('#tab-admin .panel:nth-child(6) .section-head h2','logs');
 const chips=document.querySelectorAll('.chips-label');
 if(chips[0])chips[0].textContent=d.style;
 if(chips[1])chips[1].textContent=d.ratio;
 const styleNames=currentLanguage==='ru'?['Кинематографичный','Реализм','Аниме','Фэнтези','3D-рендер']:['Cinematic','Realistic','Anime','Fantasy','3D Render'];
 document.querySelectorAll('#styles .chip').forEach((el,i)=>{if(styleNames[i])el.textContent=styleNames[i];});
 const outputTitles=currentLanguage==='ru'?['Английский промпт (для ИИ)','Русский перевод и детали']:['English Prompt (Ready for AI)','Russian Translation & Details'];
 document.querySelectorAll('#result-panel .output-title').forEach((el,i)=>{if(outputTitles[i])el.textContent=outputTitles[i];});
 const staticText={
  'ru':[['#tab-generator .panel:nth-child(1) .section-head h2','Идея'],['#tab-generator .panel:nth-child(3) .section-head h2','Настройки генерации'],['#tab-gallery .section-head h2','Публичная галерея'],['#tab-profile .panel:nth-child(1) .section-head h2','VIP без ограничений'],['#tab-profile .panel:nth-child(2) .section-head h2','Промокод'],['#tab-profile .panel:nth-child(3) .section-head h2','Реферальная программа'],['#tab-admin .panel:nth-child(3) .section-head h2','Блокировка пользователей'],['#tab-admin .panel:nth-child(4) .section-head h2','Выдать VIP'],['#tab-admin .panel:nth-child(5) .section-head h2','Рассылка уведомлений'],['#tab-admin .panel:nth-child(6) .section-head h2','Журнал действий']],
  'en':[['#tab-generator .panel:nth-child(1) .section-head h2','Source Concept'],['#tab-generator .panel:nth-child(3) .section-head h2','Execution Config'],['#tab-gallery .section-head h2','Public Gallery'],['#tab-profile .panel:nth-child(1) .section-head h2','VIP Unlimited Access'],['#tab-profile .panel:nth-child(2) .section-head h2','Redeem Promo Code'],['#tab-profile .panel:nth-child(3) .section-head h2','Referral Program'],['#tab-admin .panel:nth-child(3) .section-head h2','User Ban System'],['#tab-admin .panel:nth-child(4) .section-head h2','Grant VIP Status'],['#tab-admin .panel:nth-child(5) .section-head h2','Broadcast Message'],['#tab-admin .panel:nth-child(6) .section-head h2','Activity Logs']]
 };
 staticText[currentLanguage].forEach(([sel,val])=>{const el=document.querySelector(sel);if(el)el.textContent=val;});
 ['nav-gen','nav-gal','nav-prof','nav-adm'].forEach((id,i)=>{const el=document.getElementById(id);if(el)el.textContent=[d.engine,d.gallery,d.profile,d.admin][i];});
 document.documentElement.lang=currentLanguage;
 localStorage.setItem('fishka_language',currentLanguage);
}
function toggleLanguage(){currentLanguage=currentLanguage==='ru'?'en':'ru';applyLanguage();updateNavSlider(currentTabIdx);}
function previewSelectedImage(inputId, previewId) {
 const file=document.getElementById(inputId).files[0], box=document.getElementById(previewId);
 if(!file){box.classList.add('hidden');box.innerHTML='';return;}
 if(!file.type.startsWith('image/')){toast('Please choose an image file');return;}
 if(file.size>8*1024*1024){toast('Maximum image size is 8 MB');return;}
 const reader=new FileReader();
 reader.onload=()=>{box.innerHTML=`<img src="${reader.result}" alt="Selected image"><div style="text-align:center;font-size:11px;color:var(--text-muted);margin-top:6px">${escapeHtml(file.name)}</div>`;box.classList.remove('hidden');};
 reader.readAsDataURL(file);
}
async function uploadImage(file) {
 const fd=new FormData(); fd.append('image',file);
 const response=await fetch('/api/upload_image?user_id='+encodeURIComponent(currentUserId),{method:'POST',body:fd});
 const data=await response.json();
 if(!response.ok||!data.url)throw new Error(data.error||'Image upload failed');
 return data.url;
}
applyLanguage();

/* MUSIC PLAYER (Silent Night Melody Web Audio API) */
let audioCtx = null, musicInterval = null, musicPlaying = false;
const melody = [
    [329.63,0.4],[329.63,0.4],[329.63,0.8],
    [329.63,0.4],[329.63,0.4],[329.63,0.8],
    [329.63,0.4],[392.00,0.4],[261.63,0.5],[293.66,0.4],[329.63,0.9]
];
function playNote(freq, dur, time) {
    const osc = audioCtx.createOscillator(), gain = audioCtx.createGain();
    osc.type = 'sine'; osc.frequency.value = freq;
    gain.gain.setValueAtTime(0, time); gain.gain.linearRampToValueAtTime(0.03, time + 0.05);
    gain.gain.exponentialRampToValueAtTime(0.001, time + dur - 0.05);
    osc.connect(gain); gain.connect(audioCtx.destination); osc.start(time); osc.stop(time + dur);
}
function startMusic() {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    musicPlaying = true;
    document.getElementById('music-btn').classList.add('active');
    const loop = () => {
        if (!musicPlaying) return;
        let t = audioCtx.currentTime + 0.1;
        melody.forEach(([f,d]) => { playNote(f,d,t); t += d; });
        musicInterval = setTimeout(loop, (t - audioCtx.currentTime + 3) * 1000);
    };
    loop();
}
function toggleMusic() {
    if (musicPlaying) {
        musicPlaying = false; clearTimeout(musicInterval);
        document.getElementById('music-btn').classList.remove('active');
    } else {
        startMusic();
    }
}

/* DYNAMIC NAV SLIDER */
function updateNavSlider(index) {
    const items = document.querySelectorAll('.nav-item:not(.hidden)');
    const activeItem = items[index] || items[0];
    const slider = document.getElementById('nav-slider');
    if (activeItem && slider) {
        slider.style.width = activeItem.offsetWidth + 'px';
        slider.style.left = activeItem.offsetLeft + 'px';
    }
}
setTimeout(() => updateNavSlider(0), 100);
window.addEventListener('resize', () => updateNavSlider(currentTabIdx));

let currentTabIdx = 0;
function switchTab(t, idx) {
    currentTabIdx = idx;
    ['generator','gallery','profile','admin'].forEach(x => document.getElementById('tab-'+x).classList.add('hidden'));
    document.getElementById('tab-'+t).classList.remove('hidden');
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    
    const map = {generator:'gen', gallery:'gal', profile:'prof', admin:'adm'};
    document.getElementById('nav-'+map[t]).classList.add('active');
    updateNavSlider(idx);

    if(t==='gallery') loadGallery();
    if(t==='admin') loadAdminStats();
}

let selectedStyle = "cinematic";
let selectedRatio = "1:1";

document.querySelectorAll("#styles .chip").forEach(c => c.onclick = () => {
    document.querySelectorAll("#styles .chip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    selectedStyle = c.dataset.style;
});

document.querySelectorAll("#ratios .chip").forEach(c => c.onclick = () => {
    document.querySelectorAll("#ratios .chip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    selectedRatio = c.dataset.ratio;
});

// Voice Input
let recognition = null;
function toggleVoiceInput() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        return toast("Speech recognition not supported");
    }
    const btn = document.getElementById('mic-btn');
    if (recognition) {
        recognition.stop(); recognition = null;
        btn.classList.remove('active'); return toast("Voice input stopped");
    }
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRec();
    recognition.lang = 'ru-RU'; recognition.interimResults = false;
    btn.classList.add('active'); toast("Listening...");

    recognition.onresult = (e) => {
        const text = e.results[0][0].transcript;
        document.getElementById('prompt').value += (document.getElementById('prompt').value ? ' ' : '') + text;
        btn.classList.remove('active'); recognition = null; toast("Voice captured");
    };
    recognition.onerror = () => {
        btn.classList.remove('active'); recognition = null; toast("Voice error");
    };
}

async function loadUserData() {
    try {
        const r = await fetch(`/api/user_info?user_id=${currentUserId}`);
        const d = await r.json();

        if (d.banned) {
            document.getElementById('ban-indicator').classList.remove('hidden');
            document.getElementById('btn-enhance').disabled = true;
            toast("Your account is banned");
        }

        const b = document.getElementById('user-status-badge');
        if (d.is_vip) {
            b.className = 'vip-badge'; b.textContent = 'VIP UNLIMITED';
            document.getElementById('limit-text').textContent = '∞';
        } else {
            b.className = 'regular-badge'; b.textContent = 'Standard';
            document.getElementById('limit-text').textContent = Math.max(0, 25 + d.bonus_generations - d.used_today) + ' / ' + (25 + d.bonus_generations);
        }

        document.getElementById('user-ref-count').textContent = `${d.ref_count} (${d.bonus_generations} bonus)`;
        document.getElementById('ref-link-input').value = `https://t.me/FishkaPromt_bot?start=ref_${currentUserId}`;
    } catch(e) {}
}
loadUserData();

async function enhancePrompt() {
    const p = document.getElementById('prompt').value.trim();
    if (!p) return toast("Enter your concept first");

    document.getElementById('loader').style.display = 'block';
    document.getElementById('result-panel').classList.add('hidden');

    try {
        const r = await fetch('/api/enhance', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                prompt: p, style: selectedStyle, ratio: selectedRatio,
                goal: document.getElementById('goal').value, user_id: currentUserId
            })
        });
        const d = await r.json();
        if (d.prompt_en) {
            document.getElementById('result-text-en').textContent = d.prompt_en;
            document.getElementById('result-text-ru').textContent = d.prompt_ru;
            document.getElementById('result-panel').classList.remove('hidden');
            loadUserData(); toast("Dual Prompt Generated");
        } else {
            toast(d.error || "Generation limit reached");
        }
    } catch(e) {
        toast("Network Error");
    } finally {
        document.getElementById('loader').style.display = 'none';
    }
}

async function generateFromImage() {
    const file=document.getElementById('generator-image-file').files[0];
    let url=document.getElementById('img-url-input').value.trim();
    if(!file&&!url) return toast(currentLanguage==='ru'?'Выбери фото или вставь ссылку':'Choose a photo or paste a URL');
    document.getElementById('loader').style.display='block';
    document.getElementById('result-panel').classList.add('hidden');
    try {
        if(file) url=await uploadImage(file);
        const r=await fetch('/api/image_to_prompt',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({image_url:url,ratio:selectedRatio,user_id:currentUserId})});
        const d=await r.json();
        if(d.prompt_en){
            document.getElementById('result-text-en').textContent=d.prompt_en;
            document.getElementById('result-text-ru').textContent=d.prompt_ru;
            document.getElementById('result-panel').classList.remove('hidden');
            toast(currentLanguage==='ru'?'Промпт создан':'Prompt created');
        } else toast(d.error||(currentLanguage==='ru'?'Не удалось проанализировать фото':'Image analysis failed'));
    } catch(e){toast(e.message||'Error processing image');}
    finally{document.getElementById('loader').style.display='none';}
}

function copyEnglishResult() {
    navigator.clipboard.writeText(document.getElementById('result-text-en').textContent);
    toast("English Prompt Copied");
}

async function shareResult() {
    const p = document.getElementById('result-text-en').textContent;
    if(!p) return;
    await fetch('/api/gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ prompt: p, user_id: currentUserId })
    });
    toast("Published to Gallery");
}

async function redeemPromo() {
    const code = document.getElementById('promo-input').value.trim();
    if(!code) return toast("Enter promo code");
    const r = await fetch('/api/redeem_promo', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ code: code, user_id: currentUserId })
    });
    const d = await r.json();
    if(d.success) {
        toast(d.message); document.getElementById('promo-input').value = ''; loadUserData();
    } else {
        toast(d.error || "Invalid promo code");
    }
}

async function loadGallery() {
    const g = document.getElementById('gallery-list');
    try {
        const r = await fetch('/api/gallery');
        const d = await r.json();
        g.innerHTML = d.items.map((i) => `
            <div style="background:rgba(0,0,0,0.3); padding:16px; border-radius:12px; border:1px solid rgba(255,255,255,0.06);">
                <div style="font-size:13px; margin-bottom:12px; line-height:1.5; font-family:'JetBrains Mono';">${escapeHtml(i.prompt)}</div>
                <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted);">
                    <span>${i.date}</span>
                    <button onclick="document.getElementById('prompt').value='${escapeHtml(i.prompt)}'; switchTab('generator', 0);" style="color:var(--gold); background:none; border:none; font-weight:700; cursor:pointer;">Use Prompt</button>
                </div>
            </div>
        `).join('');
    } catch(e){}
}

async function buyVipStars() {
    try {
        const r = await fetch('/api/buy_vip', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ user_id: currentUserId })
        });
        const d = await r.json();
        if(d.invoice_url && tg?.openInvoice) {
            tg.openInvoice(d.invoice_url, s => {
                if(s === 'paid'){ loadUserData(); toast("VIP Activated"); }
            });
        }
    } catch(e){}
}

function copyRefLink() {
    navigator.clipboard.writeText(document.getElementById('ref-link-input').value);
    toast("Referral Link Copied");
}

function getRandomIdea() {
    const ideas = [
        "Futuristic metropolis with neon cherry blossoms and flying vehicles",
        "Miniature ecosystem housed inside a glowing glass sphere",
        "Cyberpunk warrior standing under rainy atmospheric skyline",
        "Ancient temple floating in space surrounded by nebulae"
    ];
    document.getElementById('prompt').value = ideas[Math.floor(Math.random()*ideas.length)];
}

function escapeHtml(t){ return String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
function toast(t){ const e = document.getElementById('toast'); e.textContent = t; e.classList.add('show'); setTimeout(()=>e.classList.remove('show'), 3000); }

/* ADMIN FUNCTIONS */
async function loadAdminStats() {
    try {
        const r = await fetch('/api/admin/stats', {
            method:'POST', headers:{'Content-Type':'application/json'},
            body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
        });
        const d = await r.json();
        if(d.users !== undefined) {
            document.getElementById('adm-stat-users').textContent = d.users;
            document.getElementById('adm-stat-gens').textContent = d.generations;
            document.getElementById('adm-stat-stars').textContent = d.stars;
            document.getElementById('admin-logs-list').innerHTML = d.logs.map(l => `
                <div style="background:rgba(0,0,0,0.3); padding:10px; border-radius:8px; margin-bottom:6px; border-left:2px solid var(--gold);">
                    <div style="display:flex; justify-content:space-between; color:var(--text-muted); font-size:10px; margin-bottom:4px;">
                        <span>${l.type}</span><span>${l.time}</span>
                    </div>
                    <div style="font-weight:600; color:#F1F5F9;">${escapeHtml(l.title)}</div>
                    ${l.details ? `<div style="font-size:10px; color:var(--text-muted); margin-top:2px;">${escapeHtml(l.details)}</div>` : ''}
                </div>
            `).join('');
        }
    } catch(e){}
}

async function adminCreatePromo() {
    const code = document.getElementById('adm-promo-code').value.trim();
    const type = document.getElementById('adm-promo-type').value;
    const val = parseInt(document.getElementById('adm-promo-val').value) || 1;
    const uses = parseInt(document.getElementById('adm-promo-uses').value) || 10;

    if(!code) return toast("Enter code name");

    const r = await fetch('/api/admin/create_promo', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, code, type, val, uses })
    });
    const d = await r.json();
    if(d.success) toast("Promo Code Created");
}

async function adminBanUser(banState) {
    const uid = document.getElementById('adm-ban-id').value.trim();
    if(!uid) return toast("Enter Telegram ID");
    await fetch('/api/admin/ban_user', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, target_id: uid, ban: banState })
    });
    toast(banState ? "User Banned" : "User Unbanned");
}

async function adminGrantVip() {
    const uid = document.getElementById('grant-vip-id').value.trim();
    if(!uid) return toast("Enter Telegram ID");
    await fetch('/api/admin/grant_vip', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, target_id: uid })
    });
    toast("VIP Granted to " + uid);
}

async function adminClearGallery() {
    if(!confirm("Clear Public Gallery?")) return;
    await fetch('/api/admin/clear_gallery', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
    });
    toast("Gallery Cleared"); loadAdminStats();
}

async function adminBroadcast() {
    const message=document.getElementById('broadcast-msg').value.trim();
    const file=document.getElementById('broadcast-photo-file').files[0];
    const photoUrl=document.getElementById('broadcast-photo-url').value.trim();
    if(!message&&!file&&!photoUrl)return toast(currentLanguage==='ru'?'Добавь текст или фото':'Add message text or a photo');
    try {
        let uploadedPhoto='';
        if(file) uploadedPhoto=await uploadImage(file);
        const r=await fetch('/api/admin/broadcast',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({admin_id:currentUserId||ADMIN_ID,text:message,photo_url:photoUrl,photo_path:uploadedPhoto})});
        const d=await r.json();
        if(!r.ok||!d.success)throw new Error(d.error||'Broadcast failed');
        toast((currentLanguage==='ru'?'Отправлено: ':'Sent: ')+d.sent);
    } catch(e){toast(e.message||'Broadcast error');}
}

</script>
</body>
</html>
"""


@app.route("/api/upload_image", methods=["POST"])
def upload_image():
    user_id = int(request.form.get("user_id") or request.args.get("user_id") or 0)
    if user_id in BANNED_USERS:
        return jsonify(error="Account Banned"), 403
    image = request.files.get("image")
    if not image or not image.filename:
        return jsonify(error="No image selected"), 400
    ext = ALLOWED_IMAGE_MIMES.get(image.mimetype)
    if not ext:
        return jsonify(error="Unsupported image type. Use JPG, PNG, WEBP or GIF."), 415
    import uuid
    filename = f"{uuid.uuid4().hex}{ext}"
    destination = os.path.join(UPLOAD_DIR, filename)
    image.save(destination)
    return jsonify(success=True, url=f"{PUBLIC_URL}/uploads/{filename}", filename=filename)


@app.route("/uploads/<path:filename>")
def uploaded_image(filename):
    return send_from_directory(UPLOAD_DIR, filename, max_age=86400)


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/user_info", methods=["GET"])
def get_user_info():
    uid = int(request.args.get("user_id", 0))
    u = get_or_create_user(uid)
    return jsonify(
        is_vip=u["is_vip"],
        bonus_generations=u["bonus_generations"],
        ref_count=len(u["invited_refs"]),
        banner=GLOBAL_BANNER,
        used_today=u["used_today"],
        banned=(uid in BANNED_USERS)
    )


@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "cinematic")).strip()
    ratio = str(data.get("ratio", "1:1")).strip()
    user_id = int(data.get("user_id") or 0)

    if user_id in BANNED_USERS:
        return jsonify(error="Account Banned"), 403

    u = get_or_create_user(user_id)
    if not idea:
        return jsonify(error="Empty idea"), 400

    daily_limit = 25 + u["bonus_generations"]
    if not u["is_vip"] and u["used_today"] >= daily_limit:
        return jsonify(error="Daily generation limit reached"), 403

    system_prompt = (
        f"You are an expert prompt engineer. Transform the idea into two versions. "
        f"1. A detailed English AI prompt formatted for image generators with aspect ratio --ar {ratio} and style {style}. "
        f"2. A clean Russian description explaining the scene elements. "
        f"Return JSON format strictly: {{\"en\": \"...\", \"ru\": \"...\"}}"
    )
    encoded_system = urllib.parse.quote(system_prompt)
    encoded_idea = urllib.parse.quote(idea)

    api_url = f"https://text.pollinations.ai/{encoded_idea}?model=openai&system={encoded_system}"

    try:
        resp = requests.get(api_url, timeout=20)
        if resp.status_code == 200:
            raw = resp.text.strip()
            try:
                parsed = json.loads(raw)
                prompt_en = parsed.get("en", raw)
                prompt_ru = parsed.get("ru", raw)
            except Exception:
                prompt_en = f"{raw} --ar {ratio}"
                prompt_ru = f"Русская версия: {idea}"

            STATS["total_generations"] += 1
            u["used_today"] += 1
            add_log("GEN", user_id, f"[{style} | {ratio}] Idea: {idea[:60]}", f"EN: {prompt_en[:80]}")
            return jsonify(prompt_en=prompt_en, prompt_ru=prompt_ru)
        return jsonify(error=f"API Error {resp.status_code}"), 502
    except Exception as e:
        return jsonify(error=f"Network Error: {str(e)}"), 502


@app.route("/api/image_to_prompt", methods=["POST"])
def image_to_prompt():
    data = request.get_json(silent=True) or {}
    image_url = str(data.get("image_url", "")).strip()
    ratio = str(data.get("ratio", "1:1")).strip()
    user_id = int(data.get("user_id") or 0)

    if user_id in BANNED_USERS:
        return jsonify(error="Account Banned"), 403

    if not image_url:
        return jsonify(error="Empty Image URL"), 400

    system_prompt = (
        f"Describe this image concept in detail for AI generation. Format output as JSON strictly: "
        f"{{\"en\": \"Detailed English prompt --ar {ratio}\", \"ru\": \"Описание изображения на русском\"}}"
    )
    encoded_system = urllib.parse.quote(system_prompt)
    encoded_url = urllib.parse.quote(f"Image analysis for: {image_url}")

    api_url = f"https://text.pollinations.ai/{encoded_url}?model=openai&system={encoded_system}"

    try:
        resp = requests.get(api_url, timeout=20)
        if resp.status_code == 200:
            raw = resp.text.strip()
            try:
                parsed = json.loads(raw)
                return jsonify(prompt_en=parsed.get("en", raw), prompt_ru=parsed.get("ru", raw))
            except Exception:
                return jsonify(prompt_en=f"{raw} --ar {ratio}", prompt_ru="Анализ изображения завершен")
        return jsonify(error="Analysis failed"), 502
    except Exception as e:
        return jsonify(error=str(e)), 502


@app.route("/api/redeem_promo", methods=["POST"])
def redeem_promo():
    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip().upper()
    user_id = int(data.get("user_id") or 0)

    u = get_or_create_user(user_id)
    if code not in PROMO_CODES:
        return jsonify(error="Invalid promo code"), 404

    promo = PROMO_CODES[code]
    if code in u["used_promos"]:
        return jsonify(error="Promo code already used"), 400

    if promo["uses"] <= 0:
        return jsonify(error="Promo code expired"), 400

    promo["uses"] -= 1
    u["used_promos"].append(code)

    if promo["type"] == "vip":
        u["is_vip"] = True
        msg = "VIP Status Activated!"
    else:
        u["bonus_generations"] += promo["val"]
        msg = f"+{promo['val']} Bonus Generations Added!"

    add_log("PROMO", user_id, f"Activated Code: {code}")
    return jsonify(success=True, message=msg)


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
        add_log("GAL", user_id, "Published to Gallery", prompt[:80])
    return jsonify(success=True)


@app.route("/api/buy_vip", methods=["POST"])
def api_buy_vip():
    data = request.get_json(silent=True) or {}
    user_id = int(data.get("user_id") or 0)

    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/createInvoiceLink",
            json={
                "title": "Fishka Studio VIP Access",
                "description": "Unlimited prompt generation access",
                "payload": f"fishka_vip_{user_id}",
                "provider_token": "",
                "currency": "XTR",
                "prices": [{"label": "VIP Access", "amount": VIP_PRICE_STARS}]
            },
            timeout=10
        ).json()
        if resp.get("ok") and resp.get("result"):
            return jsonify(invoice_url=resp["result"])
    except Exception as e:
        return jsonify(error=str(e)), 500


# ADMIN API ENDPOINTS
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


@app.route("/api/admin/create_promo", methods=["POST"])
def admin_create_promo():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403

    code = str(data.get("code", "")).strip().upper()
    ptype = str(data.get("type", "bonus")).strip()
    val = int(data.get("val", 10))
    uses = int(data.get("uses", 50))

    PROMO_CODES[code] = {"type": ptype, "val": val, "uses": uses}
    add_log("ADMIN", ADMIN_ID, f"Created Promo Code: {code}", f"Type: {ptype}, Val: {val}, Max Uses: {uses}")
    return jsonify(success=True)


@app.route("/api/admin/ban_user", methods=["POST"])
def admin_ban_user():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403

    target_id = int(data.get("target_id", 0))
    ban = bool(data.get("ban", True))

    if ban:
        BANNED_USERS.add(target_id)
        add_log("BAN", target_id, "User Banned by Admin")
    else:
        BANNED_USERS.discard(target_id)
        add_log("UNBAN", target_id, "User Unbanned by Admin")

    return jsonify(success=True)


@app.route("/api/admin/grant_vip", methods=["POST"])
def admin_grant_vip():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    target_id = int(data.get("target_id", 0))
    u = get_or_create_user(target_id)
    u["is_vip"] = True
    add_log("VIP", target_id, "VIP Granted by Admin")
    return jsonify(success=True)


@app.route("/api/admin/clear_gallery", methods=["POST"])
def admin_clear_gallery():
    data = request.get_json(silent=True) or {}
    if int(data.get("admin_id", 0)) != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    PUBLIC_GALLERY.clear()
    add_log("ADMIN", ADMIN_ID, "Gallery Cleared")
    return jsonify(success=True)


@app.route("/api/admin/broadcast", methods=["POST"])
def admin_broadcast():
    data = request.get_json(silent=True) or {}
    admin_id = int(data.get("admin_id", 0))
    message_text = str(data.get("text", "")).strip()
    photo_url = str(data.get("photo_url", "")).strip()
    photo_path = str(data.get("photo_path", "")).strip()

    if admin_id != ADMIN_ID:
        return jsonify(error="Access denied"), 403
    if not message_text and not photo_url and not photo_path:
        return jsonify(error="Message or photo required"), 400

    caption = f"<b>System Announcement:</b>\\n\\n{html.escape(message_text)}" if message_text else None
    sent = 0
    for uid in list(USERS_DB.keys()):
        try:
            if photo_path:
                filename = os.path.basename(urllib.parse.urlparse(photo_path).path)
                local_path = os.path.join(UPLOAD_DIR, filename)
                if not os.path.isfile(local_path):
                    continue
                with open(local_path, "rb") as photo_file:
                    bot.send_photo(uid, photo_file, caption=caption, parse_mode="HTML" if caption else None)
            elif photo_url:
                bot.send_photo(uid, photo_url, caption=caption, parse_mode="HTML" if caption else None)
            else:
                bot.send_message(uid, caption, parse_mode="HTML")
            sent += 1
        except Exception as exc:
            logging.warning("Broadcast failed for user %s: %s", uid, exc)

    add_log("BCAST", ADMIN_ID, f"Broadcast Sent to {sent} Users")
    return jsonify(success=True, sent=sent)



@bot.message_handler(commands=["start"])
def send_welcome(message):
    uid = message.from_user.id
    user = get_or_create_user(uid)
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            ref_id = int(args[1].replace("ref_", ""))
            if ref_id != uid and user["referrer_id"] is None:
                user["referrer_id"] = ref_id
                referrer = get_or_create_user(ref_id)
                referrer["invited_refs"].append(uid)
                referrer["bonus_generations"] += 5
                bot.send_message(ref_id, "New user joined via your link! +5 Bonus Generations granted.")
        except Exception:
            pass

    add_log("START", uid, f"User Session Started: @{message.from_user.username or 'NoUsername'}")

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Open Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        f"Welcome to <b>Fishka Studio</b>\n\nUser ID: <code>{uid}</code>\n\nAccess the prompt engine below.",
        reply_markup=markup, parse_mode="HTML"
    )


@bot.pre_checkout_query_handler(func=lambda query: True)
def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@bot.message_handler(content_types=['successful_payment'])
def process_successful_payment(message):
    uid = message.from_user.id
    u = get_or_create_user(uid)
    u["is_vip"] = True
    STATS["total_stars_earned"] += VIP_PRICE_STARS
    add_log("VIP", uid, f"Purchased VIP for {VIP_PRICE_STARS} Stars")
    bot.send_message(message.chat.id, "VIP Unlimited Access Activated!")


@bot.message_handler(commands=["admin"])
def admin_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "Access Denied.")
        return
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Open Admin App", web_app=WebAppInfo(url=f"{PUBLIC_URL}?admin=1")))
    bot.send_message(message.chat.id, "Admin Panel Access Granted.", reply_markup=markup)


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
