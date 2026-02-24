import pandas as pd
import streamlit as st
import subprocess

st.set_page_config(page_title="Hospital EHR Anomaly Monitor", layout="wide")

st.title("🏥 Hospital EHR Anomaly Monitor")
st.caption("Simulated healthcare cybersecurity monitoring dashboard")

# -----------------------------
# Controls
# -----------------------------
st.markdown("### Controls")
colA, colB = st.columns([1, 2])

with colA:
    if st.button("▶ Run Pipeline (Regenerate + Detect + Report)"):
        with st.spinner("Running pipeline..."):
            result = subprocess.run(
                "python run_pipeline.py",
                shell=True,
                capture_output=True,
                text=True
            )
        if result.returncode == 0:
            st.success("Pipeline finished! Files updated.")
            st.rerun()
        else:
            st.error("Pipeline failed. Output below:")
            st.code((result.stdout or "") + "\n" + (result.stderr or ""))

with colB:
    st.write("Click to regenerate logs, re-run detection, and rebuild the report.")

# -----------------------------
# Load data
# -----------------------------
@st.cache_data
def load_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

logs = load_csv("hospital_logs.csv")
alerts = load_csv("alerts.csv")

# -----------------------------
# Risk score mapping
# -----------------------------
risk_weights = {
    "volume_spike": 70,
    "after_hours": 40,
    "export": 80,
    "unit_mismatch": 50,
    "new_device": 45,
    "ml_behavioral_anomaly": 90,
}

# Ensure required columns exist and are strings (prevents filter crashes)
if len(alerts) > 0:
    for col in ["user_id", "risk", "signal", "details", "reason"]:
        if col in alerts.columns:
            alerts[col] = alerts[col].astype(str)

# If detect_anomalies.py didn't write risk_score yet, compute it here
if len(alerts) > 0:
    if "risk_score" not in alerts.columns:
        alerts["risk_score"] = alerts["signal"].map(risk_weights).fillna(50).astype(int)
    else:
        alerts["risk_score"] = pd.to_numeric(alerts["risk_score"], errors="coerce").fillna(50).astype(int)

# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filters")

if len(alerts) == 0:
    st.warning("alerts.csv is empty. Run the pipeline to generate alerts.")
    st.stop()

risk_options = sorted(alerts["risk"].unique().tolist())
selected_risks = st.sidebar.multiselect("Risk Level", risk_options, default=risk_options)

signal_options = sorted(alerts["signal"].unique().tolist())
selected_signals = st.sidebar.multiselect("Signal Type", signal_options, default=signal_options)

search_user = st.sidebar.text_input("Search user_id (contains)")

# -----------------------------
# Filter alerts
# -----------------------------
filtered = alerts.copy()

filtered = filtered[filtered["risk"].isin(selected_risks)]
filtered = filtered[filtered["signal"].isin(selected_signals)]

if search_user.strip():
    filtered = filtered[filtered["user_id"].str.contains(search_user.strip(), case=False, na=False)]

# -----------------------------
# Top metrics
# -----------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Events", f"{len(logs):,}")
c2.metric("Total Alerts", f"{len(alerts):,}")
c3.metric("Filtered Alerts", f"{len(filtered):,}")
c4.metric("Avg Risk Score", f"{alerts['risk_score'].mean():.1f}" if "risk_score" in alerts.columns else "—")

st.divider()

# -----------------------------
# Quick charts
# -----------------------------
chart_left, chart_right = st.columns([1, 1])

with chart_left:
    st.subheader("📊 Alerts by Signal Type")
    if len(filtered) == 0:
        st.info("No alerts to chart with current filters.")
    else:
        signal_counts = filtered.groupby("signal").size().sort_values(ascending=False)
        st.bar_chart(signal_counts)

with chart_right:
    st.subheader("🔥 Top Risky Users")
    if len(filtered) == 0:
        st.info("No users to rank with current filters.")
    else:
        top_users = (
            filtered.groupby("user_id")["risk_score"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
            .rename(columns={"risk_score": "total_risk_score"})
        )
        st.dataframe(top_users, use_container_width=True, height=320)

st.divider()

# -----------------------------
# Alerts table + case viewer
# -----------------------------
left, right = st.columns([1.2, 1])

display_cols = ["user_id", "risk", "risk_score", "signal", "details", "reason"]
display_cols = [c for c in display_cols if c in filtered.columns]

with left:
    st.subheader("🚨 Alerts")
    if len(filtered) == 0:
        st.info("No alerts match your current filters.")
    else:
        st.dataframe(filtered[display_cols], use_container_width=True, height=420)

with right:
    st.subheader("🕵️ Case Viewer")

    if len(filtered) == 0:
        st.write("Select filters on the left to view a case.")
    else:
        user_list = filtered["user_id"].unique().tolist()
        chosen_user = st.selectbox("Choose a user to investigate", user_list)

        user_alerts = filtered[filtered["user_id"] == chosen_user].copy()

        st.write("### Alerts for this user")
        st.dataframe(user_alerts[display_cols], use_container_width=True)

        st.write("### Recent activity sample (from logs)")
        user_logs = logs[logs["user_id"].astype(str) == str(chosen_user)].copy()

        if "timestamp" in user_logs.columns:
            user_logs["timestamp"] = pd.to_datetime(user_logs["timestamp"], errors="coerce")
            user_logs = user_logs.sort_values("timestamp", ascending=False)

        st.dataframe(user_logs.head(25), use_container_width=True)

        st.write("### Summary (auto)")
        if "risk_score" in user_alerts.columns and len(user_alerts) > 0:
            top_row = user_alerts.sort_values("risk_score", ascending=False).iloc[0]
        else:
            top_row = user_alerts.iloc[0]

        top_reason = str(top_row.get("reason", ""))
        top_signal = str(top_row.get("signal", ""))
        top_risk = str(top_row.get("risk", ""))
        top_score = top_row.get("risk_score", None)

        if top_score is not None:
            st.success(
                f"User **{chosen_user}** is flagged as **{top_risk}** risk "
                f"(score **{int(top_score)}**) due to **{top_signal}**. "
                f"Primary rationale: {top_reason}"
            )
        else:
            st.success(
                f"User **{chosen_user}** is flagged as **{top_risk}** risk due to **{top_signal}**. "
                f"Primary rationale: {top_reason}"
            )

st.divider()
st.caption("Next: richer charts + timeline view + investigator-style case notes.")