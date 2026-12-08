import plotly.graph_objs as go

def plotly_stock_prices(min_val, max_val, prices, domain, graph, threshold, fixed_mid=None):
    if not prices or len(prices) < 2:
        return

    midpoint = fixed_mid if fixed_mid is not None else (min_val + max_val) / 2.0

    prev_direction = ''
    previousY = prices[0]
    x_coordinate = 0.0
    intermediate_x = 0.0
    intermediate_y = 0.0

    line_x = [0.0]
    line_y = [midpoint]
    marker_x = [0.0]
    marker_y = [midpoint]

    interval = max(1.0, (max_val - min_val) / 12.0)

    # 45° 網格
    for i in range(-18, 19):
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint - domain + i * interval,
            x1=domain, y1=midpoint + domain + i * interval,
            line=dict(color="rgba(200,200,200,0.35)", width=1)
        )
        graph.add_shape(
            type="line",
            x0=-domain, y0=midpoint + domain + i * interval,
            x1=domain, y1=midpoint - domain + i * interval,
            line=dict(color="rgba(200,200,200,0.25)", width=1)
        )

    # 主對角線
    graph.add_trace(go.Scatter(
        x=[-domain, domain],
        y=[midpoint - domain, midpoint + domain],
        mode='lines',
        line=dict(color='rgba(80,80,80,0.7)', width=1.5),
        showlegend=False
    ))

    for i in range(1, len(prices)):
        difference = prices[i] - previousY
        current_y = (previousY + midpoint + x_coordinate) / 2.0
        direction = 'up' if difference > 0 else 'down'

        if direction == prev_direction or i == 1 or prev_direction == '':
            if (prices[i] > current_y and direction == 'down') or (prices[i] < current_y and direction == 'up'):
                intermediate_x = x_coordinate - difference
                intermediate_y = prices[i]
                line_x.extend([x_coordinate, intermediate_x])
                line_y.extend([previousY, intermediate_y])
                previousY = intermediate_y
                x_coordinate = intermediate_x
            else:
                if (previousY < current_y and direction == 'down') or (previousY > current_y and direction == 'up'):
                    intermediate_x = x_coordinate
                else:
                    if (prices[i] > current_y and previousY < current_y) or (prices[i] < current_y and previousY > current_y):
                        if abs(x_coordinate) < 1e-6:
                            intermediate_y = (midpoint + previousY) / 2.0
                            intermediate_x = intermediate_y - midpoint
                        else:
                            referenceC = previousY + x_coordinate
                            intermediate_y = (referenceC + midpoint) / 2.0
                            intermediate_x = intermediate_y - midpoint
                        line_x.extend([x_coordinate, intermediate_x])
                        line_y.extend([previousY, intermediate_y])
                        x_coordinate = intermediate_x
                    else:
                        intermediate_x = x_coordinate - difference if (prices[i] <= current_y and direction == 'up') or (prices[i] >= current_y and direction == 'down') else x_coordinate
                        intermediate_y = prices[i]
                        line_x.extend([x_coordinate, intermediate_x])
                        line_y.extend([previousY, intermediate_y])

                # 垂直段
                line_x.extend([intermediate_x, intermediate_x])
                line_y.extend([intermediate_y, prices[i]])
                x_coordinate = intermediate_x
                prev_direction = direction

            marker_x.append(intermediate_x)
            marker_y.append(prices[i])
            line_x.extend([x_coordinate, intermediate_x])
            line_y.extend([intermediate_y, prices[i]])
            prev_direction = direction
            x_coordinate = intermediate_x
            previousY = prices[i]
        else:
            if abs(difference) >= threshold:
                if (prices[i] > current_y and previousY < current_y) or (prices[i] < current_y and previousY > current_y):
                    if abs(x_coordinate) < 1e-6:
                        intermediate_y = (midpoint + previousY) / 2.0
                        intermediate_x = intermediate_y - midpoint
                    else:
                        referenceC = previousY + x_coordinate
                        intermediate_y = (referenceC + midpoint) / 2.0
                        intermediate_x = intermediate_y - midpoint
                    line_x.extend([x_coordinate, intermediate_x])
                    line_y.extend([previousY, intermediate_y])
                else:
                    intermediate_x = x_coordinate - difference if (prices[i] < current_y and direction == 'up') or (prices[i] > current_y and direction == 'down') else x_coordinate
                    intermediate_y = prices[i]
                    line_x.extend([x_coordinate, intermediate_x])
                    line_y.extend([previousY, intermediate_y])

                line_x.extend([intermediate_x, intermediate_x])
                line_y.extend([intermediate_y, prices[i]])
                x_coordinate = intermediate_x
                prev_direction = direction
                previousY = prices[i]

    # 畫路徑
    if len(line_x) > 1:
        graph.add_trace(go.Scatter(
            x=line_x, y=line_y,
            mode='lines',
            line=dict(color='black', width=1.6),
            showlegend=False
        ))

    # 紅星
    graph.add_trace(go.Scatter(
        x=[x_coordinate], y=[previousY],
        mode='markers',
        marker=dict(symbol='star', color='red', size=11),
        showlegend=False
    ))
