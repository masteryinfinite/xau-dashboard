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
    dcc.Store(id='fixed-origin-store', data=None),  # 記住固定起始坐標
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

    # 轉 Symbol / Timeframe / Number of bars 時都重設 origin
    need_reset = False
    if fixed_origin is None:
        need_reset = True
    elif (fixed_origin.get("symbol") != symbol or 
          fixed_origin.get("timeframe") != timeframe or 
          fixed_origin.get("bars") != bars):
        need_reset = True

    prices = getPriceArray(symbol, timeframe, bars)

    if not prices or len(prices) < 8:
        empty = go.Figure()
        empty.update_layout(title=f"{symbol} - No data available")
        return empty, 0, 50, 1, 20, 200, 5, {}, {}, "No data", fixed_origin

    # 計算當前價格範圍（只用於 y 軸顯示）
    max_range, data_range, mean_range, std_range, iqr = calculate_candlestick_range(prices)
    current_mid = (max(prices) + min(prices)) / 2
    lowerBound = round(min(prices) - data_range * 0.1)
    UpperBound = round(max(prices) + data_range * 0.1)

    # 固定起始坐標邏輯
    if need_reset or fixed_origin is None:
        # 用最舊一根 close 做固定起點（可改成 open）
        fixed_price = prices[0]          # 或者 prices[3] 用第一根 close
        fixed_origin = {
            "symbol": symbol,
            "timeframe": timeframe,
            "bars": bars,                 # ← 新增
            "fixed_price": fixed_price,
            "fixed_mid": fixed_price
        }

    fixed_mid = fixed_origin["fixed_mid"]

    graph = go.Figure()
    domain = domain_value

    try:
        # 傳入固定 midpoint
        plotly_stock_prices(lowerBound, UpperBound, prices, domain, graph, value, fixed_mid=fixed_mid)
    except Exception as e:
        print(f"plotly_stock_prices error: {e}")
        graph.update_layout(title=f"Plot error: {str(e)}")

    graph.update_layout(
        title=f"{symbol} | TF={timeframe} | Bars={bars} | n={n_intervals} | Origin fixed",
        xaxis=dict(range=[-domain, domain], showgrid=False),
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
        f"Threshold: {value} | Domain: {domain_value} | Origin fixed at {fixed_mid:.2f}",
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
