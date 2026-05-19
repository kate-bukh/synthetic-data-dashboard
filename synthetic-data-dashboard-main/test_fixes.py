"""Test the fixed generator with country data."""
from pathlib import Path
import pandas as pd
from synthetic_data_app.interpreter import interpret_file
from synthetic_data_app.generator import generate_synthetic_data

# Input file
input_file = Path(r"c:\Users\Kateryna_Bukhtoiarov\OneDrive - EPAM\Repository\Mapping documents\bronze\country_dim.csv")

print("=" * 80)
print("Testing Fixed Synthetic Data Generator")
print("=" * 80)

# Read source data
source_data = pd.read_csv(input_file)
print(f"\n📄 Source data:")
print(source_data.to_string(index=False))

# Step 1: Interpret the file
print(f"\n1️⃣  Interpreting {input_file.name}...")
profile = interpret_file(str(input_file), "csv")

print(f"\n✓ Profile created:")
print(f"  - Rows: {profile['source']['row_count']}")
print(f"  - Columns: {profile['source']['column_count']}")

# Check what generation strategy is being used
print(f"\n2️⃣  Generation strategies:")
for col in profile['columns']:
    hint = col['generation_hint']
    strategy = hint.get('strategy')
    allowed = hint.get('allowed_values', [])
    print(f"  - {col['name']:20s}: {strategy:20s} ({len(allowed)} values)")

# Step 2: Generate synthetic data WITH source data
print(f"\n3️⃣  Generating 30 synthetic rows WITH source data (perfect relationships)...")
try:
    synthetic_data = generate_synthetic_data(
        profile=profile,
        row_count=30,
        seed=42,
        locale="en_US",
        source_data=source_data
    )
    
    print(f"\n✅ SUCCESS! Generated {len(synthetic_data)} rows\n")
    print("First 30 rows:")
    print(synthetic_data.to_string(index=False))
    
    # Verify data quality
    print(f"\n4️⃣  Data Quality Checks:")
    print("=" * 80)
    
    # Build a mapping from source data
    source_mappings = {}
    for _, row in source_data.iterrows():
        code = row['countrycode']
        source_mappings[code] = {
            'name': row['countryname'],
            'region': row['region'],
            'risk': row['risk_rating']
        }
    
    # Check: Every combination must exist in source data
    print("Checking that all combinations exist in original data...")
    has_invalid = False
    for idx, row in synthetic_data.iterrows():
        code = row['countrycode']
        name = row['countryname']
        region = row['region']
        risk = row['risk_rating']
        
        if code in source_mappings:
            expected = source_mappings[code]
            if name != expected['name']:
                print(f"❌ Row {idx}: {code} should have name '{expected['name']}', got '{name}'")
                has_invalid = True
            if region != expected['region']:
                print(f"❌ Row {idx}: {code} ({name}) should be in '{expected['region']}', got '{region}'")
                has_invalid = True
            if risk != expected['risk']:
                print(f"❌ Row {idx}: {code} ({name}) should have risk '{expected['risk']}', got '{risk}'")
                has_invalid = True
    
    if not has_invalid:
        print("✅ All rows have valid combinations from the source data!")
    
    # Check: Region→Country relationship (many-to-one)
    print(f"\n📊 Relationship checks:")
    print("-" * 80)
    
    region_countries = {}
    for _, row in synthetic_data.iterrows():
        region = row['region']
        country = row['countryname']
        if region not in region_countries:
            region_countries[region] = set()
        region_countries[region].add(country)
    
    print("Regions and their countries in generated data:")
    for region in sorted(region_countries.keys()):
        countries = sorted(region_countries[region])
        print(f"  {region:20s}: {', '.join(countries)}")
    
    # Value distributions
    print(f"\n📈 Value distributions:")
    print("-" * 80)
    for col in synthetic_data.columns:
        unique = synthetic_data[col].nunique()
        total = len(synthetic_data)
        print(f"  {col:20s}: {unique:2d} unique values out of {total} rows")
    
    # Verify one region can have multiple countries
    regions_with_multiple = [r for r, countries in region_countries.items() if len(countries) > 1]
    if regions_with_multiple:
        print(f"\n✅ CORRECT: {len(regions_with_multiple)} region(s) contain multiple countries:")
        for r in regions_with_multiple:
            print(f"     - {r}: {len(region_countries[r])} different countries")
    
    print("\n" + "=" * 80)
    print("✅ TEST COMPLETE - Data maintains proper relationships!" if not has_invalid else "❌ TEST FAILED")
    print("=" * 80)
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
