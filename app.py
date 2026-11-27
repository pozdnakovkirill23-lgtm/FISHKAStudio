"""
FISHKA STUDIO — Telegram Mini App
Python 3.10+
Install: pip install flask pyTelegramBotAPI requests
"""
import requests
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
<section class="hero"><div class="eyebrow">YOUR IMAGINATION, AMPLIFIED</div><h1>Создавай красиво.<br><span>Создавай своё.</span></h1><p>Преврати короткую идею в сильный, детальный промт с помощью бесплатной AI-нейросети.</p></section>
<section class="panel">
<div class="section-head"><b>01 / Твоя идея</b><span class="hint">Опиши сцену</span></div>
<textarea id="prompt" maxlength="1200" placeholder="Например: уютная кофейня на Луне, вид из окна на Землю…"></textarea>
<div class="chips" id="styles"><button class="chip active" data-style="cinematic">🎬 Cinematic</button><button class="chip" data-style="realistic">📷 Реализм</button><button class="chip" data-style="anime">🌸 Anime</button><button class="chip" data-style="fantasy">🪄 Fantasy</button><button class="chip" data-style="3d">🧊 3D render</button><button class="chip" data-style="editorial">🖤 Editorial</button></div>
</section>
<section class="panel">
<div class="section-head"><b>02 / Направление промта</b><span class="hint">Выбери стиль</span></div>
<div class="options"><div class="field" style="grid-column:1/-1"><label for="goal">Тип промта</label><select id="goal"><option value="image">Для генерации изображения</option><option value="character">Дизайн персонажа</option><option value="logo">Логотип / айдентика</option><option value="product">Рекламный продуктовый кадр</option><option value="environment">Локация / окружение</option></select></div></div>
<div class="actions"><button class="primary" id="enhance">✦ Улучшить промт нейросетью</button><button class="secondary" id="idea" aria-label="Случайная идея">🎲</button></div>
<div class="subactions"><button id="copy">⧉ Копировать результат</button><button id="use">↻ Вернуть в редактор</button></div>
<div class="loader" id="loader"><div class="spinner"></div><span id="loadtext">AI улучшает твою идею…</span></div>
<div class="result" id="result"><div style="padding:17px"><div class="section-head"><b>Твой улучшенный промт</b><span class="hint">AI result</span></div><textarea id="result-prompt" style="min-height:180px" readonly placeholder="Здесь появится готовый промт…"></textarea><p class="hint" style="margin:10px 0 0">Копируй и используй результат в любом генераторе изображений.</p></div></div>
</section>

