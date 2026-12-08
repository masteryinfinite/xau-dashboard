from flask import Flask
from plotlyGraph import plotly_stock_prices
from priceArray import getPriceArray
import plotly.graph_objs as go
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
from rangeCalculator import calculate_candlestick_range
from priceRawData import saveInitialData, saveRealTimeData
from updateGraphComponents import updateComponents
import os

symbols = ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "UK100", "HK50", "AUDUSD", "NZDUSD", "USTEC"]
timeframes = ["M5", "M15", "M30", "H1", "H4", "D1", "W1"]

app = Flask(__name__)

dash_app = dash.Dash(
    __name__,
    server=app,
    url_base_pathname='/XAU/',
    external_stylesheets=[dbc.themes.BOOTSTRAP]
)

dash_app.layout = html.Div([
    dcc.Store(id='fixed-origin-store', data=None),
    dcc.Store(id='path-store', data=None),          # 記住累積路徑用嘅價格
    dcc.Graph(id='live-update-graph'),
    dcc.Interval(id='interval-component', interval=8 * 1000, n_intervals=0),
    html.Div([
        html.Label("Symbol"),
        dcc.Dropdown(id='symbol-dropdown', options=[{'label': s, 'value': s} for s in symbols], value='XAUUSD', style={'width': '200px'}),
        html.Label("Timeframe"),
        dcc.Dropdown(id='timeframe-dropdown', options=[{'label': t, 'value': t} for t in timeframes], value='M15', style={'width': '200px'}),
        html.Label("Number of bars:"),
        dcc.Slider(id='graph-bars-slider', min=2, max=300, step=1, value=100, marks={i: str(i) for i in range(2, 301, 20)}),
        html.Label("Graph Height:"),
        dcc.Slider(id='graph-height-slider', min=1000, max=2000, step=1, value=1500, marks={i: str(i) for i in range(1000, 2001, 100)}),
        html.Label("Graph Width:"),
        dcc.Slider(id='graph-width-slider', min=1000, max=2000, step=1, value=1500, marks={i: str(i) for i in range(1000, 2001, 100)}),
    ], className='column'),
    html.Div([
        html.Div(id='slider-value-output'),
        html.Label("Threshold:"),
        dcc.Slider(id='my-slider', min=0, max=50, step=1, value=6, marks={i: str(i) for i in range(0, 51, 10)}),
        html.Label("Graph Domain:"),
        dcc.Slider(id='graph-domain-slider', min=20, max=200, step=5, value=70, marks={i: str(i) for i in range(20, 201, 20)}),
    ], className='column')
], className='row', style={'width': '85%', 'margin': '0 auto', 'padding-bottom': '120px', 'min-height': '100vh'})


