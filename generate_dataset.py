"""Generate a realistic crop recommendation dataset."""
import pandas as pd
import numpy as np

np.random.seed(42)

crops = {
    "Rice":    {"N": (60,100), "P": (35,60), "K": (35,55), "temp": (20,28), "humidity": (78,95), "ph": (5.0,7.0), "rainfall": (180,260)},
    "Wheat":   {"N": (60,100), "P": (35,60), "K": (15,35), "temp": (12,26), "humidity": (50,75), "ph": (5.5,7.5), "rainfall": (50,120)},
    "Maize":   {"N": (60,100), "P": (35,60), "K": (15,35), "temp": (18,30), "humidity": (55,80), "ph": (5.5,7.0), "rainfall": (60,110)},
    "Cotton":  {"N": (100,160), "P": (40,80), "K": (15,30), "temp": (22,35), "humidity": (60,80), "ph": (6.0,8.0), "rainfall": (60,110)},
    "Sugarcane":{"N": (80,130), "P": (20,50), "K": (40,70), "temp": (22,34), "humidity": (70,92), "ph": (5.0,8.0), "rainfall": (150,250)},
    "Millet":  {"N": (15,40),  "P": (15,40), "K": (15,35), "temp": (25,35), "humidity": (40,65), "ph": (5.5,7.5), "rainfall": (35,70)},
    "Groundnut":{"N": (10,30), "P": (30,60), "K": (25,50), "temp": (24,32), "humidity": (60,80), "ph": (5.5,7.0), "rainfall": (50,100)},
    "Tomato":  {"N": (60,100), "P": (50,80), "K": (40,70), "temp": (18,30), "humidity": (60,85), "ph": (6.0,7.5), "rainfall": (40,80)},
    "Banana":  {"N": (80,130), "P": (60,100), "K": (40,70), "temp": (24,32), "humidity": (75,95), "ph": (5.5,7.0), "rainfall": (100,180)},
    "Coconut": {"N": (15,35),  "P": (8,20),  "K": (25,45), "temp": (25,34), "humidity": (85,98), "ph": (5.0,7.0), "rainfall": (130,220)},
    "Turmeric":{"N": (30,60),  "P": (20,50), "K": (80,130),"temp": (20,30), "humidity": (65,85), "ph": (5.0,7.5), "rainfall": (150,250)},
    "Chilli":  {"N": (80,130), "P": (40,70), "K": (30,55), "temp": (20,30), "humidity": (60,80), "ph": (6.0,7.5), "rainfall": (50,100)},
}

rows = []
for crop, ranges in crops.items():
    n_samples = 80
    for _ in range(n_samples):
        row = {
            "N": round(np.random.uniform(*ranges["N"]), 1),
            "P": round(np.random.uniform(*ranges["P"]), 1),
            "K": round(np.random.uniform(*ranges["K"]), 1),
            "temperature": round(np.random.uniform(*ranges["temp"]), 1),
            "humidity": round(np.random.uniform(*ranges["humidity"]), 1),
            "ph": round(np.random.uniform(*ranges["ph"]), 2),
            "rainfall": round(np.random.uniform(*ranges["rainfall"]), 1),
            "label": crop
        }
        rows.append(row)

df = pd.DataFrame(rows)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)
df.to_csv("dataset.csv", index=False)
print(f"Generated {len(df)} rows, {df['label'].nunique()} crops")
print(df.head())
