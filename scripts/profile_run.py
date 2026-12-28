"""Time the actual Python worker and sample RSS, excluding environment setup."""

import subprocess
import sys
import time

import psutil

start = time.perf_counter()
worker = subprocess.Popen([sys.executable, "-c", "from solarscan.rebuild import main; main()", *sys.argv[1:]])
process = psutil.Process(worker.pid)
peak = 0
while worker.poll() is None:
    try:
        # On Windows the virtualenv launcher runs Python in a child process.
        for active in [process, *process.children(recursive=True)]:
            memory = active.memory_info()
            peak = max(peak, getattr(memory, "peak_wset", memory.rss))
    except psutil.NoSuchProcess:
        break
    time.sleep(0.05)
print(f"Wall {time.perf_counter() - start:.2f} s, peak {peak / 2**20:.2f} MiB")
sys.exit(worker.wait())
