import subprocess
import time

def run_step(name, command):
    print(f"\n=== Running {name} ===")
    result = subprocess.run(command, shell=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed with exit code {result.returncode}")
    print(f"=== {name} completed ===")
    time.sleep(0.5)

def main():
    print("Starting AI Healthcare Security Monitoring Pipeline...")

    run_step("Data Generation Agent", "python generate_logs.py")
    run_step("Anomaly Detection Agent", "python detect_anomalies.py")
    run_step("Report Generation Agent", "python generate_report.py")

    print("\nPipeline Complete.")
    print("Outputs:")
    print("- hospital_logs.csv")
    print("- alerts.csv")
    print("- security_report.txt")

if __name__ == "__main__":
    main()