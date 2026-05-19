"""Generate realistic synthetic data from country_dim.csv using closed_enum strategy."""
from pathlib import Path
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.generator import generate_synthetic_data

# Input file
input_file = Path(r"c:\Users\Kateryna_Bukhtoiarov\OneDrive - EPAM\Repository\Mapping documents\bronze\country_dim.csv")

# Output file in tests folder
output_file = Path(__file__).parent / "tests" / "synthetic_country_dim_realistic.csv"

print(f"Reading input file: {input_file}")
# Step 1: Interpret the original file to create a profile
profile = interpret_file(str(input_file), "csv")

print(f"\nOriginal profile strategies:")
for col in profile['columns']:
    print(f"  - {col['name']}: strategy={col['generation_hint']['strategy']}")

# Step 2: Modify profile to use closed_enum for better realistic data
print(f"\nModifying profile to use closed_enum strategy for categorical columns...")

for col in profile['columns']:
    col_name = col['name']
    strategy = col['generation_hint']['strategy']
    
    # Force all columns to use closed_enum to sample from original values
    if col['physical_type'] in ['string', 'category']:
        # Get unique values from statistics
        if 'categories' in col['statistics']:
            categories = col['statistics']['categories']
            allowed_values = [cat['value'] for cat in categories]
            col['generation_hint']['strategy'] = 'closed_enum'
            col['generation_hint']['allowed_values'] = allowed_values
            print(f"  ✓ {col_name}: Using {len(allowed_values)} original values")

print(f"\nUpdated profile strategies:")
for col in profile['columns']:
    strategy = col['generation_hint']['strategy']
    allowed = col['generation_hint'].get('allowed_values', [])
    print(f"  - {col['name']}: strategy={strategy}, values={len(allowed) if allowed else 'N/A'}")

# Step 3: Generate 1000 rows of synthetic data
print(f"\nGenerating 1000 synthetic rows...")
synthetic_data = generate_synthetic_data(
    profile=profile,
    row_count=1000,
    seed=42,
    locale="en_US"
)

print(f"Generated {len(synthetic_data)} rows with {len(synthetic_data.columns)} columns")

# Step 4: Save to CSV
output_file.parent.mkdir(exist_ok=True)
synthetic_data.to_csv(output_file, index=False)

print(f"\n✅ Synthetic data saved to: {output_file}")
print(f"\nFirst 15 rows preview:")
print(synthetic_data.head(15).to_string(index=False))

# Show value distributions
print(f"\n📊 Value distributions:")
for col in synthetic_data.columns:
    unique_count = synthetic_data[col].nunique()
    print(f"  - {col}: {unique_count} unique values")
    print(f"    Top 5: {synthetic_data[col].value_counts().head(5).to_dict()}")
