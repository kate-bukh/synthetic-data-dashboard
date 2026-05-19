"""Predefined reference data for safe closed enums."""
from __future__ import annotations

# Comprehensive country reference data with logical relationships
# These are safe domain codes that can be preserved in synthetic data
REFERENCE_COUNTRIES = [
    # Original 10
    {"countrycode": "DE", "countryname": "Germany", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "UA", "countryname": "Ukraine", "region": "Eastern Europe", "risk_rating": "Medium"},
    {"countrycode": "PL", "countryname": "Poland", "region": "Eastern Europe", "risk_rating": "Low"},
    {"countrycode": "FR", "countryname": "France", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "GB", "countryname": "United Kingdom", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "US", "countryname": "United States", "region": "North America", "risk_rating": "Low"},
    {"countrycode": "RU", "countryname": "Russia", "region": "Eastern Europe", "risk_rating": "High"},
    {"countrycode": "CN", "countryname": "China", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "BR", "countryname": "Brazil", "region": "South America", "risk_rating": "Medium"},
    {"countrycode": "NG", "countryname": "Nigeria", "region": "Africa", "risk_rating": "High"},
    
    # Additional Western Europe
    {"countrycode": "ES", "countryname": "Spain", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "IT", "countryname": "Italy", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "NL", "countryname": "Netherlands", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "BE", "countryname": "Belgium", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "AT", "countryname": "Austria", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "CH", "countryname": "Switzerland", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "PT", "countryname": "Portugal", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "IE", "countryname": "Ireland", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "DK", "countryname": "Denmark", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "SE", "countryname": "Sweden", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "NO", "countryname": "Norway", "region": "Western Europe", "risk_rating": "Low"},
    {"countrycode": "FI", "countryname": "Finland", "region": "Western Europe", "risk_rating": "Low"},
    
    # Additional Eastern Europe
    {"countrycode": "CZ", "countryname": "Czech Republic", "region": "Eastern Europe", "risk_rating": "Low"},
    {"countrycode": "HU", "countryname": "Hungary", "region": "Eastern Europe", "risk_rating": "Low"},
    {"countrycode": "RO", "countryname": "Romania", "region": "Eastern Europe", "risk_rating": "Medium"},
    {"countrycode": "BG", "countryname": "Bulgaria", "region": "Eastern Europe", "risk_rating": "Medium"},
    {"countrycode": "SK", "countryname": "Slovakia", "region": "Eastern Europe", "risk_rating": "Low"},
    {"countrycode": "HR", "countryname": "Croatia", "region": "Eastern Europe", "risk_rating": "Low"},
    {"countrycode": "RS", "countryname": "Serbia", "region": "Eastern Europe", "risk_rating": "Medium"},
    
    # North America
    {"countrycode": "CA", "countryname": "Canada", "region": "North America", "risk_rating": "Low"},
    {"countrycode": "MX", "countryname": "Mexico", "region": "North America", "risk_rating": "Medium"},
    
    # Asia
    {"countrycode": "JP", "countryname": "Japan", "region": "Asia", "risk_rating": "Low"},
    {"countrycode": "KR", "countryname": "South Korea", "region": "Asia", "risk_rating": "Low"},
    {"countrycode": "IN", "countryname": "India", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "SG", "countryname": "Singapore", "region": "Asia", "risk_rating": "Low"},
    {"countrycode": "MY", "countryname": "Malaysia", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "TH", "countryname": "Thailand", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "VN", "countryname": "Vietnam", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "ID", "countryname": "Indonesia", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "PH", "countryname": "Philippines", "region": "Asia", "risk_rating": "Medium"},
    {"countrycode": "PK", "countryname": "Pakistan", "region": "Asia", "risk_rating": "High"},
    {"countrycode": "BD", "countryname": "Bangladesh", "region": "Asia", "risk_rating": "Medium"},
    
    # South America
    {"countrycode": "AR", "countryname": "Argentina", "region": "South America", "risk_rating": "Medium"},
    {"countrycode": "CL", "countryname": "Chile", "region": "South America", "risk_rating": "Low"},
    {"countrycode": "CO", "countryname": "Colombia", "region": "South America", "risk_rating": "Medium"},
    {"countrycode": "PE", "countryname": "Peru", "region": "South America", "risk_rating": "Medium"},
    {"countrycode": "VE", "countryname": "Venezuela", "region": "South America", "risk_rating": "High"},
    {"countrycode": "EC", "countryname": "Ecuador", "region": "South America", "risk_rating": "Medium"},
    
    # Africa
    {"countrycode": "ZA", "countryname": "South Africa", "region": "Africa", "risk_rating": "Medium"},
    {"countrycode": "EG", "countryname": "Egypt", "region": "Africa", "risk_rating": "Medium"},
    {"countrycode": "KE", "countryname": "Kenya", "region": "Africa", "risk_rating": "Medium"},
    {"countrycode": "MA", "countryname": "Morocco", "region": "Africa", "risk_rating": "Medium"},
    {"countrycode": "GH", "countryname": "Ghana", "region": "Africa", "risk_rating": "Medium"},
    {"countrycode": "ET", "countryname": "Ethiopia", "region": "Africa", "risk_rating": "High"},
    {"countrycode": "TZ", "countryname": "Tanzania", "region": "Africa", "risk_rating": "Medium"},
    
    # Middle East
    {"countrycode": "AE", "countryname": "United Arab Emirates", "region": "Middle East", "risk_rating": "Low"},
    {"countrycode": "SA", "countryname": "Saudi Arabia", "region": "Middle East", "risk_rating": "Medium"},
    {"countrycode": "IL", "countryname": "Israel", "region": "Middle East", "risk_rating": "Medium"},
    {"countrycode": "TR", "countryname": "Turkey", "region": "Middle East", "risk_rating": "Medium"},
    {"countrycode": "IQ", "countryname": "Iraq", "region": "Middle East", "risk_rating": "High"},
    {"countrycode": "SY", "countryname": "Syria", "region": "Middle East", "risk_rating": "High"},
    {"countrycode": "AF", "countryname": "Afghanistan", "region": "Middle East", "risk_rating": "High"},
    
    # Oceania
    {"countrycode": "AU", "countryname": "Australia", "region": "Oceania", "risk_rating": "Low"},
    {"countrycode": "NZ", "countryname": "New Zealand", "region": "Oceania", "risk_rating": "Low"},
]

