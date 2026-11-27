"""
FISHKA STUDIO — Telegram Mini App
Python 3.10+
Install: pip install flask pyTelegramBotAPI requests
"""
import os
import re
import urllib.parse
import threading
import logging
import time
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# CONFIG — сохранены исходные токен и ссылка
TOKEN = os.getenv("BOT_TOKEN") or "9197238423:AAEa5uX09HhWA3AscWjR7F6Rq28RQz6udWs"
PUBLIC_URL = "https://fishkastudio.onrender.com"

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

HTML_TEMPLATE = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#090b14">
<title>Fishka Studio</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root{--bg:#090b14;--panel:rgba(255,255,255,.065);--line:rgba(255,255,255,.11);--muted:#929ab5;--text:#f7f8ff;--purple:#8b5cf6;--cyan:#43d9ff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 8% 0%,#29204d 0,transparent 38%),radial-gradient(ellipse at 100% 30%,#102d48 0,transparent 34%),var(--bg);color:var(--text);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;min-height:100vh;padding:18px 15px 34px}
button,textarea,select{font:inherit}button{cursor:pointer;border:0;color:inherit}.app{max-width:510px;margin:auto}.top{display:flex;align-items:center;justify-content:space-between;margin:5px 2px 24px}.brand{display:flex;align-items:center;gap:11px}.logo{width:43px;height:43px;border-radius:15px;display:grid;place-items:center;background:linear-gradient(135deg,#a855f7,#4f46e5 58%,#06b6d4);box-shadow:0 8px 30px #7552ee55;font-size:23px}.brand strong{display:block;font-size:18px;letter-spacing:-.4px}.brand small{color:var(--muted);font-size:11px;letter-spacing:1.6px;text-transform:uppercase}.status{border:1px solid var(--line);border-radius:30px;padding:7px 10px;color:#c7c9df;font-size:11px;background:#ffffff08}
.hero{margin:0 0 20px}.eyebrow{color:#b6a1ff;font-size:11px;font-weight:800;letter-spacing:2px;text-transform:uppercase}.hero h1{font-size:clamp(29px,8vw,39px);line-height:1.07;letter-spacing:-1.6px;margin:9px 0 10px;font-weight:850}.hero h1 span{background:linear-gradient(90deg,#c4a5ff,#69e1ff);-webkit-background-clip:text;background-clip:text;color:transparent}.hero p{color:var(--muted);margin:0;font-size:13px;max-width:350px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:23px;padding:17px;margin-bottom:14px;backdrop-filter:blur(18px);box-shadow:0 12px 40px #00000015}.section-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}.section-head b{font-size:14px}.hint{font-size:11px;color:var(--muted)}textarea{width:100%;min-height:112px;resize:vertical;border:1px solid #ffffff12;background:#070a13a8;border-radius:15px;padding:14px;color:var(--text);outline:none;line-height:1.5}textarea:focus{border-color:#9b7aff88;box-shadow:0 0 0 3px #8b5cf615}textarea::placeholder{color:#727b98}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:11px}.chip{padding:8px 11px;border:1px solid var(--line);border-radius:30px;background:#ffffff06;color:#c6c9dc;font-size:11px}.chip.active{background:#8b5cf626;border-color:#a78bfa88;color:#e5d9ff}
.options{display:grid;grid-template-columns:1fr 1fr;gap:10px}.field label{display:block;color:var(--muted);font-size:11px;margin:0 0 7px 2px}.field select{width:100%;padding:12px 10px;background:#101321;border:1px solid var(--line);border-radius:12px;color:#eee;outline:none}
.actions{display:grid;grid-template-columns:1fr auto;gap:9px;margin-top:14px}.primary{border-radius:15px;padding:15px 14px;background:linear-gradient(110deg,#8b5cf6,#5965f5 60%,#278fc9);font-weight:800;box-shadow:0 9px 24px #6555e933;transition:transform .15s,opacity .15s}.primary:active{transform:scale(.985)}.secondary{border-radius:15px;padding:0 15px;background:#ffffff0b;border:1px solid var(--line);font-size:13px;font-weight:700}
.subactions{display:flex;gap:8px;margin-top:9px}.subactions button{flex:1;padding:10px;border-radius:12px;background:transparent;color:var(--muted);border:1px solid #ffffff0c;font-size:12px}
.loader{display:none;text-align:center;padding:22px;color:#c9c4ff;font-size:12px}.spinner{width:27px;height:27px;margin:0 auto 10px;border:3px solid #ffffff20;border-top-color:#a78bfa;border-radius:50%;animation:spin .75s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
.result{display:none;overflow:hidden;border-radius:20px;border:1px solid var(--line);background:#080a12;margin-top:14px}.result img{display:block;width:100%;height:auto;min-height:180px;object-fit:contain;background:#090b14}.resultbar{padding:12px;display:flex;gap:8px}.resultbar button{flex:1;padding:11px;border-radius:12px;background:#ffffff0c;font-size:12px}.history{display:flex;gap:9px;overflow-x:auto;padding:2px 0 5px}.history img{width:72px;height:72px;object-fit:cover;border-radius:12px;border:1px solid var(--line);flex-shrink:0}.toast{position:fixed;left:50%;bottom:22px;transform:translate(-50%,20px);opacity:0;pointer-events:none;background:#24233b;border:1px solid #ffffff20;padding:11px 16px;border-radius:30px;font-size:12px;transition:.25s;z-index:5}.toast.show{opacity:1;transform:translate(-50%,0)}.foot{text-align:center;color:#626b87;font-size:10px;margin-top:22px}
@media(min-width:480px){body{padding-top:27px}.panel{padding:20px}}
</style>
</head>
<body>
<div class="app">
<header class="top"><div class="brand"><div class="logo">✦</div><div><strong>Fishka Studio</strong><small>AI creative lab</small></div></div><div class="status">✧ MINI APP</div></header>
<section class="hero"><div class="eyebrow">YOUR IMAGINATION, AMPLIFIED</div><h1>Создавай красиво.<br><span>Создавай своё.</span></h1><p>Прокачай идею в профессиональный промт и преврати её в изображение.</p></section>
<section class="panel">
<div class="section-head"><b>01 / Твоя идея</b><span class="hint">Опиши сцену</span></div>
<textarea id="prompt" maxlength="1200" placeholder="Например: уютная кофейня на Луне, вид из окна на Землю…"></textarea>
<div class="chips" id="styles"><button class="chip active" data-style="cinematic">🎬 Cinematic</button><button class="chip" data-style="realistic">📷 Реализм</button><button class="chip" data-style="anime">🌸 Anime</button><button class="chip" data-style="fantasy">🪄 Fantasy</button><button class="chip" data-style="3d">🧊 3D render</button><button class="chip" data-style="editorial">🖤 Editorial</button></div>
</section>
<section class="panel">
<div class="section-head"><b>02 / Настройки кадра</b><span class="hint">На твой вкус</span></div>
<div class="options">
<div class="field"><label for="ratio">Формат</label><select id="ratio"><option value="1024,1024">Квадрат · 1:1</option><option value="832,1216">Портрет · 2:3</option><option value="1216,832">Пейзаж · 3:2</option><option value="1024,1792">Story · 9:16</option><option value="1792,1024">Wide · 16:9</option></select></div>
<div class="field"><label for="quality">Детализация</label><select id="quality"><option value="detailed">Высокая</option><option value="balanced">Сбалансированная</option><option value="minimal">Минимализм</option></select></div>
</div>
<div class="actions"><button class="primary" id="generate">✦ Сгенерировать изображение</button><button class="secondary" id="idea" aria-label="Случайная идея">🎲</button></div>
<div class="subactions"><button id="enhance">✧ Улучшить промт</button><button id="copy">⧉ Копировать промт</button></div>
<div class="loader" id="loader"><div class="spinner"></div><span id="loadtext">Создаём твою идею…</span></div>
<div class="result" id="result"><img id="image" alt="Сгенерированное изображение"><div class="resultbar"><button id="open">↗ Открыть оригинал</button><button id="again">↻ Ещё вариант</button></div></div>
</section>
<section class="panel" id="historypanel" style="display:none"><div class="section-head"><b>Недавние работы</b><span class="hint">В этой сессии</span></div><div class="history" id="history"></div></section>
<div class="foot">FISHKA STUDIO · CREATE SOMETHING EXTRAORDINARY</div>
</div><div class="toast" id="toast"></div>
<script>
const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();
let style="cinematic",lastPrompt="",lastUrl="",busy=false;
const $=id=>document.getElementById(id);
const styles={cinematic:"cinematic photography, dramatic composition, atmospheric lighting, film still",realistic:"photorealistic, natural skin and materials, realistic lighting, professional photography",anime:"beautiful anime illustration, expressive details, refined line art, vibrant color design",fantasy:"epic fantasy concept art, magical atmosphere, intricate worldbuilding, painterly details", "3d":"high-end 3D render, physically based materials, studio lighting, polished composition",editorial:"luxury editorial photography, art direction, fashion magazine aesthetic, refined composition"};
const ideas=["Футуристический город, утопающий в цветущих сакурах","Миниатюрный домик внутри стеклянной планеты","Космический поезд мчится сквозь северное сияние","Лис в длинном плаще на улочках старого Токио","Парящий остров с водопадом из звёзд","Подводная библиотека с окнами в океан"];
document.querySelectorAll(".chip").forEach(b=>b.onclick=()=>{document.querySelectorAll(".chip").forEach(x=>x.classList.remove("active"));b.classList.add("active");style=b.dataset.style;haptic("selectionChanged")});
function haptic(type){try{tg?.HapticFeedback?.[type]?.(type==="impactOccurred"?"light":undefined)}catch(e){}}
function toast(t){$("toast").textContent=t;$("toast").classList.add("show");setTimeout(()=>$("toast").classList.remove("show"),2200)}
function buildPrompt(){let p=$("prompt").value.trim();if(!p)return "";let detail=$("quality").value==="minimal"?"clean composition, restrained details":$("quality").value==="balanced"?"balanced detail, clear focal point":"intricate details, exceptional texture, crisp focus";return `${p}, ${styles[style]}, ${detail}, professional visual quality`.replace(/\s+/g," ").trim()}
$("idea").onclick=()=>{$("prompt").value=ideas[Math.floor(Math.random()*ideas.length)];haptic("selectionChanged")};
$("enhance").onclick=()=>{let p=buildPrompt();if(!p){toast("Сначала напиши идею");return}$("prompt").value=p;lastPrompt=p;toast("Промт прокачан ✨");haptic("notificationOccurred")};
$("copy").onclick=async()=>{let p=buildPrompt();if(!p){toast("Пока нечего копировать");return}try{await navigator.clipboard.writeText(p);toast("Промт скопирован")}catch(e){$("prompt").select();toast("Выдели и скопируй промт")}};
async function generate(){if(busy)return;let p=buildPrompt();if(!p){toast("Добавь идею для изображения");return}busy=true;lastPrompt=p;$("generate").disabled=true;$("loader").style.display="block";$("result").style.display="none";$("loadtext").textContent="Генерируем изображение…";haptic("impactOccurred");
try{const r=await fetch("/api/generate",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({prompt:p,ratio:$("ratio").value})});const raw=await r.text();let d;try{d=JSON.parse(raw)}catch(parseError){const preview=raw.replace(/<[^>]*>/g," ").replace(/\\s+/g," ").trim().slice(0,120);throw Error("Ответ не JSON · HTTP "+r.status+" · "+r.url+" · "+(preview||r.headers.get("content-type")||"пустой ответ"))}if(!r.ok||!d.request_id)throw Error(d.error||"Не удалось отправить запрос");$("loadtext").textContent="Запрос в очереди AI Horde…";let started=Date.now();while(Date.now()-started<300000){await new Promise(resolve=>setTimeout(resolve,4500));const sr=await fetch("/api/status/"+encodeURIComponent(d.request_id),{headers:{"Accept":"application/json"}});const statusRaw=await sr.text();try{d=JSON.parse(statusRaw)}catch(parseError){throw Error("Статус не JSON · HTTP "+sr.status+" · "+sr.url+" · "+statusRaw.replace(/<[^>]*>/g," ").replace(/\\s+/g," ").trim().slice(0,100))}if(!sr.ok)throw Error(d.error||"Ошибка проверки очереди");if(d.image_url)break;if(d.done&& !d.image_url)throw Error(d.error||"AI Horde не смог выполнить запрос");$("loadtext").textContent=d.wait_time?`В очереди · примерно ${Math.max(1,Math.ceil(d.wait_time/60))} мин`:"В очереди AI Horde · ждём свободный GPU…"}if(!d.image_url)throw Error("Генерация заняла слишком долго. Попробуй ещё раз.");lastUrl=d.image_url;$("image").src=d.image_url;$("result").style.display="block";$("historypanel").style.display="block";const thumb=document.createElement("img");thumb.src=d.image_url;thumb.alt="Работа";thumb.onclick=()=>{$("image").src=d.image_url;$("result").style.display="block";lastUrl=d.image_url};$("history").prepend(thumb);if($("history").children.length>8)$("history").lastChild.remove();haptic("notificationOccurred");$("result").scrollIntoView({behavior:"smooth",block:"nearest"})}catch(e){toast("Ошибка: "+e.message)}finally{$("loader").style.display="none";$("generate").disabled=false;busy=false}}
$("generate").onclick=generate;$("again").onclick=generate;$("open").onclick=()=>{if(lastUrl)tg?.openLink?tg.openLink(lastUrl):window.open(lastUrl,"_blank")};
</script>
</body></html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/enhance", methods=["POST"])
def enhance_prompt():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify(error="Введите идею"), 400
    if len(prompt) > 1200:
        return jsonify(error="Слишком длинный промт"), 400
    return jsonify({"prompt": prompt})

@app.route("/api/generate", methods=["POST"])
def generate_image():
    """Submit an anonymous, keyless request to AI Horde."""
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify(error="Введите идею для изображения"), 400
    prompt = prompt[:1500]
    try:
        width, height = (int(x) for x in str(data.get("ratio", "1024,1024")).split(","))
        allowed = {832, 1024, 1216, 1792}
        if width not in allowed or height not in allowed:
            width, height = 1024, 1024
    except (ValueError, TypeError):
        width, height = 1024, 1024

    payload = {
        "prompt": prompt,
        "params": {
            "width": width,
            "height": height,
            "steps": 25,
            "n": 1,
            "cfg_scale": 7,
            "sampler_name": "k_euler",
        },
        "models": ["stable_diffusion"],
        "dry_run": False,
    }
    headers = {
        "apikey": "0000000000",
        "Client-Agent": "FishkaStudio:2.0:TelegramMiniApp",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(
            "https://aihorde.net/api/v2/generate/async",
            json=payload, headers=headers, timeout=25,
        )
        if not response.ok:
            try:
                upstream = response.json()
                detail = upstream.get("message") or upstream.get("errors") or upstream
            except ValueError:
                detail = "AI Horde вернул HTML вместо JSON (HTTP %s)" % response.status_code
            logging.warning("AI Horde submit HTTP %s: %s", response.status_code, detail)
            return jsonify(error="AI Horde: %s" % str(detail)[:350]), 502
        try:
            result = response.json()
        except ValueError:
            logging.warning("AI Horde submit returned non-JSON: %s", response.text[:250])
            return jsonify(error="AI Horde вернул некорректный ответ. Попробуй позже."), 502
        if not result.get("id"):
            return jsonify(error=result.get("message", "AI Horde не вернул ID запроса")), 502
        return jsonify({
            "request_id": result["id"],
            "wait_time": result.get("wait_time", 0),
            "queue_position": result.get("queue_position", 0),
        })
    except requests.RequestException as exc:
        logging.warning("AI Horde submit error: %s", exc)
        return jsonify(error="AI Horde сейчас недоступен. Попробуй чуть позже."), 502

@app.route("/api/status/<request_id>", methods=["GET"])
def image_status(request_id):
    """Poll AI Horde and return the first completed image."""
    if not re.fullmatch(r"[a-fA-F0-9-]{8,64}", request_id):
        return jsonify(error="Некорректный ID запроса"), 400
    headers = {
        "apikey": "0000000000",
        "Client-Agent": "FishkaStudio:2.0:TelegramMiniApp",
    }
    try:
        # The lightweight check endpoint is designed for queue polling.
        response = requests.get(
            f"https://aihorde.net/api/v2/generate/check/{request_id}",
            headers=headers, timeout=20,
        )
        if not response.ok:
            try:
                detail = response.json().get("message", "HTTP %s" % response.status_code)
            except ValueError:
                detail = "AI Horde вернул HTML (HTTP %s)" % response.status_code
            return jsonify(error="Ошибка AI Horde: %s" % str(detail)[:250]), 502
        try:
            check = response.json()
        except ValueError:
            return jsonify(error="AI Horde прислал не JSON при проверке очереди"), 502
        if check.get("done") or check.get("finished", 0) >= 1:
            # Fetch final image only once the job is completed.
            final_response = requests.get(
                f"https://aihorde.net/api/v2/generate/status/{request_id}",
                headers=headers, timeout=25,
            )
            if not final_response.ok:
                return jsonify(error="AI Horde завершил запрос, но не отдал результат"), 502
            try:
                status = final_response.json()
            except ValueError:
                return jsonify(error="AI Horde вернул HTML вместо изображения/JSON"), 502
        else:
            return jsonify(
                done=False,
                wait_time=check.get("wait_time", 0),
                queue_position=check.get("queue_position", 0),
            )
        if status.get("done") and status.get("generations"):
            image = status["generations"][0].get("img", "")
            # Horde usually returns a base64 data URI; also accept a direct URL.
            if image.startswith("http://") or image.startswith("https://") or image.startswith("data:image/"):
                image_url = image
            elif image:
                image_url = "data:image/png;base64," + image
            else:
                image_url = ""
            if image_url:
                return jsonify(done=True, image_url=image_url)
            return jsonify(done=True, error="AI Horde завершил запрос, но не вернул изображение")
        return jsonify(
            done=bool(status.get("done")),
            wait_time=status.get("wait_time", 0),
            queue_position=status.get("queue_position", 0),
        )
    except requests.RequestException as exc:
        logging.warning("AI Horde status error: %s", exc)
        return jsonify(error="Не удалось проверить статус AI Horde"), 502

@app.route("/health")
def health():
    return jsonify(status="ok", service="Fishka Studio AI Horde", version="horde-fixed-2")

@app.route("/api")
def api_info():
    return jsonify(
        service="Fishka Studio",
        generator="AI Horde",
        endpoints=["POST /api/generate", "GET /api/status/<request_id>"],
        version="horde-fixed-2",
    )

@bot.message_handler(commands=["start"])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🚀 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в Fishka Studio ✨\nСоздавай промты и генерируй изображения прямо в Telegram.",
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
