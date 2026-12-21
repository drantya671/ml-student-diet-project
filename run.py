"""Run from any working directory with Python 3.12 and requirements.txt installed."""
import argparse
from pathlib import Path
import subprocess
import sys
import os

def main():
    """Rebuild the analysis, both reports, run the checks, and prepare the Pages directory."""
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    os.environ['MKL_NUM_THREADS'] = '1'
    from analyze import main as analyze
    from extensions import build

    parser = argparse.ArgumentParser(description='Rebuild the student diet project')
    parser.add_argument('--data', required=True, type=Path, help='Directory with original CSV and XLSX')
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    out = base / 'results'
    frame = analyze(args.data, out)
    build(frame, out)
    for script in ('make_report.py', 'make_explorer.py', 'verify.py', 'make_docs.py'):
        subprocess.run([sys.executable, str(base / script)], check=True)
    print('Rebuilt tables, reports, and Pages files in', base)


if __name__ == '__main__':
    main()
