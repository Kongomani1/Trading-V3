import requests
import time
import os
from datetime import datetime, timezone, timedelta

BOT_TOKEN = os.environ.get("BOT_TOKEN", "METS_TON_TOKEN_ICI")
CHAT_ID = os.environ.get("CHAT_ID", "METS_TON_CHAT_ID_ICI")

SYMBOL = "PAXGUSDT"
INTERVAL = "1h"

last_signal = ""
last_signal_time = None

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=10)
        print("Envoyé:", msg[:60])
    except Exception as e:
        print("Erreur Telegram:", e)

def get_klines(limit=250):
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": SYMBOL, "interval": INTERVAL, "limit": limit}
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    closes = [float(x[4]) for x in data]
    return closes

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
        print(f"{kin_time} Kin - Prix: {price:.2f} RSI: {rsi:.1f} Sup: {support:.2f} Res: {resistance:.2f}")

        signal = None
        raison = ""
        sl = tp1 = tp2 = 0

        # --- SIGNAL ACHAT ---
        if rsi < 30 and price > ema50 and price > ema200 and price < support * 1.002:
            signal = "ACHAT"
            raison = f"RSI {rsi:.1f} survente + Prix au-dessus EMA + Rebond sur support {support:.2f}$"
            # SL juste sous le support, TP1 = résistance, TP2 = résistance + mouvement
            sl = support * 0.997  # 0.3% sous le support
            tp1 = resistance
            tp2 = resistance + (resistance - price)

        # --- SIGNAL VENTE ---
        elif rsi > 70 and price < ema50 and price < ema200 and price > resistance * 0.998:
            signal = "VENTE"
            raison = f"RSI {rsi:.1f} surachat + Prix en-dessous EMA + Rejet sur résistance {resistance:.2f}$"
            # SL juste au-dessus de la résistance, TP1 = support, TP2 = support - mouvement
            sl = resistance * 1.003  # 0.3% au-dessus de la résistance
            tp1 = support
            tp2 = support - (price - support)

        if signal:
            now = datetime.now()
            if last_signal == signal and last_signal_time and (now - last_signal_time).seconds < 14400:
                return
            last_signal = signal
            last_signal_time = now

            # Calcul du risque / gain
            risque = abs(price - sl)
            gain1 = abs(tp1 - price)
            ratio = gain1 / risque if risque > 0 else 0

            emoji = "🟢" if signal == "ACHAT" else "🔴"
            msg = f"{emoji} SIGNAL {signal} OR - {kin_time} Kin\n\n💰 Entrée: {price:.2f}$\n📊 RSI: {rsi:.1f}\n📈 EMA50: {ema50:.2f}$ / EMA200: {ema200:.2f}$\n🧱 Support: {support:.2f}$ / Résistance: {resistance:.2f}$\n\n🎯 TP1: {tp1:.2f}$\n🎯 TP2: {tp2:.2f}$\n🛑 SL: {sl:.2f}$\n⚖️ Ratio Risque/Gain TP1: 1 pour {ratio:.1f}\n\n✅ Raison: {raison}\n\n⚠️ Règle: Si le prix touche le SL, tu sors. Ne déplace jamais ton SL pour espérer."
            send_telegram(msg)
        else:
            if datetime.now().minute < 15:
                send_telegram(f"💛 V5 GOLD en vie - {kin_time} Kin - Or: {price:.2f}$ | RSI: {rsi:.1f} | Pas de signal.")

    except Exception as e:
        print("Erreur check:", e)

if __name__ == "__main__":
    send_telegram("✅ V5 GOLD LIVE - Bot à 3 conditions + TP/SL activé")
    while True:
        check_signal()
        time.sleep(900)
