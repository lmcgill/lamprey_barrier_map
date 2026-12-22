"""Run every step in order. Use --from N to restart at step N, e.g. python pipeline/run_all.py --from 6"""
import glob, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
first = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
for f in sorted(glob.glob(os.path.join(here, "0*_*.py"))):
    if int(os.path.basename(f)[:2]) < first:
        continue
    t = time.time()
    print("==", os.path.basename(f), flush=True)
    subprocess.run([sys.executable, f], check=True)
    print(f"   {time.time() - t:.0f} s", flush=True)
