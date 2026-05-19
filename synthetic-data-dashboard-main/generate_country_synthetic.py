"""Generate synthetic data from country_dim.csv and save to tests folder."""
from pathlib import Path
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.generator import generate_synthetic_data

# Input file
input_file = Path(r"c:\Users\Kateryna_Bukhtoiarov\OneDrive - EPAM\Repository\Mapping documents\bronze\country_dim.csv")

# Output file in tests folder
output_file = Path(__file__).parent / "tests" / "synthetic_country_dim.csv"

print(f"Reading input file: {input_file}")
# Step 1: Interpret the original file to create a profile
profile = interpret_file(str(input_file), "csv")

print(f"\nProfile created:")
print(f"  - Source rows: {profile['source']['row_count']}")
print(f"  - Columns: {profile['source']['column_count']}")
print(f"  - Contains PII: {profile['privacy']['contains_pii']}")

print(f"\nColumn details:")
for col in profile['columns']:
    print(f"  - {col['name']}: {col['physical_type']} / {col['semantic_type']} / strategy={col['generation_hint']['strategy']}")

# Step 2: Generate 1000 rows of synthetic data
print(f"\nGenerating 1000 synthetic rows...")
synthetic_data = generate_synthetic_data(
    profile=profile,
    row_count=1000,
    seed=42,
    locale="en_US"
)

print(f"Generated {len(synthetic_data)} rows with {len(synthetic_data.columns)} columns")

# Step 3: Save to CSV
output_file.parent.mkdir(exist_ok=True)
synthetic_data.to_csv(output_file, index=False)

print(f"\n✅ Synthetic data saved to: {output_file}")
print(f"\nFirst 10 rows preview:")
print(synthetic_data.head(10).to_string(index=False))
print(f"\n... and {len(synthetic_data) - 10} more rows")
