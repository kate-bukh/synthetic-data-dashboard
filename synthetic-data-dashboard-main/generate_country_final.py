"""Generate realistic synthetic data by sampling from original values."""
from pathlib import Path
import pandas as pd
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.generator import generate_synthetic_data

# Input file
input_file = Path(r"c:\Users\Kateryna_Bukhtoiarov\OneDrive - EPAM\Repository\Mapping documents\bronze\country_dim.csv")
output_file = Path(__file__).parent / "tests" / "synthetic_country_dim_final.csv"

print(f"Reading input file: {input_file}")

# Read original data to extract unique values
original_data = pd.read_csv(input_file)
print(f"\nOriginal data: {len(original_data)} rows, {len(original_data.columns)} columns")
print(f"Columns: {list(original_data.columns)}")

# Step 1: Create profile
profile = interpret_file(str(input_file), "csv")

# Step 2: Inject original values as allowed_values for each column
print(f"\nInjecting original values into profile:")
for col in profile['columns']:
    col_name = col['name']
    
    # Get unique values from original data
    unique_values = original_data[col_name].unique().tolist()
    
    # Update generation hint to use closed_enum
    col['generation_hint']['strategy'] = 'closed_enum'
    col['generation_hint']['allowed_values'] = unique_values
    
    print(f"  ✓ {col_name}: {len(unique_values)} unique values -> {unique_values}")

# Step 3: Generate 1000 rows
print(f"\nGenerating 1000 synthetic rows...")
synthetic_data = generate_synthetic_data(
    profile=profile,
    row_count=1000,
    seed=42,
    locale="en_US"
)

print(f"Generated {len(synthetic_data)} rows")

# Step 4: Save to CSV
output_file.parent.mkdir(exist_ok=True)
synthetic_data.to_csv(output_file, index=False)

print(f"\n✅ Synthetic data saved to: {output_file.name}")
print(f"\nFirst 20 rows:")
print(synthetic_data.head(20).to_string(index=False))

# Show distributions
print(f"\n📊 Value distributions in synthetic data:")
for col in synthetic_data.columns:
    print(f"\n{col}:")
    counts = synthetic_data[col].value_counts()
    for val, count in counts.items():
        pct = (count/len(synthetic_data)*100)
        print(f"  {val:20s}: {count:4d} ({pct:5.1f}%)")
