"""Local supervisor. Children run in their own process groups on POSIX."""
import os
import signal
import subprocess
import sys
import time

processes = []
try:
    for command in [[sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--reload-dir", "apps/api", "--no-access-log"],
                    [sys.executable, "-m", "app.workers.runner"], ["npm", "--prefix", "apps/web", "run", "dev"]]:
        processes.append(subprocess.Popen(command, start_new_session=True))
    while all(p.poll() is None for p in processes):
        time.sleep(1)
    sys.exit(1)
except KeyboardInterrupt:
    pass
finally:
    for process in processes:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