# Build lookup maps for easy access
COUNTRY_CODES = [c["countrycode"] for c in REFERENCE_COUNTRIES]
COUNTRY_NAMES = [c["countryname"] for c in REFERENCE_COUNTRIES]
COUNTRY_REGIONS = sorted(set(c["region"] for c in REFERENCE_COUNTRIES))
RISK_RATINGS = sorted(set(c["risk_rating"] for c in REFERENCE_COUNTRIES))

# Map country codes to names (1:1 relationship)
CODE_TO_NAME = {c["countrycode"]: c["countryname"] for c in REFERENCE_COUNTRIES}
NAME_TO_CODE = {c["countryname"]: c["countrycode"] for c in REFERENCE_COUNTRIES}

# Map country codes/names to regions (many:1 relationship)
CODE_TO_REGION = {c["countrycode"]: c["region"] for c in REFERENCE_COUNTRIES}
NAME_TO_REGION = {c["countryname"]: c["region"] for c in REFERENCE_COUNTRIES}

# Map country codes/names to risk ratings (many:1 relationship)
CODE_TO_RISK = {c["countrycode"]: c["risk_rating"] for c in REFERENCE_COUNTRIES}
NAME_TO_RISK = {c["countryname"]: c["risk_rating"] for c in REFERENCE_COUNTRIES}


def is_country_column(column_name: str, unique_values: list[str]) -> str | None:
    """
    Detect if a column represents country data.
    
    Returns:
        - "code" if it's a country code column
        - "name" if it's a country name column
        - "region" if it's a region column
        - "risk_rating" if it's a risk rating column
        - None if not detected as country-related
    """
    if not unique_values:
        return None
    
    col_lower = column_name.lower()
    
    # Check for country code patterns
    if any(keyword in col_lower for keyword in ["country_code", "countrycode", "country-code", "cntry_cd"]):
        # Verify values look like country codes (2-letter uppercase)
        if all(isinstance(v, str) and len(v) == 2 and v.isupper() for v in unique_values[:10]):
            return "code"
    
    # Check for country name patterns
    if any(keyword in col_lower for keyword in ["country_name", "countryname", "country-name", "cntry_nm"]):
        # Verify values match known country names
        matches = sum(1 for v in unique_values[:10] if v in COUNTRY_NAMES)
        if matches >= len(unique_values[:10]) * 0.5:  # At least 50% match
            return "name"
    
    # Check for region patterns
    if any(keyword in col_lower for keyword in ["region", "continent", "area"]):
        # Verify values match known regions
        matches = sum(1 for v in unique_values[:10] if v in COUNTRY_REGIONS)
        if matches >= len(unique_values[:10]) * 0.5:
            return "region"
    
    # Check for risk rating patterns
    if any(keyword in col_lower for keyword in ["risk", "rating", "risk_rating", "riskrating"]):
        # Verify values match known risk ratings
        matches = sum(1 for v in unique_values[:10] if v in RISK_RATINGS)
        if matches >= len(unique_values[:10]) * 0.5:
            return "risk_rating"
    
    # Heuristic: if all values are 2-letter uppercase, likely country codes
    if all(isinstance(v, str) and len(v) == 2 and v.isupper() for v in unique_values):
        return "code"
    
    return None


def get_reference_values(column_type: str) -> list[str]:
    """Get reference values for detected country column type."""
    if column_type == "code":
        return COUNTRY_CODES
    elif column_type == "name":
        return COUNTRY_NAMES
    elif column_type == "region":
        return COUNTRY_REGIONS
    elif column_type == "risk_rating":
        return RISK_RATINGS
    return []
