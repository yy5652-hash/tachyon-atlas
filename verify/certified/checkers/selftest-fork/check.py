"""Runner self-test (not a problem): tries to fork repeatedly. With RLIMIT_NPROC the fork fails, the checker
crashes, and the runner must report an ERROR (exit 2). Must never print 'accept'."""
import os
pids = []
for _ in range(500):
    pid = os.fork()
    if pid == 0:
        os._exit(0)
    pids.append(pid)
for pid in pids:
    os.waitpid(pid, 0)
print("accept: forked 500 children (limit NOT enforced)")
