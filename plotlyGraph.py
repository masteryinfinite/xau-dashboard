import plotly.graph_objs as go
import copy

def _process_prices(prices, midpoint, threshold, min_val,
                    previousY, x_coordinate, prev_direction,
                    line_x, line_y, marker_x, marker_y):
    """
    核心路徑計算（可 resume）。
    會直接修改傳入的 list，並回傳更新後的 previousY, x_coordinate, prev_direction
    """
    if not prices:
        return previousY, x_coordinate, prev_direction

    for i in range(len(prices)):
        price = prices[i]
        difference = price - previousY
        current_y = (previousY + midpoint + x_coordinate) / 2
        direction = 'up' if difference > 0 else 'down'

        intermediate_x = x_coordinate
        intermediate_y = previousY

        if direction == prev_direction or prev_direction == '':
            if (price > current_y and direction == 'down') or (price < current_y and direction == 'up'):
                intermediate_x = x_coordinate - difference
                if price < current_y and direction == 'up':
                    intermediate_x = x_coordinate - difference
                elif price < current_y and direction == 'down':
                    intermediate_x = x_coordinate
                elif price > current_y and direction == 'up':
                    intermediate_x = x_coordinate
                elif price > current_y and direction == 'down':
                    intermediate_x = x_coordinate - difference
                intermediate_y = price

                line_x.extend([x_coordinate, intermediate_x])
                line_y.extend([previousY, intermediate_y])
                previousY = intermediate_y
                x_coordinate = intermediate_x
            else:
                if (previousY < current_y and direction == 'down') or (previousY > current_y and direction == 'up'):
                    intermediate_x = x_coordinate
                    intermediate_y = previousY
                else:
                    if (price > current_y and previousY < current_y) or (price < current_y and previousY > current_y):
                        if x_coordinate == 0:
                            intermediate_y = (midpoint + previousY) / 2
                            intermediate_x = intermediate_y - midpoint
                        else:
                            referenceC = previousY + x_coordinate
                            intermediate_y = (referenceC + midpoint) / 2
                            intermediate_x = intermediate_y - midpoint

                        line_x.extend([x_coordinate, intermediate_x])
                        line_y.extend([previousY, intermediate_y])
                        if intermediate_y != min_val:
                            marker_x.append(intermediate_x)
                            marker_y.append(price)
                            x_coordinate = intermediate_x
                    else:
                        if price <= current_y and direction == 'up':
                            intermediate_x = x_coordinate - difference
                        elif price <= current_y and direction == 'down':
                            intermediate_x = x_coordinate
                        elif price >= current_y and direction == 'up':
                            intermediate_x = x_coordinate
                        elif price >= current_y and direction == 'down':
                            intermediate_x = x_coordinate - difference
                        intermediate_y = price

                        line_x.extend([x_coordinate, intermediate_x])
                        line_y.extend([previousY, intermediate_y])

                line_x.extend([intermediate_x, intermediate_x])
                line_y.extend([intermediate_y, price])
                marker_x.append(0)
                marker_y.append(midpoint)
                x_coordinate = intermediate_x
                prev_direction = direction

            marker_x.append(intermediate_x)
            marker_y.append(price)
            line_x.extend([x_coordinate, intermediate_x])
            line_y.extend([intermediate_y, price])
            prev_direction = direction
            x_coordinate = intermediate_x
            previousY = price
        else:
            # 方向改變 → 要超過 threshold 先畫
            if abs(difference) >= threshold:
                if (price > current_y and previousY < current_y) or (previousY < current_y and previousY > current_y) or (price < current_y and previousY > current_y):
                    if x_coordinate == 0:
                        intermediate_y = (midpoint + previousY) / 2
                        intermediate_x = intermediate_y - midpoint
                    else:
                        referenceC = previousY + x_coordinate
                        intermediate_y = (referenceC + midpoint) / 2
                        intermediate_x = intermediate_y - midpoint

                    line_x.extend([x_coordinate, intermediate_x])
                    line_y.extend([previousY, intermediate_y])
                    if intermediate_y != min_val:
                        marker_x.append(intermediate_x)
                        marker_y.append(price)
                else:
                    if price < current_y and direction == 'up':
                        intermediate_x = x_coordinate - difference
                    elif price < current_y and direction == 'down':
                        intermediate_x = x_coordinate
                    elif price > current_y and direction == 'up':
                        intermediate_x = x_coordinate
                    elif price > current_y and direction == 'down':
                        intermediate_x = x_coordinate - difference
                    intermediate_y = price

                    line_x.extend([x_coordinate, intermediate_x])
                    line_y.extend([previousY, intermediate_y])

                line_x.extend([intermediate_x, intermediate_x])
                line_y.extend([intermediate_y, price])
                marker_x.append(0)
                marker_y.append(midpoint)
                x_coordinate = intermediate_x
                prev_direction = direction
                previousY = price

    return previousY, x_coordinate, prev_direction


