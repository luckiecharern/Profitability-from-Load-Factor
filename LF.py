import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output

# Load and clean CSV
data = pd.read_csv("Book(Sheet1).csv")

for col in ['Seats', 'Pax', 'Miles']: #loops over columns
    data[col] = data[col].astype(str).str.replace(',', '', regex=False) #astype(str) converts the values in the columns to strings while str.replace in this case removes commas
    data[col] = pd.to_numeric(data[col], errors='coerce') #converts our strings to integers/floats, the parse returns as NaN if it fails

data.dropna(subset=['Seats', 'Pax', 'Miles', 'Load Factor'], inplace=True)
data[['Seats', 'Pax', 'Miles']] = data[['Seats', 'Pax', 'Miles']].astype(int)

# Add profitability score (proxy)
fare_per_mile_by_carrier = {
    'Delta Air Lines': 0.225,     # 0.18 * 1.25
    'American Airlines': 0.175,  # 0.15 * 1.25
    'United Airlines': 0.1875,     # 0.14 * 1.25
    'Breeze Airways': 0.1125      # 0.09 * 1.25
}

DEFAULT_FARE_PER_MILE = 0.15

def fare_per_mile(row):
    return fare_per_mile_by_carrier.get(row['Carrier'], DEFAULT_FARE_PER_MILE)

# Apply fare calculation
data['Fare per Mile'] = data.apply(fare_per_mile, axis=1)

# Estimated cost per seat-mile
cost_per_mile = 0.10

# Revenue and cost estimates
data['Estimated Revenue'] = data['Pax'] * data['Miles'] * data['Fare per Mile']
data['Estimated Cost'] = data['Seats'] * data['Miles'] * cost_per_mile

# Profitability proxy (as percentage)
data['Profitability Proxy'] = (data['Estimated Revenue'] / data['Estimated Cost']) * 100

# Create a readable route label
data['Route'] = data['Carrier'] + " → " + data['Destination']

# Create app
app = Dash(__name__)

app.layout = html.Div([
    html.H1("Airline Route Load Factor & Profitability Dashboard"),

    # Explanation box
    html.Div([
        html.H3("How Profitability is Estimated"),
    html.P("""
        The Profitability Proxy is a simplified estimate based on passenger revenue 
        and estimated operating costs. It factors in how much money an airline likely 
        earns from passengers (using fare-per-mile estimates) versus how much it costs 
        to fly those passengers (based on seat miles).
    """),
    html.P("""
        Revenue is estimated as: Passengers × Miles × Average Fare per Mile.
        Cost is estimated as: Seats × Miles × Cost per Mile.
        Profitability Proxy = (Estimated Revenue ÷ Estimated Cost) × 100.
    """),
    html.P("""
        Different airlines have different fare-per-mile values, and all routes originate 
        from Huntsville, where fares tend to be higher. This is accounted for in the estimates.
    """),
    html.P("""
        A breakeven line at 100% indicates the threshold where revenue matches cost. 
        Although a route may report a load factor greater than 80%, it is not always sufficient enough for a route to generate enough revenue to make the route sustainable.
    """),
    html.P("Use the dropdown below to select an airline and explore their route profitability."),
    ], style={
        'backgroundColor': '#f9f9f9',
        'padding': '15px',
        'marginBottom': '20px',
        'border': '1px solid #ddd',
        'borderRadius': '5px',
        'fontFamily': 'Arial, sans-serif',
        'lineHeight': '1.5',
    }),

    dcc.Dropdown(
        options=[{'label': c, 'value': c} for c in data['Carrier'].unique()],
        id='carrier-dropdown',
        placeholder="Select an Airline",
        multi=False
    ),

    dcc.Graph(id='load-factor-bar'),

    dcc.Graph(id='profitability-scatter')
])

@app.callback(
    Output('load-factor-bar', 'figure'),
    Output('profitability-scatter', 'figure'),
    Input('carrier-dropdown', 'value')
)
def update_dashboard(selected_carrier):
    if selected_carrier:
        filtered = data[data['Carrier']==selected_carrier]
    else:
        filtered = data

    fig1 = px.bar(filtered, x='Route', y='Load Factor', color='Load Factor', title='Load Factor by Route', hover_data=['Seats', 'Pax', 'Miles'])
    fig1.add_shape(type="line", x0=-0.5, x1=len(filtered)-0.5, y0=80, y1=80, line=dict(color="Red", width=2, dash="dash"), xref='x', yref='y')

    fig2 = px.scatter(filtered, x='Route', y='Profitability Proxy', size='Load Factor', color='Load Factor', title='Estimated Route Profitability',hover_data=['Seats', 'Pax', 'Miles'])
    fig2.add_shape(type="line", x0=-0.5, x1=len(filtered)-0.5, y0=100, y1=100, line=dict(color="Green", width=2, dash="dash"), xref='x', yref='y')
    fig2.add_annotation(x=len(filtered)/2, y=102, text="Breakeven for Profitability (100)", showarrow=False, font=dict(color="green"))
    return fig1, fig2

if __name__ == '__main__':
    app.run(debug=True)