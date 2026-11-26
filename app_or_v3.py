import os, threading, urllib.request, urllib.parse, time, json
from flask import Flask
from datetime import datetime


web_app = Flask(__name__)
@web_app.route('/')
def home(): return "V4 GOLD Bot LIVE"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host='0.0.0.0', port=port)
threading.Thread(target=run_web, daemon=True).start()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_BOT")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("TELEGRAM_CHAT")

def send(msg):
    try:
        if not BOT_TOKEN or not CHAT_ID:
            print("TOKEN ou CHAT_ID manquant")
            return
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage?chat_id={CHAT_ID}&text={urllib.parse.quote(msg)}"
        urllib.request.urlopen(url, timeout=15).read()
        print("Envoye Telegram")
    except Exception as e:
        print(f"Erreur Telegram: {e}")

def get_gold():
    try:
        d = json.loads(urllib.request.urlopen("https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd", timeout=10).read())
        return d['pax-gold']['usd']
    except:
        return 4150

from datetime import timezone, timedelta
kin = timezone(timedelta(hours=1))
send(f"✅ V4 GOLD LIVE - {datetime.now(kin).strftime('%H:%M')} Kin - Bot relance")
sent_briefing_today = ""

while True:
    try:
        now = datetime.now(kin)
        h = now.strftime("%H:%M")
        day = now.strftime("%Y-%m-%d")
        # Briefing 7h00
        if h == "07:00" and sent_briefing_today != day:
            price = get_gold()
            txt = f"☀️ BRIEFING OR 7h00 Kin\nPrix Or: {price} $\n\nAujourd'hui: Surveille CPI / NFP / FOMC si prevu.\nRegle: Pas de trade pendant news, attends M5 cassure + retest.\nSupport: 3500$ / Resistance: 3602$"
            send(txt)
            sent_briefing_today = day
        # Heartbeat chaque heure pile pour prouver qu'il vit
        if now.minute == 0 and now.second < 10:
            price = get_gold()
            send(f"💛 V4 GOLD en vie - {h} Kin - Or: {price} $")
            time.sleep(60)
        time.sleep(10)
    except Exception as e:
        print(e)
        time.sleep(30)
