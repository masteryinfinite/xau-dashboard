import plotly.graph_objs as go

def plotly_stock_prices(min_val, max_val, prices, domain, graph, threshold):
    if not prices or len(prices) < 2:
        return

    midpoint = (min_val + max_val) / 2.0
    n = len(prices)

    # 計算合理格距
    price_range = max_val - min_val
    if price_range <= 0:
        price_range = 1
    interval = max(1.0, price_range / 12.0)

    # 畫 45° 網格（淡色）
    for i in range(-20, 21):
        # 主對角線方向
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint - domain + i * interval,
            x1=domain,  y1=midpoint + domain + i * interval,
            line=dict(color="rgba(200, 200, 200, 0.35)", width=1)
        )
        # 另一方向
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint + domain + i * interval,
            x1=domain,  y1=midpoint - domain + i * interval,
            line=dict(color="rgba(200, 200, 200, 0.25)", width=1)
        )

    # 主對角線（較明顯）
    graph.add_trace(go.Scatter(
        x=[-domain, domain],
        y=[midpoint - domain, midpoint + domain],
        mode='lines',
        line=dict(color='rgba(80,80,80,0.7)', width=1.5),
        showlegend=False
    ))

    # ========== 路徑計算（貼線 + 簡化借位）==========
    path_x = [0.0]
    path_y = [midpoint]
    marker_x = [0.0]
    marker_y = [midpoint]

    current_x = 0.0
    current_y = midpoint
    prev_price = prices[0]

    for i in range(1, n):
        target_price = prices[i]
        diff = target_price - prev_price

        # 目標 y 位置（相對中軸）
        target_y = target_price

        # 理想 45° 移動：Δx ≈ Δy
        ideal_dx = target_y - current_y

        # 限制單步最大移動，避免跳太遠
        max_step = interval * 2.5
        if abs(ideal_dx) > max_step:
            ideal_dx = max_step if ideal_dx > 0 else -max_step

        next_x = current_x + ideal_dx
        next_y = current_y + ideal_dx   # 保持 45°

        # 如果同目標價差太大，先做垂直調整（短距離）
        if abs(next_y - target_y) > interval * 0.8:
            # 垂直落到接近目標價
            path_x.append(next_x)
            path_y.append(next_y)
            path_x.append(next_x)
            path_y.append(target_y)
            next_y = target_y
        else:
            path_x.append(next_x)
            path_y.append(next_y)

        # 簡化借位：如果落在格線中間，微調到最近格線
        # （模擬書中「先滑到格線再轉」）
        grid_offset = (next_y - midpoint) % interval
        if 0.15 * interval < grid_offset < 0.85 * interval:
            # 向最近格線借位
            if grid_offset > interval / 2:
                adjust = interval - grid_offset
            else:
                adjust = -grid_offset
            next_y += adjust
            next_x += adjust
            path_x.append(next_x)
            path_y.append(next_y)

        current_x = next_x
        current_y = next_y
        prev_price = target_price

        # 每幾個點加一個小標記
        if i % 3 == 0:
            marker_x.append(current_x)
            marker_y.append(current_y)

    # 畫主路徑（一條線）
    graph.add_trace(go.Scatter(
        x=path_x,
        y=path_y,
        mode='lines',
        line=dict(color='black', width=1.8),
        name='path',
        showlegend=False
    ))

    # 小圓點
    if len(marker_x) > 1:
        graph.add_trace(go.Scatter(
            x=marker_x,
            y=marker_y,
            mode='markers',
            marker=dict(symbol='circle', color='black', size=3),
            showlegend=False
        ))

    # 最新價紅星
    graph.add_trace(go.Scatter(
        x=[current_x],
        y=[current_y],
        mode='markers',
        marker=dict(symbol='star', color='red', size=11),
        name='latest',
        showlegend=False
    ))
