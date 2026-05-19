"""Show all country relationships from reference data."""
from synthetic_data_app.reference_data import REFERENCE_COUNTRIES
import pandas as pd

# Convert to DataFrame for easy viewing
df = pd.DataFrame(REFERENCE_COUNTRIES)

print("=" * 80)
print("COUNTRY REFERENCE DATA - ALL RELATIONSHIPS")
print("=" * 80)
print(f"\nTotal countries: {len(df)}")
print(f"Regions: {df['region'].nunique()} - {sorted(df['region'].unique())}")
print(f"Risk ratings: {df['risk_rating'].nunique()} - {sorted(df['risk_rating'].unique())}")

print("\n" + "=" * 80)
print("COMPLETE LIST (Code → Name → Region → Risk Rating)")
print("=" * 80)

# Group by region for easier reading
for region in sorted(df['region'].unique()):
    region_countries = df[df['region'] == region].sort_values('countrycode')
    print(f"\n{region}:")
    for _, row in region_countries.iterrows():
        print(f"  {row['countrycode']} → {row['countryname']:<30} → {row['region']:<20} → {row['risk_rating']}")

print("\n" + "=" * 80)
print("VERIFICATION - Austria should be:")
print("=" * 80)
austria = df[df['countryname'] == 'Austria']
if not austria.empty:
    row = austria.iloc[0]
    print(f"  Code: {row['countrycode']}")
    print(f"  Name: {row['countryname']}")
    print(f"  Region: {row['region']}")
    print(f"  Risk Rating: {row['risk_rating']}")
else:
    print("  Austria not found in reference data")

# Save to CSV for reference
output_file = "country_reference_data.csv"
df.to_csv(output_file, index=False)
print(f"\n✅ Saved to {output_file}")
