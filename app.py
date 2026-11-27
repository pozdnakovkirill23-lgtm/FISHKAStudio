"""
FISHKA MINI APP — ALL-IN-ONE
Python 3.10+
Requirements: pip install flask pyTelegramBotAPI requests
"""
import os
import re
import urllib.parse
import threading
import logging
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
import requests

# ═══════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════

TOKEN = os.getenv("BOT_TOKEN") or """"
FISHKA MINI APP — ALL-IN-ONE
Python 3.10+
Requirements: pip install flask pyTelegramBotAPI requests
"""
import os
import re
import urllib.parse
import threading
import logging
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
import requests

# ═══════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════

TOKEN = os.getenv("BOT_TOKEN") or "9286939041:AAGpFo7mNPiOJB84LSuxh0zgcdFdZfWRbM"

# ВАЖНО: Сюда вставь HTTPS-ссылку, на которой будет крутиться этот скрипт.
# Например: "https://my-fishka-app.onrender.com"
# Если ссылки нет, бот не сможет открыть Mini App.
PUBLIC_URL = "https://fishkastudio.onrender.com" 

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ═══════════════════════════════════════════════════════════════════
#  HTML ИНТЕРФЕЙС (ФРОНТЕНД)
# ═══════════════════════════════════════════════════════════════════

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Fishka Studio</title>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        :root {
            --bg-color: var(--tg-theme-bg-color, #1c1c1e);
            --text-color: var(--tg-theme-text-color, #ffffff);
            --hint-color: var(--tg-theme-hint-color, #8e8e93);
            --button-color: var(--tg-theme-button-color, #0a84ff);
            --button-text: var(--tg-theme-button-text-color, #ffffff);
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0; padding: 20px;
            display: flex; flex-direction: column; align-items: center;
        }
        .container { width: 100%; max-width: 400px; }
        h1 { text-align: center; font-size: 24px; margin-bottom: 20px; }
        .card {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 12px; padding: 15px; margin-bottom: 15px;
        }
        textarea {
            width: 100%; height: 80px; background: transparent;
            border: none; color: var(--text-color);
            font-size: 16px; resize: none; outline: none;
        }
        .btn {
            width: 100%; padding: 15px; border-radius: 10px; border: none;
            background-color: var(--button-color); color: var(--button-text);
            font-size: 16px; font-weight: 600; cursor: pointer; margin-bottom: 10px;
        }
        .btn:active { opacity: 0.8; }
        .btn-secondary { background-color: rgba(255, 255, 255, 0.1); color: var(--text-color); }
        #image-container {
            width: 100%; border-radius: 12px; overflow: hidden;
            margin-top: 20px; display: none;
        }
        #image-container img { width: 100%; display: block; }
        .loader {
            border: 4px solid rgba(255,255,255,0.1); border-top: 4px solid var(--button-color);
            border-radius: 50%; width: 30px; height: 30px;
            animation: spin 1s linear infinite; margin: 20px auto; display: none;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <h1>✨ Fishka Studio</h1>
        <div class="card">
            <textarea id="prompt-input" placeholder="Опиши, что хочешь увидеть (например: дракон на скале)"></textarea>
        </div>
        <button class="btn" onclick="generateImage()">📸 Сгенерировать фото</button>
        <button class="btn btn-secondary" onclick="getRandomIdea()">🎲 Случайная идея</button>
        <div id="loader" class="loader"></div>
        <div id="image-container">
            <img id="result-image" src="" alt="Result">
        </div>
    </div>

    <script>
        const tg = window.Telegram.WebApp;
        tg.expand();

        function getRandomIdea() {
            const ideas = [
                "Дракон сидит на скале", "Самурай под неоновым дождем",
                "Космонавт в библиотеке на Марсе", "Огромный кит плывет по облакам",
                "Кот детектив в дождливом городе"
            ];
            document.getElementById('prompt-input').value = ideas[Math.floor(Math.random() * ideas.length)];
        }

        async function generateImage() {
            const prompt = document.getElementById('prompt-input').value;
            if (!prompt) {
                tg.showAlert("Пожалуйста, напиши идею!");
                return;
            }

            const loader = document.getElementById('loader');
            const imgContainer = document.getElementById('image-container');
            const img = document.getElementById('result-image');

            loader.style.display = 'block';
            imgContainer.style.display = 'none';
            tg.HapticFeedback.impactOccurred('medium');

            try {
                // Отправляем запрос на наш же Python-сервер
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ prompt: prompt })
                });

                const data = await response.json();
                
                if (data.image_url) {
                    img.src = data.image_url;
                    imgContainer.style.display = 'block';
                    tg.HapticFeedback.notificationOccurred('success');
                } else {
                    tg.showAlert("Ошибка генерации: " + (data.error || "Неизвестно"));
                }
            } catch (e) {
                tg.showAlert("Ошибка сети: " + e.message);
            } finally {
                loader.style.display = 'none';
            }
        }
    </script>
</body>
</html>
"""

# ═══════════════════════════════════════════════════════════════════
#  FLASK ROUTES (БЭКЕНД)
# ═══════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    """Отдает HTML-страницу Mini App."""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/generate', methods=['POST'])
def generate_image():
    """Принимает текст из Mini App и возвращает URL картинки."""
    data = request.json
    prompt = data.get('prompt', '')
    
    # Очищаем от кириллицы
    clean_prompt = re.sub(r'[^\x00-\x7F]+', '', prompt).strip()
    if not clean_prompt:
        clean_prompt = "cinematic scene, highly detailed"
        
    final_prompt = f"{clean_prompt}, cinematic lighting, 8k resolution, masterpiece, sharp focus"
    encoded_prompt = urllib.parse.quote(final_prompt)
    
    # Генерируем через Pollinations
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&model=flux"
    
    return jsonify({"image_url": image_url})

# ═══════════════════════════════════════════════════════════════════
#  TELEGRAM BOT (ОТПРАВЛЯЕТ КНОПКУ)
# ═══════════════════════════════════════════════════════════════════

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    # Кнопка открывает Mini App по нашему URL
    markup.add(InlineKeyboardButton("🚀 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    
    bot.send_message(
        message.chat.id,
        "Привет! Нажми на кнопку ниже, чтобы открыть студию прямо внутри Telegram.",
        reply_markup=markup
    )

def run_bot():
    logging.info("Бот запущен...")
    bot.infinity_polling()

# ═══════════════════════════════════════════════════════════════════
#  ЗАПУСК
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    # Запускаем бота в фоновом потоке
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.daemon = True
    bot_thread.start()
    
    # Запускаем веб-сервер
    port = int(os.environ.get('PORT', 5000))
    logging.info(f"Веб-сервер запущен на порту {port}...")
    app.run(host='0.0.0.0', port="

# ВАЖНО: Сюда вставь HTTPS-ссылку, на которой будет крутиться этот скрипт.
# Например: "https://my-fishka-app.onrender.com"
# Если ссылки нет, бот не сможет открыть Mini App.
PUBLIC_URL = "https://твой-сайт.com" 

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ═══════════════════════════════════════════════════════════════════
#  HTML ИНТЕРФЕЙС (ФРОНТЕНД)
# ═══════════════════════════════════════════════════════════════════

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Fishka Studio</title>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        :root {
            --bg-color: var(--tg-theme-bg-color, #1c1c1e);
            --text-color: var(--tg-theme-text-color, #ffffff);
            --hint-color: var(--tg-theme-hint-color, #8e8e93);
            --button-color: var(--tg-theme-button-color, #0a84ff);
            --button-text: var(--tg-theme-button-text-color, #ffffff);
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0; padding: 20px;
            display: flex; flex-direction: column; align-items: center;
        }
        .container { width: 100%; max-width: 400px; }
        h1 { text-align: center; font-size: 24px; margin-bottom: 20px; }
        .card {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 12px; padding: 15px; margin-bottom: 15px;
        }
        textarea {
            width: 100%; height: 80px; background: transparent;
            border: none; color: var(--text-color);
            font-size: 16px; resize: none; outline: none;
        }
        .btn {
            width: 100%; padding: 15px; border-radius: 10px; border: none;
            background-color: var(--button-color); color: var(--button-text);
            font-size: 16px; font-weight: 600; cursor: pointer; margin-bottom: 10px;
        }
        .btn:active { opacity: 0.8; }
        .btn-secondary { background-color: rgba(255, 255, 255, 0.1); color: var(--text-color); }
        #image-container {
            width: 100%; border-radius: 12px; overflow: hidden;
            margin-top: 20px; display: none;
        }
        #image-container img { width: 100%; display: block; }
        .loader {
            border: 4px solid rgba(255,255,255,0.1); border-top: 4px solid var(--button-color);
            border-radius: 50%; width: 30px; height: 30px;
            animation: spin 1s linear infinite; margin: 20px auto; display: none;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <h1>✨ Fishka Studio</h1>
        <div class="card">
            <textarea id="prompt-input" placeholder="Опиши, что хочешь увидеть (например: дракон на скале)"></textarea>
        </div>
        <button class="btn" onclick="generateImage()">📸 Сгенерировать фото</button>
        <button class="btn btn-secondary" onclick="getRandomIdea()">🎲 Случайная идея</button>
        <div id="loader" class="loader"></div>
        <div id="image-container">
            <img id="result-image" src="" alt="Result">
        </div>
    </div>

    <script>
        const tg = window.Telegram.WebApp;
        tg.expand();

        function getRandomIdea() {
            const ideas = [
                "Дракон сидит на скале", "Самурай под неоновым дождем",
                "Космонавт в библиотеке на Марсе", "Огромный кит плывет по облакам",
                "Кот детектив в дождливом городе"
            ];
            document.getElementById('prompt-input').value = ideas[Math.floor(Math.random() * ideas.length)];
        }

        async function generateImage() {
            const prompt = document.getElementById('prompt-input').value;
            if (!prompt) {
                tg.showAlert("Пожалуйста, напиши идею!");
                return;
            }

            const loader = document.getElementById('loader');
            const imgContainer = document.getElementById('image-container');
            const img = document.getElementById('result-image');

            loader.style.display = 'block';
            imgContainer.style.display = 'none';
            tg.HapticFeedback.impactOccurred('medium');

            try {
                // Отправляем запрос на наш же Python-сервер
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ prompt: prompt })
                });

                const data = await response.json();
                
                if (data.image_url) {
                    img.src = data.image_url;
                    imgContainer.style.display = 'block';
                    tg.HapticFeedback.notificationOccurred('success');
                } else {
                    tg.showAlert("Ошибка генерации: " + (data.error || "Неизвестно"));
                }
            } catch (e) {
                tg.showAlert("Ошибка сети: " + e.message);
            } finally {
                loader.style.display = 'none';
            }
        }
    </script>
</body>
</html>
"""

# ═══════════════════════════════════════════════════════════════════
#  FLASK ROUTES (БЭКЕНД)
# ═══════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    """Отдает HTML-страницу Mini App."""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/generate', methods=['POST'])
def generate_image():
    """Принимает текст из Mini App и возвращает URL картинки."""
    data = request.json
    prompt = data.get('prompt', '')
    
    # Очищаем от кириллицы
    clean_prompt = re.sub(r'[^\x00-\x7F]+', '', prompt).strip()
    if not clean_prompt:
        clean_prompt = "cinematic scene, highly detailed"
        
    final_prompt = f"{clean_prompt}, cinematic lighting, 8k resolution, masterpiece, sharp focus"
    encoded_prompt = urllib.parse.quote(final_prompt)
    
    # Генерируем через Pollinations
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&model=flux"
    
    return jsonify({"image_url": image_url})

# ═══════════════════════════════════════════════════════════════════
#  TELEGRAM BOT (ОТПРАВЛЯЕТ КНОПКУ)
# ═══════════════════════════════════════════════════════════════════

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    # Кнопка открывает Mini App по нашему URL
    markup.add(InlineKeyboardButton("🚀 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    
    bot.send_message(
        message.chat.id,
        "Привет! Нажми на кнопку ниже, чтобы открыть студию прямо внутри Telegram.",
        reply_markup=markup
    )

def run_bot():
    logging.info("Бот запущен...")
    bot.infinity_polling()

# ═══════════════════════════════════════════════════════════════════
#  ЗАПУСК
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    # Запускаем бота в фоновом потоке
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.daemon = True
    bot_thread.start()
    
    # Запускаем веб-сервер
    port = int(os.environ.get('PORT', 5000))
    logging.info(f"Веб-сервер запущен на порту {port}...")
    app.run(host='0.0.0.0', port=port) 
  
