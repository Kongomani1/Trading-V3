import requests
import time
import os
import threading
from flask import Flask
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

@app.route('/')
def home():
    return "V5 GOLD LIVE - Bot en ligne"

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", os.environ.get("BOT_TOKEN", ""))
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", os.environ.get("CHAT_ID", ""))

SYMBOL = "PAXGUSDT"
INTERVAL = "1h"
last_signal = ""
last_signal_time = None

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except Exception as e:
        print("Erreur Telegram:", e)

def get_klines(limit=250):
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": SYMBOL, "interval": INTERVAL, "limit": limit}
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    return [float(x[4]) for x in data]

def calc_rsi(closes, period=14):
    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    if len(gains) < period:
        return 50
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calc_ema(closes, period):
    k = 2 / (period + 1)
    ema = closes[0]
    for price in closes[1:]:
        ema = price * k + ema * (1 - k)
    return ema

def check_signal():
    global last_signal, last_signal_time
    try:
        closes = get_klines()
        price = closes[-1]
        rsi = calc_rsi(closes)
        ema50 = calc_ema(closes, 50)
        ema200 = calc_ema(closes, 200)
        recent = closes[-48:]
        support = min(recent)
        resistance = max(recent)
        kin_time = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%H:%M")
        print(f"{kin_time} Prix: {price:.2f} RSI: {rsi:.1f} Sup: {support:.2f} Res: {resistance:.2f}")

        signal = None
        raison = ""
        sl = tp1 = tp2 = 0

        if rsi < 30 and price > ema50 and price > ema200 and price < support * 1.002:
            signal = "ACHAT"
            raison = f"RSI {rsi:.1f} survente + Prix au-dessus EMA + Rebond sur support {support:.2f}$"
            sl = support * 0.997
            tp1 = resistance
            tp2 = resistance + (resistance - price)
        elif rsi > 70 and price < ema50 and price < ema200 and price > resistance * 0.998:
            signal = "VENTE"
            raison = f"RSI {rsi:.1f} surachat + Prix en-dessous EMA + Rejet sur résistance {resistance:.2f}$"
            sl = resistance * 1.003
            tp1 = support
            tp2 = support - (price - support)

        if signal:
            now = datetime.now()
            if last_signal == signal and last_signal_time and (now - last_signal_time).seconds < 14400:
                return
            last_signal = signal
            last_signal_time = now
            risque = abs(price - sl)
            gain1 = abs(tp1 - price)
            ratio = gain1 / risque if risque > 0 else 0
            emoji = "🟢" if signal == "ACHAT" else "🔴"
            msg = f"{emoji} SIGNAL {signal} OR - {kin_time} Kin\n\n💰 Entrée: {price:.2f}$\n📊 RSI: {rsi:.1f}\n📈 EMA50: {ema50:.2f}$ / EMA200: {ema200:.2f}$\n🧱 Support: {support:.2f}$ / Résistance: {resistance:.2f}$\n\n🎯 TP1: {tp1:.2f}$\n🎯 TP2: {tp2:.2f}$\n🛑 SL: {sl:.2f}$\n⚖️ Ratio: 1 pour {ratio:.1f}\n\n✅ Raison: {raison}\n\n⚠️ Si le prix touche le SL, tu sors."
            send_telegram(msg)
    except Exception as e:
        print("Erreur check:", e)

def bot_loop():
    send_telegram("✅ V5 GOLD LIVE - Bot à 3 conditions + TP/SL activé")
    while True:
        check_signal()
        time.sleep(900)

if __name__ == "__main__":
    threading.Thread(target=bot_loop, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
