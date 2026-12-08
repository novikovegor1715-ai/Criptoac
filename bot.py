import os
import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone

# КРИПТОАС — Bybit signal bot

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

BYBIT_URL = "https://api.bybit.com/v5/market/kline"

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "15"
CANDLE_LIMIT = 100


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CryptoAssignalBot/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def get_candles(symbol):
    params = urllib.parse.urlencode({
        "category": "linear",
        "symbol": symbol,
        "interval": TIMEFRAME,
        "limit": CANDLE_LIMIT
    })

    data = get_json(BYBIT_URL + "?" + params)

    if data.get("retCode") != 0:
        raise RuntimeError("Ошибка Bybit: " + str(data.get("retMsg")))

    candles = data["result"]["list"]

    # Bybit отдаёт свечи от новых к старым.
    candles.reverse()

    return candles


def calculate_ema(values, period):
    multiplier = 2 / (period + 1)
    ema = values[0]

    result = [ema]

    for value in values[1:]:
        ema = (value - ema) * multiplier + ema
        result.append(ema)

    return result


def analyze(symbol):
    candles = get_candles(symbol)

    # Исключаем последнюю свечу: она может быть незакрытой.
    closed = candles[:-1]

    if len(closed) < 30:
        return None

    closes = [float(candle[4]) for candle in closed]

    ema9 = calculate_ema(closes, 9)
    ema21 = calculate_ema(closes, 21)

    previous_fast = ema9[-2]
    previous_slow = ema21[-2]

    current_fast = ema9[-1]
    current_slow = ema21[-1]

    price = closes[-1]

    if previous_fast <= previous_slow and current_fast > current_slow:
        direction = "BUY"
        emoji = "🟢"
        description = "Возможный восходящий сигнал"

    elif previous_fast >= previous_slow and current_fast < current_slow:
        direction = "SELL"
        emoji = "🔴"
        description = "Возможный нисходящий сигнал"

    else:
        return None

    candle_time = datetime.fromtimestamp(
        int(closed[-1][0]) / 1000,
        tz=timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    return (
        f"{emoji} КРИПТОАС — СИГНАЛ\n\n"
        f"Монета: {symbol}\n"
        f"Направление: {direction}\n"
        f"Цена закрытия: {price:.4f} USDT\n"
        f"Таймфрейм: 15 минут\n"
        f"EMA 9 / EMA 21\n\n"
        f"{description}\n"
        f"Свеча: {candle_time}\n\n"
        f"⚠️ Это аналитический сигнал, не гарантия прибыли. "
        f"Перед сделкой проверь риск."
    )


def send_telegram(message):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        raise RuntimeError("Не настроены TELEGRAM_TOKEN и CHAT_ID")

    url = (
        f"https://api.telegram.org/bot"
        f"{TELEGRAM_TOKEN}/sendMessage"
    )

    payload = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message
    }).encode("utf-8")

    request = urllib.request.Request(url, data=payload)

    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError("Ошибка Telegram: " + str(result))


def main():
    print("КРИПТОАС запущен")

    for symbol in SYMBOLS:
        try:
            print("Анализируем", symbol)

            signal = analyze(symbol)

            if signal:
                send_telegram(signal)
                print("Сигнал отправлен:", symbol)
            else:
                print("Сигнала нет:", symbol)

        except Exception as error:
            print(f"Ошибка {symbol}: {error}")


if __name__ == "__main__":
    main()
