"""Debug script to trace closed_enum issue with specific file."""
import pandas as pd
from synthetic_data_app.interpreter import interpret_file
import json

# Load the user's file
file_path = r"c:\Users\Kateryna_Bukhtoiarov\Downloads\synthetic_data.csv"

print("=" * 80)
print("DEBUG: Loading file and creating profile...")
print("=" * 80)

# Read the file to see what we're working with
df = pd.read_csv(file_path, dtype=object)
print(f"\nFile shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")
print("\nFirst 5 rows:")
print(df.head())
print("\nColumn dtypes:")
print(df.dtypes)
print("\nUnique counts per column:")
for col in df.columns:
    print(f"  {col}: {df[col].nunique()} unique values")

print("\n" + "=" * 80)
print("DEBUG: Creating profile...")
print("=" * 80)

# Create profile
try:
    profile = interpret_file(file_path, file_type="csv")
    
    print("\n✅ Profile created successfully!")
    print("\nChecking each column's generation_hint:")
    
    for i, col in enumerate(profile.get("columns", [])):
        col_name = col.get("column_name", "Unknown")
        gen_hint = col.get("generation_hint", {})
        strategy = gen_hint.get("strategy", "None")
        has_allowed_values = "allowed_values" in gen_hint
        allowed_count = len(gen_hint.get("allowed_values", [])) if has_allowed_values else 0
        
        print(f"\nColumn {i}: {col_name}")
        print(f"  Strategy: {strategy}")
        print(f"  Has allowed_values: {has_allowed_values}")
        if has_allowed_values:
            print(f"  Allowed values count: {allowed_count}")
            if allowed_count <= 5:
                print(f"  Values: {gen_hint['allowed_values']}")
        else:
            print(f"  ❌ MISSING allowed_values!")
        
        # Show full generation_hint
        print(f"  Full generation_hint: {json.dumps(gen_hint, indent=4)}")
    
    print("\n" + "=" * 80)
    print("Saving full profile to debug_profile_output.json...")
    with open("debug_profile_output.json", "w") as f:
        json.dump(profile, f, indent=2)
    print("✅ Saved to debug_profile_output.json")
    
except Exception as e:
    print(f"\n❌ ERROR creating profile: {e}")
    import traceback
    traceback.print_exc()
