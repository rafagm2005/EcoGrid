"""Scheduler utilities to run preventative forecast checks periodically.

Provides `run_once` which is easy to unit-test, and `run_loop` for long-running mode.
"""
from typing import Any, Dict
import time
import json
import os


def run_once(system, horizon_seconds: int = 3600, steps: int = 6, margin: float = 0.95, handle_events: bool = False, log_path: str = 'scheduler.log') -> int:
    """Run a single preventative check against the given `system`.

    Returns the number of events scheduled.
    If `handle_events` is True the system will also call `handle_events()` after scheduling.
    A log entry (JSON per line) is appended to `log_path` with details.
    """
    scheduled = 0
    try:
        scheduled = system.schedule_preventative_checks(horizon_seconds=horizon_seconds, steps=steps, margin=margin)
    except Exception:
        # do not fail the scheduler on single-node exceptions
        scheduled = 0

    entry: Dict[str, Any] = {"ts": int(time.time()), "scheduled": int(scheduled)}
    # attempt to capture queued event summaries for logging without mutating queue
    try:
        heap_events = [tup[2] for tup in list(system.events._heap)] if hasattr(system.events, '_heap') else []
        fifo_events = list(system.events._fifo) if hasattr(system.events, '_fifo') else []
        evs = []
        for e in heap_events + fifo_events:
            try:
                evs.append({"type": e.type, "node": getattr(e, 'node', None) or (e.payload.get('node') if isinstance(e.payload, dict) else None), "predicted": (e.payload.get('predicted') if isinstance(e.payload, dict) else None)})
            except Exception:
                evs.append({"type": getattr(e, 'type', None)})
        if evs:
            entry['events'] = evs
    except Exception:
        pass

    try:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    except Exception:
        # ignore logging failures
        pass

    if handle_events:
        try:
            system.handle_events()
        except Exception:
            pass

    return int(scheduled)


def run_loop(system, interval_seconds: int = 60, horizon_seconds: int = 3600, steps: int = 6, margin: float = 0.95, handle_events: bool = True, log_path: str = 'scheduler.log'):
    """Run the scheduler loop until interrupted.

    Sleeps `interval_seconds` between runs. Safe to call from a process.
    """
    try:
        while True:
            run_once(system, horizon_seconds=horizon_seconds, steps=steps, margin=margin, handle_events=handle_events, log_path=log_path)
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        return


__all__ = ['run_once', 'run_loop']
