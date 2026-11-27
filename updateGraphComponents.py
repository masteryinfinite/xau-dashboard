def updateComponents(symbol):
    # 每個品種的 [threshold_min, threshold_max, domain_min, domain_max]
    symbol_ranges = {
        "XAUUSD":  [0, 50, 20, 200],
        "EURUSD":  [0, 30, 10, 100],
        "GBPUSD":  [0, 30, 10, 100],
        "USDJPY":  [0, 40, 15, 120],
        "UK100":   [0, 80, 30, 300],
        "HK50":    [0, 100, 40, 400],
        "AUDUSD":  [0, 30, 10, 100],
        "NZDUSD":  [0, 30, 10, 100],
        "USTEC":   [0, 150, 50, 1000],   # ← Nasdaq (US Tech 100)
    }

    if symbol not in symbol_ranges:
        # 預設值，防止再出現 KeyError
        ranges = [0, 50, 20, 200]
    else:
        ranges = symbol_ranges[symbol]

    threshold_min = ranges[0]
    threshold_max = ranges[1]
    domain_min = ranges[2]
    domain_max = ranges[3]

    # 產生 marks
    domain_marks = {i: str(i) for i in range(domain_min, domain_max + 1, max(10, (domain_max - domain_min) // 8))}
    threshold_marks = {i: str(i) for i in range(threshold_min, threshold_max + 1, max(5, (threshold_max - threshold_min) // 6))}

    return threshold_min, threshold_max, domain_min, domain_max, domain_marks, threshold_marks
