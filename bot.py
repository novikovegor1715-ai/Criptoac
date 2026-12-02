import json
import os
import time
import urllib.parse
import urllib.request

# CryptoAs - Bybit Telegram Signal Bot

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

BYBIT_URL = "https://api.bybit.com"
TELEGRAM_URL = f"https://api.telegram.org/bot{TOKEN}"

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
CHECK_INTERVAL = 900

subscribers = set()
last_alerts = {}


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CryptoAs/1.0"}
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def telegram(method, data):
    url = f"{TELEGRAM_URL}/{method}"
    body = urllib.parse.urlencode(data).encode()
    request = urllib.request.Request(url, data=body)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id, message):
    try:
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": message
        })
    except Exception as error:
        print("Telegram error:", error)


def get_candles(symbol):
    params = urllib.parse.urlencode({
        "category": "linear",
        "symbol": symbol,
        "interval": "60",
        "limit": "100"
    })

    data = get_json(
        f"{BYBIT_URL}/v5/market/kline?{params}"
    )

    if data.get("retCode") != 0:
        raise Exception("Bybit API error")

    candles = data["result"]["list"]
    candles.reverse()

    return [float(candle[4]) for candle in candles]


def calculate_ema(values, period):
    multiplier = 2 / (period + 1)
    ema = sum(values[:period]) / period

    for price in values[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(values, period=14):
    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]

    average_gain = sum(gains[-period:]) / period
    average_loss = sum(losses[-period:]) / period

    if average_loss == 0:
        return 100

    rs = average_gain / average_loss
    return 100 - (100 / (1 + rs))


def analyze_market(symbol):
    prices = get_candles(symbol)

    if len(prices) < 50:
        raise Exception("Not enough market data")

    ema20 = calculate_ema(prices, 20)
    ema50 = calculate_ema(prices, 50)
    rsi = calculate_rsi(prices)
    price = prices[-1]

    if ema20 > ema50 and 50 < rsi < 70:
        signal = "BUY"
    elif ema20 < ema50 and 30 < rsi < 50:
        signal = "SELL"
    else:
        signal = "WAIT"

    return {
        "symbol": symbol,
        "price": price,
        "ema20": ema20,
        "ema50": ema50,
        "rsi": rsi,
        "signal": signal
    }


def format_signal(result):
    return (
        f"CryptoAs - {result['symbol']}\n\n"
        f"Price: {result['price']:.4f} USDT\n"
        f"EMA 20: {result['ema20']:.4f}\n"
        f"EMA 50: {result['ema50']:.4f}\n"
        f"RSI: {result['rsi']:.2f}\n\n"
        f"Signal: {result['signal']}\n\n"
        "Analysis only. Not financial advice."
    )


def scan_market():
    for symbol in SYMBOLS:
        try:
            result = analyze_market(symbol)
            print(symbol, result["signal"])

            if result["signal"] == "WAIT":
                continue

            for subscriber in list(subscribers):
                key = (subscriber, symbol)

                if last_alerts.get(key) != result["signal"]:
                    send_message(
                        subscriber,
                        format_signal(result)
                    )
                    last_alerts[key] = result["signal"]

        except Exception as error:
            print(f"Error analyzing {symbol}:", error)


def handle_updates():
    offset = None

    while True:
        try:
            params = {"timeout": 25}

            if offset is not None:
                params["offset"] = offset

            query = urllib.parse.urlencode(params)

            data = get_json(
                f"{TELEGRAM_URL}/getUpdates?{query}"
            )

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                message = update.get("message", {})
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                text = message.get("text", "").strip()

                if not chat_id:
                    continue

                if text == "/start":
                    subscribers.add(chat_id)

                    send_message(
                        chat_id,
                        "Welcome to CryptoAs!\n\n"
                        "Bybit market analysis bot.\n\n"
                        "Commands:\n"
                        "/signals - Market analysis\n"
                        "/status - Bot status\n"
                        "/stop - Stop notifications"
                    )

                elif text == "/signals":
                    send_message(chat_id, "Analyzing the market...")

                    for symbol in SYMBOLS:
                        try:
                            result = analyze_market(symbol)
                            send_message(
                                chat_id,
                                format_signal(result)
                            )
                        except Exception as error:
                            print("Analysis error:", error)

                elif text == "/status":
                    send_message(
                        chat_id,
                        "CryptoAs is running.\n"
                        "Exchange: Bybit\n"
                        "Monitoring: BTC, ETH, SOL"
                    )

                elif text == "/stop":
                    subscribers.discard(chat_id)
                    send_message(chat_id, "Notifications stopped.")

        except Exception as error:
            print("Telegram polling error:", error)
            time.sleep(5)


