import requests
import time
import os
import threading
from flask import Flask
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

@app.route('/')
def home():
    return "V5.1 GOLD LIVE - Bot en ligne"

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", os.environ.get("BOT_TOKEN", ""))
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", os.environ.get("CHAT_ID", ""))

SYMBOL = "PAXGUSDT"
INTERVAL = "1h"

last_signal = ""
last_signal_time = None
last_heartbeat_hour = -1

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=10)
        print("Envoyé:", msg[:80])
    except Exception as e:
        print("Erreur Telegram:", e)

def get_klines(limit=250):
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": SYMBOL, "interval": INTERVAL, "limit": limit}
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    closes = [float(x[4]) for x in data]
    opens = [float(x[1]) for x in data]
    highs = [float(x[2]) for x in data]
    lows = [float(x[3]) for x in data]
    return closes, opens, highs, lows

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
    global last_signal, last_signal_time, last_heartbeat_hour
    try:
        closes, opens, highs, lows = get_klines()
        price = closes[-1]
        last_open = opens[-1]
        last_low = lows[-1]
        last_high = highs[-1]
        rsi = calc_rsi(closes)
        ema50 = calc_ema(closes, 50)
        ema200 = calc_ema(closes, 200)
        recent = closes[-48:]
        support = min(recent)
        resistance = max(recent)
        kin_time = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%H:%M")
        kin_hour = (datetime.now(timezone.utc) + timedelta(hours=1)).hour
        print(f"{kin_time} Kin - Prix: {price:.2f} RSI: {rsi:.1f} EMA50: {ema50:.2f} EMA200: {ema200:.2f} Sup: {support:.2f} Res: {resistance:.2f}")

        cond_achat_1 = price > ema200
        cond_achat_2 = 40 <= rsi <= 55
        proche_achat = (price < support * 1.01) or (abs(price - ema50) / ema50 < 0.005)
        rejet_achat = (closes[-1] > last_open) and (last_low < min(last_open, closes[-1]))
        cond_achat_3 = proche_achat and rejet_achat

        cond_vente_1 = price < ema200
        cond_vente_2 = 45 <= rsi <= 60
        proche_vente = (price > resistance * 0.99) or (abs(price - ema50) / ema50 < 0.005)
        rejet_vente = (closes[-1] < last_open) and (last_high > max(last_open, closes[-1]))
        cond_vente_3 = proche_vente and rejet_vente

        nb_achat = sum([cond_achat_1, cond_achat_2, cond_achat_3])
        nb_vente = sum([cond_vente_1, cond_vente_2, cond_vente_3])

        signal = None
        raison = ""
        sl = tp1 = tp2 = 0

        if cond_achat_1 and cond_achat_2 and cond_achat_3:
            signal = "ACHAT"
            sl = round(support - 15, 2) if price < support * 1.01 else round(ema50 - 25, 2)
            tp1 = round(price + 40, 2)
            tp2 = round(price + 75, 2)
            raison = f"Tendance haussière (Prix > EMA200) + RSI {rsi:.1f} refroidi + Rejet sur Support {support:.2f}$ / EMA50 {ema50:.2f}$"
        elif cond_vente_1 and cond_vente_2 and cond_vente_3:
            signal = "VENTE"
            sl = round(resistance + 15, 2) if price > resistance * 0.99 else round(ema50 + 25, 2)
            tp1 = round(price - 40, 2)
            tp2 = round(price - 75, 2)
            raison = f"Tendance baissière (Prix < EMA200) + RSI {rsi:.1f} réchauffé + Rejet sur Résistance {resistance:.2f}$ / EMA50
