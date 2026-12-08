# priceArray.py
import requests
from typing import List, Tuple, Dict, Any

TF_MAP = {
    "M5": "5m",
    "M15": "15m",
    "M30": "30m",
    "H1": "1h",
    "H4": "4h",
    "D1": "1d",
    "W1": "1d",
}

def getPriceArray(symbol: str, timeframe: str, bars: int = 100) -> Tuple[List[float], List[Dict[str, Any]]]:
    """
    回傳:
      - flat: flattened OHLC list [open, high, low, close, ...]  oldest → newest
      - bars_data: list of dicts with openTime, open, high, low, close (oldest → newest)
    """
    interval = TF_MAP.get(timeframe, "30m")
    url = f"https://biquote.io/api/{symbol}/ohlc"
    params = {"interval": interval, "limit": bars}

    try:
        r = requests.get(url, params=params, timeout=12)
        r.raise_for_status()
        data = r.json()
        bars_data = data.get("bars", [])

        if not bars_data:
            print(f"[getPriceArray] No bars returned for {symbol} {timeframe}")
            return [], []

        # biquote 預設 newest-first，反轉成 oldest-first
        bars_data = list(reversed(bars_data))

        clean_bars = []
        flat = []
        for b in bars_data:
            o = float(b["open"])
            h = float(b["high"])
            l = float(b["low"])
            c = float(b["close"])
            clean_bars.append({
                "openTime": b.get("openTime", ""),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "isOpen": b.get("isOpen", False)
            })
            flat.extend([o, h, l, c])

        return flat, clean_bars

    except Exception as e:
        print(f"[getPriceArray] Error fetching {symbol} {timeframe}: {e}")
        return [], []
