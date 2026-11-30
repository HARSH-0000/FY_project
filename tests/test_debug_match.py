"""
Debug what keywords are matching in the problematic query
"""
import sys
sys.path.insert(0, '.')

from app.services.query_validator import query_validator


query = "give python code for maximum subarray sum k"
q_lower = query.lower()

print(f"Testing query: '{query}'")
print(f"Lowercase: '{q_lower}'")
print()

# Check which finance keywords match
matching_finance_keywords = [kw for kw in query_validator.finance_keywords if kw in q_lower]
print(f"Matching finance keywords: {matching_finance_keywords}")
print()

# Check which tech keywords match  
matching_tech_keywords = [kw for kw in query_validator.pure_tech_keywords if kw in q_lower]
print(f"Matching tech keywords: {matching_tech_keywords}")
print()

# Check code request patterns
import re
matching_code_patterns = []
for pattern in query_validator.code_request_patterns:
    if re.search(pattern, q_lower):
        matching_code_patterns.append(pattern)
print(f"Matching code patterns: {matching_code_patterns}")
