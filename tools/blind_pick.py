"""Run one scenario at random and hide its name until you have written your diagnosis.
Usage: python tools/blind_pick.py blind/scenarios.txt
"""
import random, subprocess, sys, time
from pathlib import Path

lines = [l for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if "|" in l]
name, command = [part.strip() for part in random.choice(lines).split("|", 1)]
Path("blind").mkdir(exist_ok=True)
Path("blind/answer.txt").write_text(f"{time.strftime('%H:%M')} {name}\n", encoding="utf-8")
Path("results/blind.jtl").unlink(missing_ok=True)
print("Running a hidden scenario. Results go to results/blind.jtl. Do not open blind/answer.txt yet.")
subprocess.run(command, shell=True, check=False)
