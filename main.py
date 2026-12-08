from flask import Flask
from plotlyGraph import compute_path_state, draw_path
from priceArray import getPriceArray
import plotly.graph_objs as go
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
from rangeCalculator import calculate_candlestick_range
from priceRawData import saveInitialData, saveRealTimeData
from updateGraphComponents import updateComponents
import os
import copy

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
    dcc.Graph(id='live-update-graph'),
    dcc.Interval(
        id='interval-component',
        interval=8 * 1000,
        n_intervals=0
    ),
    html.Div([
        html.Label("Symbol"),
        dcc.Dropdown(
            id='symbol-dropdown',
            options=[{'label': s, 'value': s} for s in symbols],
            value='USTEC',
            style={'width': '200px'}
        ),
        html.Label("Timeframe"),
        dcc.Dropdown(
            id='timeframe-dropdown',
            options=[{'label': t, 'value': t} for t in timeframes],
            value='M15',
            style={'width': '200px'}
        ),
        html.Label("Number of bars:"),
        dcc.Slider(id='graph-bars-slider', min=2, max=300, step=1, value=100,
                   marks={i: str(i) for i in range(2, 301, 20)}),
        html.Label("Graph Height:"),
        dcc.Slider(id='graph-height-slider', min=1000, max=2000, step=1, value=1500,
                   marks={i: str(i) for i in range(1000, 2001, 100)}),
        html.Label("Graph Width:"),
        dcc.Slider(id='graph-width-slider', min=1000, max=2000, step=1, value=1500,
                   marks={i: str(i) for i in range(1000, 2001, 100)}),
    ], className='column'),
    html.Div([
        html.Div(id='slider-value-output'),
        html.Label("Threshold:"),
        dcc.Slider(id='my-slider', min=0, max=50, step=1, value=6,
                   marks={i: str(i) for i in range(0, 51, 10)}),
        html.Label("Graph Domain:"),
        dcc.Slider(id='graph-domain-slider', min=20, max=200, step=5, value=70,
                   marks={i: str(i) for i in range(20, 201, 20)}),
    ], className='column')
], className='row', style={
    'width': '85%',
    'margin': '0 auto',
    'padding-bottom': '120px',
    'min-height': '100vh'
})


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
    Input('interval-component', 'n_intervals'),
    Input('graph-height-slider', 'value'),
    Input('graph-width-slider', 'value'),
    Input('my-slider', 'value'),
    Input('symbol-dropdown', 'value'),
    Input('timeframe-dropdown', 'value'),
    Input('graph-domain-slider', 'value'),
    Input('graph-bars-slider', 'value'),
    State('fixed-origin-store', 'data')
)
def update_graph(n_intervals, graph_height, graph_width, value, symbol, timeframe, domain_value, bars, fixed_origin):
    folder_path = os.path.join(os.getcwd(), "data")
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    need_reset = False
    if fixed_origin is None:
        need_reset = True
    elif (fixed_origin.get("symbol") != symbol or
          fixed_origin.get("timeframe") != timeframe or
          fixed_origin.get("bars") != bars):
        need_reset = True

    flat, new_bars = getPriceArray(symbol, timeframe, bars)

    if not flat or len(flat) < 8 or not new_bars:
        empty = go.Figure()
        empty.update_layout(title=f"{symbol} - No data available")
        return empty, 0, 50, 1, 20, 200, 5, {}, {}, "No data", fixed_origin

    # ===== 真正累積 =====
    if need_reset:
        history_dict = {b["openTime"]: b for b in new_bars}
        first_bar = new_bars[0]
        fixed_mid = first_bar["open"]

        prices = []
        for b in sorted(history_dict.values(), key=lambda x: x["openTime"]):
            prices.extend([b["open"], b["high"], b["low"], b["close"]])

        max_range, data_range, mean_range, std_range, iqr = calculate_candlestick_range(prices)
        lowerBound = round(min(prices) - data_range * 0.1)
        UpperBound = round(max(prices) + data_range * 0.1)

        path_state = compute_path_state(
            prices, fixed_mid, value, lowerBound, state=None
        )

        closed_bars = [b for b in new_bars if not b.get("isOpen", False)]
        last_committed = closed_bars[-1]["openTime"] if closed_bars else new_bars[-1]["openTime"]

        fixed_origin = {
            "symbol": symbol,
            "timeframe": timeframe,
            "bars": bars,
            "fixed_mid": fixed_mid,
            "history_dict": history_dict,
            "path_state": path_state,
            "last_committed_openTime": last_committed
        }

        graph = go.Figure()
        draw_path(graph, path_state, fixed_mid, domain_value, lowerBound, UpperBound)

    else:
        history_dict = dict(fixed_origin.get("history_dict", {}))
        fixed_mid = fixed_origin["fixed_mid"]
        path_state = fixed_origin.get("path_state")
        last_committed = fixed_origin.get("last_committed_openTime")

        for b in new_bars:
            history_dict[b["openTime"]] = b

        sorted_all = sorted(history_dict.values(), key=lambda x: x["openTime"])

        new_closed_prices = []
        new_last_committed = last_committed
        for b in sorted_all:
            if last_committed and b["openTime"] <= last_committed:
                continue
            if b.get("isOpen", False):
                break
            new_closed_prices.extend([b["open"], b["high"], b["low"], b["close"]])
            new_last_committed = b["openTime"]

        all_prices = []
        for b in sorted_all:
            all_prices.extend([b["open"], b["high"], b["low"], b["close"]])
        max_range, data_range, mean_range, std_range, iqr = calculate_candlestick_range(all_prices)
        lowerBound = round(min(all_prices) - data_range * 0.1)
        UpperBound = round(max(all_prices) + data_range * 0.1)

        if path_state is None:
            path_state = compute_path_state(
                all_prices, fixed_mid, value, lowerBound, state=None
            )
        elif new_closed_prices:
            path_state = compute_path_state(
                [], fixed_mid, value, lowerBound,
                state=path_state,
                only_new_prices=new_closed_prices
            )

        # 臨時處理 open bar（只影響畫圖）
        draw_state = path_state
        open_bars = [b for b in sorted_all if b.get("isOpen", False)]
        if open_bars and path_state is not None:
            open_bar = open_bars[-1]
            temp_prices = [open_bar["open"], open_bar["high"], open_bar["low"], open_bar["close"]]
            draw_state = compute_path_state(
                [], fixed_mid, value, lowerBound,
                state=copy.deepcopy(path_state),
                only_new_prices=temp_prices
            )

        fixed_origin = {
            "symbol": symbol,
            "timeframe": timeframe,
            "bars": bars,
            "fixed_mid": fixed_mid,
            "history_dict": history_dict,
            "path_state": path_state,
            "last_committed_openTime": new_last_committed
        }

        graph = go.Figure()
        draw_path(graph, draw_state, fixed_mid, domain_value, lowerBound, UpperBound)

    bar_count = len(fixed_origin["history_dict"])
    graph.update_layout(
        title=f"{symbol} | TF={timeframe} | Bars={bar_count} (true accum) | n={n_intervals} | Origin fixed",
        xaxis=dict(range=[-domain_value, domain_value], showgrid=False),
        yaxis=dict(range=[lowerBound - 10, UpperBound + 10], showgrid=False),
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
        f"Threshold: {value} | Domain: {domain_value} | Origin fixed at {fixed_mid:.2f} | Accum bars: {bar_count}",
        fixed_origin
    )


@app.route('/XAU')
def XAU():
    return dash_app.index()

@app.route('/')
def index():
    return '<h1>XAU Dashboard</h1><p><a href="/XAU/">Open Chart</a></p>'

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8050)
