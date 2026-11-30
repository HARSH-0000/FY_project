from app.services.source_policy import (
    official_domains_for_query,
    rank_source,
    source_is_official,
)


def test_repo_rate_prioritizes_rbi():
    domains = official_domains_for_query("What is the RBI repo rate?")
    assert "rbi.org.in" in domains


def test_tcs_revenue_prioritizes_company_domain():
    domains = official_domains_for_query("What was TCS revenue in FY2025?")
    assert "tcs.com" in domains


def test_official_domains_rank_above_secondary_sources():
    preferred = ["rbi.org.in"]
    official = {"url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx"}
    secondary = {"url": "https://www.moneycontrol.com/news/business/"}
    assert rank_source(official, preferred) > rank_source(secondary, preferred)


def test_government_domains_are_official():
    assert source_is_official("https://mospi.gov.in/")