def main():
    if not TOKEN:
        raise RuntimeError("Please configure TELEGRAM_BOT_TOKEN")

    print("CryptoAs started!")

    next_scan = time.time()

    while True:
        try:
            if time.time() >= next_scan:
                scan_market()
                next_scan = time.time() + CHECK_INTERVAL

            handle_updates()

        except Exception as error:
            print("Main error:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()

import json
import os
import time
import urllib.parse
import urllib.request

# CryptoAs - Bybit Telegram Signal Bot

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

BYBIT_URL = "https://api.bybit.com"
TELEGRAM_URL = f"https://api.telegram.org/bot{TOKEN}"

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
CHECK_INTERVAL = 900

subscribers = set()
last_alerts = {}


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CryptoAs/1.0"}
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def telegram(method, data):
    url = f"{TELEGRAM_URL}/{method}"
    body = urllib.parse.urlencode(data).encode()
    request = urllib.request.Request(url, data=body)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id, message):
    try:
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": message
        })
    except Exception as error:
        print("Telegram error:", error)


def get_candles(symbol):
    params = urllib.parse.urlencode({
        "category": "linear",
        "symbol": symbol,
        "interval": "60",
        "limit": "100"
    })

    data = get_json(
        f"{BYBIT_URL}/v5/market/kline?{params}"
    )

    if data.get("retCode") != 0:
        raise Exception("Bybit API error")

    candles = data["result"]["list"]
    candles.reverse()

    return [float(candle[4]) for candle in candles]


def calculate_ema(values, period):
    multiplier = 2 / (period + 1)
    ema = sum(values[:period]) / period

    for price in values[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(values, period=14):
    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]

    average_gain = sum(gains[-period:]) / period
    average_loss = sum(losses[-period:]) / period

    if average_loss == 0:
        return 100

    rs = average_gain / average_loss
    return 100 - (100 / (1 + rs))


def analyze_market(symbol):
    prices = get_candles(symbol)

    if len(prices) < 50:
        raise Exception("Not enough market data")

    ema20 = calculate_ema(prices, 20)
    ema50 = calculate_ema(prices, 50)
    rsi = calculate_rsi(prices)
    price = prices[-1]

    if ema20 > ema50 and 50 < rsi < 70:
        signal = "BUY"
    elif ema20 < ema50 and 30 < rsi < 50:
        signal = "SELL"
    else:
        signal = "WAIT"

    return {
        "symbol": symbol,
        "price": price,
        "ema20": ema20,
        "ema50": ema50,
        "rsi": rsi,
        "signal": signal
    }


def format_signal(result):
    return (
        f"CryptoAs - {result['symbol']}\n\n"
        f"Price: {result['price']:.4f} USDT\n"
        f"EMA 20: {result['ema20']:.4f}\n"
        f"EMA 50: {result['ema50']:.4f}\n"
        f"RSI: {result['rsi']:.2f}\n\n"
        f"Signal: {result['signal']}\n\n"
        "Analysis only. Not financial advice."
    )


def scan_market():
    for symbol in SYMBOLS:
        try:
            result = analyze_market(symbol)
            print(symbol, result["signal"])

            if result["signal"] == "WAIT":
                continue

            for subscriber in list(subscribers):
                key = (subscriber, symbol)

                if last_alerts.get(key) != result["signal"]:
                    send_message(
                        subscriber,
                        format_signal(result)
                    )
                    last_alerts[key] = result["signal"]

        except Exception as error:
            print(f"Error analyzing {symbol}:", error)


def handle_updates():
    offset = None

    while True:
        try:
            params = {"timeout": 25}

            if offset is not None:
                params["offset"] = offset

            query = urllib.parse.urlencode(params)

            data = get_json(
                f"{TELEGRAM_URL}/getUpdates?{query}"
            )

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                message = update.get("message", {})
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                text = message.get("text", "").strip()

                if not chat_id:
                    continue

                if text == "/start":
                    subscribers.add(chat_id)

                    send_message(
                        chat_id,
                        "Welcome to CryptoAs!\n\n"
                        "Bybit market analysis bot.\n\n"
                        "Commands:\n"
                        "/signals - Market analysis\n"
                        "/status - Bot status\n"
                        "/stop - Stop notifications"
                    )

                elif text == "/signals":
                    send_message(chat_id, "Analyzing the market...")

                    for symbol in SYMBOLS:
                        try:
                            result = analyze_market(symbol)
                            send_message(
                                chat_id,
                                format_signal(result)
                            )
                        except Exception as error:
                            print("Analysis error:", error)

                elif text == "/status":
                    send_message(
                        chat_id,
                        "CryptoAs is running.\n"
                        "Exchange: Bybit\n"
                        "Monitoring: BTC, ETH, SOL"
                    )

                elif text == "/stop":
                    subscribers.discard(chat_id)
                    send_message(chat_id, "Notifications stopped.")

        except Exception as error:
            print("Telegram polling error:", error)
            time.sleep(5)


