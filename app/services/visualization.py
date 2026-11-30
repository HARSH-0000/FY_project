"""
Visualization Service for IRIUM
Provides deterministic, rule-based chart detection, chart type selection,
and robust data transformation from financial research outputs into structured
chart specifications for frontend rendering.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from app.core import logger


# ==============================================================================
# Centralized Keywords and Patterns for Chart Detection
# ==============================================================================

CHARTS_EXPLICIT_KW = r'\b(chart|charts|graph|graphs|graphical|graphically|plot|plots|plotting|visualize|visualise|visualization|visualisation|visually)\b'

CHARTS_PHRASES = [
    'draw a graph', 'show graph', 'show chart', 'graphical representation',
    'plot a trend', 'graphically compare', 'visualize the trend', 'show me visually',
    'show visually', 'plot visually', 'display a chart', 'display a graph',
    'visual representation', 'draw chart', 'draw a chart'
]

CHARTS_DATA_TERMS = r'\b(stock\s+price|revenue|profit|inflation|interest\s+rate|allocation|portfolio|cash\s+flow|share\s+price|market\s+share|profits|revenues|earnings|margin|gdp|pat|ebitda|valuation|sales|dividend)\b'
CHARTS_ACTION_TERMS = r'\b(show|plot|display|graph|compare|illustrate|track|visually\s+compare)\b'
CHARTS_TREND_TERMS = r'\b(trend|trajectory|movement|visually|graphically|over\s+time)\b'

# Educational/informational questions that should NOT trigger a chart
INFORMATIONAL_PATTERNS = [
    r'^(what\s+is|what\s+are|define|meaning\s+of)\s+(an?\s+)?(line\s+chart|bar\s+chart|pie\s+chart|scatter\s+plot|graph|chart|graphs|charts)\b',
    r'^(what\s+does\s+(an?\s+)?(line|bar|pie|scatter)?\s*(chart|graph)\s+represent)\b',
    r'^(explain|describe)\s+(graphs?|charts?)\s+in\s+',
    r'^(how\s+does\s+(an?\s+)?(line|bar|pie|scatter)?\s*(chart|graph)\s+work)\b'
]


def should_generate_chart(query: str) -> bool:
    """
    Determine whether a user explicitly requests a visualization.
    Uses pure deterministic rules with no LLM overhead.
    """
    if not query:
        return False

    q = query.strip().lower()

    # 1. Exclude educational / informational questions
    for pattern in INFORMATIONAL_PATTERNS:
        if re.search(pattern, q):
            return False

    # 2. Check explicit visualization phrases
    for phrase in CHARTS_PHRASES:
        if phrase in q:
            return True

    # 3. Check explicit chart keywords
    if re.search(CHARTS_EXPLICIT_KW, q):
        return True

    # 4. Action + Data + Trend/Visual term combinations (e.g. 'Show the stock price trend')
    has_action = bool(re.search(CHARTS_ACTION_TERMS, q))
    has_data = bool(re.search(CHARTS_DATA_TERMS, q))
    has_trend = bool(re.search(CHARTS_TREND_TERMS, q))

    if has_action and has_data and has_trend:
        return True

    return False


def determine_chart_type(query: str, columns: Optional[List[str]] = None) -> str:
    """
    Determine the appropriate chart type based on query intent and optional data structure.
    Supported types: 'line', 'bar', 'pie', 'scatter'
    """
    q = query.strip().lower()

    # 1. Explicit chart type requested by user
    if re.search(r'\b(pie\s+chart|pie\s+graph|pie)\b', q):
        return "pie"
    if re.search(r'\b(bar\s+chart|bar\s+graph|column\s+chart|bar)\b', q):
        return "bar"
    if re.search(r'\b(line\s+chart|line\s+graph|line)\b', q):
        return "line"
    if re.search(r'\b(scatter\s+plot|scatter\s+graph|scatter)\b', q):
        return "scatter"

    # 2. Intent-based mapping
    # Portfolio allocation / composition / distribution -> Pie chart
    if re.search(r'\b(portfolio|allocation|composition|breakdown|distribution|market\s+share)\b', q):
        return "pie"

    # Relationship / correlation / risk vs return -> Scatter plot
    if re.search(r'\b(relationship|correlation|risk\s+and\s+return|risk\s+vs\s+return|vs\b.*\bcorrelation)\b', q):
        return "scatter"

    # Historical trend or change over time -> Line chart
    if re.search(r'\b(trend|historical|over\s+time|past|movement|trajectory|annual|monthly|quarterly|daily)\b', q) or \
       re.search(r'\b(over|in|during|for)\s+(the\s+)?(last|past)?\s*\w*\s*(months?|years?|days?|quarters?)\b', q) or \
       re.search(r'\b(stock\s+price|share\s+price|price\s+history|price\s+trend)\b', q):
        return "line"

    # Comparison between companies / financial metrics -> Bar chart
    if re.search(r'\b(compare|comparison|versus|vs\.?|companies|revenues|profits|earnings)\b', q):
        return "bar"

    # Fallback based on column headers if available
    if columns:
        cols_lower = [str(c).lower() for c in columns]
        if any(c in cols_lower for c in ['date', 'month', 'year', 'period', 'quarter', 'time']):
            return "line"
        if any(c in cols_lower for c in ['asset', 'sector', 'category', 'allocation', 'share']):
            return "pie"

    return "bar"


# ==============================================================================
# Data Extraction and Chart Specification Builder
# ==============================================================================

def clean_numerical_value(val: Any) -> Tuple[Optional[float], str]:
    """
    Extract a numeric value and any detected unit/currency from raw cell text.
    Returns (numeric_value, unit). Disqualifies date, period, and fiscal year strings.
    """
    if val is None:
        return None, ""
    if isinstance(val, (int, float)):
        return float(val), ""

    s = str(val).strip()
    if not s or s.lower() in ["n/a", "none", "null", "-", "—"]:
        return None, ""

    # Disqualify date strings, period labels, quarters, fiscal years
    # e.g. "2026-02-05", "14/10/2025", "Feb 2026", "December 2025", "Q1 FY26", "FY2025"
    if (
        re.search(r'^\d{4}[-/]\d{1,2}[-/]\d{1,2}$', s) or
        re.search(r'^\d{1,2}[-/]\d{1,2}[-/]\d{2,4}$', s) or
        re.search(r'^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*\d{2,4}$', s, re.IGNORECASE) or
        re.search(r'^(?:q[1-4]\s*)?fy\s*\d{2,4}$', s, re.IGNORECASE) or
        re.search(r'^q[1-4]\s*\d{2,4}$', s, re.IGNORECASE)
    ):
        return None, ""

    unit = ""
    # Detect currency or percentage
    if "₹" in s or "inr" in s.lower():
        unit = "INR"
    elif "$" in s or "usd" in s.lower():
        unit = "USD"
    elif "€" in s or "eur" in s.lower():
        unit = "EUR"
    elif "%" in s:
        unit = "%"

    # Detect magnitude
    s_lower = s.lower()
    multiplier = 1.0
    if "cr" in s_lower or "crore" in s_lower:
        unit = f"{unit} (Cr)" if unit and unit != "%" else "Cr"
    elif "lakh" in s_lower or "lac" in s_lower:
        unit = f"{unit} (Lakh)" if unit and unit != "%" else "Lakh"
    elif "billion" in s_lower or re.search(r'\bb\b', s_lower):
        unit = f"{unit} (B)" if unit and unit != "%" else "B"
    elif "million" in s_lower or re.search(r'\bm\b', s_lower):
        unit = f"{unit} (M)" if unit and unit != "%" else "M"

    # Disqualify standalone 4-digit years without currency/percent (e.g. "2025", "2026")
    if not unit and re.match(r'^(19\d\d|20\d\d)$', s):
        return None, ""

    # Clean numbers
    cleaned = re.sub(r'[^\d\.\-]', '', s)
    try:
        num = float(cleaned) * multiplier
        return round(num, 2), unit.strip()
    except ValueError:
        return None, ""


def extract_date_range(query: str, text: str = "") -> str:
    """Extract date range or time period mentioned in query or response."""
    combined = f"{query} {text}"
    m = re.search(r'\b(over\s+(the\s+last\s+|past\s+)?\d+\s+(months?|years?|quarters?|days?)|fy\d{2,4}(\s*-\s*fy\d{2,4})?|last\s+\d+\s+years?|past\s+\d+\s+months?|202\d\s*-\s*202\d)\b', combined, re.IGNORECASE)
    if m:
        return m.group(0).strip()
    return "Recent Period"


def is_time_or_label_col(col_name: str) -> bool:
    """Check if column name represents a date, period, or entity label rather than a numeric metric."""
    c = str(col_name).strip().lower()
    return bool(re.search(r'\b(date|period|time|year\s*\/\s*period|year|month|quarter|day|exchange|ticker|symbol|name|title|category|source)\b', c))


def parse_date_for_sort(label: str) -> Optional[str]:
    """Helper to convert common date formats to ISO YYYY-MM-DD for chronological sorting."""
    s = str(label).strip()
    # YYYY-MM-DD
    m = re.match(r'^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$', s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    # DD/MM/YYYY
    m = re.match(r'^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$', s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    
    # Month YYYY or DD Month YYYY
    months = {
        'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
        'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
    }
    m = re.search(r'([A-Za-z]+)\s+(\d{4})', s)
    if m:
        mon_str = m.group(1)[:3].lower()
        if mon_str in months:
            # Check for day
            day_m = re.search(r'\b(\d{1,2})\b', s.replace(m.group(2), ''))
            day = int(day_m.group(1)) if day_m else 1
            return f"{m.group(2)}-{months[mon_str]:02d}-{day:02d}"
    return None


def extract_markdown_tables(text: str) -> List[Dict[str, Any]]:
    """Parse markdown tables embedded in text strings."""
    tables = []
    # Match markdown tables with header, separator, and rows
    table_pattern = re.compile(
        r'(\|[^\n]+\|\r?\n\|[-:\s|]+\|\r?\n(?:\|[^\n]+\|\r?\n?)+)',
        re.MULTILINE
    )
    for match in table_pattern.finditer(text):
        raw_table = match.group(1).strip()
        lines = [line.strip() for line in raw_table.split('\n') if line.strip()]
        if len(lines) < 3:
            continue
        
        headers = [c.strip() for c in lines[0].split('|')[1:-1]]
        rows = []
        for line in lines[2:]:
            cols = [c.strip() for c in line.split('|')[1:-1]]
            if len(cols) == len(headers):
                rows.append(cols)
        
        if headers and rows:
            tables.append({
                "type": "table",
                "title": "Historical Financial Data",
                "columns": headers,
                "rows": rows
            })
    return tables


def build_visualization(
    query: str,
    answer: Any,
    sources: Optional[List[Dict]] = None,
    evidence: Optional[List[Dict]] = None
) -> List[Dict[str, Any]]:
    """
    Build validated chart specifications from research response data.
    Ensures real data is used and never fabricates financial values.
    """
    if not should_generate_chart(query):
        return []

    visualizations: List[Dict[str, Any]] = []
    sources = sources or []
    evidence = evidence or []

    # Get primary source attribution
    source_name = "IRIUM Financial Research"
    if sources and len(sources) > 0:
        first_src = sources[0]
        source_name = first_src.get("name") or first_src.get("title") or "Verified Sources"
    elif evidence and len(evidence) > 0:
        first_ev = evidence[0]
        source_name = first_ev.get("source_name") or first_ev.get("source_title") or "Research Evidence"

    date_range = extract_date_range(query)

    # 1. Search for structured table sections in answer
    tables = []
    text_content = ""

    if isinstance(answer, str):
        text_content = answer
    elif isinstance(answer, dict):
        sections = answer.get("sections", [])
        if isinstance(sections, list):
            for sec in sections:
                if isinstance(sec, dict):
                    if sec.get("type") == "table":
                        tables.append(sec)
                    elif sec.get("type") == "text":
                        text_content += f" {sec.get('content', '')}"
        # Check direct table key if present
        if isinstance(answer.get("table"), dict):
            tables.append(answer["table"])

    # Also search for markdown tables inside text content
    if len(tables) == 0 and text_content:
        tables.extend(extract_markdown_tables(text_content))

    # Also check search results / evidence snippets for markdown tables if answer had none
    if len(tables) == 0 and evidence:
        for ev in evidence:
            ev_text = ev.get("evidence_text", "")
            if "|" in ev_text:
                tables.extend(extract_markdown_tables(ev_text))

    # 2. Convert table(s) to chart specification
    for table in tables:
        columns = table.get("columns", [])
        rows = table.get("rows", [])

        if not columns or not rows or len(rows) < 1:
            continue

        chart_type = determine_chart_type(query, columns)

        # Categorize columns into label/time columns vs numeric metric columns
        col_names = [str(c).strip() for c in columns]
        
        # Test each column for numeric values across rows
        col_numeric_counts = {c: 0 for c in col_names}
        col_units = {c: "" for c in col_names}

        for row in rows:
            if isinstance(row, list):
                for idx, col in enumerate(col_names):
                    if idx < len(row):
                        num_val, unit = clean_numerical_value(row[idx])
                        if num_val is not None:
                            col_numeric_counts[col] += 1
                            if unit and not col_units[col]:
                                col_units[col] = unit
            elif isinstance(row, dict):
                for col in col_names:
                    num_val, unit = clean_numerical_value(row.get(col))
                    if num_val is not None:
                        col_numeric_counts[col] += 1
                        if unit and not col_units[col]:
                            col_units[col] = unit

        # Candidate numeric columns must have at least 1 valid numeric value and not be pure label/time columns
        valid_numeric_cols = [
            c for idx, c in enumerate(col_names)
            if col_numeric_counts[c] >= 1 and (idx > 0 or not is_time_or_label_col(c))
        ]

        # Case A: Exactly 1 numeric metric column (e.g. ["Date", "Price"] or ["Date", "Year/Period", "Closing Price"])
        if len(valid_numeric_cols) == 1:
            y_col = valid_numeric_cols[0]
            # Primary X label is the first column that is not the numeric metric
            x_candidates = [c for c in col_names if c != y_col]
            x_col = x_candidates[0] if x_candidates else col_names[0]

            data_points = []
            detected_unit = col_units.get(y_col, "")

            for row in rows:
                label = ""
                raw_val = None
                if isinstance(row, list):
                    x_idx = col_names.index(x_col) if x_col in col_names else 0
                    y_idx = col_names.index(y_col) if y_col in col_names else 1
                    if x_idx < len(row):
                        label = str(row[x_idx])
                    if y_idx < len(row):
                        raw_val = row[y_idx]
                elif isinstance(row, dict):
                    label = str(row.get(x_col, ""))
                    raw_val = row.get(y_col)

                num_val, unit = clean_numerical_value(raw_val)
                if unit and not detected_unit:
                    detected_unit = unit
                if num_val is not None:
                    data_points.append({
                        x_col: label,
                        y_col: num_val,
                        "label": label,
                        "value": num_val
                    })

            # Sort chronologically for line charts if labels are dates
            if chart_type == "line" and len(data_points) >= 2:
                sort_keys = [parse_date_for_sort(dp["label"]) for dp in data_points]
                if all(k is not None for k in sort_keys):
                    # Check if reverse sorted
                    if sort_keys[0] > sort_keys[-1]:
                        data_points.reverse()

            if len(data_points) >= 2 or (chart_type == "pie" and len(data_points) >= 1):
                y_label_text = f"{y_col} ({detected_unit})" if detected_unit and detected_unit not in y_col else y_col
                title = table.get("title") or f"{y_col} by {x_col}"

                vis = {
                    "type": chart_type,
                    "title": title,
                    "xKey": x_col,
                    "yKey": y_col,
                    "xLabel": x_col,
                    "yLabel": y_label_text,
                    "data": data_points,
                    "source": source_name,
                    "dateRange": date_range
                }
                visualizations.append(vis)

        # Case B: Multi-metric or Multi-period comparison (e.g., Company | FY23 | FY24 | FY25)
        elif len(valid_numeric_cols) > 1:
            x_col = col_names[0]
            data_points = []
            detected_unit = ""

            for row in rows:
                item = {}
                label = ""
                if isinstance(row, list) and len(row) >= 1:
                    label = str(row[0])
                    item[x_col] = label
                    item["label"] = label
                    has_valid_num = False
                    for col in valid_numeric_cols:
                        if col in col_names:
                            col_idx = col_names.index(col)
                            if col_idx < len(row):
                                num_val, unit = clean_numerical_value(row[col_idx])
                                if unit and not detected_unit:
                                    detected_unit = unit
                                if num_val is not None:
                                    item[col] = num_val
                                    has_valid_num = True
                    if has_valid_num:
                        data_points.append(item)
                elif isinstance(row, dict):
                    label = str(row.get(x_col, ""))
                    item[x_col] = label
                    item["label"] = label
                    has_valid_num = False
                    for col in valid_numeric_cols:
                        num_val, unit = clean_numerical_value(row.get(col))
                        if unit and not detected_unit:
                            detected_unit = unit
                        if num_val is not None:
                            item[col] = num_val
                            has_valid_num = True
                    if has_valid_num:
                        data_points.append(item)

            if len(data_points) >= 1:
                title = table.get("title") or f"Comparison by {x_col}"
                y_key = valid_numeric_cols[0]
                y_label_text = f"Value ({detected_unit})" if detected_unit else "Value"

                vis = {
                    "type": chart_type,
                    "title": title,
                    "xKey": x_col,
                    "yKey": y_key,
                    "seriesKeys": valid_numeric_cols,
                    "xLabel": x_col,
                    "yLabel": y_label_text,
                    "data": data_points,
                    "source": source_name,
                    "dateRange": date_range
                }
                visualizations.append(vis)

    # 3. If no table was present, but user requested a chart:
    # Attempt to parse numerical data points from structured text / findings without hallucinating
    if len(visualizations) == 0 and text_content:
        data_points = []
        detected_unit = ""

        # Pattern A: Price on Date e.g. "461.60 INR on February 5, 2026" or "473.75 on Jan 29, 2026"
        p_matches = re.findall(
            r'([₹\$€£]?\s*[\d\.,]+(?:\s*(?:INR|USD|Cr|Lakh))?)\s*(?:on|as of|in|dated)\s+([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2}|[A-Za-z]+\s+\d{4})',
            text_content,
            re.IGNORECASE
        )
        for val_str, date_str in p_matches:
            num_val, unit = clean_numerical_value(val_str)
            if unit and not detected_unit:
                detected_unit = unit
            if num_val is not None:
                clean_date = date_str.strip()
                data_points.append({
                    "label": clean_date,
                    "value": num_val,
                    "Date": clean_date,
                    "Price": num_val
                })

        # Pattern B: 52-week High/Low e.g. "52-week high of 421.55 INR on October 14, 2025"
        if len(data_points) < 2:
            hl_matches = re.findall(
                r'(52-week\s+(?:high|low))\s*(?:of|:)?\s*([₹\$€£]?\s*[\d\.,]+(?:\s*INR)?)(?:\s*(?:on|in)\s+([A-Za-z0-9\s,\/\-]+?))?(?:[,\.]|$)',
                text_content,
                re.IGNORECASE
            )
            for hl_label, val_str, date_str in hl_matches:
                num_val, unit = clean_numerical_value(val_str)
                if unit and not detected_unit:
                    detected_unit = unit
                if num_val is not None:
                    label = f"{hl_label.strip()} ({date_str.strip()})" if date_str and date_str.strip() else hl_label.strip()
                    data_points.append({
                        "label": label,
                        "value": num_val,
                        "Metric": label,
                        "Price": num_val
                    })

        # Pattern C: Entity matches e.g. "Reliance: 10 Lakh Cr", "TCS: 2.4 Lakh Cr"
        if len(data_points) < 2:
            entity_matches = re.findall(r'([A-Za-z0-9\s\.\-]{3,25})[:\-=]\s*([₹\$€£]?\s*[\d\.,]+\s*(?:Cr|Lakh|B|M|%)?)', text_content)
            for ent, val_str in entity_matches[:8]:
                num_val, unit = clean_numerical_value(val_str)
                if unit and not detected_unit:
                    detected_unit = unit
                if num_val is not None:
                    clean_ent = ent.strip()
                    if clean_ent.lower() not in ["note", "source", "date", "total"]:
                        data_points.append({
                            "label": clean_ent,
                            "value": num_val,
                            "entity": clean_ent,
                            "metric": num_val
                        })

        if len(data_points) >= 2:
            chart_type = determine_chart_type(query)
            # Sort chronologically if line chart with dates
            if chart_type == "line":
                sort_keys = [parse_date_for_sort(dp["label"]) for dp in data_points]
                if all(k is not None for k in sort_keys):
                    if sort_keys[0] > sort_keys[-1]:
                        data_points.reverse()

            vis = {
                "type": chart_type,
                "title": f"Stock Price Trend ({date_range})",
                "xKey": "label",
                "yKey": "value",
                "xLabel": "Date / Period",
                "yLabel": f"Price ({detected_unit})" if detected_unit else "Price",
                "data": data_points,
                "source": source_name,
                "dateRange": date_range
            }
            visualizations.append(vis)

    logger.info(f"Visualization Service: Generated {len(visualizations)} chart specifications for query: '{query[:40]}...'")
    return visualizations


# Global instance
visualization_service = None