@dash_app.callback(
    Output('live-update-graph', 'figure'),
    Output('my-slider', 'min'),
    Output('my-slider', 'max'),
    Output('my-slider', 'step'),
    Output('graph-domain-slider', 'min'),
    Output('graph-domain-slider', 'max'),
    Output('graph-domain-slider', 'step'),
    Output('graph-domain-slider', 'marks'),
    Output('my-slider', 'marks'),
    Output('slider-value-output', 'children'),
    Output('fixed-origin-store', 'data'),
    Output('path-store', 'data'),
    Input('interval-component', 'n_intervals'),
    Input('graph-height-slider', 'value'),
    Input('graph-width-slider', 'value'),
    Input('my-slider', 'value'),
    Input('symbol-dropdown', 'value'),
    Input('timeframe-dropdown', 'value'),
    Input('graph-domain-slider', 'value'),
    Input('graph-bars-slider', 'value'),
    State('fixed-origin-store', 'data'),
    State('path-store', 'data')
)
def update_graph(n_intervals, graph_height, graph_width, value, symbol, timeframe, domain_value, bars,
                 fixed_origin, path_store):

    # 攞最新數據（多攞啲，方便偵測新 bar）
    latest_prices = getPriceArray(symbol, timeframe, max(bars, 150))

    if not latest_prices or len(latest_prices) < 8:
        empty = go.Figure()
        empty.update_layout(title=f"{symbol} - No data")
        return empty, 0, 50, 1, 20, 200, 5, {}, {}, "No data", fixed_origin, path_store

    # 判斷是否需要完全重設
    need_reset = False
    if fixed_origin is None or path_store is None:
        need_reset = True
    elif (fixed_origin.get("symbol") != symbol or
          fixed_origin.get("timeframe") != timeframe or
          fixed_origin.get("bars") != bars):
        need_reset = True

    if need_reset:
        # 用當前 window 最舊 open 做固定起點
        fixed_price = float(latest_prices[0])
        fixed_origin = {
            "symbol": symbol,
            "timeframe": timeframe,
            "bars": bars,
            "fixed_mid": fixed_price
        }
        # 初始化累積價格（只取最新 bars 數量）
        accumulated = latest_prices[-(bars*4):] if len(latest_prices) >= bars*4 else latest_prices
        path_store = {
            "prices": accumulated,
            "symbol": symbol,
            "timeframe": timeframe
        }
        print(f"[RESET] {symbol} {timeframe} bars={bars} | origin={fixed_price:.2f} | points={len(accumulated)//4}")
    else:
        # 累積模式：只加入比而家更新嘅價格
        current_prices = path_store.get("prices", [])
        if not current_prices:
            current_prices = latest_prices[-(bars*4):]

        # 簡單判斷：如果最新 close 唔同，就 append 最新一根完整 OHLC
        last_close = current_prices[-1] if current_prices else None
        newest_close = latest_prices[-1]

        if last_close is None or abs(newest_close - last_close) > 1e-6:
            # 有新 bar，append 最新 4 個數（O H L C）
            new_bar = latest_prices[-4:]
            current_prices = current_prices + new_bar
            # 限制最長，避免無限長大（保留最近約 400 根）
            max_len = 400 * 4
            if len(current_prices) > max_len:
                current_prices = current_prices[-max_len:]
            path_store = {
                "prices": current_prices,
                "symbol": symbol,
                "timeframe": timeframe
            }
            print(f"[APPEND] new bar | total points={len(current_prices)//4}")
        else:
            # 冇新 bar，保持原狀
            path_store = path_store

    prices = path_store["prices"]
    fixed_mid = fixed_origin["fixed_mid"]

    # y 軸範圍用當前累積數據
    data_min = min(prices)
    data_max = max(prices)
    data_range = data_max - data_min
    lowerBound = round(data_min - data_range * 0.08)
    UpperBound = round(data_max + data_range * 0.08)

    graph = go.Figure()
    domain = domain_value

    try:
        plotly_stock_prices(lowerBound, UpperBound, prices, domain, graph, value, fixed_mid=fixed_mid)
    except Exception as e:
        print(f"plotly error: {e}")
        graph.update_layout(title=f"Plot error: {e}")

    graph.update_layout(
        title=f"{symbol} | TF={timeframe} | Bars≈{len(prices)//4} | n={n_intervals} | Origin fixed {fixed_mid:.2f}",
        xaxis=dict(range=[-domain, domain], showgrid=False),
        yaxis=dict(range=[lowerBound - 5, UpperBound + 5], showgrid=False),
        showlegend=False,
        height=graph_height,
        width=graph_width
    )

    threshold_min, threshold_max, threshold_step, domain_min, domain_max, domain_step, domain_marks, threshold_marks = updateComponents(symbol)

    return (
        graph,
        threshold_min, threshold_max, threshold_step,
        domain_min, domain_max, domain_step,
        domain_marks, threshold_marks,
        f"Threshold: {value} | Domain: {domain_value} | Accumulated bars: {len(prices)//4}",
        fixed_origin,
        path_store
    )


@app.route('/XAU')
def XAU():
    return dash_app.index()

@app.route('/')
def index():
    return '<h1>XAU Dashboard</h1><p><a href="/XAU/">Open Chart</a></p>'

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8050)