<div class="foot">FISHKA PROMPT LAB · AI PROMPT ENHANCER</div>
</div><div class="toast" id="toast"></div>
<script>
const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();
let style="cinematic",busy=false,lastResult="";
const $=id=>document.getElementById(id);
const styles={cinematic:"cinematic visual storytelling, dramatic coherent lighting, intentional composition",realistic:"photorealistic, believable materials and lighting, professional photography",anime:"polished anime illustration, expressive visual design, refined linework",fantasy:"fantasy concept art, immersive atmosphere, imaginative details","3d":"high-quality 3D render, physically based materials, art-directed lighting",editorial:"premium editorial art direction, refined composition, sophisticated visual language"};
const ideas=["Футуристический город, утопающий в цветущих сакурах","Миниатюрный домик внутри стеклянной планеты","Космический поезд мчится сквозь северное сияние","Лис в длинном плаще на улочках старого Токио","Парящий остров с водопадом из звёзд","Подводная библиотека с окнами в океан"];
document.querySelectorAll(".chip").forEach(b=>b.onclick=()=>{document.querySelectorAll(".chip").forEach(x=>x.classList.remove("active"));b.classList.add("active");style=b.dataset.style;haptic("selectionChanged")});
function haptic(type){try{if(type==="impactOccurred")tg?.HapticFeedback?.impactOccurred("light");else tg?.HapticFeedback?.[type]?.()}catch(e){}}
function toast(t){$("toast").textContent=t;$("toast").classList.add("show");setTimeout(()=>$("toast").classList.remove("show"),3000)}
$("idea").onclick=()=>{$("prompt").value=ideas[Math.floor(Math.random()*ideas.length)];haptic("selectionChanged")};
$("use").onclick=()=>{if(!lastResult){toast("Сначала улучши идею");return}$("prompt").value=lastResult;$("result").style.display="none";toast("Промт перенесён в редактор")};
$("copy").onclick=async()=>{let p=lastResult||$("prompt").value.trim();if(!p){toast("Пока нечего копировать");return}try{await navigator.clipboard.writeText(p);toast("Промт скопирован ✨")}catch(e){$("result-prompt").value=p;$("result-prompt").select();toast("Выдели и скопируй вручную")}};
$("enhance").onclick=async()=>{if(busy)return;let idea=$("prompt").value.trim();if(!idea){toast("Сначала опиши свою идею");return}busy=true;$("enhance").disabled=true;$("loader").style.display="block";$("result").style.display="none";$("loadtext").textContent="Нейросеть улучшает идею…";haptic("impactOccurred");
try{const r=await fetch("/api/enhance",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({prompt:idea,style:styles[style],goal:$("goal").value})});const raw=await r.text();let d;try{d=JSON.parse(raw)}catch(e){throw Error("Сервер ответил не JSON. Проверь запуск нового Python-файла.")}if(!r.ok||!d.prompt)throw Error(d.error||"Не удалось улучшить промт");lastResult=d.prompt;$("result-prompt").value=lastResult;$("result").style.display="block";$("result").scrollIntoView({behavior:"smooth",block:"nearest"});haptic("notificationOccurred");toast("Промт готов ✨")}catch(e){toast("Ошибка: "+e.message)}finally{$("loader").style.display="none";$("enhance").disabled=false;busy=false}};
</script>
</body></html>
"""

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
            try: detail=submitted.json().get("message","HTTP %s"%submitted.status_code)
            except ValueError: detail="AI Horde вернул HTML вместо JSON"
            return jsonify(error="AI Horde: %s"%str(detail)[:250]),502
        try: job=submitted.json()
        except ValueError: return jsonify(error="AI Horde прислал некорректный ответ"),502
        rid=job.get("id")
        if not rid: return jsonify(error=job.get("message","Не удалось создать запрос")),502
        deadline=time.time()+150
        while time.time()<deadline:
            time.sleep(3)
            sr=requests.get("https://aihorde.net/api/v2/generate/text/status/"+urllib.parse.quote(str(rid),safe=""),
                             headers=headers,timeout=20)
            if not sr.ok: return jsonify(error="Ошибка проверки очереди AI Horde (HTTP %s)"%sr.status_code),502
            try: status=sr.json()
            except ValueError: return jsonify(error="AI Horde вернул HTML при проверке статуса"),502
            if status.get("done"):
                gens=status.get("generations") or []
                if not gens: return jsonify(error="Модель завершила запрос без текста"),502
                result=str(gens[0].get("text","")).strip()
                result=re.sub(r"^(FINAL PROMPT:|Prompt:|Final prompt:)\s*","",result,flags=re.I).strip().strip('"`')
                if not result: return jsonify(error="Нейросеть вернула пустой промт"),502
                return jsonify(prompt=result,model=gens[0].get("model","AI Horde"))
        return jsonify(error="AI Horde сейчас в очереди. Подожди немного и попробуй снова."),504
    except requests.RequestException as exc:
        logging.warning("AI Horde text enhancement error: %s",exc)
        return jsonify(error="AI Horde временно недоступен. Попробуй позже."),502

@app.route("/health")
def health():
    return jsonify(status="ok", service="FishkaPrompt AI text-only", version="prompt-only-3")

@app.route("/api")
def api_info():
    return jsonify(
        service="Fishka Studio",
        generator="AI Horde text models",
        endpoints=["POST /api/generate", "GET /api/status/<request_id>"],
        version="horde-fixed-2",
    )

@bot.message_handler(commands=["start"])
def send_welcome(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🚀 Открыть Fishka Studio", web_app=WebAppInfo(url=PUBLIC_URL)))
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в Fishka Studio ✨\nУлучшай идеи и создавай профессиональные промты прямо в Telegram.",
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