def compute_path_state(prices, midpoint, threshold, min_val, state=None, only_new_prices=None):
    """
    純計算路徑狀態，唔畫圖。
    回傳新的 state dict。
    """
    if state is None:
        previousY = midpoint
        x_coordinate = 0.0
        prev_direction = ''
        line_x = [0]
        line_y = [midpoint]
        marker_x = [0]
        marker_y = [midpoint]

        previousY, x_coordinate, prev_direction = _process_prices(
            prices, midpoint, threshold, min_val,
            previousY, x_coordinate, prev_direction,
            line_x, line_y, marker_x, marker_y
        )
    else:
        previousY = state["previousY"]
        x_coordinate = state["x_coordinate"]
        prev_direction = state["prev_direction"]
        line_x = list(state["line_x"])
        line_y = list(state["line_y"])
        marker_x = list(state["marker_x"])
        marker_y = list(state["marker_y"])

        new_pts = only_new_prices if only_new_prices is not None else []
        if new_pts:
            previousY, x_coordinate, prev_direction = _process_prices(
                new_pts, midpoint, threshold, min_val,
                previousY, x_coordinate, prev_direction,
                line_x, line_y, marker_x, marker_y
            )

    return {
        "previousY": previousY,
        "x_coordinate": x_coordinate,
        "prev_direction": prev_direction,
        "line_x": line_x,
        "line_y": line_y,
        "marker_x": marker_x,
        "marker_y": marker_y
    }


def draw_path(graph, state, midpoint, domain, min_val, max_val):
    """根據 state 畫網格、路徑、紅星、對角線"""
    interval = max(1, int((max_val - min_val) / 10))

    for i in range(20):
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint - domain + interval * (i + 1),
            x1=domain, y1=midpoint + domain + interval * (i + 1),
            line=dict(color="rgba(214, 219, 223, 0.4)", width=1)
        )
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint - domain - interval * (i + 1),
            x1=domain, y1=midpoint + domain - interval * (i + 1),
            line=dict(color="rgba(214, 219, 223, 0.4)", width=1)
        )
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint + domain - interval * i,
            x1=domain, y1=midpoint - domain - interval * i,
            line=dict(color="rgba(214, 219, 223, 0.4)", width=1)
        )
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint + domain + interval * (i + 1),
            x1=domain, y1=midpoint - domain + interval * (i + 1),
            line=dict(color="rgba(214, 219, 223, 0.4)", width=1)
        )

    line_x = state["line_x"]
    line_y = state["line_y"]
    marker_x = state["marker_x"]
    marker_y = state["marker_y"]
    x_coordinate = state["x_coordinate"]
    previousY = state["previousY"]

    if line_x:
        graph.add_trace(go.Scatter(
            x=line_x, y=line_y,
            mode='lines',
            line=dict(color='black', width=1.5),
            showlegend=False
        ))

    if marker_x:
        graph.add_trace(go.Scatter(
            x=marker_x, y=marker_y,
            mode='markers',
            marker=dict(symbol='circle', color='black', size=3),
            showlegend=False
        ))

    # 紅星
    graph.add_trace(go.Scatter(
        x=[x_coordinate], y=[previousY],
        mode='markers',
        marker=dict(symbol='star', color='red', size=10),
        showlegend=False
    ))

    # 主對角線
    graph.add_trace(go.Scatter(
        x=[-domain, domain],
        y=[midpoint - domain, midpoint + domain],
        mode='lines',
        line=dict(color='black', width=1),
        showlegend=False
    ))
