import sys
import os
import argparse

# Ensure repository root is on sys.path
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root not in sys.path:
    sys.path.insert(0, root)

from src.scheduler import run_loop
from src.ui import system


def main():
    p = argparse.ArgumentParser(description='Run EcoGrid preventative scheduler loop')
    p.add_argument('--interval', type=int, default=60, help='Loop interval seconds')
    p.add_argument('--horizon', type=int, default=3600, help='Forecast horizon seconds')
    p.add_argument('--steps', type=int, default=6, help='Forecast steps')
    p.add_argument('--margin', type=float, default=0.95, help='Capacity margin threshold')
    p.add_argument('--no-handle', dest='handle', action='store_false', help="Don't run handle_events after scheduling")
    p.add_argument('--log', default='scheduler.log', help='Log path')
    args = p.parse_args()
    print('Starting scheduler loop (Ctrl+C to stop)')
    run_loop(system, interval_seconds=args.interval, horizon_seconds=args.horizon, steps=args.steps, margin=args.margin, handle_events=args.handle, log_path=args.log)


if __name__ == '__main__':
    main()
