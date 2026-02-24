import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

alerts_df = None  # helps VS Code understand variable exists later

LOG_FILE = "hospital_logs.csv"

# ---- Load data ----
df = pd.read_csv(LOG_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
df = df.dropna(subset=["timestamp"]).copy()

# Create helper columns
df["date"] = df["timestamp"].dt.date
df["hour"] = df["timestamp"].dt.hour
df["after_hours"] = (df["hour"] < 6) | (df["hour"] > 20)

# ---- Baselines: daily volume per user ----
daily_counts = (
    df.groupby(["user_id", "date"])
      .size()
      .reset_index(name="events_per_day")
)

user_baseline = (
    daily_counts.groupby("user_id")["events_per_day"]
      .agg(["mean", "std"])
      .reset_index()
      .rename(columns={"mean": "mean_events", "std": "std_events"})
)

# Avoid divide-by-zero
user_baseline["std_events"] = user_baseline["std_events"].fillna(0).replace(0, 1)

daily_counts = daily_counts.merge(user_baseline, on="user_id", how="left")
daily_counts["z_score"] = (daily_counts["events_per_day"] - daily_counts["mean_events"]) / daily_counts["std_events"]

spike_days = daily_counts[daily_counts["z_score"] >= 3].copy()
spike_days["reason"] = "Unusual spike in daily EHR activity (z>=3)"

# ---- After-hours activity ----
after_hours_counts = (
    df[df["after_hours"]]
      .groupby("user_id")
      .size()
      .reset_index(name="after_hours_events")
)

total_counts = df.groupby("user_id").size().reset_index(name="total_events")

after_hours_counts = after_hours_counts.merge(total_counts, on="user_id", how="left")
after_hours_counts["after_hours_rate"] = after_hours_counts["after_hours_events"] / after_hours_counts["total_events"]

after_hours_flags = after_hours_counts[after_hours_counts["after_hours_rate"] >= 0.25].copy()
after_hours_flags["reason"] = "High rate of after-hours access (>=25%)"

# ---- Export behavior ----
export_flags = (
    df[df["action"] == "export"]
      .groupby("user_id")
      .size()
      .reset_index(name="export_events")
)

export_flags = export_flags.merge(total_counts, on="user_id", how="left")
export_flags["export_rate"] = export_flags["export_events"] / export_flags["total_events"]

export_flags = export_flags[export_flags["export_events"] >= 1].copy()
export_flags["reason"] = "Export activity detected (potential data exfiltration)"

# ---- Combine alerts ----
alerts = []

# Spike day alerts
for _, r in spike_days.iterrows():
    alerts.append({
        "user_id": r["user_id"],
        "risk": "HIGH",
        "signal": "volume_spike",
        "details": f"{int(r['events_per_day'])} events on {r['date']} (z={r['z_score']:.2f})",
        "reason": r["reason"]
    })

# After-hours alerts
for _, r in after_hours_flags.iterrows():
    alerts.append({
        "user_id": r["user_id"],
        "risk": "MED",
        "signal": "after_hours",
        "details": f"{int(r['after_hours_events'])}/{int(r['total_events'])} after-hours ({r['after_hours_rate']:.1%})",
        "reason": r["reason"]
    })

# Export alerts
for _, r in export_flags.iterrows():
    alerts.append({
        "user_id": r["user_id"],
        "risk": "HIGH",
        "signal": "export",
        "details": f"{int(r['export_events'])} export events ({r['export_rate']:.2%} of activity)",
        "reason": r["reason"]
    })

# ---- Unit mismatch detection (if columns exist) ----
# This assumes your synthetic logs have both "department" and "location".
if "department" in df.columns and "location" in df.columns:
    unit_mismatch_flags = df[df["department"].astype(str) != df["location"].astype(str)].copy()

    # Limit per-user to avoid hundreds of duplicates
    # (keep first 3 mismatches per user)
    unit_mismatch_flags = unit_mismatch_flags.groupby("user_id").head(3)

    for _, r in unit_mismatch_flags.iterrows():
        alerts.append({
            "user_id": r["user_id"],
            "risk": "MED",
            "signal": "unit_mismatch",
            "details": f"Accessed {r['location']} records while assigned to {r['department']}",
            "reason": "Cross-department access outside normal workflow"
        })

# ==========================================================
# ML BEHAVIORAL ANOMALY DETECTION (AI LAYER)
# ==========================================================

# Build per-user behavioral metrics
user_metrics = df.groupby("user_id").agg(
    total_events=("user_id", "count"),
    after_hours_events=("after_hours", "sum"),
    export_events=("action", lambda x: (x == "export").sum())
).reset_index()

# Derived behavioral ratios
user_metrics["after_hours_rate"] = user_metrics["after_hours_events"] / user_metrics["total_events"]
user_metrics["export_rate"] = user_metrics["export_events"] / user_metrics["total_events"]

# Replace NaNs
user_metrics = user_metrics.fillna(0)

# Features used by ML model
feature_cols = ["total_events", "after_hours_rate", "export_rate"]
X = user_metrics[feature_cols]

# Train IsolationForest (unsupervised anomaly detection)
model = IsolationForest(contamination=0.05, random_state=42)
user_metrics["ml_flag"] = model.fit_predict(X)

ml_flags = user_metrics[user_metrics["ml_flag"] == -1]

# Convert ML detections into alerts
for _, row in ml_flags.iterrows():
    alerts.append({
        "user_id": row["user_id"],
        "risk": "HIGH",
        "signal": "ml_behavioral_anomaly",
        "details": "IsolationForest detected abnormal behavior pattern",
        "reason": "AI detected multivariate behavioral anomaly"
    })

# ---- New device detection (device OR device_id) ----
device_col = None
if "device" in df.columns:
    device_col = "device"
elif "device_id" in df.columns:
    device_col = "device_id"

if device_col is not None:
    device_counts = df.groupby(["user_id", device_col]).size().reset_index(name="count")

    for user in device_counts["user_id"].unique():
        user_devices = device_counts[device_counts["user_id"] == user].copy()
        if len(user_devices) <= 1:
            continue

        # Rare device = used less than 20% of the user's most-used device count
        max_ct = user_devices["count"].max()
        threshold = max(1, int(max_ct * 0.2))
        rare_devices = user_devices[user_devices["count"] < threshold]

        for _, r in rare_devices.iterrows():
            alerts.append({
                "user_id": user,
                "risk": "MED",
                "signal": "new_device",
                "details": f"Used uncommon {device_col}={r[device_col]} (count={int(r['count'])})",
                "reason": "Login from unfamiliar workstation/device"
            })

# ---- Safety cleanup: ensure alerts are valid dicts & consistent schema ----
clean_alerts = []
for a in alerts:
    if not isinstance(a, dict):
        continue
    clean_alerts.append({
        "user_id": str(a.get("user_id", "")),
        "risk": str(a.get("risk", "")),
        "signal": str(a.get("signal", "")),
        "details": str(a.get("details", "")),
        "reason": str(a.get("reason", "")),
    })

risk_weights = {
    "volume_spike": 70,
    "after_hours": 40,
    "export": 80,
    "unit_mismatch": 50,
    "new_device": 45,
    "ml_behavioral_anomaly": 90
}

# Build alerts_df FIRST
alerts_df = pd.DataFrame(
    clean_alerts,
    columns=["user_id", "risk", "signal", "details", "reason"]
)

# Then compute risk_score safely (works even if alerts_df is empty)
alerts_df["risk_score"] = alerts_df["signal"].map(risk_weights).fillna(50).astype(int)

# Save
alerts_df.to_csv("alerts.csv", index=False)

print(f"Saved alerts.csv with {len(alerts_df)} alerts.")
if len(alerts_df) > 0:
    print("\nTop alerts preview:")
    print(alerts_df.head(10).to_string(index=False))