"""Generate synthetic data by sampling complete rows to maintain relationships."""
from pathlib import Path
import pandas as pd
import numpy as np

# Set seed for reproducibility
np.random.seed(42)

# Input and output files
input_file = Path(r"c:\Users\Kateryna_Bukhtoiarov\OneDrive - EPAM\Repository\Mapping documents\bronze\country_dim.csv")
output_file = Path(__file__).parent / "tests" / "synthetic_country_dim_sampled.csv"

print(f"📁 Reading input file: {input_file.name}")

# Read original data
original_data = pd.read_csv(input_file)

print(f"✓ Original data: {len(original_data)} rows, {len(original_data.columns)} columns")
print(f"  Columns: {list(original_data.columns)}")

# Show original data
print(f"\n📊 Original data:")
print(original_data.to_string(index=False))

# Generate 1000 rows by randomly sampling COMPLETE ROWS (maintains relationships!)
print(f"\n🔄 Generating 1000 synthetic rows by sampling complete rows...")
print(f"   ✓ This maintains relationships: countrycode ↔ countryname ↔ region")

# Sample row indices with replacement
sampled_indices = np.random.choice(len(original_data), size=1000, replace=True)
synthetic_data = original_data.iloc[sampled_indices].reset_index(drop=True)

print(f"✓ Generated {len(synthetic_data)} rows")

# Save to tests folder
output_file.parent.mkdir(exist_ok=True)
synthetic_data.to_csv(output_file, index=False)

print(f"\n✅ Synthetic data saved to: {output_file.name}")
print(f"   Full path: {output_file}")

# Show preview
print(f"\n📋 First 30 rows of synthetic data:")
print(synthetic_data.head(30).to_string(index=False))

# Show value distributions
print(f"\n📊 Value distributions in synthetic data (1000 rows):")
print("=" * 80)

# Show which complete country records were sampled most
print("\nCountry combinations (countrycode + countryname + region + risk_rating):")
print("-" * 80)
combo_counts = synthetic_data.groupby(['countrycode', 'countryname', 'region', 'risk_rating']).size().sort_values(ascending=False)
for (code, name, region, risk), count in combo_counts.items():
    pct = (count/len(synthetic_data)*100)
    bar = '█' * int(pct / 2)
    print(f"  {code} | {name:15s} | {region:15s} | {risk:6s}: {count:4d} ({pct:5.1f}%) {bar}")

# Summary statistics
print("\n" + "=" * 80)
print("Summary by column:")
print("-" * 80)

for col in synthetic_data.columns:
    unique_count = synthetic_data[col].nunique()
    print(f"\n{col}: {unique_count} unique values")
    counts = synthetic_data[col].value_counts().head(5)
    for val, count in counts.items():
        pct = (count/len(synthetic_data)*100)
        print(f"  {val:20s}: {count:4d} ({pct:5.1f}%)")

print("\n" + "=" * 80)
print(f"✓ Generation complete! Data maintains logical relationships.")
print(f"✓ File location: {output_file.relative_to(Path.cwd())}")
