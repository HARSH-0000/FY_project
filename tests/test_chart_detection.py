import re

CHARTS_EXPLICIT_KW = r'\b(chart|charts|graph|graphs|graphical|graphically|plot|plots|plotting|visualize|visualise|visualization|visualisation|visually)\b'
CHARTS_PHRASES = [
    'draw a graph', 'show graph', 'show chart', 'graphical representation',
    'plot a trend', 'graphically compare', 'visualize the trend', 'show me visually',
    'show visually', 'plot visually', 'display a chart', 'display a graph',
    'visual representation', 'draw chart', 'draw a chart'
]

CHARTS_DATA_TERMS = r'\b(stock\s+price|revenue|profit|inflation|interest\s+rate|allocation|portfolio|cash\s+flow|share\s+price|market\s+share|profits|revenues|earnings|margin|gdp|pat|ebitda)\b'
CHARTS_ACTION_TERMS = r'\b(show|plot|display|graph|compare|illustrate|track|visually\s+compare)\b'
CHARTS_TREND_TERMS = r'\b(trend|trajectory|movement|visually|graphically|over\s+time)\b'

INFORMATIONAL_PATTERNS = [
    r'^(what\s+is|what\s+are|define|meaning\s+of)\s+(an?\s+)?(line\s+chart|bar\s+chart|pie\s+chart|scatter\s+plot|graph|chart|graphs|charts)\b',
    r'^(what\s+does\s+(an?\s+)?(line|bar|pie|scatter)?\s*(chart|graph)\s+represent)\b',
    r'^(explain|describe)\s+(graphs?|charts?)\s+in\s+',
    r'^(how\s+does\s+(an?\s+)?(line|bar|pie|scatter)?\s*(chart|graph)\s+work)\b'
]

def should_generate_chart(query: str) -> bool:
    q = query.strip().lower()

    # Exclude educational / informational questions about charts
    for pattern in INFORMATIONAL_PATTERNS:
        if re.search(pattern, q):
            return False

    # Check explicit phrases
    for phrase in CHARTS_PHRASES:
        if phrase in q:
            return True

    # Check explicit keywords
    if re.search(CHARTS_EXPLICIT_KW, q):
        return True

    # Action + Data + Trend/Visual term combinations (e.g. 'Show the stock price trend', 'Visually compare company profits')
    has_action = bool(re.search(CHARTS_ACTION_TERMS, q))
    has_data = bool(re.search(CHARTS_DATA_TERMS, q))
    has_trend = bool(re.search(CHARTS_TREND_TERMS, q))

    if has_action and has_data and has_trend:
        return True

    return False

test_cases = [
    ("What is inflation?", False),
    ("Plot Reliance's stock price over the last six months.", True),
    ("Compare the annual revenue of Reliance and TCS using a bar chart.", True),
    ("Show my portfolio allocation as a pie chart.", True),
    ("Compare Reliance and TCS.", False),
    ("What is a line chart in machine learning?", False),
    ("Plot the stock price of an unknown company.", True),
    ("Explain the revenue difference and show a chart.", True),
    ("Show the stock price trend.", True),
    ("Plot monthly revenue.", True),
    ("Graph the inflation rate.", True),
    ("Visually compare company profits.", True),
    ("Display quarterly revenue in a bar chart.", True),
    ("Plot the historical price of Reliance.", True),
    ("Compare the performance of these stocks graphically.", True),
    ("What does a bar chart represent?", False),
    ("What is a line chart?", False),
    ("Explain EBITDA", False)
]

if __name__ == "__main__":
    print("=== TESTING CHART DETECTION RULES ===")
    all_ok = True
    for query, expected in test_cases:
        actual = should_generate_chart(query)
        ok = (actual == expected)
        if not ok:
            all_ok = False
        print(f"[{'PASS' if ok else 'FAIL'}] Expected: {expected!s:5} Got: {actual!s:5} :: {query}")

    print("\nALL DETECTION TESTS PASSED:", all_ok)
