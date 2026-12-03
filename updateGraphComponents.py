def updateComponents(symbol):
    # [threshold_min, threshold_max, domain_min, domain_max]
    symbol_ranges = {
        "XAUUSD":  [0, 50, 20, 200],
        "EURUSD":  [0, 30, 10, 100],
        "GBPUSD":  [0, 30, 10, 100],
        "USDJPY":  [0, 40, 15, 120],
        "UK100":   [0, 80, 30, 300],
        "HK50":    [0, 100, 40, 400],
        "AUDUSD":  [0, 30, 10, 100],
        "NZDUSD":  [0, 30, 10, 100],
        "USTEC":   [0, 150, 50, 600],
    }

    if symbol not in symbol_ranges:
        ranges = [0, 50, 20, 200]
    else:
        ranges = symbol_ranges[symbol]

    threshold_min, threshold_max, domain_min, domain_max = ranges

    # 計算合適的 step（細啲，方便微調）
    domain_step = 5 if domain_max - domain_min <= 200 else 10
    threshold_step = 1

    # marks
    domain_marks = {i: str(i) for i in range(domain_min, domain_max + 1, max(domain_step * 2, (domain_max - domain_min) // 8))}
    threshold_marks = {i: str(i) for i in range(threshold_min, threshold_max + 1, max(5, (threshold_max - threshold_min) // 6))}

    return (
        threshold_min, threshold_max, threshold_step,
        domain_min, domain_max, domain_step,
        domain_marks, threshold_marks
    )
