"""Generate realistic synthetic data with expanded country list."""
from pathlib import Path
import pandas as pd
import numpy as np
from synthetic_data_app.reference_data import REFERENCE_COUNTRIES

# Set seed for reproducibility
np.random.seed(42)

# Use the centralized country reference data
expanded_countries = REFERENCE_COUNTRIES

# Create DataFrame from expanded data
expanded_data = pd.DataFrame(expanded_countries)

print(f"📁 Expanded country dataset:")
print(f"✓ {len(expanded_data)} countries (vs 10 in original)")
print(f"✓ {expanded_data['region'].nunique()} regions: {sorted(expanded_data['region'].unique())}")
print(f"✓ {expanded_data['risk_rating'].nunique()} risk levels: {sorted(expanded_data['risk_rating'].unique())}")

print(f"\n📊 Expanded dataset preview (first 15):")
print(expanded_data.head(15).to_string(index=False))

# Generate 1000 rows by randomly sampling COMPLETE ROWS
print(f"\n🔄 Generating 1000 synthetic rows by sampling complete rows...")
print(f"   ✓ Maintains relationships: countrycode ↔ countryname ↔ region ↔ risk_rating")

# Sample row indices with replacement
sampled_indices = np.random.choice(len(expanded_data), size=1000, replace=True)
synthetic_data = expanded_data.iloc[sampled_indices].reset_index(drop=True)

print(f"✓ Generated {len(synthetic_data)} rows")

# Save to tests folder
output_file = Path(__file__).parent / "tests" / "synthetic_country_dim_sampled.csv"
output_file.parent.mkdir(exist_ok=True)
synthetic_data.to_csv(output_file, index=False)

print(f"\n✅ Synthetic data saved to: {output_file.name}")
print(f"   Full path: {output_file}")

# Show preview
print(f"\n📋 First 30 rows of synthetic data:")
print(synthetic_data.head(30).to_string(index=False))

# Show value distributions
print(f"\n📊 Distribution summary:")
print("=" * 90)

print("\n🌍 Top 15 countries in generated data:")
print("-" * 90)
country_counts = synthetic_data.groupby(['countrycode', 'countryname']).size().sort_values(ascending=False).head(15)
for (code, name), count in country_counts.items():
    pct = (count/len(synthetic_data)*100)
    bar = '█' * int(pct / 2)
    print(f"  {code:3s} | {name:25s}: {count:3d} ({pct:4.1f}%) {bar}")

print("\n🗺️  Regions:")
print("-" * 90)
for region, count in synthetic_data['region'].value_counts().items():
    pct = (count/len(synthetic_data)*100)
    bar = '█' * int(pct)
    print(f"  {region:20s}: {count:3d} ({pct:5.1f}%) {bar}")

print("\n⚠️  Risk Ratings:")
print("-" * 90)
for risk, count in synthetic_data['risk_rating'].value_counts().items():
    pct = (count/len(synthetic_data)*100)
    bar = '█' * int(pct)
    print(f"  {risk:10s}: {count:3d} ({pct:5.1f}%) {bar}")

print("\n" + "=" * 90)
print(f"✅ SUCCESS! Data is now realistic with proper relationships maintained.")
print(f"✓ File location: {output_file.relative_to(Path.cwd())}")
