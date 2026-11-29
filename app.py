"""
FISHKA STUDIO — Christmas Premium Edition 🎄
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

/* Realistic Moon */
.intro-moon-real {
    position: absolute; top: 8%; right: 15%;
    width: 90px; height: 90px; border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #FFFDF5 0%, #E8E2CE 50%, #B8AF95 100%);
    box-shadow: 0 0 60px rgba(255, 253, 245, 0.4), inset -10px -10px 20px rgba(0,0,0,0.5);
    animation: floatMoon 6s ease-in-out infinite alternate;
}
.intro-moon-real::after {
    content: ''; position: absolute; inset: -20px; border-radius: 50%;
    background: radial-gradient(circle, rgba(255,255,255,0.15) 0%, transparent 60%);
}
@keyframes floatMoon { 0% { transform: translateY(0); } 100% { transform: translateY(-10px); } }

/* Starry Sky Layer */
.intro-stars-bg {
    position: absolute; inset: 0;
    background-image: 
        radial-gradient(1px 1px at 10% 20%, rgba(255,255,255,0.8), transparent),
        radial-gradient(1.5px 1.5px at 30% 70%, rgba(255,255,255,0.6), transparent),
        radial-gradient(1px 1px at 50% 40%, rgba(255,255,255,0.9), transparent),
        radial-gradient(2px 2px at 70% 10%, rgba(255,255,255,0.4), transparent),
        radial-gradient(1px 1px at 90% 80%, rgba(255,255,255,0.7), transparent);
    background-size: 200px 200px;
    animation: starsTwinkle 4s infinite alternate;
}
@keyframes starsTwinkle { 0% { opacity: 0.6; } 100% { opacity: 1; } }

/* Custom SVG Sleigh & Reindeer */
.sleigh-svg-container {
    position: absolute; top: 30%; left: -300px;
    width: 250px; height: 100px;
    animation: flyAcross 5s cubic-bezier(0.4, 0, 0.6, 1) forwards;
    z-index: 10;
}
@keyframes flyAcross {
    0% { left: -300px; top: 35%; transform: rotate(-8deg) scale(0.8); opacity: 0; }
    10% { opacity: 1; }
    40% { top: 25%; transform: rotate(3deg) scale(1); }
    70% { top: 35%; transform: rotate(-3deg) scale(1.1); }
    90% { opacity: 1; }
    100% { left: 110vw; top: 20%; transform: rotate(5deg) scale(0.9); opacity: 0; }
}
.sleigh-glow {
    position: absolute; top: 30%; left: -300px;
    width: 300px; height: 60px;
    background: linear-gradient(90deg, transparent, rgba(230, 194, 122, 0.3) 80%, rgba(255, 255, 255, 0.8));
    border-radius: 50%;
    filter: blur(8px);
    animation: flyGlow 5s cubic-bezier(0.4, 0, 0.6, 1) forwards;
}
@keyframes flyGlow {
    0% { left: -300px; top: 35%; opacity: 0; }
    10% { opacity: 1; }
    40% { top: 25%; }
    70% { top: 35%; }
    90% { opacity: 1; }
    100% { left: 110vw; top: 20%; opacity: 0; }
}
/* SVG Animate Properties */
.reindeer-leg { animation: runLeg 0.4s ease-in-out infinite alternate; transform-origin: top center; }
.reindeer-leg:nth-child(2) { animation-delay: 0.2s; }
@keyframes runLeg { 0% { transform: rotate(-20deg); } 100% { transform: rotate(20deg); } }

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
#snow-canvas { position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; opacity: 0.6; }
.hidden { display: none !important; }
</style>
</head>
<body data-theme="dark">

<!-- PREMIUM INTRO -->
<div id="intro-screen">
    <div class="intro-nebula"></div>
    <div class="intro-stars-bg"></div>
    <div class="intro-moon-real"></div>
    
    <div class="sleigh-glow"></div>
    <div class="sleigh-svg-container">
        <!-- Custom Drawn Reindeer & Sleigh -->
        <svg viewBox="0 0 250 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Trail/Stars -->
            <path d="M10 50 Q 30 40 50 50" stroke="rgba(255,255,255,0.4)" stroke-width="2" stroke-linecap="round" stroke-dasharray="4 4"/>
            
            <!-- Reindeer 1 (Front) -->
            <g transform="translate(10, 30)">
                <path class="reindeer-leg" d="M15 30 L12 45" stroke="#D4C4A3" stroke-width="3" stroke-linecap="round"/>
                <path class="reindeer-leg" d="M25 30 L28 45" stroke="#D4C4A3" stroke-width="3" stroke-linecap="round"/>
                <path d="M10 20 Q 20 10 30 20 L35 30 Q 20 35 10 30 Z" fill="#A68A64"/>
                <!-- Head -->
                <path d="M30 15 L40 10 L45 18 L35 22 Z" fill="#A68A64"/>
                <!-- Antlers -->
                <path d="M35 12 L30 2 M35 12 L42 4 M30 2 L25 5 M42 4 L45 0" stroke="#D4C4A3" stroke-width="2" stroke-linecap="round"/>
                <!-- Glowing Nose -->
                <circle cx="45" cy="18" r="3" fill="#FF0000" filter="drop-shadow(0 0 4px #FF0000)"/>
                <!-- Harness -->
                <path d="M20 20 L40 18" stroke="#B91C1C" stroke-width="1.5"/>
            </g>

            <!-- Reindeer 2 (Back) -->
            <g transform="translate(70, 30)">
                <path class="reindeer-leg" d="M15 30 L12 45" stroke="#D4C4A3" stroke-width="3" stroke-linecap="round"/>
                <path class="reindeer-leg" d="M25 30 L28 45" stroke="#D4C4A3" stroke-width="3" stroke-linecap="round"/>
                <path d="M10 20 Q 20 10 30 20 L35 30 Q 20 35 10 30 Z" fill="#A68A64"/>
                <path d="M30 15 L40 10 L45 18 L35 22 Z" fill="#A68A64"/>
                <path d="M35 12 L30 2 M35 12 L42 4 M30 2 L25 5 M42 4 L45 0" stroke="#D4C4A3" stroke-width="2" stroke-linecap="round"/>
                <circle cx="45" cy="18" r="3" fill="#FF0000" filter="drop-shadow(0 0 4px #FF0000)"/>
                <path d="M20 20 L40 18" stroke="#B91C1C" stroke-width="1.5"/>
            </g>

            <!-- Sleigh (Santa) -->
            <g transform="translate(130, 25)">
                <!-- Sleigh Body -->
                <path d="M10 30 Q 15 50 30 50 L 80 50 Q 90 50 90 40 L 90 25 Q 70 25 50 25 Z" fill="#991B1B"/>
                <path d="M10 30 Q 15 50 30 50 L 80 50 Q 90 50 90 40" stroke="var(--gold)" stroke-width="2" fill="none"/>
                <!-- Skis -->
                <path d="M5 52 L 95 52 Q 105 52 105 45" stroke="var(--gold)" stroke-width="3" stroke-linecap="round" fill="none"/>
                <!-- Santa Body -->
                <circle cx="40" cy="15" r="8" fill="#F8FAFC"/> <!-- Face -->
                <path d="M30 20 Q 40 40 50 20 Z" fill="#991B1B"/> <!-- Coat -->
                <!-- Hat -->
                <path d="M32 10 Q 40 0 48 10 L 50 12 L 30 12 Z" fill="#DC2626"/>
                <circle cx="50" cy="12" r="3" fill="#FFF"/> <!-- Pompom -->
                <!-- Sack -->
                <path d="M70 25 C 65 20 80 15 85 25 L 80 40 L 70 40 Z" fill="#4A1C1C"/>
                <!-- Reins -->
                <path d="M20 20 C 0 15 -30 20 -50 15" stroke="#B91C1C" stroke-width="1.5" fill="none"/>
            </g>
        </svg>
    </div>

    <div class="intro-title">
        <h1>Fishka Studio</h1>
        <p>Premium AI Prompts</p>
    </div>
    
    <div class="intro-loader-line"></div>
</div>

<canvas id="snow-canvas"></canvas>

<!-- MAIN APP -->
<div class="app" id="main-app">
    <header class="header">
        <div class="logo-area">
            <div class="logo-mark">🎄</div>
            <div class="logo-text">
                <h1>FISHKA</h1>
                <span>Premium AI</span>
            </div>
        </div>
        <div style="display:flex; gap:8px;">
            <button class="theme-btn" id="music-toggle" onclick="toggleMusic()">🎵</button>
            <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">☀️</button>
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
                <textarea id="prompt" maxlength="1200" placeholder="Describe your concept..."></textarea>
                <button class="mic-btn" onclick="startVoice()">🎤</button>
            </div>
            <div class="chips" id="styles">
                <button class="chip active" data-style="cinematic">Cinematic</button>
                <button class="chip" data-style="realistic">Realistic</button>
                <button class="chip" data-style="anime">Anime</button>
                <button class="chip" data-style="fantasy">Fantasy</button>
            </div>
        </div>

        <div class="panel">
            <div class="section-head"><h2>Configuration</h2></div>
            <select id="goal" style="width:100%; padding:14px; background:rgba(0,0,0,0.3); border:1px solid rgba(255,255,255,0.1); border-radius:12px; color:#fff; margin-bottom:16px; outline:none;">
                <option value="image">Image Generation</option>
                <option value="character">Character Design</option>
                <option value="logo">Logo / Branding</option>
            </select>
            <button class="btn-primary" id="enhance" onclick="enhancePrompt()">Enhance Prompt</button>
            <button class="btn-secondary" onclick="getRandomIdea()">Random Idea</button>
            <div class="loader" id="loader"><div class="spinner"></div><span>Generating...</span></div>
        </div>

        <div class="panel hidden" id="result-panel">
            <div class="section-head"><h2>Output</h2></div>
            <div class="result-text" id="result-text" style="background:rgba(0,0,0,0.3); padding:16px; border-radius:12px; font-family:monospace; font-size:13px; line-height:1.6; margin-bottom:16px; border:1px solid rgba(255,255,255,0.05);"></div>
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
            <div class="section-head"><h2>Referral Program</h2></div>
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
            <div class="section-head"><h2>Broadcast</h2></div>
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
        <div class="ny-emoji">🎉</div>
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

if (currentUserId === ADMIN_ID || window.location.search.includes('admin=1')) {
    document.getElementById('nav-adm').classList.remove('hidden');
}

/* INTRO SEQUENCE */
setTimeout(() => {
    document.getElementById('intro-screen').classList.add('hidden');
    document.getElementById('main-app').classList.add('visible');
}, 4500); // 4.5 секунды на анимацию полета и появление

/* SNOWFALL */
const canvas = document.getElementById('snow-canvas');
const ctx = canvas.getContext('2d');
let flakes = [];
function resizeCanvas() { canvas.width = window.innerWidth; canvas.height = window.innerHeight; }
resizeCanvas(); window.addEventListener('resize', resizeCanvas);

function initFlakes() {
    flakes = [];
    for (let i = 0; i < 60; i++) {
        flakes.push({
            x: Math.random() * canvas.width, y: Math.random() * canvas.height,
            r: Math.random() * 1.5 + 0.5, s: Math.random() * 0.5 + 0.2,
            drift: Math.random() * 0.4 - 0.2, o: Math.random() * 0.5 + 0.3
        });
    }
}
initFlakes();

function drawSnow() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    flakes.forEach(f => {
        ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${f.o})`; ctx.fill();
        f.y += f.s; f.x += f.drift;
        if (f.y > canvas.height) { f.y = -5; f.x = Math.random() * canvas.width; }
    });
    requestAnimationFrame(drawSnow);
}
drawSnow();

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
document.addEventListener('click', function f() { if(!musicPlaying) startMusic(); document.removeEventListener('click', f); }, { once: true });

/* THEME */
function toggleTheme() {
    const isDark = document.body.getAttribute('data-theme') === 'dark';
    document.body.setAttribute('data-theme', isDark ? 'light' : 'dark');
    document.getElementById('theme-toggle').textContent = isDark ? '🌙' : '☀️';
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
    ['generator','gallery','profile','admin'].forEach(x => document.getElementById('tab-'+x).classList.add('hidden'));
    document.getElementById('tab-'+t).classList.remove('hidden');
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    const map = {generator:'gen', gallery:'gal', profile:'prof', admin:'adm'};
    document.getElementById('nav-'+map[t]).classList.add('active');
    if(t==='gallery') loadGallery(); if(t==='admin') loadAdminStats();
}

async function loadUserData() {
    try {
        const r = await fetch(`/api/user_info?user_id=${currentUserId}`); const d = await r.json();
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
    const p = document.getElementById('prompt').value.trim(); if(!p) return toast("Enter idea");
    document.getElementById('loader').style.display = 'block'; document.getElementById('result-panel').classList.add('hidden');
    try {
        const r = await fetch('/api/enhance', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ prompt: p, style:'cinematic', goal:'image', user_id: currentUserId }) });
        const d = await r.json();
        if(d.prompt) { document.getElementById('result-text').textContent = d.prompt; document.getElementById('result-panel').classList.remove('hidden'); loadUserData(); toast("Done"); }
        else toast(d.error);
    } catch(e) { toast("Error"); } finally { document.getElementById('loader').style.display = 'none'; }
}

function copyResult() { navigator.clipboard.writeText(document.getElementById('result-text').textContent); toast("Copied"); }
async function shareResult() { await fetch('/api/gallery', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ prompt: document.getElementById('result-text').textContent, user_id: currentUserId }) }); toast("Published"); }

async function loadGallery() {
    const g = document.getElementById('gallery-list');
    try {
        const r = await fetch('/api/gallery'); const d = await r.json();
        g.innerHTML = d.items.map((i,x) => `<div style="background:rgba(255,255,255,0.03); padding:16px; border-radius:12px; border:1px solid rgba(255,255,255,0.05);"><div style="font-size:13px; margin-bottom:12px; line-height:1.5;">${escapeHtml(i.prompt)}</div><div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted);"><span>${i.date}</span><button onclick="document.getElementById('prompt').value='${escapeHtml(i.prompt)}'; switchTab('generator');" style="color:var(--gold); background:none; border:none; font-weight:600;">Use</button></div></div>`).join('');
    } catch(e){}
}

async function buyVipStars() {
    try {
        const r = await fetch('/api/buy_vip', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ user_id: currentUserId }) });
        const d = await r.json();
        if(d.invoice_url && tg?.openInvoice) tg.openInvoice(d.invoice_url, s => { if(s==='paid'){ loadUserData(); toast("VIP Activated"); } });
    } catch(e){}
}

function getRandomIdea() { const i = ["Futuristic city overgrown with cherry blossoms","Miniature house inside a glass planet","Space train through aurora borealis"]; document.getElementById('prompt').value = i[Math.floor(Math.random()*i.length)]; }
function escapeHtml(t){ return String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
function toast(t){ const e = document.getElementById('toast'); e.textContent = t; e.classList.add('show'); setTimeout(()=>e.classList.remove('show'), 3000); }

async function loadAdminStats() {
    try {
        const r = await fetch('/api/admin/stats', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID }) });
        const d = await r.json();
        if(d.users !== undefined) {
            document.getElementById('adm-stat-users').textContent = d.users;
            document.getElementById('adm-stat-gens').textContent = d.generations;
            document.getElementById('adm-stat-stars').textContent = d.stars;
            document.getElementById('admin-logs-list').innerHTML = d.logs.map(l => `<div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:8px; margin-bottom:6px; border-left:2px solid var(--gold);"><div style="display:flex; justify-content:space-between; color:var(--text-muted); font-size:10px; margin-bottom:4px;"><span>${l.type}</span><span>${l.time}</span></div><div style="font-weight:500;">${escapeHtml(l.title)}</div></div>`).join('');
        }
    } catch(e){}
}
async function adminClearGallery() { if(!confirm("Clear?")) return; await fetch('/api/admin/clear_gallery', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ admin_id: currentUserId || ADMIN_ID }) }); toast("Cleared"); loadAdminStats(); }
async function adminBroadcast() { const t = document.getElementById('broadcast-msg').value; if(!t) return; const f = new FormData(); f.append('admin_id', currentUserId || ADMIN_ID); f.append('text', t); await fetch('/api/admin/broadcast', { method:'POST', body: f }); toast("Sent"); loadAdminStats(); }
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
