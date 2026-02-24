import pandas as pd
import numpy as np
from faker import Faker
import random

fake = Faker()

NUM_RECORDS = 10000

roles = {
    "nurse": ["ICU", "ER", "Ward"],
    "doctor": ["ICU", "ER", "Cardiology"],
    "billing": ["Admin"],
    "lab": ["Lab"]
}

actions = ["view", "edit"]
devices = [f"WS_{i}" for i in range(1, 50)]

data = []

for _ in range(NUM_RECORDS):

    role = random.choice(list(roles.keys()))
    department = random.choice(roles[role])

    timestamp = fake.date_time_between(start_date="-30d", end_date="now")

    row = {
        "timestamp": timestamp,
        "user_id": f"{role}_{random.randint(1,40)}",
        "role": role,
        "department": department,
        "patient_id": f"P{random.randint(1000,9999)}",
        "action": random.choice(actions),
        "device_id": random.choice(devices),
        "location": department,
        "shift": "day" if 6 <= timestamp.hour <= 18 else "night",
        "is_anomaly": 0
    }

    data.append(row)

df = pd.DataFrame(data)

# Inject anomalies
for i in range(200):
    idx = random.randint(0, len(df)-1)
    df.loc[idx, "action"] = "export"
    df.loc[idx, "shift"] = "night"
    df.loc[idx, "is_anomaly"] = 1

df.to_csv("hospital_logs.csv", index=False)

print("Generated hospital_logs.csv")