import schedule
import time
import subprocess
import sys

def run_scraper():
    print("Running scraper...")
    subprocess.run([sys.executable, "scraper.py"])
    print("Done!")

schedule.every(6).hours.do(run_scraper)

print("Scheduler started - scraper runs every 6 hours")
run_scraper()

while True:
    schedule.run_pending()
    time.sleep(60)
