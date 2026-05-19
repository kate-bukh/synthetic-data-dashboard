# Synthetic Data Generation Best Practices

## ✅ Correct Approach: Sample Complete Rows

When generating synthetic data by sampling from original data, **always sample complete rows** to maintain relationships between columns.

```python
import pandas as pd
import numpy as np

# Read original data
original_data = pd.read_csv("country_dim.csv")

# ✅ CORRECT: Sample complete rows
sampled_indices = np.random.choice(len(original_data), size=1000, replace=True)
synthetic_data = original_data.iloc[sampled_indices].reset_index(drop=True)
```

**Result:** Logical data where relationships are preserved
```
countrycode  countryname  region           risk_rating
FR           France       Western Europe   Low         ✓
DE           Germany      Western Europe   Low         ✓
CN           China        Asia             Medium      ✓
```

---

## ❌ Wrong Approach: Sample Columns Independently

**NEVER** sample each column independently - this destroys relationships!

```python
# ❌ WRONG: Sampling each column independently
synthetic_data = pd.DataFrame({
    col: np.random.choice(original_data[col].values, size=1000, replace=True)
    for col in original_data.columns
})
```

**Result:** Nonsensical combinations that make no sense
```
countrycode  countryname  region           risk_rating
FR           China        North America    Medium      ❌ NONSENSE!
DE           Nigeria      Asia             Low         ❌ ILLOGICAL!
UA           France       South America    High        ❌ WRONG!
```

---

## Why This Matters

1. **Data Integrity**: Related columns (country codes, names, regions) must stay together
2. **Real-world Consistency**: France should always be in Europe with code FR, not in Asia
3. **Usability**: Generated data must be realistic enough to use for testing
4. **Trust**: Nonsensical data undermines confidence in synthetic data generation

---

## When to Use Each Approach

### Sample Complete Rows When:
- Columns have logical relationships (IDs, names, locations, dates)
- Data represents entities with attributes (countries, customers, products)
- Referential integrity matters
- **Default choice for most use cases**

### Independent Sampling (Use Sparingly):
- Columns are truly independent with no relationships
- Deliberately breaking correlations for privacy (after careful consideration)
- Creating intentionally randomized test data for stress testing

---

## Examples in This Repository

✅ **generate_realistic.py** - Shows correct complete row sampling with expanded dataset
✅ **generate_simple.py** - Updated to use complete row sampling

❌ **synthetic_country_dim_sampled.csv** (first version) - Example of what NOT to do
