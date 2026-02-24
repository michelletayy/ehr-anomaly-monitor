import pandas as pd
from datetime import datetime

alerts = pd.read_csv("alerts.csv")

report_lines = []

report_lines.append("=== AI SECURITY REVIEW REPORT ===\n")
report_lines.append(f"Generated: {datetime.now()}\n")
report_lines.append("System: Simulated EHR Monitoring Environment\n")
report_lines.append("--------------------------------------------------\n")

if len(alerts) == 0:
    report_lines.append("No suspicious behavior detected.\n")
else:
    for _, row in alerts.iterrows():

        summary = f"""
User Under Review: {row['user_id']}
Risk Level: {row['risk']}
Detection Signal: {row['signal']}

Observed Behavior:
{row['details']}

Why This Matters:
{row['reason']}

Recommended Action:
Initiate compliance review and validate access justification.

--------------------------------------------------
"""
        report_lines.append(summary)

# IMPORTANT — write AFTER building report_lines
with open("security_report.txt", "w") as f:
    f.writelines(report_lines)

print("Generated security_report.txt")