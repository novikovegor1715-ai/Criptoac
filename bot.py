
import json
import urllib.parse
import urllib.request

# CRYPTOAS - MARKET ANALYSIS
BYBIT_URL = "https://api.bybit.com"

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CryptoAs/1.0"}
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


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
        raise Exception(data.get("retMsg", "Bybit API error"))

    candles = data["result"]["list"]
    candles.reverse()

    # Exclude unfinished candle
    candles = candles[:-1]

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

    if average_gain == 0 and average_loss == 0:
        return 50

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


def main():
    print("================================")
    print("       CRYPTOAS STARTED")
    print("================================")

    for symbol in SYMBOLS:
        try:
            result = analyze_market(symbol)

            print(f"\n{symbol}")
            print(f"Price: {result['price']:.4f} USDT")
            print(f"EMA 20: {result['ema20']:.4f}")
            print(f"EMA 50: {result['ema50']:.4f}")
            print(f"RSI: {result['rsi']:.2f}")
            print(f"Signal: {result['signal']}")
            print("-------------------------------")

        except Exception as error:
            print(f"Error analyzing {symbol}: {error}")


if __name__ == "__main__":
    main()
