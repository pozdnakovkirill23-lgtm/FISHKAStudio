"""
FISHKA STUDIO — Christmas Edition 🎄
Telegram Mini App with Admin Logs, Photo Broadcast, Stars Monetization & Referral System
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
VIP_PRICE_STARS = 10  # ⭐ Новая цена VIP

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

PUBLIC_GALLERY = []
MAX_GALLERY_SIZE = 100
GLOBAL_BANNER = ""  # 🚫 Убран баннер с поздравлениями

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
<title>🎄 Fishka Studio — Christmas Edition</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Marck+Script&display=swap" rel="stylesheet">
<style>
:root {
    --bg: #0A1428;
    --bg-2: #0F1E3D;
    --panel: #142A4A;
    --panel-2: #1A3358;
    --border: #264B7A;
    --text: #F5F8FF;
    --text-muted: #8BA3C7;
    --accent: #E63946;
    --accent-hover: #F04A58;
    --accent-dim: #3D1522;
    --gold: #FFD700;
    --gold-2: #FFC700;
    --snow: #E8F1FF;
    --green: #2A9D8F;
    --danger: #C1121F;
}
[data-theme="light"] {
    --bg: #F0F5FC;
    --bg-2: #E6EFFA;
    --panel: #FFFFFF;
    --panel-2: #F8FBFF;
    --border: #C8DAF0;
    --text: #0A1428;
    --text-muted: #5A7295;
    --accent: #C1121F;
    --accent-hover: #A30F1A;
    --accent-dim: #FCE4E6;
    --gold: #D4A500;
    --gold-2: #B89000;
    --snow: #FFFFFF;
    --green: #1F7A6F;
    --danger: #C1121F;
}
* { box-sizing: border-box; }
html, body { overflow-x: hidden; }
body {
    margin: 0; background: linear-gradient(180deg, var(--bg) 0%, var(--bg-2) 100%);
    color: var(--text);
    font-family: 'Inter', -apple-system, sans-serif;
    font-size: 14px; line-height: 1.5; min-height: 100vh;
    padding: 16px 16px 100px; transition: background 0.3s, color 0.3s;
    position: relative;
}

/* ================= INTRO / SPLASH SCREEN ================= */
#intro-screen {
    position: fixed; inset: 0; z-index: 9999;
    background: linear-gradient(180deg, #050A18 0%, #0A1428 50%, #101E3D 100%);
    display: flex; align-items: center; justify-content: center;
    overflow: hidden;
    transition: opacity 1.2s ease, visibility 1.2s ease;
}
#intro-screen.hidden { opacity: 0; visibility: hidden; pointer-events: none; }

/* Stars background */
.intro-stars {
    position: absolute; inset: 0;
    background-image:
        radial-gradient(1.5px 1.5px at 20% 30%, #fff, transparent),
        radial-gradient(1px 1px at 60% 70%, #fff, transparent),
        radial-gradient(1.5px 1.5px at 80% 20%, #fff, transparent),
        radial-gradient(1px 1px at 30% 80%, #fff, transparent),
        radial-gradient(2px 2px at 50% 50%, #fff, transparent),
        radial-gradient(1px 1px at 90% 60%, #fff, transparent),
        radial-gradient(1px 1px at 10% 50%, #fff, transparent),
        radial-gradient(1.5px 1.5px at 70% 40%, #fff, transparent);
    animation: starTwinkle 3s ease-in-out infinite alternate;
}
@keyframes starTwinkle {
    0% { opacity: 0.5; }
    100% { opacity: 1; }
}

/* Moon */
.intro-moon {
    position: absolute; top: 8%; right: 12%;
    width: 70px; height: 70px; border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #FFFCE8, #FFE9A8 70%, #E8C974);
    box-shadow: 0 0 40px rgba(255,240,180,0.7), 0 0 80px rgba(255,240,180,0.3);
    animation: moonGlow 4s ease-in-out infinite alternate;
}
@keyframes moonGlow {
    0% { box-shadow: 0 0 30px rgba(255,240,180,0.6), 0 0 60px rgba(255,240,180,0.2); }
    100% { box-shadow: 0 0 50px rgba(255,240,180,0.9), 0 0 100px rgba(255,240,180,0.4); }
}

/* Santa sleigh flying across */
.santa-sleigh {
    position: absolute; top: 35%; left: -220px;
    font-size: 64px; line-height: 1;
    animation: sleighFly 4.2s ease-in-out forwards;
    filter: drop-shadow(0 0 12px rgba(255,215,0,0.8));
    z-index: 5;
}
.santa-sleigh .reindeer-team {
    display: inline-block;
    transform: scaleX(-1);
    animation: reindeerBob 0.5s ease-in-out infinite alternate;
}
@keyframes sleighFly {
    0%   { left: -220px; top: 35%; transform: translateY(0) rotate(-6deg) scale(0.6); opacity: 0; }
    10%  { opacity: 1; }
    35%  { top: 28%; transform: translateY(-10px) rotate(2deg) scale(0.9); }
    65%  { top: 38%; transform: translateY(10px) rotate(-3deg) scale(1.1); }
    90%  { opacity: 1; }
    100% { left: 110vw; top: 25%; transform: translateY(-20px) rotate(4deg) scale(0.8); opacity: 0; }
}
@keyframes reindeerBob {
    from { transform: scaleX(-1) translateY(0); }
    to   { transform: scaleX(-1) translateY(-4px); }
}

/* Sleigh trail */
.sleigh-trail {
    position: absolute; top: 35%; left: -220px;
    width: 200px; height: 3px; border-radius: 3px;
    background: linear-gradient(90deg, transparent, rgba(255,215,0,0.9), rgba(255,255,255,0.4), transparent);
    animation: trailFly 4.2s ease-in-out forwards;
    filter: blur(1px);
    z-index: 4;
}
@keyframes trailFly {
    0%   { left: -220px; top: 35%; opacity: 0; }
    10%  { opacity: 1; }
    35%  { top: 28%; }
    65%  { top: 38%; }
    90%  { opacity: 1; }
    100% { left: 110vw; top: 25%; opacity: 0; }
}

/* Intro title */
.intro-title {
    position: relative; z-index: 10;
    text-align: center; color: #fff;
    opacity: 0;
    animation: titleFade 2.5s ease-in-out 1.2s forwards;
    padding: 0 24px;
}
.intro-title h1 {
    font-family: 'Marck Script', cursive;
    font-size: 48px; margin: 0;
    background: linear-gradient(90deg, #FFD700, #FFA500, #FFD700);
    background-size: 200% auto;
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shine 3s linear infinite;
    text-shadow: 0 0 30px rgba(255,215,0,0.3);
}
.intro-title p {
    font-size: 14px; color: #8BA3C7;
    margin-top: 8px; letter-spacing: 4px;
    text-transform: uppercase; font-weight: 500;
}
@keyframes titleFade {
    0% { opacity: 0; transform: translateY(20px); }
    100% { opacity: 1; transform: translateY(0); }
}
@keyframes shine {
    to { background-position: 200% center; }
}

/* Loading dots */
.intro-loader {
    position: absolute; bottom: 20%; left: 50%;
    transform: translateX(-50%);
    display: flex; gap: 8px;
    opacity: 0;
    animation: titleFade 1s ease 2.5s forwards;
}
.intro-loader span {
    width: 8px; height: 8px; border-radius: 50%;
    background: var(--gold);
    animation: dotPulse 1.2s ease-in-out infinite;
}
.intro-loader span:nth-child(2) { animation-delay: 0.2s; }
.intro-loader span:nth-child(3) { animation-delay: 0.4s; }
@keyframes dotPulse {
    0%, 100% { transform: scale(0.7); opacity: 0.4; }
    50%      { transform: scale(1.2); opacity: 1; }
}

/* ================= MAIN APP ================= */
.app {
    max-width: 480px; margin: auto; position: relative; z-index: 1;
    opacity: 0; transition: opacity 1s ease 0.3s;
}
.app.visible { opacity: 1; }

#snow-canvas {
    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
    pointer-events: none; z-index: 0; opacity: 0.85;
}

.garland {
    display: flex; justify-content: space-around; align-items: flex-start;
    padding: 0 4px; margin-bottom: 4px; height: 22px; overflow: hidden;
    position: relative;
}
.garland::before {
    content: ''; position: absolute; top: 6px; left: 0; right: 0;
    height: 1px; background: linear-gradient(90deg, transparent, var(--border), transparent);
}
.bulb {
    width: 10px; height: 10px; border-radius: 50%; margin-top: 0;
    animation: twinkle 2s infinite ease-in-out; position: relative; z-index: 1;
    box-shadow: 0 0 8px currentColor, 0 0 14px currentColor;
}
.bulb:nth-child(3n)   { color: #FFD700; background: #FFD700; animation-delay: 0s; }
.bulb:nth-child(3n+1) { color: #E63946; background: #E63946; animation-delay: 0.4s; }
.bulb:nth-child(3n+2) { color: #4FC3F7; background: #4FC3F7; animation-delay: 0.8s; }
@keyframes twinkle {
    0%, 100% { opacity: 0.5; transform: scale(0.85); }
    50%      { opacity: 1;   transform: scale(1.15); }
}

.header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px; border-bottom: 1px solid var(--border); padding-bottom: 14px; }
.logo-area { display: flex; align-items: center; gap: 12px; }
.logo-mark {
    width: 42px; height: 42px; background: linear-gradient(135deg, var(--accent), var(--gold));
    color: #fff; display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 20px; border-radius: 10px;
    box-shadow: 0 0 16px rgba(230,57,70,0.4);
}
.logo-text h1 {
    margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.3px;
    background: linear-gradient(90deg, var(--accent), var(--gold));
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
}
.logo-text span {
    font-family: 'Marck Script', cursive; font-size: 15px;
    color: var(--gold); text-transform: none; letter-spacing: 0.5px;
}
.header-btns { display: flex; gap: 6px; }
.theme-btn, .music-btn {
    padding: 6px 10px; border: 1px solid var(--border); border-radius: 6px;
    font-size: 13px; font-weight: 500; color: var(--text); transition: 0.2s;
    background: var(--panel);
}
.theme-btn:hover, .music-btn:hover { border-color: var(--gold); color: var(--gold); }
.music-btn.on {
    border-color: var(--gold); color: var(--gold);
    box-shadow: 0 0 10px rgba(255,215,0,0.4); animation: pulseMusic 1.5s infinite;
}
@keyframes pulseMusic { 0%,100% { box-shadow: 0 0 8px rgba(255,215,0,0.3); } 50% { box-shadow: 0 0 16px rgba(255,215,0,0.7); } }

.user-status-card {
    background: linear-gradient(135deg, var(--panel), var(--panel-2));
    border: 1px solid var(--border); border-radius: 10px;
    padding: 12px 16px; margin-bottom: 16px;
    display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 4px 20px rgba(0,0,0,0.2);
}
.vip-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600;
    background: linear-gradient(135deg, var(--gold), var(--gold-2)); color: #000;
    padding: 3px 8px; border-radius: 4px; text-transform: uppercase; display: inline-block;
    box-shadow: 0 0 10px rgba(255,215,0,0.5);
}
.regular-badge {
    font-size: 11px; background: var(--accent-dim); color: var(--accent);
    padding: 3px 8px; border-radius: 4px; display: inline-block;
}

.panel {
    background: linear-gradient(180deg, var(--panel), var(--panel-2));
    border: 1px solid var(--border); border-radius: 12px;
    padding: 18px; margin-bottom: 16px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.15);
    position: relative; overflow: hidden;
}
.panel::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, transparent, var(--gold), transparent);
    opacity: 0.6;
}
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.section-head h2 {
    margin: 0; font-size: 13px; font-weight: 600; text-transform: uppercase;
    letter-spacing: 1px; color: var(--gold);
}
.limit-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 11px; padding: 3px 8px;
    background: var(--accent-dim); color: var(--accent); border-radius: 4px;
}

.input-wrap { position: relative; }
textarea, input[type="text"] {
    width: 100%; min-height: 100px; padding: 14px;
    background: var(--bg); border: 1px solid var(--border); border-radius: 8px;
    color: var(--text); resize: vertical; outline: none;
    font-size: 14px; line-height: 1.5; transition: border-color 0.2s, box-shadow 0.2s;
}
input[type="text"] { min-height: 44px; }
textarea:focus, input[type="text"]:focus {
    border-color: var(--gold); box-shadow: 0 0 0 3px rgba(255,215,0,0.15);
}
.mic-btn {
    position: absolute; right: 10px; bottom: 10px; padding: 6px 10px;
    font-size: 13px; color: var(--text-muted); background: var(--panel);
    border: 1px solid var(--border); border-radius: 6px; transition: 0.2s;
}
.mic-btn:hover { color: var(--gold); border-color: var(--gold); }

.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip {
    padding: 6px 12px; border: 1px solid var(--border); border-radius: 6px;
    font-size: 12px; font-weight: 500; color: var(--text-muted); transition: 0.2s;
    background: var(--bg);
}
.chip:hover { border-color: var(--gold); color: var(--gold); }
.chip.active {
    border-color: var(--gold); color: #000; background: var(--gold);
    box-shadow: 0 0 12px rgba(255,215,0,0.4);
}

select {
    width: 100%; padding: 12px 14px; background: var(--bg);
    border: 1px solid var(--border); border-radius: 8px; color: var(--text);
    outline: none; appearance: none; font-size: 14px; margin-bottom: 14px;
}

.btn-primary {
    width: 100%; padding: 13px; background: linear-gradient(135deg, var(--accent), #B02A36);
    color: #fff; border-radius: 8px; font-weight: 600; font-size: 14px;
    transition: all 0.2s; box-shadow: 0 4px 14px rgba(230,57,70,0.35);
}
.btn-primary:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(230,57,70,0.5); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
.btn-secondary {
    width: 100%; padding: 13px; background: transparent;
    border: 1px solid var(--border); border-radius: 8px; font-weight: 600;
    font-size: 14px; color: var(--text); margin-top: 10px; transition: 0.2s;
}
.btn-secondary:hover { border-color: var(--gold); color: var(--gold); }
.btn-gold {
    width: 100%; padding: 13px;
    background: linear-gradient(135deg, var(--gold), var(--gold-2));
    color: #000; border-radius: 8px; font-weight: 700; font-size: 14px;
    transition: all 0.2s; margin-top: 10px;
    box-shadow: 0 4px 16px rgba(255,215,0,0.4);
}
.btn-gold:hover { transform: translateY(-1px); box-shadow: 0 6px 22px rgba(255,215,0,0.6); }
.btn-danger {
    width: 100%; padding: 13px; background: var(--danger); color: #fff;
    border-radius: 8px; font-weight: 600; font-size: 14px; margin-top: 10px;
}

.announcement-banner {
    background: linear-gradient(135deg, rgba(230,57,70,0.25), rgba(255,215,0,0.15));
    border: 1px solid var(--gold); border-radius: 10px; padding: 10px 14px;
    font-size: 12px; font-weight: 500; color: var(--text); margin-bottom: 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    box-shadow: 0 0 20px rgba(255,215,0,0.2);
}

.loader { display: none; text-align: center; padding: 20px 0; }
.spinner {
    width: 22px; height: 22px; margin: 0 auto 12px;
    border: 2px solid var(--border); border-top-color: var(--gold);
    border-radius: 50%; animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.loader span { font-size: 12px; color: var(--text-muted); }

.result-panel { display: none; }
.result-text {
    font-family: 'JetBrains Mono', monospace; font-size: 13px; line-height: 1.6;
    background: var(--bg); padding: 14px; border: 1px solid var(--border);
    border-radius: 8px; margin-bottom: 14px; white-space: pre-wrap; word-break: break-word;
}

.gallery-grid { display: grid; gap: 10px; }
.gallery-card {
    background: var(--bg); border: 1px solid var(--border);
    border-radius: 8px; padding: 14px;
}
.gallery-text { font-size: 13px; line-height: 1.5; margin-bottom: 10px; color: var(--text); word-break: break-word; }
.gallery-meta { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--text-muted); }
.gallery-btn {
    font-weight: 600; color: var(--gold); padding: 4px 10px;
    border: 1px solid var(--gold); border-radius: 4px;
}

.logs-container { max-height: 320px; overflow-y: auto; display: grid; gap: 8px; padding-right: 2px; }
.log-item { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 10px 12px; font-size: 12px; }
.log-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--text-muted); }
.log-type { padding: 2px 6px; border-radius: 3px; font-weight: 600; background: var(--accent-dim); color: var(--accent); }
.log-title { font-weight: 500; color: var(--text); word-break: break-word; }
.log-details { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--text-muted); margin-top: 4px; word-break: break-word; }

.admin-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px; }
.admin-card { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 12px; text-align: center; }
.admin-card-val { font-size: 16px; font-weight: 600; color: var(--gold); font-family: 'JetBrains Mono', monospace; }
.admin-card-lbl { font-size: 10px; color: var(--text-muted); text-transform: uppercase; margin-top: 4px; }

.file-upload-box {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--bg); border: 1px dashed var(--border); border-radius: 8px;
    padding: 10px 12px; margin-bottom: 10px; font-size: 12px; color: var(--text-muted);
}
.file-upload-btn {
    padding: 6px 12px; background: var(--accent-dim); color: var(--accent);
    border-radius: 4px; font-weight: 600; font-size: 12px; cursor: pointer;
}
.preview-img-wrap { display: none; position: relative; margin-bottom: 10px; }
.preview-img-wrap img { width: 100%; max-height: 180px; object-fit: cover; border-radius: 8px; border: 1px solid var(--border); }
.preview-remove-btn {
    position: absolute; top: 6px; right: 6px; background: rgba(0,0,0,0.75);
    color: #fff; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: 600;
}

.nav {
    position: fixed; bottom: 0; left: 0; right: 0;
    background: var(--panel); border-top: 1px solid var(--border);
    display: flex; justify-content: center; z-index: 100;
    box-shadow: 0 -4px 20px rgba(0,0,0,0.3);
}
.nav-item {
    flex: 1; max-width: 120px; padding: 14px 0; text-align: center;
    font-size: 11px; font-weight: 600; color: var(--text-muted);
    border-bottom: 2px solid transparent; transition: 0.2s;
}
.nav-item.active { color: var(--gold); border-bottom-color: var(--gold); }

.toast {
    position: fixed; left: 50%; bottom: 90px; transform: translate(-50%, 20px);
    opacity: 0; pointer-events: none; background: var(--panel);
    color: var(--text); padding: 12px 20px; border-radius: 8px;
    font-size: 13px; font-weight: 500; transition: 0.3s; z-index: 100;
    border: 1px solid var(--gold); box-shadow: 0 0 20px rgba(255,215,0,0.3);
}
.toast.show { opacity: 1; transform: translate(-50%, 0); }

/* ================= NEW YEAR MODAL ================= */
#ny-modal {
    position: fixed; inset: 0; z-index: 10000;
    background: rgba(5, 10, 24, 0.92);
    display: none; align-items: center; justify-content: center;
    padding: 20px;
    backdrop-filter: blur(6px);
    animation: fadeIn 0.6s ease;
}
#ny-modal.show { display: flex; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

.ny-card {
    position: relative;
    background: linear-gradient(135deg, #0F1E3D, #1A3358, #0F1E3D);
    border: 2px solid var(--gold);
    border-radius: 20px;
    padding: 30px 24px;
    max-width: 380px; width: 100%;
    text-align: center;
    box-shadow: 0 0 60px rgba(255,215,0,0.5), inset 0 0 40px rgba(255,215,0,0.05);
    animation: nyCardIn 0.8s cubic-bezier(0.34, 1.56, 0.64, 1);
    overflow: hidden;
}
@keyframes nyCardIn {
    0% { transform: scale(0.5) rotate(-5deg); opacity: 0; }
    100% { transform: scale(1) rotate(0); opacity: 1; }
}
.ny-card::before {
    content: ''; position: absolute; top: -50%; left: -50%;
    width: 200%; height: 200%;
    background: conic-gradient(from 0deg, transparent 0deg, rgba(255,215,0,0.15) 60deg, transparent 120deg, rgba(255,215,0,0.15) 180deg, transparent 240deg);
    animation: rotate 8s linear infinite;
    pointer-events: none;
}
@keyframes rotate { to { transform: rotate(360deg); } }

.ny-emoji {
    font-size: 64px; line-height: 1;
    margin-bottom: 12px;
    animation: bounce 1.2s ease-in-out infinite;
    position: relative; z-index: 1;
}
@keyframes bounce {
    0%, 100% { transform: translateY(0) rotate(-5deg); }
    50%      { transform: translateY(-12px) rotate(5deg); }
}

.ny-title {
    font-family: 'Marck Script', cursive;
    font-size: 34px;
    background: linear-gradient(90deg, #FFD700, #FFA500, #FFD700);
    background-size: 200% auto;
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shine 3s linear infinite;
    margin: 0 0 12px;
    position: relative; z-index: 1;
}
.ny-subtitle {
    color: #E8F1FF;
    font-size: 14px; line-height: 1.6;
    margin-bottom: 20px;
    position: relative; z-index: 1;
}
.ny-subtitle strong { color: var(--gold); }
.ny-btn {
    position: relative; z-index: 1;
    padding: 12px 32px;
    background: linear-gradient(135deg, var(--gold), var(--gold-2));
    color: #000; border: none; border-radius: 10px;
    font-weight: 700; font-size: 14px;
    cursor: pointer;
    box-shadow: 0 4px 16px rgba(255,215,0,0.5);
    transition: transform 0.2s;
}
.ny-btn:hover { transform: translateY(-2px); }

/* Fireworks */
.firework {
    position: absolute;
    width: 4px; height: 4px; border-radius: 50%;
    animation: firework 1.5s ease-out infinite;
    pointer-events: none;
}
@keyframes firework {
    0%   { transform: translate(0,0) scale(1); opacity: 1; }
    100% { transform: translate(var(--dx), var(--dy)) scale(0); opacity: 0; }
}
</style>
</head>
<body data-theme="dark">

<!-- ================= INTRO SCREEN ================= -->
<div id="intro-screen">
    <div class="intro-stars"></div>
    <div class="intro-moon"></div>
    <div class="sleigh-trail"></div>
    <div class="santa-sleigh">
        <span class="reindeer-team">🦌🦌🦌</span>🛷
    </div>
    <div class="intro-title">
        <h1>Fishka Studio</h1>
        <p>Christmas Edition</p>
    </div>
    <div class="intro-loader">
        <span></span><span></span><span></span>
    </div>
</div>

<canvas id="snow-canvas"></canvas>

<div class="app" id="main-app">
    <div class="garland">
        <div class="bulb"></div><div class="bulb"></div><div class="bulb"></div>
        <div class="bulb"></div><div class="bulb"></div><div class="bulb"></div>
        <div class="bulb"></div><div class="bulb"></div><div class="bulb"></div>
        <div class="bulb"></div><div class="bulb"></div><div class="bulb"></div>
    </div>

    <div id="banner-area" class="announcement-banner" style="display:none;">
        <span id="banner-text"></span>
        <button onclick="document.getElementById('banner-area').style.display='none'" style="font-weight:bold; color: var(--gold);">✕</button>
    </div>

    <header class="header">
        <div class="logo-area">
            <div class="logo-mark">🎄</div>
            <div class="logo-text">
                <h1>FISHKA STUDIO</h1>
                <span>Christmas Edition</span>
            </div>
        </div>
        <div class="header-btns">
            <button class="music-btn" id="music-toggle" onclick="toggleMusic()" title="Новогодняя музыка">🎵</button>
            <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">🌙</button>
        </div>
    </header>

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

    <div id="tab-generator">
        <div class="panel">
            <div class="section-head">
                <h2>🎁 01. Ваша идея</h2>
                <span class="limit-badge" id="limit-text">25 / 25</span>
            </div>
            <div class="input-wrap">
                <textarea id="prompt" maxlength="1200" placeholder="Опишите вашу концепцию..."></textarea>
                <button class="mic-btn" onclick="startVoice()">🎤</button>
            </div>
            <div class="chips" id="styles">
                <button class="chip active" data-style="cinematic">🎬 Cinematic</button>
                <button class="chip" data-style="realistic">📷 Realistic</button>
                <button class="chip" data-style="anime">🌸 Anime</button>
                <button class="chip" data-style="fantasy">✨ Fantasy</button>
                <button class="chip" data-style="3d">🎨 3D</button>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>⚙️ 02. Настройки</h2></div>
            <select id="goal">
                <option value="image">🖼 Image Prompt</option>
                <option value="character">👤 Character Design</option>
                <option value="logo">🎨 Logo / Branding</option>
            </select>
            <button class="btn-primary" id="enhance" onclick="enhancePrompt()">✨ Улучшить промпт</button>
            <button class="btn-secondary" onclick="getRandomIdea()">🎲 Случайная идея</button>
            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span>Обработка...</span>
            </div>
        </div>

        <div class="panel result-panel" id="result-panel">
            <div class="section-head"><h2>🎯 03. Результат</h2></div>
            <div class="result-text" id="result-text"></div>
            <button class="btn-primary" onclick="copyResult()">📋 Копировать</button>
            <button class="btn-secondary" onclick="shareResult()">🎄 Опубликовать в галерее</button>
        </div>
    </div>

    <div id="tab-gallery" style="display:none;">
        <div class="panel">
            <div class="section-head">
                <h2>🖼 Публичная галерея</h2>
                <button style="font-size:12px; color:var(--gold); font-weight:600; background:none; border:none;" onclick="loadGallery()">Обновить</button>
            </div>
            <div class="gallery-grid" id="gallery-list">
                <div style="color:var(--text-muted); font-size:13px;">Загрузка...</div>
            </div>
        </div>
    </div>

    <div id="tab-profile" style="display:none;">
        <div class="panel">
            <div class="section-head"><h2>⭐ VIP Подписка</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Получите <b style="color:var(--gold);">безлимитные генерации</b> и приоритетный сервер 🎅</p>
            <button class="btn-gold" onclick="buyVipStars()">🎁 Купить VIP (10 Stars ⭐)</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>👥 Реферальная программа</h2></div>
            <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Приглашайте друзей и получайте <b style="color:var(--gold);">+5 бонусных генераций</b> за каждого!</p>
            <input type="text" id="ref-link-input" readonly value="Загрузка..." style="margin-bottom:10px;">
            <button class="btn-primary" onclick="copyRefLink()">🔗 Копировать ссылку</button>
        </div>
    </div>

    <div id="tab-admin" style="display:none;">
        <div class="panel">
            <div class="section-head">
                <h2>👑 Admin Center</h2>
                <span class="limit-badge">ID: 5339449228</span>
            </div>
            <div class="admin-grid">
                <div class="admin-card"><div class="admin-card-val" id="adm-stat-users">0</div><div class="admin-card-lbl">Юзеры</div></div>
                <div class="admin-card"><div class="admin-card-val" id="adm-stat-gens">0</div><div class="admin-card-lbl">Генерации</div></div>
                <div class="admin-card"><div class="admin-card-val" id="adm-stat-stars">0 ⭐</div><div class="admin-card-lbl">Звёзды</div></div>
            </div>
            <button class="btn-secondary" onclick="loadAdminStats()">🔄 Обновить</button>
            <button class="btn-danger" onclick="adminClearGallery()">🗑 Очистить галерею</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>📢 Рассылка</h2></div>
            <textarea id="broadcast-msg" style="min-height:80px; margin-bottom:10px;" placeholder="Текст или подпись..."></textarea>
            <div class="file-upload-box">
                <span id="broadcast-file-name">Фото не выбрано</span>
                <label class="file-upload-btn">
                    📷 Выбрать
                    <input type="file" id="broadcast-photo" accept="image/*" style="display:none;" onchange="handlePhotoSelect(this)">
                </label>
            </div>
            <div class="preview-img-wrap" id="broadcast-preview-wrap">
                <img id="broadcast-preview-img" src="" alt="Preview">
                <button class="preview-remove-btn" onclick="clearBroadcastPhoto()">✕ Убрать</button>
            </div>
            <input type="text" id="broadcast-photo-url" placeholder="URL фото (опционально)" style="margin-bottom:10px;">
            <button class="btn-primary" id="btn-broadcast" onclick="adminBroadcast()">🚀 Отправить</button>
        </div>

        <div class="panel">
            <div class="section-head">
                <h2>📋 Логи</h2>
                <button style="font-size:12px; color:var(--gold); font-weight:600; background:none; border:none;" onclick="loadAdminStats()">Обновить</button>
            </div>
            <div class="logs-container" id="admin-logs-list">
                <div style="color:var(--text-muted); font-size:12px;">Логов пока нет...</div>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>🎄 Баннер</h2></div>
            <input type="text" id="banner-input" placeholder="Текст объявления..." style="margin-bottom:10px;">
            <button class="btn-primary" onclick="adminSetBanner()">Обновить</button>
        </div>

        <div class="panel">
            <div class="section-head"><h2>⭐ Выдать VIP</h2></div>
            <input type="text" id="grant-vip-id" placeholder="Telegram ID" style="margin-bottom:10px;">
            <button class="btn-gold" onclick="adminGrantVip()">Выдать VIP</button>
        </div>
    </div>
</div>

<div class="nav">
    <button class="nav-item active" id="nav-gen" onclick="switchTab('generator')">✨ Генератор</button>
    <button class="nav-item" id="nav-gal" onclick="switchTab('gallery')">🖼 Галерея</button>
    <button class="nav-item" id="nav-prof" onclick="switchTab('profile')">👤 Профиль</button>
    <button class="nav-item" id="nav-adm" style="display:none;" onclick="switchTab('admin')">👑 Админ</button>
</div>

<!-- New Year Modal -->
<div id="ny-modal">
    <div class="ny-card">
        <div class="ny-emoji">🎉🎄🎆</div>
        <h2 class="ny-title">С Новым Годом!</h2>
        <p class="ny-subtitle">
            Дорогой друг!<br>
            Пусть <strong>новый год</strong> принесёт<br>
            вдохновение, удачу и <strong>много креативных промптов</strong>!<br>
            ✨🎁✨
        </p>
        <button class="ny-btn" onclick="closeNYModal()">🎊 Спасибо!</button>
    </div>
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

/* ============ INTRO ANIMATION ============ */
// Скрываем интро после 4.2 сек (олени пролетают) + показываем приложение
setTimeout(() => {
    document.getElementById('intro-screen').classList.add('hidden');
    document.getElementById('main-app').classList.add('visible');
}, 4200);

/* ============ СНЕГОПАД ============ */
const canvas = document.getElementById('snow-canvas');
const ctx = canvas.getContext('2d');
let flakes = [];
function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
}
resizeCanvas();
window.addEventListener('resize', resizeCanvas);

function initFlakes() {
    flakes = [];
    const count = Math.min(80, Math.floor(window.innerWidth / 8));
    for (let i = 0; i < count; i++) {
        flakes.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            r: Math.random() * 2.2 + 0.6,
            s: Math.random() * 0.6 + 0.3,
            drift: Math.random() * 0.6 - 0.3,
            o: Math.random() * 0.6 + 0.3
        });
    }
}
initFlakes();

function drawSnow() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    flakes.forEach(f => {
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(232,241,255,${f.o})`;
        ctx.shadowColor = 'rgba(255,255,255,0.8)';
        ctx.shadowBlur = 4;
        ctx.fill();
        ctx.shadowBlur = 0;
        f.y += f.s;
        f.x += f.drift;
        if (f.y > canvas.height) { f.y = -5; f.x = Math.random() * canvas.width; }
        if (f.x > canvas.width) f.x = 0;
        if (f.x < 0) f.x = canvas.width;
    });
    requestAnimationFrame(drawSnow);
}
drawSnow();

/* ============ МУЗЫКА (Jingle Bells via Web Audio) ============ */
let audioCtx = null;
let musicInterval = null;
let musicPlaying = false;

const jingle = [
    [329.63,0.3],[329.63,0.3],[329.63,0.6],
    [329.63,0.3],[329.63,0.3],[329.63,0.6],
    [329.63,0.3],[392.00,0.3],[261.63,0.4],[293.66,0.3],[329.63,0.7],
    [349.23,0.3],[349.23,0.3],[349.23,0.3],[349.23,0.3],
    [349.23,0.3],[329.63,0.3],[329.63,0.3],[329.63,0.2],
    [329.63,0.3],[293.66,0.3],[293.66,0.3],[329.63,0.3],[293.66,0.5],[392.00,0.5],
    [329.63,0.3],[329.63,0.3],[329.63,0.6],
    [329.63,0.3],[329.63,0.3],[329.63,0.6],
    [329.63,0.3],[392.00,0.3],[261.63,0.4],[293.66,0.3],[329.63,0.7],
    [349.23,0.3],[349.23,0.3],[349.23,0.3],[349.23,0.3],
    [349.23,0.3],[329.63,0.3],[329.63,0.3],[329.63,0.2],
    [392.00,0.3],[392.00,0.3],[349.23,0.3],[293.66,0.3],[261.63,0.8]
];

function playNote(freq, duration, startTime, volume = 0.04) {
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0, startTime);
    gain.gain.linearRampToValueAtTime(volume, startTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, startTime + duration - 0.05);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(startTime);
    osc.stop(startTime + duration);
}

function playJingleOnce() {
    if (!audioCtx) return 0;
    const now = audioCtx.currentTime + 0.1;
    let t = now;
    jingle.forEach(([freq, dur]) => {
        playNote(freq, dur, t, 0.035);
        t += dur;
    });
    return t - now;
}

function startMusic() {
    if (!audioCtx) {
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === 'suspended') audioCtx.resume();
    musicPlaying = true;
    document.getElementById('music-toggle').classList.add('on');
    document.getElementById('music-toggle').textContent = '🔊';
    const loop = () => {
        if (!musicPlaying) return;
        const len = playJingleOnce();
        musicInterval = setTimeout(loop, (len + 2) * 1000);
    };
    loop();
}

function stopMusic() {
    musicPlaying = false;
    clearTimeout(musicInterval);
    document.getElementById('music-toggle').classList.remove('on');
    document.getElementById('music-toggle').textContent = '🎵';
}

function toggleMusic() {
    if (musicPlaying) {
        stopMusic();
        localStorage.setItem('xmas_music', 'off');
    } else {
        startMusic();
        localStorage.setItem('xmas_music', 'on');
    }
}

if (localStorage.getItem('xmas_music') === 'on') {
    document.addEventListener('click', function firstTap() {
        if (!musicPlaying) startMusic();
        document.removeEventListener('click', firstTap);
    }, { once: true });
}

/* ============ ТЕМА ============ */
function toggleTheme() {
    const b = document.body;
    const isDark = b.getAttribute('data-theme') === 'dark';
    b.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? '☀️' : '🌙';
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
}
if (localStorage.getItem('theme') === 'light') {
    document.body.setAttribute('data-theme', 'light');
    document.getElementById('theme-toggle').textContent = '☀️';
}

/* ============ NEW YEAR CHECK ============ */
function checkNewYear() {
    const now = new Date();
    // 31 декабря с 23:55 или 1 января весь день
    const isDec31Late = now.getMonth() === 11 && now.getDate() === 31 && now.getHours() === 23 && now.getMinutes() >= 55;
    const isJan1 = now.getMonth() === 0 && now.getDate() === 1;

    // Проверяем, не показывали ли уже сегодня
    const lastShown = localStorage.getItem('ny_shown_year');
    const currentYear = now.getFullYear();

    if ((isDec31Late || isJan1) && lastShown !== String(currentYear)) {
        showNYModal();
        localStorage.setItem('ny_shown_year', String(currentYear));
        // Планируем повтор на следующий день
        setTimeout(checkNewYear, 60000);
    }
}

// Точная проверка раз в 30 секунд
setInterval(checkNewYear, 30000);
// Проверка при загрузке (после интро)
setTimeout(checkNewYear, 4500);

function showNYModal() {
    document.getElementById('ny-modal').classList.add('show');
    startFireworks();
}

function closeNYModal() {
    document.getElementById('ny-modal').classList.remove('show');
    stopFireworks();
}

/* Fireworks in NY modal */
let fwInterval = null;
function startFireworks() {
    const modal = document.querySelector('.ny-card');
    if (!modal) return;
    stopFireworks();
    fwInterval = setInterval(() => {
        const colors = ['#FFD700', '#E63946', '#4FC3F7', '#2A9D8F', '#FFA500', '#FF69B4'];
        for (let i = 0; i < 12; i++) {
            const fw = document.createElement('div');
            fw.className = 'firework';
            const angle = (Math.PI * 2 * i) / 12;
            const dist = 60 + Math.random() * 60;
            fw.style.setProperty('--dx', Math.cos(angle) * dist + 'px');
            fw.style.setProperty('--dy', Math.sin(angle) * dist + 'px');
            fw.style.background = colors[Math.floor(Math.random() * colors.length)];
            fw.style.left = (Math.random() * 60 + 20) + '%';
            fw.style.top = (Math.random() * 60 + 20) + '%';
            fw.style.boxShadow = `0 0 8px ${fw.style.background}`;
            fw.style.animationDelay = (Math.random() * 0.3) + 's';
            modal.appendChild(fw);
            setTimeout(() => fw.remove(), 2000);
        }
    }, 800);
}
function stopFireworks() {
    clearInterval(fwInterval);
    document.querySelectorAll('.firework').forEach(f => f.remove());
}

/* ============ ОСТАЛЬНОЕ ============ */
function escapeHtml(text) {
    return String(text || '')
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;").replace(/'/g, "&#039;");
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
            badge.textContent = 'VIP UNLIMITED ⭐';
            document.getElementById('limit-text').textContent = '∞';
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
    ['generator','gallery','profile','admin'].forEach(t => {
        document.getElementById('tab-' + t).style.display = t === tab ? 'block' : 'none';
    });
    document.getElementById('nav-gen').classList.toggle('active', tab === 'generator');
    document.getElementById('nav-gal').classList.toggle('active', tab === 'gallery');
    document.getElementById('nav-prof').classList.toggle('active', tab === 'profile');
    document.getElementById('nav-adm').classList.toggle('active', tab === 'admin');
    if (tab === 'gallery') loadGallery();
    if (tab === 'admin') loadAdminStats();
}

function startVoice() {
    if (!('webkitSpeechRecognition' in window)) return toast("Голосовой ввод не поддерживается");
    const rec = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
    rec.lang = 'ru-RU';
    toast("🎤 Слушаю...");
    rec.onresult = (e) => {
        document.getElementById('prompt').value += ' ' + e.results[0][0].transcript;
        toast("✅ Распознано");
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
    if (!prompt) return toast("✏️ Введите идею");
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
            toast("✨ Готово!");
        } else {
            toast("❌ " + (data.error || "Превышен лимит"));
        }
    } catch (e) {
        toast("❌ Ошибка запроса");
    } finally {
        document.getElementById('loader').style.display = 'none';
    }
}

function copyResult() {
    const text = document.getElementById('result-text').textContent;
    navigator.clipboard.writeText(text);
    toast("📋 Скопировано!");
}

async function shareResult() {
    const text = document.getElementById('result-text').textContent;
    if (!text) return;
    await fetch('/api/gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ prompt: text, user_id: currentUserId })
    });
    toast("🎄 Опубликовано!");
}

async function loadGallery() {
    const grid = document.getElementById('gallery-list');
    try {
        const res = await fetch('/api/gallery');
        const data = await res.json();
        if (data.items.length === 0) {
            grid.innerHTML = '<div style="color:var(--text-muted); font-size:13px;">Галерея пуста</div>';
            return;
        }
        grid.innerHTML = data.items.map((item, idx) => `
            <div class="gallery-card">
                <div class="gallery-text">${escapeHtml(item.prompt)}</div>
                <div class="gallery-meta">
                    <span>${escapeHtml(item.date)}</span>
                    <button class="gallery-btn" onclick="copyFromGalleryIndex(${idx})">Использовать</button>
                </div>
            </div>
        `).join('');
        window._galleryItems = data.items;
    } catch(e) {
        grid.innerHTML = '<div style="color:var(--text-muted); font-size:13px;">Ошибка загрузки</div>';
    }
}

function copyFromGalleryIndex(idx) {
    const item = window._galleryItems?.[idx];
    if (!item) return;
    document.getElementById('prompt').value = item.prompt;
    switchTab('generator');
    toast("📝 Перенесено в редактор");
}

function copyRefLink() {
    const link = document.getElementById('ref-link-input').value;
    navigator.clipboard.writeText(link);
    toast("🔗 Ссылка скопирована!");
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
                    toast("⭐ VIP активирован!");
                    loadUserData();
                }
            });
        } else if (data.sent_to_bot) {
            toast("📩 Счёт отправлен в бот!");
        } else {
            toast(data.error || "Ошибка счёта");
        }
    } catch(e) {
        toast("❌ Ошибка подключения");
    }
}

function getRandomIdea() {
    const ideas = [
        "Заснеженный замок в горах, северное сияние",
        "Рождественская ёлка в киберпанк-городе",
        "Кот в шарфе у камина с кружкой какао",
        "Старинная площадь с рождественской ярмаркой и снегом",
        "Маленький оленёнок с гирляндой на рогах"
    ];
    document.getElementById('prompt').value = ideas[Math.floor(Math.random() * ideas.length)];
    toast("🎲 Идея сгенерирована!");
}

/* ADMIN */
function handlePhotoSelect(input) {
    const file = input.files && input.files[0];
    if (!file) { clearBroadcastPhoto(); return; }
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
        toast("❌ Ошибка загрузки");
    }
}

async function adminSetBanner() {
    const banner = document.getElementById('banner-input').value;
    await fetch('/api/admin/set_banner', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, banner: banner })
    });
    toast("🎄 Баннер обновлён!");
    loadUserData();
}

async function adminGrantVip() {
    const uid = document.getElementById('grant-vip-id').value;
    if (!uid) return toast("Введите ID");
    await fetch('/api/admin/grant_vip', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID, target_id: uid })
    });
    toast("⭐ VIP выдан " + uid);
    loadAdminStats();
}

async function adminClearGallery() {
    if (!confirm("Очистить галерею?")) return;
    await fetch('/api/admin/clear_gallery', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID })
    });
    toast("🗑 Очищено");
    loadAdminStats();
}

async function adminBroadcast() {
    const txt = document.getElementById('broadcast-msg').value.trim();
    const photoInput = document.getElementById('broadcast-photo');
    const photoFile = photoInput.files && photoInput.files[0];
    const photoUrl = document.getElementById('broadcast-photo-url').value.trim();
    if (!txt && !photoFile && !photoUrl) return toast("Пустая рассылка");
    const btn = document.getElementById('btn-broadcast');
    btn.disabled = true;
    btn.textContent = "Отправка...";
    try {
        const formData = new FormData();
        formData.append('admin_id', currentUserId || ADMIN_ID);
        formData.append('text', txt);
        formData.append('photo_url', photoUrl);
        if (photoFile) formData.append('photo', photoFile);
        const res = await fetch('/api/admin/broadcast', { method: 'POST', body: formData });
        const data = await res.json();
        if (data.success) {
            toast(`✅ Отправлено (${data.sent})`);
            document.getElementById('broadcast-msg').value = '';
            document.getElementById('broadcast-photo-url').value = '';
            clearBroadcastPhoto();
            loadAdminStats();
        } else {
            toast(data.error || "Ошибка");
        }
    } catch(e) {
        toast("❌ Ошибка отправки");
    } finally {
        btn.disabled = false;
        btn.textContent = "🚀 Отправить";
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
                "title": "🎄 Fishka Studio VIP Access",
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
            title="🎄 Fishka Studio VIP Access",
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

    formatted_html = f"<b>🎄 Сообщение от администрации:</b>\n\n{html.escape(text)}" if text else None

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


# ============ BOT HANDLERS ============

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
                    "🎉 По вашей ссылке зарегистрировался новый пользователь!\nВам начислено *+5 бонусных генераций*!",
                    parse_mode="Markdown"
                )
        except Exception:
            pass

    add_log("START", uid, f"Запуск бота @{message.from_user.username or 'без_ника'}{ref_info}")

    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎄 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    # 🚫 Без поздравлений — обычное приветствие
    bot.send_message(
        message.chat.id,
        f"👋 Добро пожаловать в **Fishka Studio**!\n\n"
        f"Ваш ID: `{uid}`\n\n"
        f"✨ Создавайте качественные промпты для нейросетей.",
        reply_markup=markup,
        parse_mode="Markdown"
    )


@bot.callback_query_handler(func=lambda call: call.data == "buy_vip")
def send_vip_invoice(call):
    prices = [LabeledPrice(label="VIP Unlimited Access", amount=VIP_PRICE_STARS)]
    bot.send_invoice(
        call.message.chat.id,
        title="🎄 Fishka Studio VIP Access",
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
        f"🎉 Вам активирован **VIP доступ** с безлимитными генерациями!",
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
