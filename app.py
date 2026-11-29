"""
FISHKA STUDIO — Premium AI Prompt Studio
Telegram Mini App with prompt creation and secure administration
Python 3.10+
Install: pip install flask pyTelegramBotAPI requests
Optional environment: PUBLIC_URL, PROMO_DB_PATH
For persistent promo codes on Render, mount a persistent disk and point PROMO_DB_PATH to it.
"""
import os
import io
import html
import time
import threading
import logging
import urllib.parse
import hashlib
import hmac
import json
import sqlite3
from functools import wraps
import requests
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LabeledPrice, PreCheckoutQuery

# CONFIG
TOKEN = "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udWs"
PUBLIC_URL = os.getenv("PUBLIC_URL", "https://fishkastudio.onrender.com")
ADMIN_ID = 5339449228
VIP_PRICE_STARS = 10  # ⭐ Цена VIP

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100
GLOBAL_BANNER = ""

USERS_DB = {}
STATS = {
    "total_generations": 0,
    "total_stars_earned": 0,
    "recent_logs": []
}
MAX_LOGS = 50
PROMO_CODES = {}
PROMO_DB_PATH = os.getenv("PROMO_DB_PATH", "fishka_data.db")

def init_promo_db():
    with sqlite3.connect(PROMO_DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS promo_codes (
            code TEXT PRIMARY KEY, max_uses INTEGER NOT NULL, used INTEGER NOT NULL,
            reward TEXT NOT NULL, amount INTEGER NOT NULL, users_json TEXT NOT NULL
        )""")
        for code, max_uses, used, reward, amount, users_json in con.execute(
            "SELECT code,max_uses,used,reward,amount,users_json FROM promo_codes"
        ):
            PROMO_CODES[code] = {"max":max_uses,"used":used,"reward":reward,
                                 "amount":amount,"users":json.loads(users_json)}

def persist_promo(code):
    p = PROMO_CODES[code]
    with sqlite3.connect(PROMO_DB_PATH) as con:
        con.execute("""INSERT OR REPLACE INTO promo_codes
            (code,max_uses,used,reward,amount,users_json) VALUES (?,?,?,?,?,?)""",
            (code,p["max"],p["used"],p["reward"],p["amount"],json.dumps(p["users"])))

init_promo_db()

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
            "is_banned": False,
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




def telegram_user_id():
    """Return a verified Telegram WebApp user ID; never trust a client-supplied ID."""
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    if not init_data or not TOKEN:
        return None
    try:
        parsed = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
        received_hash = parsed.pop("hash", None)
        if not received_hash:
            return None
        check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received_hash):
            return None
        user_data = json.loads(parsed.get("user", "{}"))
        return int(user_data.get("id", 0)) or None
    except Exception:
        return None


def require_user():
    uid = telegram_user_id()
    if not uid:
        return None, (jsonify(error="Откройте приложение через Telegram"), 401)
    user = get_or_create_user(uid)
    if user.get("is_banned"):
        return None, (jsonify(error="Ваш аккаунт заблокирован"), 403)
    return uid, None


def require_admin():
    uid, error = require_user()
    if error:
        return None, error
    if uid != ADMIN_ID:
        return None, (jsonify(error="Access denied"), 403)
    return uid, None


HTML_TEMPLATE = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Fishka Studio</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap" rel="stylesheet">
<style>
:root {
    --bg-dark: #070B14;
    --bg-panel: rgba(20, 27, 45, 0.7);
    --bg-panel-hover: rgba(30, 40, 65, 0.8);
    --border-color: rgba(255, 215, 0, 0.15);
    --border-glow: rgba(255, 215, 0, 0.4);
    --text-main: #F8FAFC;
    --text-muted: #94A3B8;
    --gold: #E6C27A;
    --gold-bright: #FDE047;
    --red: #991B1B;
    --red-bright: #DC2626;
}
* { box-sizing: border-box; }
body {
    margin: 0; background: var(--bg-dark); color: var(--text-main);
    font-family: 'Inter', sans-serif; font-size: 14px;
    min-height: 100vh; padding: 20px 16px 100px;
    overflow-x: hidden; position: relative;
}
/* Ambient Background Lighting */
body::before {
    content: ''; position: fixed; inset: 0;
    background: 
        radial-gradient(circle at 10% 10%, rgba(230, 194, 122, 0.08) 0%, transparent 40%),
        radial-gradient(circle at 90% 80%, rgba(153, 27, 27, 0.12) 0%, transparent 50%);
    z-index: -1; pointer-events: none;
}

/* ================= PREMIUM INTRO SCREEN ================= */
#intro-screen {
    position: fixed; inset: 0; z-index: 9999;
    background: #03050A;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    overflow: hidden;
    transition: opacity 1.5s cubic-bezier(0.4, 0, 0.2, 1), visibility 1.5s;
}
#intro-screen.hidden { opacity: 0; visibility: hidden; pointer-events: none; }

/* Deep Space & Nebula */
.intro-nebula {
    position: absolute; inset: 0;
    background: 
        radial-gradient(ellipse at 20% 30%, rgba(46, 58, 110, 0.4) 0%, transparent 50%),
        radial-gradient(ellipse at 80% 70%, rgba(110, 38, 50, 0.3) 0%, transparent 50%);
    filter: blur(40px);
    animation: nebulaPulse 10s infinite alternate;
}
@keyframes nebulaPulse { 0% { opacity: 0.7; } 100% { opacity: 1; } }

/* Elegant Title */
.intro-title {
    position: relative; z-index: 20; text-align: center;
    opacity: 0; transform: translateY(20px);
    animation: revealTitle 2.5s cubic-bezier(0.2, 0.8, 0.2, 1) 1.5s forwards;
}
.intro-title h1 {
    font-family: 'Playfair Display', serif; font-size: 46px; font-weight: 700;
    margin: 0; color: #FFF;
    text-shadow: 0 4px 20px rgba(0,0,0,0.8), 0 0 40px rgba(230, 194, 122, 0.3);
    letter-spacing: 1px;
}
.intro-title p {
    font-family: 'Inter', sans-serif; font-size: 12px; color: var(--gold);
    margin-top: 10px; letter-spacing: 6px; text-transform: uppercase; font-weight: 500;
}
@keyframes revealTitle {
    0% { opacity: 0; transform: translateY(20px) scale(0.95); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}

/* Premium Loading Line */
.intro-loader-line {
    position: absolute; bottom: 15%; width: 150px; height: 2px;
    background: rgba(255,255,255,0.1); border-radius: 2px; overflow: hidden;
    opacity: 0; animation: revealTitle 1s ease 2.5s forwards;
}
.intro-loader-line::after {
    content: ''; position: absolute; top: 0; left: 0; height: 100%; width: 0%;
    background: linear-gradient(90deg, var(--gold), var(--gold-bright));
    box-shadow: 0 0 10px var(--gold);
    animation: loadProgress 2.5s ease-in-out forwards;
}
@keyframes loadProgress { 0% { width: 0%; } 100% { width: 100%; } }

/* ================= MAIN APP ================= */
.app {
    max-width: 480px; margin: auto; position: relative; z-index: 1;
    opacity: 0; transition: opacity 1.2s ease 0.5s; display: none;
}
.app.visible { opacity: 1; display: block; }

/* Header */
.header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid rgba(255,255,255,0.05); }
.logo-area { display: flex; align-items: center; gap: 12px; }
.logo-mark {
    width: 38px; height: 38px; background: linear-gradient(135deg, var(--red), #500);
    border: 1px solid var(--gold); border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; box-shadow: 0 4px 15px rgba(153, 27, 27, 0.4);
}
.logo-text h1 { margin: 0; font-size: 18px; font-weight: 600; font-family: 'Playfair Display', serif; letter-spacing: 0.5px; }
.logo-text span { font-size: 10px; color: var(--gold); text-transform: uppercase; letter-spacing: 2px; }
.theme-btn {
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 8px; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center;
    color: var(--text-main); transition: all 0.2s;
}
.theme-btn:hover { background: rgba(255,255,255,0.1); border-color: var(--gold); }

/* Premium Panels (Glassmorphism) */
.panel {
    background: var(--bg-panel); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255,255,255,0.06); border-radius: 16px;
    padding: 20px; margin-bottom: 16px; position: relative; overflow: hidden;
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}
.panel::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(230, 194, 122, 0.5), transparent);
}
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.section-head h2 { margin: 0; font-size: 12px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1.5px; }
.limit-badge { font-size: 11px; font-weight: 600; background: rgba(230, 194, 122, 0.1); color: var(--gold); padding: 4px 10px; border-radius: 20px; border: 1px solid rgba(230, 194, 122, 0.2); }

/* Status Card */
.user-status-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.05), rgba(255, 255, 255, 0.01));
    border: 1px solid rgba(255,255,255,0.08); border-radius: 16px;
    padding: 16px 20px; margin-bottom: 20px; display: flex; align-items: center; justify-content: space-between;
}
.vip-badge { font-size: 11px; font-weight: 700; background: linear-gradient(135deg, #FDE047, #CA8A04); color: #000; padding: 4px 12px; border-radius: 20px; text-transform: uppercase; box-shadow: 0 2px 10px rgba(253, 224, 71, 0.3); }
.regular-badge { font-size: 11px; font-weight: 500; background: rgba(255,255,255,0.1); color: #E2E8F0; padding: 4px 12px; border-radius: 20px; }

/* Inputs */
textarea, input[type="text"] {
    width: 100%; padding: 16px; background: rgba(0,0,0,0.3); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px; color: var(--text-main); outline: none; font-size: 14px; resize: none; transition: all 0.3s;
}
textarea:focus, input[type="text"]:focus { border-color: var(--gold); background: rgba(0,0,0,0.5); box-shadow: 0 0 0 3px rgba(230, 194, 122, 0.1); }
textarea { min-height: 110px; line-height: 1.6; }
.mic-btn {
    position: absolute; right: 12px; bottom: 12px; width: 32px; height: 32px;
    background: rgba(255,255,255,0.1); border-radius: 8px; display: flex; align-items: center; justify-content: center;
}

/* Modern Chips */
.chips { display: flex; gap: 8px; margin-top: 14px; overflow-x: auto; padding-bottom: 4px; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chip {
    white-space: nowrap; padding: 8px 16px; border-radius: 20px; border: 1px solid rgba(255,255,255,0.1);
    background: rgba(255,255,255,0.03); font-size: 12px; font-weight: 500; color: var(--text-muted); transition: all 0.2s;
}
.chip.active { background: var(--text-main); color: var(--bg-dark); border-color: var(--text-main); font-weight: 600; box-shadow: 0 4px 15px rgba(255,255,255,0.2); }

/* Buttons */
.btn-primary {
    width: 100%; padding: 16px; background: linear-gradient(135deg, var(--red), #7F1D1D);
    border: 1px solid rgba(255,100,100,0.2); color: #fff; border-radius: 12px;
    font-weight: 600; font-size: 14px; letter-spacing: 0.5px; transition: all 0.3s;
    box-shadow: 0 8px 25px rgba(153, 27, 27, 0.4);
}
.btn-primary:active { transform: scale(0.98); }
.btn-primary:disabled { opacity: 0.5; pointer-events: none; }
.btn-secondary {
    width: 100%; padding: 16px; background: transparent; border: 1px solid rgba(255,255,255,0.1);
    color: var(--text-main); border-radius: 12px; font-weight: 500; font-size: 14px; margin-top: 10px; transition: all 0.3s;
}
.btn-secondary:active { background: rgba(255,255,255,0.05); }
.btn-gold {
    width: 100%; padding: 16px; background: linear-gradient(135deg, var(--gold-bright), #CA8A04);
    border: none; color: #000; border-radius: 12px; font-weight: 700; font-size: 14px; margin-top: 10px;
    box-shadow: 0 8px 25px rgba(230, 194, 122, 0.3);
}

/* Nav */
.nav {
    position: fixed; bottom: 0; left: 0; right: 0; background: rgba(10, 15, 28, 0.9);
    backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); border-top: 1px solid rgba(255,255,255,0.05);
    display: flex; justify-content: center; z-index: 100; padding-bottom: env(safe-area-inset-bottom);
}
.nav-item {
    flex: 1; max-width: 120px; padding: 16px 0; text-align: center; font-size: 11px; font-weight: 500;
    color: var(--text-muted); border-bottom: 2px solid transparent; transition: all 0.2s;
}
.nav-item.active { color: var(--gold); }
.nav-item.active::after {
    content: ''; position: absolute; bottom: 0; left: 50%; transform: translateX(-50%);
    width: 20px; height: 2px; background: var(--gold); border-radius: 2px; box-shadow: 0 0 10px var(--gold);
}

/* Modals & Loaders */
.toast {
    position: fixed; bottom: 100px; left: 50%; transform: translate(-50%, 20px);
    background: rgba(30, 40, 65, 0.95); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.1);
    color: #fff; padding: 12px 24px; border-radius: 30px; font-size: 13px; font-weight: 500;
    opacity: 0; pointer-events: none; transition: all 0.3s; z-index: 1000; box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}
.toast.show { opacity: 1; transform: translate(-50%, 0); }

.loader { display: none; text-align: center; padding: 20px 0; }
.spinner { width: 24px; height: 24px; margin: 0 auto 12px; border: 2px solid rgba(255,255,255,0.1); border-top-color: var(--gold); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* New Year Modal */
#ny-modal { position: fixed; inset: 0; z-index: 10000; background: rgba(3, 5, 10, 0.9); backdrop-filter: blur(8px); display: none; align-items: center; justify-content: center; padding: 20px; }
#ny-modal.show { display: flex; animation: fadeIn 0.5s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.ny-card { background: linear-gradient(180deg, rgba(30,40,65,0.9), rgba(15,20,35,0.95)); border: 1px solid var(--gold); border-radius: 24px; padding: 40px 24px; max-width: 340px; width: 100%; text-align: center; box-shadow: 0 20px 60px rgba(0,0,0,0.6), 0 0 40px rgba(230,194,122,0.2); position: relative; overflow: hidden; animation: popIn 0.6s cubic-bezier(0.34, 1.56, 0.64, 1); }
@keyframes popIn { 0% { transform: scale(0.8); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
.ny-emoji { font-size: 56px; margin-bottom: 16px; animation: float 3s ease-in-out infinite; }
@keyframes float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
.ny-title { font-family: 'Playfair Display', serif; font-size: 32px; color: var(--gold-bright); margin: 0 0 16px; }
.ny-subtitle { color: #CBD5E1; font-size: 14px; line-height: 1.6; margin-bottom: 24px; }
.ny-btn { background: var(--text-main); color: var(--bg-dark); border: none; padding: 14px 32px; border-radius: 12px; font-weight: 600; font-size: 14px; transition: transform 0.2s; }
.ny-btn:active { transform: scale(0.95); }

/* Utilities */
 .ambient-grain { position:fixed; inset:0; z-index:0; pointer-events:none; opacity:.12; background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.22'/%3E%3C/svg%3E"); } 
.intro-orbit { position:absolute; border:1px solid rgba(208,198,255,.18); border-radius:50%; transform:rotate(-25deg); filter:drop-shadow(0 0 24px rgba(151,130,239,.18)); }
.intro-orbit-one { width:340px; height:150px; animation:orbitDrift 12s ease-in-out infinite alternate; }
.intro-orbit-two { width:460px; height:220px; transform:rotate(38deg); animation:orbitDrift 16s ease-in-out infinite alternate-reverse; }
.intro-glass-shape { position:absolute; width:170px; height:170px; border-radius:38px; transform:rotate(35deg); background:linear-gradient(135deg,rgba(191,178,255,.16),rgba(74,180,197,.05)); border:1px solid rgba(220,215,255,.18); box-shadow:inset 0 0 60px rgba(255,255,255,.04),0 0 100px rgba(117,102,202,.16); backdrop-filter:blur(8px); }
@keyframes orbitDrift { from {translate:-14px -10px; rotate:-5deg;} to {translate:18px 12px; rotate:7deg;} }
.hidden { display: none !important; }

/* Motion-led visual system */
:root { --gold:#b9a2ff; --gold-bright:#e5ddff; --red:#5542a5; --red-bright:#8e7ae0; --bg-dark:#080912; --bg-panel:rgba(19,20,36,.72); }
body { background:radial-gradient(ellipse at 18% 18%,#252044 0,transparent 38%),radial-gradient(ellipse at 82% 72%,#142b3b 0,transparent 42%),#080912; background-attachment:fixed; }
body::before { background:linear-gradient(120deg,rgba(8,9,18,.2),rgba(8,9,18,.7)),radial-gradient(circle at 20% 20%,rgba(139,118,226,.2),transparent 38%),radial-gradient(circle at 80% 75%,rgba(50,150,170,.13),transparent 42%); transition:transform .25s ease-out; }
.panel,.user-status-card { border:1px solid rgba(205,195,255,.13); box-shadow:0 18px 55px rgba(0,0,0,.24); }
.panel { animation:contentIn .65s cubic-bezier(.2,.8,.2,1) both; }
@keyframes contentIn { from {opacity:0; transform:translateY(18px) scale(.985); filter:blur(5px)} to {opacity:1; transform:none; filter:blur(0)} }
.chip { border-radius:12px; padding:10px 14px; }
.chip.active { background:linear-gradient(135deg,#d9d0ff,#8e7ae0); color:#111020; border-color:transparent; box-shadow:0 8px 26px rgba(142,122,224,.25); }
.style-rail { position:fixed; z-index:101; bottom:68px; left:12px; right:12px; padding:10px; margin:0; border:1px solid rgba(220,215,255,.13); border-radius:18px; background:rgba(12,13,26,.88); backdrop-filter:blur(22px); box-shadow:0 12px 40px rgba(0,0,0,.35); }
.style-rail .chip { flex:0 0 auto; }
body { padding-bottom:170px; }
.nav { background:rgba(8,9,18,.94); }
.field-label,.result-heading { display:block; color:var(--text-muted); font-size:11px; letter-spacing:1px; text-transform:uppercase; margin:10px 0 8px; }
.premium-select { width:100%; padding:14px; margin-bottom:12px; color:white; background:#141528; border:1px solid rgba(205,195,255,.18); border-radius:12px; outline:none; }
.result-block { margin-bottom:14px; }
.result-text { white-space:pre-wrap; overflow-wrap:anywhere; background:rgba(0,0,0,.28); padding:15px; border-radius:12px; font-size:13px; line-height:1.65; border:1px solid rgba(255,255,255,.07); }
.admin-actions { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.promo-list { margin-top:12px; font-size:12px; color:var(--text-muted); }
input[type=number] { width:100%; padding:14px; margin:7px 0; color:white; background:rgba(0,0,0,.3); border:1px solid rgba(255,255,255,.1); border-radius:12px; }
.mic-btn { border:1px solid rgba(205,195,255,.2); color:#e5ddff; cursor:pointer; }
@media (max-width:560px) { .style-rail { bottom:66px; } .style-rail .chip { font-size:11px; padding:9px 11px; } }

</style>
</head>
<body data-theme="dark">

<!-- PREMIUM INTRO -->
<div id="intro-screen">
    <div class="intro-nebula"></div>
    <div class="intro-stars-bg"></div>
    <div class="intro-orbit intro-orbit-one"></div>
    <div class="intro-orbit intro-orbit-two"></div>
    <div class="intro-glass-shape"></div>

    <div class="intro-title">
        <h1>Fishka Studio</h1>
        <p>VISUAL PROMPT STUDIO</p>
    </div>
    
    <div class="intro-loader-line"></div>
</div>

<div class="ambient-grain" aria-hidden="true"></div>

<!-- MAIN APP -->
<div class="app" id="main-app">
    <header class="header">
        <div class="logo-area">
            <div class="logo-mark">F</div>
            <div class="logo-text">
                <h1>FISHKA</h1>
                <span>Premium AI</span>
            </div>
        </div>
        <div style="display:flex; gap:8px;">
            <button class="theme-btn" id="music-toggle" onclick="toggleMusic()"></button>
            <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">️</button>
        </div>
    </header>

    <div class="user-status-card">
        <div>
            <div style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Статус</div>
            <div id="user-status-badge" class="regular-badge">Standard</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Рефералы</div>
            <div style="font-weight:600; font-size:14px;" id="user-ref-count">0 чел. (0 бон.)</div>
        </div>
    </div>

    <!-- TABS -->
    <div id="tab-generator">
        <div class="panel">
            <div class="section-head">
                <h2>Source Idea</h2>
                <span class="limit-badge" id="limit-text">25 / 25</span>
            </div>
            <div class="input-wrap">
                <textarea id="prompt" maxlength="1200" placeholder="Опишите вашу идею..."></textarea>
                <button class="mic-btn" type="button" onclick="startVoice()" aria-label="Голосовой ввод">MIC</button>
            </div>
            <div class="chips style-rail" id="styles" aria-label="Визуальный стиль">
                <button class="chip active" data-style="cinematic">Кинематографичный</button>
                <button class="chip" data-style="realistic">Фотореализм</button>
                <button class="chip" data-style="editorial">Редакционный</button>
                <button class="chip" data-style="anime">Аниме</button>
                <button class="chip" data-style="fantasy">Фэнтези</button>
                <button class="chip" data-style="minimal">Минимализм</button>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Configuration</h2></div>
            <label class="field-label" for="goal">Тип результата</label>
            <select id="goal" class="premium-select">
                <option value="image">Генерация изображения</option>
                <option value="character">Дизайн персонажа</option>
                <option value="logo">Логотип и брендинг</option>
            </select>
            <label class="field-label" for="aspect-ratio">Соотношение сторон</label>
            <select id="aspect-ratio" class="premium-select">
                <option value="1:1">1:1 — квадрат</option>
                <option value="16:9">16:9 — широкий</option>
                <option value="9:16">9:16 — вертикальный</option>
                <option value="4:3">4:3 — классический</option>
                <option value="3:4">3:4 — портрет</option>
            </select>
            <button class="btn-primary" id="enhance" onclick="enhancePrompt()">Создать промпт</button>
            <button class="btn-secondary" onclick="getRandomIdea()">Случайная идея</button>
            <div class="loader" id="loader"><div class="spinner"></div><span>Generating...</span></div>
        </div>

        <div class="panel hidden" id="result-panel">
            <div class="section-head"><h2>Output</h2></div>
            <div class="result-block"><div class="result-heading">English prompt</div><div class="result-text" id="result-text"></div></div>
            <div class="result-block"><div class="result-heading">Русский промпт</div><div class="result-text" id="result-text-ru"></div></div>
            <button class="btn-primary" onclick="copyResult()">Copy to Clipboard</button>
            <button class="btn-secondary" onclick="shareResult()">Publish to Gallery</button>
        </div>
    </div>

    <div id="tab-gallery" class="hidden">
        <div class="panel">
            <div class="section-head">
                <h2>Public Gallery</h2>
                <button style="font-size:12px; color:var(--gold); background:none; border:none;" onclick="loadGallery()">Refresh</button>
            </div>
            <div class="gallery-grid" id="gallery-list" style="display:grid; gap:12px;"></div>
        </div>
    </div>

    <div id="tab-profile" class="hidden">
        <div class="panel">
            <div class="section-head"><h2>VIP Access</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0; line-height:1.6;">Unlock <b style="color:var(--gold);">unlimited generations</b> and priority server access.</p>
            <button class="btn-gold" onclick="buyVipStars()">Buy VIP (10 Stars ⭐)</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Промокод</h2></div>
            <input type="text" id="promo-redeem-code" placeholder="Введите промокод">
            <button class="btn-secondary" onclick="redeemPromo()">Активировать</button>
        </div>
        <div class="panel">
            <div class="section-head"><h2>Реферальная программа</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0; line-height:1.6;">Invite friends and get <b style="color:var(--gold);">+5 bonus generations</b> for each!</p>
            <input type="text" id="ref-link-input" readonly value="Loading..." style="margin-bottom:12px;">
            <button class="btn-secondary" onclick="copyRefLink()">Copy Link</button>
        </div>
    </div>

    <div id="tab-admin" class="hidden">
        <div class="panel">
            <div class="section-head"><h2>Admin Center</h2><span class="limit-badge">ID: 5339449228</span></div>
            <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; margin-bottom:16px;">
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:12px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold);" id="adm-stat-users">0</div>
                    <div style="font-size:10px; color:var(--text-muted); text-transform:uppercase;">Users</div>
                </div>
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:12px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold);" id="adm-stat-gens">0</div>
                    <div style="font-size:10px; color:var(--text-muted); text-transform:uppercase;">Gens</div>
                </div>
                <div style="background:rgba(0,0,0,0.3); padding:12px; border-radius:12px; text-align:center;">
                    <div style="font-size:18px; font-weight:700; color:var(--gold);" id="adm-stat-stars">0</div>
                    <div style="font-size:10px; color:var(--text-muted); text-transform:uppercase;">Stars</div>
                </div>
            </div>
            <button class="btn-secondary" onclick="loadAdminStats()">Refresh Stats</button>
            <button class="btn-danger" onclick="adminClearGallery()">Clear Gallery</button>
        </div>


        <div class="panel">
            <div class="section-head"><h2>Управление пользователями</h2></div>
            <input type="number" id="admin-target-id" placeholder="Telegram ID пользователя">
            <div class="admin-actions">
                <button class="btn-secondary" onclick="adminUserAction('grant_vip')">Выдать VIP</button>
                <button class="btn-secondary" onclick="adminUserAction('ban')">Заблокировать</button>
                <button class="btn-secondary" onclick="adminUserAction('unban')">Разблокировать</button>
            </div>
        </div>
        <div class="panel">
            <div class="section-head"><h2>Промокоды</h2></div>
            <input type="text" id="promo-code" placeholder="Название промокода">
            <input type="number" id="promo-activations" min="1" placeholder="Количество активаций">
            <select id="promo-reward" class="premium-select">
                <option value="vip">VIP-доступ</option>
                <option value="generations">Бонусные генерации</option>
            </select>
            <input type="number" id="promo-amount" min="1" value="10" placeholder="Размер награды / генераций">
            <button class="btn-primary" onclick="adminCreatePromo()">Создать промокод</button>
            <div id="promo-admin-list" class="promo-list"></div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Рассылка</h2></div>
            <textarea id="broadcast-msg" style="min-height:80px; margin-bottom:12px;" placeholder="Message text..."></textarea>
            <input type="text" id="broadcast-photo-url" placeholder="Photo URL (optional)" style="margin-bottom:12px;">
            <button class="btn-primary" id="btn-broadcast" onclick="adminBroadcast()">Send Broadcast</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Recent Logs</h2></div>
            <div class="logs-container" id="admin-logs-list" style="max-height:300px; overflow-y:auto; font-size:12px;"></div>
        </div>
    </div>
</div>

<!-- NAV -->
<div class="nav">
    <button class="nav-item active" id="nav-gen" onclick="switchTab('generator')">Generator</button>
    <button class="nav-item" id="nav-gal" onclick="switchTab('gallery')">Gallery</button>
    <button class="nav-item" id="nav-prof" onclick="switchTab('profile')">Profile</button>
    <button class="nav-item hidden" id="nav-adm" onclick="switchTab('admin')">Admin</button>
</div>

<!-- NY MODAL -->
<div id="ny-modal">
    <div class="ny-card">
        <div class="ny-emoji"></div>
        <h2 class="ny-title">С Новым Годом!</h2>
        <p class="ny-subtitle">Пусть этот год принесёт вам вдохновение, удачу и множество креативных идей.</p>
        <button class="ny-btn" onclick="closeNYModal()">Продолжить</button>
    </div>
</div>

<div class="toast" id="toast"></div>

<script>
const tg = window.Telegram?.WebApp;
tg?.ready(); tg?.expand();

const ADMIN_ID = 5339449228;
const currentUserId = tg?.initDataUnsafe?.user?.id || 0;
const initData = tg?.initData || "";
const apiHeaders = {"Content-Type":"application/json", "X-Telegram-Init-Data":initData};
let selectedStyle = "cinematic";
document.querySelectorAll("#styles .chip").forEach(chip => chip.addEventListener("click", () => {
    document.querySelectorAll("#styles .chip").forEach(x => x.classList.remove("active"));
    chip.classList.add("active"); selectedStyle = chip.dataset.style;
}));
document.addEventListener("pointermove", e => {
    const x=(e.clientX/window.innerWidth-.5)*12, y=(e.clientY/window.innerHeight-.5)*12;
    document.body.style.setProperty("--px", x+"px"); document.body.style.setProperty("--py", y+"px");
    document.body.style.backgroundPosition = `${50+x*.15}% ${50+y*.15}%`;
});
function startVoice(){
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR) return toast("Голосовой ввод не поддерживается этим браузером");
    const rec=new SR(); rec.lang="ru-RU"; rec.interimResults=false;
    rec.onresult=e=>{document.getElementById("prompt").value += (document.getElementById("prompt").value?" ":"")+e.results[0][0].transcript;};
    rec.onerror=()=>toast("Не удалось распознать речь");
    rec.start(); toast("Слушаю...");
}

if (currentUserId === ADMIN_ID && initData) {
    document.getElementById('nav-adm').classList.remove('hidden');
}

/* INTRO SEQUENCE */
setTimeout(() => {
    document.getElementById('intro-screen').classList.add('hidden');
    document.getElementById('main-app').classList.add('visible');
}, 4500); // 4.5 секунды на анимацию полета и появление

/* MUSIC (Silent Night melody via Web Audio) */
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
    musicPlaying = true; document.getElementById('music-toggle').style.color = 'var(--gold)';
    const loop = () => {
        if (!musicPlaying) return;
        let t = audioCtx.currentTime + 0.1;
        melody.forEach(([f,d]) => { playNote(f,d,t); t += d; });
        musicInterval = setTimeout(loop, (t - audioCtx.currentTime + 3) * 1000);
    };
    loop();
}
function toggleMusic() {
    if (musicPlaying) { musicPlaying = false; clearTimeout(musicInterval); document.getElementById('music-toggle').style.color = ''; }
    else startMusic();
}


/* THEME */
function togglet t = audioCtx.currentTime + 0.1;

    const isDark = document.body.getAttribute('data-theme') === 'dark';
    document.body.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? '' : '️';
    // (В реальном проекте тут переключение CSS переменных для светлой темы)
}

/* NEW YEAR CHECK */
function checkNY() {
    const now = new Date();
    const isNY = (now.getMonth() === 11 && now.getDate() === 31 && now.getHours() === 23) || (now.getMonth() === 0 && now.getDate() === 1);
    if (isNY && localStorage.getItem('ny_shown') !== String(now.getFullYear())) {
        document.getElementById('ny-modal').classList.add('show');
        localStorage.setItem('ny_shown', String(now.getFullYear()));
    }
}
setInterval(checkNY, 30000); setTimeout(checkNY, 5000);
function closeNYModal() { document.getElementById('ny-modal').classList.remove('show'); }

/* CORE LOGIC */
function switchTab(t) {
    if(t==="admin" && currentUserId!==ADMIN_ID) return toast("Доступ запрещён");
    ['generator','gallery','profile','admin'].forEach(x => document.getElementById('tab-'+x).classList.add('hidden'));
    document.getElementById('tab-'+t).classList.remove('hidden');
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    const map = {generator:'gen', gallery:'gal', profile:'prof', admin:'adm'};
    document.getElementById('nav-'+map[t]).classList.add('active');
    if(t==='gallery') loadGallery(); if(t==='admin') loadAdminStats();
}

async function loadUserData() {
    try {
        const r = await fetch('/api/user_info', {headers:{"X-Telegram-Init-Data":initData}}); const d = await r.json();
        if (d.banner) { /* ... */ }
        const b = document.getElementById('user-status-badge');
        if (d.is_vip) { b.className = 'vip-badge'; b.textContent = 'VIP UNLIMITED'; document.getElementById('limit-text').textContent = '∞'; }
        else { b.className = 'regular-badge'; b.textContent = 'Standard'; document.getElementById('limit-text').textContent = Math.max(0, 25+d.bonus_generations-d.used_today) + ' / ' + (25+d.bonus_generations); }
        document.getElementById('user-ref-count').textContent = `${d.ref_count} чел. (+${d.bonus_generations})`;
        document.getElementById('ref-link-input').value = `https://t.me/FishkaPromt_bot?start=ref_${currentUserId}`;
    } catch(e){}
}
loadUserData();

async function enhancePrompt() {
    const p = document.getElementById('prompt').value.trim();
    if(!p) return toast("Введите идею");
    document.getElementById('loader').style.display = 'block';
    document.getElementById('result-panel').classList.add('hidden');
    try {
        const r=await fetch('/api/enhance', {method:'POST',headers:apiHeaders,
          body:JSON.stringify({prompt:p,style:selectedStyle,goal:document.getElementById("goal").value,
            aspect_ratio:document.getElementById("aspect-ratio").value})});
        const d=await r.json();
        if(d.prompt){
            document.getElementById('result-text').textContent=d.prompt;
            document.getElementById('result-text-ru').textContent=d.prompt_ru||"Русская версия не получена";
            document.getElementById('result-panel').classList.remove('hidden');
            loadUserData(); toast("Промпты готовы");
        } else toast(d.error||"Ошибка генерации");
    } catch(e){toast("Ошибка соединения");}
    finally{document.getElementById('loader').style.display='none';}
}

function copyResult() { navigator.clipboard.writeText("ENGLISH:\n"+document.getElementById('result-text').textContent+"\n\nРУССКИЙ:\n"+document.getElementById('result-text-ru').textContent); toast("Скопировано"); }
async function shareResult() { await fetch('/api/gallery', { method:'POST', headers:apiHeaders, body: JSON.stringify({ prompt: document.getElementById('result-text').textContent }) }); toast("Published"); }

async function loadGallery() {
    const g = document.getElementById('gallery-list');
    try {
        const r = await fetch('/api/gallery'); const d = await r.json();
        g.innerHTML = d.items.map((i,x) => `<div style="background:rgba(255,255,255,0.03); padding:16px; border-radius:12px; border:1px solid rgba(255,255,255,0.05);"><div style="font-size:13px; margin-bottom:12px; line-height:1.5;">${escapeHtml(i.prompt)}</div><div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted);"><span>${i.date}</span><button onclick="document.getElementById('prompt').value='${escapeHtml(i.prompt)}'; switchTab('generator');" style="color:var(--gold); background:none; border:none; font-weight:600;">Use</button></div></div>`).join('');
    } catch(e){}
}

async function buyVipStars() {
    try {
        const r = await fetch('/api/buy_vip', { method:'POST', headers:apiHeaders, body: JSON.stringify({}) });
        const d = await r.json();
        if(d.invoice_url && tg?.openInvoice) tg.openInvoice(d.invoice_url, s => { if(s==='paid'){ loadUserData(); toast("VIP Activated"); } });
    } catch(e){}
}

function getRandomIdea() { const i = ["Futuristic city overgrown with cherry blossoms","Miniature house inside a glass planet","Space train through aurora borealis"]; document.getElementById('prompt').value = i[Math.floor(Math.random()*i.length)]; }
function escapeHtml(t){ return String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
function toast(t){ const e = document.getElementById('toast'); e.textContent = t; e.classList.add('show'); setTimeout(()=>e.classList.remove('show'), 3000); }


async function adminUserAction(action){
    const target=document.getElementById("admin-target-id").value;
    if(!/^\d+$/.test(target)) return toast("Введите корректный Telegram ID");
    const r=await fetch("/api/admin/user_action",{method:"POST",headers:apiHeaders,body:JSON.stringify({target_id:Number(target),action})});
    const d=await r.json(); toast(d.success?"Готово":(d.error||"Ошибка"));
}
async function adminCreatePromo(){
    const payload={code:document.getElementById("promo-code").value,activations:Number(document.getElementById("promo-activations").value),
      reward:document.getElementById("promo-reward").value,amount:Number(document.getElementById("promo-amount").value)};
    const r=await fetch("/api/admin/promo_create",{method:"POST",headers:apiHeaders,body:JSON.stringify(payload)});
    const d=await r.json(); toast(d.success?"Промокод создан":(d.error||"Ошибка")); loadAdminStats();
}
async function redeemPromo(){
    const code=document.getElementById("promo-redeem-code").value.trim();
    const r=await fetch("/api/promo/redeem",{method:"POST",headers:apiHeaders,body:JSON.stringify({code})});
    const d=await r.json(); toast(d.success?d.message:(d.error||"Ошибка")); loadUserData();
}

async function loadAdminStats() {
    try {
        const r = await fetch('/api/admin/stats', { method:'POST', headers:apiHeaders, body: JSON.stringify({}) });
        const d = await r.json();
        if(d.users !== undefined) {
            document.getElementById('adm-stat-users').textContent = d.users;
            document.getElementById('adm-stat-gens').textContent = d.generations;
            document.getElementById('adm-stat-stars').textContent = d.stars;
            document.getElementById('promo-admin-list').textContent = (d.promos||[]).map(p=>`${p.code} — ${p.used}/${p.max} — ${p.reward}`).join(' | ');\n            document.getElementById('admin-logs-list').innerHTML = d.logs.map(l => `<div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:8px; margin-bottom:6px; border-left:2px solid var(--gold);"><div style="display:flex; justify-content:space-between; color:var(--text-muted); font-size:10px; margin-bottom:4px;"><span>${l.type}</span><span>${l.time}</span></div><div style="font-weight:500;">${escapeHtml(l.title)}</div></div>`).join('');
        }
    } catch(e){}
}
async function adminClearGallery() { if(!confirm("Clear?")) return; await fetch('/api/admin/clear_gallery', { method:'POST', headers:apiHeaders, body: JSON.stringify({}) }); toast("Cleared"); loadAdminStats(); }
async function adminBroadcast() { const t = document.getElementById('broadcast-msg').value; if(!t) return; const f = new FormData(); f.append('text', t); await fetch('/api/admin/broadcast', { method:'POST', headers:{'X-Telegram-Init-Data':initData}, body: f }); toast("Sent"); loadAdminStats(); }
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/user_info", methods=["GET"])
def get_user_info():
    uid, error = require_user()
    if error: return error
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
    user_id, error = require_user()
    if error: return error
    data = request.get_json(silent=True) or {}
    idea = str(data.get("prompt", "")).strip()
    style = str(data.get("style", "cinematic")).strip()
    goal = str(data.get("goal", "image"))
    aspect = str(data.get("aspect_ratio", "1:1"))
    if aspect not in {"1:1","16:9","9:16","4:3","3:4"}: aspect = "1:1"
    u = get_or_create_user(user_id)
    if not idea:
        return jsonify(error="Empty idea"), 400

    daily_limit = 25 + u["bonus_generations"]
    if not u["is_vip"] and u["used_today"] >= daily_limit:
        return jsonify(error="Дневной лимит исчерпан. Пригласите друзей или купите VIP!"), 403

    system_prompt = f"""You are an expert visual prompt engineer. Create two polished, specific prompts from the user's idea.
Style: {style}. Goal: {goal}. Aspect ratio: {aspect}.
Return exactly two sections:
EN: [detailed English prompt]
RU: [faithful detailed Russian translation]
Avoid generic filler, vague adjectives, and AI clichés. Include composition, lighting, lens/camera language where relevant, materials, texture, visual hierarchy, and negative constraints when useful."""
    encoded_system = urllib.parse.quote(system_prompt)
    encoded_idea = urllib.parse.quote(idea)

    api_url = f"https://text.pollinations.ai/{encoded_idea}?model=openai&system={encoded_system}"

    try:
        resp = requests.get(api_url, timeout=20)
        if resp.status_code == 200:
            raw = resp.text.strip()
            en_match = re.search(r"EN:\s*(.*?)\s*RU:\s*(.*)", raw, re.S | re.I)
            if en_match:
                enhanced, enhanced_ru = en_match.group(1).strip(), en_match.group(2).strip()
            else:
                enhanced, enhanced_ru = raw, "Перевод не удалось выделить. Повторите генерацию."
            STATS["total_generations"] += 1
            u["used_today"] += 1
            add_log("GEN", user_id, f"[{style}] Идея: {idea[:80]}", f"Промпт: {enhanced[:120]}")
            return jsonify(prompt=enhanced, prompt_ru=enhanced_ru)
        add_log("ERR", user_id, f"API Error {resp.status_code}", idea[:80])
        return jsonify(error=f"API Error: {resp.status_code}"), 502
    except Exception as e:
        add_log("ERR", user_id, "Network Error", str(e)[:100])
        return jsonify(error=f"Network Error: {str(e)}"), 502





@app.route("/api/admin/user_action", methods=["POST"])
def admin_user_action():
    admin_id, error = require_admin()
    if error: return error
    data = request.get_json(silent=True) or {}
    try: target_id = int(data.get("target_id", 0))
    except (TypeError, ValueError): target_id = 0
    action = data.get("action")
    if not target_id or target_id == ADMIN_ID:
        return jsonify(error="Некорректный ID пользователя"), 400
    user = get_or_create_user(target_id)
    if action == "grant_vip":
        user["is_vip"] = True
        title = "VIP выдан администратором"
    elif action == "ban":
        user["is_banned"] = True
        title = "Пользователь заблокирован"
    elif action == "unban":
        user["is_banned"] = False
        title = "Пользователь разблокирован"
    else:
        return jsonify(error="Неизвестное действие"), 400
    add_log("ADMIN", target_id, title)
    return jsonify(success=True)


@app.route("/api/admin/promo_create", methods=["POST"])
def admin_promo_create():
    admin_id, error = require_admin()
    if error: return error
    data = request.get_json(silent=True) or {}
    code = re.sub(r"[^A-Z0-9_-]", "", str(data.get("code", "")).upper())[:32]
    try:
        activations, amount = int(data.get("activations", 0)), int(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify(error="Неверное количество"), 400
    reward = data.get("reward")
    if not code or activations < 1 or activations > 100000 or amount < 1 or amount > 100000:
        return jsonify(error="Проверьте код, число активаций и награду"), 400
    if reward not in {"vip", "generations"}:
        return jsonify(error="Неизвестная награда"), 400
    if code in PROMO_CODES:
        return jsonify(error="Такой промокод уже существует"), 409
    PROMO_CODES[code] = {"max":activations,"used":0,"reward":reward,"amount":amount,"users":[]}
    persist_promo(code)
    add_log("PROMO", ADMIN_ID, f"Создан промокод {code}", f"{reward}: {amount}; активаций: {activations}")
    return jsonify(success=True)


@app.route("/api/promo/redeem", methods=["POST"])
def redeem_promo():
    user_id, error = require_user()
    if error: return error
    data = request.get_json(silent=True) or {}
    code = re.sub(r"[^A-Z0-9_-]", "", str(data.get("code", "")).upper())[:32]
    promo = PROMO_CODES.get(code)
    if not promo: return jsonify(error="Промокод не найден"), 404
    if user_id in promo["users"]: return jsonify(error="Вы уже активировали этот промокод"), 409
    if promo["used"] >= promo["max"]: return jsonify(error="Лимит активаций исчерпан"), 410
    user = get_or_create_user(user_id)
    if promo["reward"] == "vip":
        user["is_vip"] = True
        message = "VIP успешно активирован"
    else:
        user["bonus_generations"] += promo["amount"]
        message = f"Начислено генераций: {promo['amount']}"
    promo["users"].append(user_id)
    promo["used"] += 1
    persist_promo(code)
    add_log("PROMO", user_id, f"Активация промокода {code}", message)
    return jsonify(success=True, message=message)



@app.route("/api/gallery", methods=["GET"])
def get_gallery():
    return jsonify(items=PUBLIC_GALLERY)


@app.route("/api/gallery", methods=["POST"])
def add_gallery():
    user_id, error = require_user()
    if error: return error
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if prompt:
        PUBLIC_GALLERY.insert(0, {"prompt": prompt, "date": datetime.now().strftime("%d.%m %H:%M")})
        if len(PUBLIC_GALLERY) > MAX_GALLERY_SIZE:
            PUBLIC_GALLERY.pop()
        add_log("GAL", user_id, "Публикация в галерею", prompt[:100])
    return jsonify(success=True)


@app.route("/api/buy_vip", methods=["POST"])
def api_buy_vip():
    user_id, error = require_user()
    if error: return error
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
                "prices": [{"label": "VIP Unlimited Access", "amount": VIP_PRICE_STARS}]
            },
            timeout=10
        ).json()
        if resp.get("ok") and resp.get("result"):
            return jsonify(invoice_url=resp["result"])
    except Exception:
        pass

    try:
        prices = [LabeledPrice(label="VIP Unlimited Access", amount=VIP_PRICE_STARS)]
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


@app.route("/api/admin/stats", methods=["POST"])
def admin_stats():
    data = request.get_json(silent=True) or {}
    admin_id, error = require_admin()
    if error: return error
    return jsonify(
        users=len(USERS_DB),
        generations=STATS["total_generations"],
        stars=STATS["total_stars_earned"],
        logs=STATS["recent_logs"],
        promos=[{"code":k,"max":v["max"],"used":v["used"],"reward":f'{v["reward"]} ({v["amount"]})'} for k,v in PROMO_CODES.items()]
    )


@app.route("/api/admin/set_banner", methods=["POST"])
def admin_set_banner():
    global GLOBAL_BANNER
    data = request.get_json(silent=True) or {}
    admin_id, error = require_admin()
    if error: return error
    GLOBAL_BANNER = str(data.get("banner", "")).strip()
    add_log("ADMIN", ADMIN_ID, "Обновлен баннер", GLOBAL_BANNER or "(удален)")
    return jsonify(success=True)


@app.route("/api/admin/grant_vip", methods=["POST"])
def admin_grant_vip():
    data = request.get_json(silent=True) or {}
    admin_id, error = require_admin()
    if error: return error
    target_id = int(data.get("target_id", 0))
    u = get_or_create_user(target_id)
    u["is_vip"] = True
    add_log("VIP", target_id, "VIP выдан администратором")
    return jsonify(success=True)


@app.route("/api/admin/clear_gallery", methods=["POST"])
def admin_clear_gallery():
    data = request.get_json(silent=True) or {}
    admin_id, error = require_admin()
    if error: return error
    PUBLIC_GALLERY.clear()
    add_log("ADMIN", ADMIN_ID, "Галерея очищена")
    return jsonify(success=True)


@app.route("/api/admin/broadcast", methods=["POST"])
def admin_broadcast():
    if request.content_type and "multipart/form-data" in request.content_type:
        admin_id = telegram_user_id() or 0
        text = str(request.form.get("text", "")).strip()
        photo_url = str(request.form.get("photo_url", "")).strip()
        photo_file = request.files.get("photo")
    else:
        data = request.get_json(silent=True) or {}
        admin_id = telegram_user_id() or 0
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

    formatted_html = f"<b>Сообщение от администрации:</b>\n\n{html.escape(text)}" if text else None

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


@bot.message_handler(commands=["start"])
def send_welcome(message):
    uid = message.from_user.id
    user = get_or_create_user(uid)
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
                    "🎉 По вашей ссылке зарегистрировался новый пользователь!\nВам начислено <b>+5 бонусных генераций</b>!",
                    parse_mode="HTML"
                )
        except Exception:
            pass

    add_log("START", uid, f"Запуск бота @{message.from_user.username or 'без_ника'}{ref_info}")

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        f"👋 Добро пожаловать в <b>Fishka Studio</b>!\n\n"
        f"Ваш ID: <code>{uid}</code>\n\n"
        f"✨ Создавайте качественные промпты для нейросетей.",
        reply_markup=markup,
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data == "buy_vip")
def send_vip_invoice(call):
    prices = [LabeledPrice(label="VIP Unlimited Access", amount=VIP_PRICE_STARS)]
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
    STATS["total_stars_earned"] += VIP_PRICE_STARS
    add_log("VIP", uid, f"Оплатил VIP за {VIP_PRICE_STARS} Stars ⭐")
    bot.send_message(
        message.chat.id,
        f"🎉 Вам активирован <b>VIP доступ</b> с безлимитными генерациями!",
        parse_mode="HTML"
    )


@bot.message_handler(commands=["admin"])
def admin_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ Доступ запрещен!")
        return
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"))
    markup.add(InlineKeyboardButton("🚀 Открыть WebApp (Админ)", web_app=WebAppInfo(url=f"{PUBLIC_URL}?admin=1")))
    bot.send_message(message.chat.id, "👑 <b>Панель Администратора</b>\nВыберите действие:", reply_markup=markup, parse_mode="HTML")


@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_callback(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "⛔ Отказано в доступе", show_alert=True)
        return
    if call.data == "admin_stats":
        msg = (
            f"📊 <b>Статистика Fishka Studio</b>\n\n"
            f"👥 Пользователей: {len(USERS_DB)}\n"
            f"⚡ Всего генераций: {STATS['total_generations']}\n"
            f"⭐ Заработано звезд: {STATS['total_stars_earned']} XTR\n"
            f"🖼 Элементов в галерее: {len(PUBLIC_GALLERY)}"
        )
        bot.send_message(call.message.chat.id, msg, parse_mode="HTML")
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
