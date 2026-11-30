"""
Comprehensive Unit & Integration Test Suite for Conditional Chart Visualization in IRIUM
Verifies:
- Case A: Ordinary informational query
- Case B: Explicit line chart
- Case C: Bar chart
- Case D: Pie chart
- Case E: No explicit chart request
- Case F: Educational question
- Case G: Missing data handling (no fabrication)
- Case H: Mixed response (text + table + chart)
- Case I: Schema & backward compatibility
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.visualization import (
    should_generate_chart,
    determine_chart_type,
    clean_numerical_value,
    build_visualization
)


class TestConditionalVisualization(unittest.TestCase):

    def test_case_a_ordinary_informational_query(self):
        """Case A: Ordinary informational query -> No chart."""
        query = "What is inflation?"
        self.assertFalse(should_generate_chart(query))
        
        # When passed through build_visualization, must return empty list
        answer = {
            "sections": [
                {"type": "text", "title": "Definition", "content": "Inflation is the rate of increase in prices..."}
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(vis, [])

    def test_case_b_explicit_line_chart(self):
        """Case B: Explicit line chart -> returns True, type is line."""
        query = "Plot Reliance's stock price over the last six months."
        self.assertTrue(should_generate_chart(query))
        chart_type = determine_chart_type(query)
        self.assertEqual(chart_type, "line")

        # Mock real data in table
        answer = {
            "sections": [
                {
                    "type": "table",
                    "title": "Reliance Share Price Trend",
                    "columns": ["Month", "Price (INR)"],
                    "rows": [
                        ["Nov 2025", "₹2,850"],
                        ["Dec 2025", "₹2,910"],
                        ["Jan 2026", "₹2,950"],
                        ["Feb 2026", "₹2,890"]
                    ]
                }
            ]
        }
        vis = build_visualization(query, answer, sources=[{"name": "NSE India"}])
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "line")
        self.assertEqual(vis[0]["xKey"], "Month")
        self.assertEqual(vis[0]["yKey"], "Price (INR)")
        self.assertEqual(len(vis[0]["data"]), 4)
        self.assertEqual(vis[0]["data"][0]["value"], 2850.0)

    def test_case_c_bar_chart(self):
        """Case C: Bar chart -> returns True, type is bar."""
        query = "Compare the annual revenue of Reliance and TCS using a bar chart."
        self.assertTrue(should_generate_chart(query))
        chart_type = determine_chart_type(query)
        self.assertEqual(chart_type, "bar")

        answer = {
            "sections": [
                {
                    "type": "table",
                    "title": "Annual Revenue Comparison",
                    "columns": ["Company", "Revenue (₹ Cr)"],
                    "rows": [
                        ["Reliance Industries", "₹10,00,122 Cr"],
                        ["Tata Consultancy Services", "₹2,40,893 Cr"]
                    ]
                }
            ]
        }
        vis = build_visualization(query, answer, sources=[{"name": "BSE India"}])
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "bar")
        self.assertEqual(vis[0]["xKey"], "Company")
        self.assertEqual(len(vis[0]["data"]), 2)
        self.assertEqual(vis[0]["data"][0]["value"], 1000122.0)
        self.assertEqual(vis[0]["data"][1]["value"], 240893.0)

    def test_case_d_pie_chart(self):
        """Case D: Pie chart -> returns True, type is pie."""
        query = "Show my portfolio allocation as a pie chart."
        self.assertTrue(should_generate_chart(query))
        chart_type = determine_chart_type(query)
        self.assertEqual(chart_type, "pie")

        answer = {
            "sections": [
                {
                    "type": "table",
                    "title": "Asset Allocation",
                    "columns": ["Asset Class", "Allocation (%)"],
                    "rows": [
                        ["Equities", "60%"],
                        ["Debt & Fixed Income", "25%"],
                        ["Gold", "10%"],
                        ["Cash", "5%"]
                    ]
                }
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "pie")
        self.assertEqual(len(vis[0]["data"]), 4)
        self.assertEqual(vis[0]["data"][0]["value"], 60.0)

    def test_case_e_no_explicit_chart_request(self):
        """Case E: Comparison query with no visualization request -> No chart."""
        query = "Compare Reliance and TCS."
        self.assertFalse(should_generate_chart(query))
        
        answer = {
            "sections": [
                {
                    "type": "table",
                    "title": "Comparison",
                    "columns": ["Metric", "Reliance", "TCS"],
                    "rows": [["Market Cap", "₹20L Cr", "₹14L Cr"]]
                }
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(vis, [])

    def test_case_f_educational_question(self):
        """Case F: Educational questions about charts -> No chart."""
        queries = [
            "What is a line chart in machine learning?",
            "What does a bar chart represent?",
            "Explain graphs in machine learning.",
            "What is a scatter plot?",
            "How does a pie chart work?"
        ]
        for q in queries:
            self.assertFalse(should_generate_chart(q), f"Failed for educational query: {q}")
            vis = build_visualization(q, {"sections": [{"type": "text", "content": "A line chart shows..."}]})
            self.assertEqual(vis, [])

    def test_case_g_missing_data_no_fabrication(self):
        """Case G: Chart requested but no numerical observations found -> Empty list (no fabrication)."""
        query = "Plot the stock price of an unknown company."
        self.assertTrue(should_generate_chart(query))
        
        # When response has no numbers/table
        answer = {
            "sections": [
                {"type": "text", "title": "Data Unavailable", "content": "Stock price data could not be found for this entity."}
            ]
        }
        vis = build_visualization(query, answer)
        # MUST NOT fabricate data
        self.assertEqual(vis, [])

    def test_case_h_mixed_response(self):
        """Case H: Explanatory text and chart requested together."""
        query = "Explain the revenue difference and show a chart."
        self.assertTrue(should_generate_chart(query))
        
        answer = {
            "sections": [
                {"type": "text", "title": "Analysis", "content": "Reliance generates significantly higher gross revenue due to refining and retail operations."},
                {
                    "type": "table",
                    "title": "Revenue Comparison",
                    "columns": ["Company", "Revenue (INR Cr)"],
                    "rows": [["Reliance", "1000122"], ["TCS", "240893"]]
                }
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "bar")
        self.assertEqual(len(vis[0]["data"]), 2)

    def test_number_cleaner(self):
        """Verify cleaning of formatted numbers."""
        val, unit = clean_numerical_value("₹1,250.50")
        self.assertEqual(val, 1250.50)
        self.assertEqual(unit, "INR")

        val, unit = clean_numerical_value("45.2%")
        self.assertEqual(val, 45.2)
        self.assertEqual(unit, "%")

        val, unit = clean_numerical_value("N/A")
        self.assertIsNone(val)


    def test_tata_motors_query_and_multicol_table(self):
        """Case I: Tata Motors stock price query with 3-column table (Date, Period, Closing Price)."""
        query = "show the graph for stock price of tata motors over the last three years"
        self.assertTrue(should_generate_chart(query))
        self.assertEqual(determine_chart_type(query), "line")

        answer = {
            "sections": [
                {
                    "type": "table",
                    "title": "Tata Motors Closing Prices",
                    "columns": ["Date", "Year / Period", "Closing Price (INR)"],
                    "rows": [
                        ["2026-02-05", "Feb 2026", "461.60"],
                        ["2026-02-04", "Feb 2026", "464.00"],
                        ["2026-02-03", "Feb 2026", "470.00"],
                        ["2025-11-28", "Nov 2025", "340.55"]
                    ]
                }
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "line")
        self.assertEqual(vis[0]["xKey"], "Date")
        self.assertEqual(vis[0]["yKey"], "Closing Price (INR)")
        self.assertEqual(len(vis[0]["data"]), 4)
        # Check chronological sort: earliest first
        self.assertEqual(vis[0]["data"][0]["Date"], "2025-11-28")
        self.assertEqual(vis[0]["data"][0]["value"], 340.55)
        self.assertEqual(vis[0]["data"][-1]["Date"], "2026-02-05")
        self.assertEqual(vis[0]["data"][-1]["value"], 461.60)

    def test_text_fallback_extraction(self):
        """Case J: When agent returns text containing dates and stock prices, fallback extracts points."""
        query = "show the graph for stock price of tata motors over the last three years"
        answer = {
            "sections": [
                {
                    "type": "text",
                    "title": "Verified Fact & Finding",
                    "content": "Tata Motors closed at 461.60 INR on February 5, 2026, and 355.00 INR on December 5, 2025."
                }
            ]
        }
        vis = build_visualization(query, answer)
        self.assertEqual(len(vis), 1)
        self.assertEqual(vis[0]["type"], "line")
        self.assertGreaterEqual(len(vis[0]["data"]), 2)


if __name__ == "__main__":
    unittest.main()