def main():
    if not TOKEN:
        raise RuntimeError("Please configure TELEGRAM_BOT_TOKEN")

    print("CryptoAs started!")

    next_scan = time.time()

    while True:
        try:
            if time.time() >= next_scan:
                scan_market()
                next_scan = time.time() + CHECK_INTERVAL

            handle_updates()

        except Exception as error:
            print("Main error:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()

import json
import os
import time
import urllib.parse
import urllib.request

# CryptoAs - Bybit Telegram Signal Bot

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

BYBIT_URL = "https://api.bybit.com"
TELEGRAM_URL = f"https://api.telegram.org/bot{TOKEN}"

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
CHECK_INTERVAL = 900

subscribers = set()
last_alerts = {}


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CryptoAs/1.0"}
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def telegram(method, data):
    url = f"{TELEGRAM_URL}/{method}"
    body = urllib.parse.urlencode(data).encode()
    request = urllib.request.Request(url, data=body)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id, message):
    try:
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": message
        })
    except Exception as error:
        print("Telegram error:", error)


def get_candles(symbol):
    params = urllib.parse.urlencode({
        "category": "linear",
        "symbol": symbol,
        "interval": "60",
        "limit": "100"
    })

    data = get_json(
        f"{BYBIT_URL}/v5/market/kline?{params}"
    )

    if data.get("retCode") != 0:
        raise Exception("Bybit API error")

    candles = data["result"]["list"]
    candles.reverse()

    return [float(candle[4]) for candle in candles]


def calculate_ema(values, period):
    multiplier = 2 / (period + 1)
    ema = sum(values[:period]) / period

    for price in values[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(values, period=14):
    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]

    average_gain = sum(gains[-period:]) / period
    average_loss = sum(losses[-period:]) / period

    if average_loss == 0:
        return 100

    rs = average_gain / average_loss
    return 100 - (100 / (1 + rs))


def analyze_market(symbol):
    prices = get_candles(symbol)

    if len(prices) < 50:
        raise Exception("Not enough market data")

    ema20 = calculate_ema(prices, 20)
    ema50 = calculate_ema(prices, 50)
    rsi = calculate_rsi(prices)
    price = prices[-1]

    if ema20 > ema50 and 50 < rsi < 70:
        signal = "BUY"
    elif ema20 < ema50 and 30 < rsi < 50:
        signal = "SELL"
    else:
        signal = "WAIT"

    return {
        "symbol": symbol,
        "price": price,
        "ema20": ema20,
        "ema50": ema50,
        "rsi": rsi,
        "signal": signal
    }


def format_signal(result):
    return (
        f"CryptoAs - {result['symbol']}\n\n"
        f"Price: {result['price']:.4f} USDT\n"
        f"EMA 20: {result['ema20']:.4f}\n"
        f"EMA 50: {result['ema50']:.4f}\n"
        f"RSI: {result['rsi']:.2f}\n\n"
        f"Signal: {result['signal']}\n\n"
        "Analysis only. Not financial advice."
    )


def scan_market():
    for symbol in SYMBOLS:
        try:
            result = analyze_market(symbol)
            print(symbol, result["signal"])

            if result["signal"] == "WAIT":
                continue

            for subscriber in list(subscribers):
                key = (subscriber, symbol)

                if last_alerts.get(key) != result["signal"]:
                    send_message(
                        subscriber,
                        format_signal(result)
                    )
                    last_alerts[key] = result["signal"]

        except Exception as error:
            print(f"Error analyzing {symbol}:", error)


def handle_updates():
    offset = None

    while True:
        try:
            params = {"timeout": 25}

            if offset is not None:
                params["offset"] = offset

            query = urllib.parse.urlencode(params)

            data = get_json(
                f"{TELEGRAM_URL}/getUpdates?{query}"
            )

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                message = update.get("message", {})
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                text = message.get("text", "").strip()

                if not chat_id:
                    continue

                if text == "/start":
                    subscribers.add(chat_id)

                    send_message(
                        chat_id,
                        "Welcome to CryptoAs!\n\n"
                        "Bybit market analysis bot.\n\n"
                        "Commands:\n"
                        "/signals - Market analysis\n"
                        "/status - Bot status\n"
                        "/stop - Stop notifications"
                    )

                elif text == "/signals":
                    send_message(chat_id, "Analyzing the market...")

                    for symbol in SYMBOLS:
                        try:
                            result = analyze_market(symbol)
                            send_message(
                                chat_id,
                                format_signal(result)
                            )
                        except Exception as error:
                            print("Analysis error:", error)

                elif text == "/status":
                    send_message(
                        chat_id,
                        "CryptoAs is running.\n"
                        "Exchange: Bybit\n"
                        "Monitoring: BTC, ETH, SOL"
                    )

                elif text == "/stop":
                    subscribers.discard(chat_id)
                    send_message(chat_id, "Notifications stopped.")

        except Exception as error:
            print("Telegram polling error:", error)
            time.sleep(5)


def main():
    if not TOKEN:
        raise RuntimeError("Please configure TELEGRAM_BOT_TOKEN")

    print("CryptoAs started!")

    next_scan = time.time()

    while True:
        try:
            if time.time() >= next_scan:
                scan_market()
                next_scan = time.time() + CHECK_INTERVAL

            handle_updates()

        except Exception as error:
            print("Main error:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()

