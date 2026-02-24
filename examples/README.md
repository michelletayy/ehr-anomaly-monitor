# 🏥 AI-Driven Healthcare Cybersecurity Anomaly Detection

## Overview
This project simulates how hospitals can use AI to detect insider threats, credential misuse, and abnormal behavior inside Electronic Health Record (EHR) systems.

Modern healthcare breaches are rarely caused by hackers breaking in —
they are caused by valid users behaving abnormally.

This system models how AI agents can monitor behavioral signals and flag risks before data exfiltration occurs.

---

## 🚨 Problem

Healthcare organizations generate massive audit logs, but security teams cannot manually review:

- Thousands of daily record accesses
- After-hours logins
- Export behavior
- Cross-department access
- Device anomalies

Traditional rule-based systems miss subtle insider threats.

---

## 🧠 Solution

This project builds an **AI-assisted anomaly detection pipeline** that:

1. Generates synthetic hospital access logs  
2. Detects suspicious activity using statistical rules  
3. Applies unsupervised machine learning (Isolation Forest)
4. Scores risk severity
5. Produces investigator-ready alerts
6. Visualizes cases in an interactive dashboard

---

## 🔍 Detection Signals

| Signal | Description |
|--------|-------------|
Volume Spike | Sudden abnormal activity compared to baseline
After Hours Access | High rate of late-night usage
Export Activity | Potential data exfiltration
Unit Mismatch | Access outside assigned department
New Device | Login from unusual workstation
ML Behavioral Anomaly | AI detects multivariate deviation

---

## ⚙️ Architecture
generate_logs.py → synthetic EHR activity
detect_anomalies.py → detection engine + ML model
generate_report.py → investigation summary
run_pipeline.py → orchestration
dashboard.py → analyst interface (Streamlit)


---

## 🤖 AI Component

Uses **IsolationForest** to identify behavioral outliers based on:

- Total activity volume
- After-hours usage ratio
- Export behavior

This mimics real-world UEBA (User & Entity Behavior Analytics).

---

## 📊 Dashboard Features

- Risk scoring
- Alert filtering
- Case investigation view
- User behavior summaries
- Signal visualization

---

## 🚀 Run Locally

Install dependencies:
pip install -r requirements.txt

Run pipeline:
python run_pipeline.py

Launch dashboard:
streamlit run dashboard.py



---

## 🎯 Educational Purpose

This project demonstrates how AI agents can assist cybersecurity teams in protecting healthcare data systems.

It is a simulation — no real patient data is used.

---

## 📁 Example Output

See `/examples` for sample alerts and reports.

---

## Author
Michelle Tay  
AI + Cybersecurity + Healthcare Systems