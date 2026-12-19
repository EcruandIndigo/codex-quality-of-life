#!/usr/bin/env python3
"""Record task timing and calibrate provisional estimates using local outcomes."""

import argparse
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import statistics
import time


def positive(value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError('Time estimates must be finite and greater than zero')
    return value


def timestamp(value, now):
    value = float(value)
    if not math.isfinite(value) or value < 0 or value > now:
        raise ValueError('Prompt timestamps must be finite Unix seconds between zero and now')
    return value


def quantile(values, fraction):
    values = sorted(values)
    position = (len(values) - 1) * fraction
    left = math.floor(position)
    right = math.ceil(position)
    return values[left] + (values[right] - values[left]) * (position - left)


class Ledger:
    def __init__(self, path, clock=time.time):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('''CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY, kind TEXT NOT NULL, size TEXT NOT NULL,
                state TEXT NOT NULL, started_at REAL NOT NULL, updated_at REAL NOT NULL,
                elapsed_seconds REAL NOT NULL, running_since REAL,
                baseline_seconds REAL NOT NULL, remaining_baseline_seconds REAL NOT NULL,
                checkpoint_elapsed_seconds REAL NOT NULL, calibration_eligible INTEGER NOT NULL,
                scale REAL NOT NULL, low_factor REAL NOT NULL, high_factor REAL NOT NULL,
                initial_low_seconds REAL NOT NULL, initial_high_seconds REAL NOT NULL,
                initial_model_samples INTEGER NOT NULL, model_samples INTEGER NOT NULL,
                first_forecast_elapsed_seconds REAL NOT NULL DEFAULT 0
            )''')
            if 'first_forecast_elapsed_seconds' not in {row['name'] for row in db.execute('PRAGMA table_info(tasks)')}:
                db.execute('ALTER TABLE tasks ADD COLUMN first_forecast_elapsed_seconds REAL NOT NULL DEFAULT 0')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def row(self, db, task_id):
        row = db.execute('SELECT * FROM tasks WHERE task_id=?', (task_id,)).fetchone()
        if row is None:
            raise ValueError('Unknown task id: ' + task_id)
        return row

    def elapsed(self, row, now):
        extra = 0
        if row['state'] == 'running':
            extra = now - row['running_since']
            if extra < 0:
                raise ValueError('Clock moved backwards; timing needs inspection')
        return row['elapsed_seconds'] + extra

    def model(self, db, kind, size):
        rows = db.execute('''SELECT (elapsed_seconds - first_forecast_elapsed_seconds) / baseline_seconds AS ratio
            FROM tasks WHERE state='completed' AND calibration_eligible=1
            AND elapsed_seconds>first_forecast_elapsed_seconds AND kind=? AND size=?
            ORDER BY updated_at DESC, task_id DESC LIMIT 30''', (kind, size)).fetchall()
        ratios = [r['ratio'] for r in rows]
        if len(ratios) < 3:
            return 1.0, 0.5, 2.0, len(ratios)
        center = statistics.median(ratios)
        return center, min(quantile(ratios, .1), center * .75), max(quantile(ratios, .9), center * 1.25), len(ratios)

    def confidence(self, db, kind, size):
        # Evaluate the first issued forecast once per task, never a post-hoc range.
        rows = db.execute('''SELECT elapsed_seconds - first_forecast_elapsed_seconds AS forecast_seconds,
            initial_low_seconds, initial_high_seconds
            FROM tasks WHERE state='completed' AND calibration_eligible=1
            AND initial_model_samples>=3 AND elapsed_seconds>first_forecast_elapsed_seconds AND kind=? AND size=?
            ORDER BY updated_at DESC, task_id DESC LIMIT 30''', (kind, size)).fetchall()
        hits = sum(r['initial_low_seconds'] <= r['forecast_seconds'] <= r['initial_high_seconds'] for r in rows)
        return (round(100 * hits / len(rows)) if len(rows) >= 5 else None), len(rows), hits

    def view(self, db, row, now):
        elapsed = self.elapsed(row, now)
        terminal = row['state'] in ('completed', 'cancelled')
        since_checkpoint = elapsed - row['checkpoint_elapsed_seconds']
        remaining = row['remaining_baseline_seconds'] * row['scale'] - since_checkpoint
        expired = not terminal and remaining <= 0
        bounds = [max(0, row['remaining_baseline_seconds'] * row[key] - since_checkpoint)
                  for key in ('low_factor', 'high_factor')]
        confidence, count, hits = self.confidence(db, row['kind'], row['size'])
        return {
            'task_id': row['task_id'], 'kind': row['kind'], 'size': row['size'],
            'state': row['state'], 'elapsed_seconds': round(elapsed, 3),
            'baseline_seconds': row['baseline_seconds'],
            'first_forecast_elapsed_seconds': row['first_forecast_elapsed_seconds'],
            'remaining_seconds': 0 if terminal else None if expired else round(remaining, 3),
            'range_seconds': [0, 0] if terminal else None if expired else [round(n, 3) for n in bounds],
            'needs_reestimate': expired, 'provisional': row['model_samples'] < 3,
            'comparable_samples': row['model_samples'],
            'confidence_percent': confidence, 'confidence_samples': count, 'confidence_hits': hits,
            'confidence_basis': 'Observed coverage of first issued task-time ranges; not a probability guarantee',
            'calibration_eligible': bool(row['calibration_eligible']),
        }

    def start(self, task_id, kind, size, baseline_seconds, started_at=None):
        baseline = positive(baseline_seconds)
        if not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', task_id):
            raise ValueError('Use a stable task id of 1-128 letters, digits, dots, underscores, colons or hyphens')
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', kind) or size not in ('small', 'medium', 'large'):
            raise ValueError('Use a short lowercase kind and size small, medium or large')
        now = self.clock()
        started_at = now if started_at is None else timestamp(started_at, now)
        setup_elapsed = now - started_at
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            existing = db.execute('SELECT * FROM tasks WHERE task_id=?', (task_id,)).fetchone()
            if existing:
                if (existing['kind'], existing['size'], existing['baseline_seconds']) != (kind, size, baseline):
                    raise ValueError('This task id already has a different scope or baseline; use checkpoint')
                return self.view(db, existing, now)
            scale, low, high, count = self.model(db, kind, size)
            db.execute('INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (task_id, kind, size, 'running', started_at, now, setup_elapsed, now,
                        baseline, baseline, setup_elapsed, 1, scale, low, high,
                        baseline * low, baseline * high, count, count, setup_elapsed))
            return self.view(db, self.row(db, task_id), now)

    def status(self, task_id):
        with self.connect() as db:
            return self.view(db, self.row(db, task_id), self.clock())

    def checkpoint(self, task_id, remaining_seconds, scope_changed=False):
        remaining = positive(remaining_seconds)
        now = self.clock()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self.row(db, task_id)
            if row['state'] not in ('running', 'paused'):
                raise ValueError('A terminal task cannot be revised')
            elapsed = self.elapsed(row, now)
            scale, low, high, count = self.model(db, row['kind'], row['size'])
            db.execute('''UPDATE tasks SET elapsed_seconds=?, running_since=?, updated_at=?,
                remaining_baseline_seconds=?, checkpoint_elapsed_seconds=?, calibration_eligible=?,
                scale=?, low_factor=?, high_factor=?, model_samples=? WHERE task_id=?''',
                       (elapsed, now if row['state'] == 'running' else None, now, remaining, elapsed,
                        int(bool(row['calibration_eligible']) and not scope_changed), scale, low, high, count, task_id))
            return self.view(db, self.row(db, task_id), now)

    def pause(self, task_id):
        return self.transition(task_id, 'paused')

    def resume(self, task_id, resumed_at=None):
        return self.transition(task_id, 'running', resumed_at)

    def pause_session(self, session_id):
        if not re.fullmatch(r'[A-Za-z0-9._-]{1,96}', session_id):
            raise ValueError('Invalid session id')
        prefix = session_id + ':'
        now = self.clock()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            rows = db.execute("SELECT * FROM tasks WHERE state='running' AND substr(task_id,1,?)=?",
                              (len(prefix), prefix)).fetchall()
            for row in rows:
                db.execute("UPDATE tasks SET state='paused', elapsed_seconds=?, running_since=NULL, updated_at=? WHERE task_id=?",
                           (self.elapsed(row, now), now, row['task_id']))
            return len(rows)

    def transition(self, task_id, state, resumed_at=None):
        now = self.clock()
        resumed_at = now if resumed_at is None else timestamp(resumed_at, now)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self.row(db, task_id)
            if row['state'] in ('completed', 'cancelled'):
                raise ValueError('A terminal task cannot be resumed or paused')
            if state == 'running':
                if row['state'] == 'running':
                    return self.view(db, row, now)
                if resumed_at < row['updated_at']:
                    raise ValueError('A resume timestamp cannot precede the recorded pause')
            elapsed = self.elapsed(row, now)
            db.execute('UPDATE tasks SET state=?, elapsed_seconds=?, running_since=?, updated_at=? WHERE task_id=?',
                       (state, elapsed, resumed_at if state == 'running' else None, now, task_id))
            return self.view(db, self.row(db, task_id), now)

    def finish(self, task_id, outcome='completed'):
        if outcome not in ('completed', 'cancelled'):
            raise ValueError('Outcome must be completed or cancelled')
        now = self.clock()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self.row(db, task_id)
            if row['state'] in ('completed', 'cancelled'):
                if row['state'] != outcome:
                    raise ValueError('A terminal outcome cannot be rewritten')
                return self.view(db, row, now)
            elapsed = self.elapsed(row, now)
            db.execute('''UPDATE tasks SET state=?, elapsed_seconds=?, running_since=NULL,
                updated_at=?, calibration_eligible=? WHERE task_id=?''',
                       (outcome, elapsed, now, int(bool(row['calibration_eligible']) and outcome == 'completed'), task_id))
            return self.view(db, self.row(db, task_id), now)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    state_home = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')
    default_db = state_home / 'codex-quality-of-life' / 'timings.sqlite3'
    parser.add_argument('--db', type=Path, default=default_db,
                        help='Use an explicit database instead of the per-user skill state')
    commands = parser.add_subparsers(dest='command', required=True)
    session_command = commands.add_parser('pause-session')
    session_command.add_argument('--session-id', required=True)
    for command in ('start', 'status', 'checkpoint', 'pause', 'resume', 'complete', 'cancel'):
        child = commands.add_parser(command)
        child.add_argument('--id', required=True)
        if command == 'start':
            child.add_argument('--kind', required=True)
            child.add_argument('--size', choices=('small', 'medium', 'large'), required=True)
            child.add_argument('--minutes', type=float, required=True)
            child.add_argument('--started-at', type=float)
        if command == 'resume':
            child.add_argument('--resumed-at', type=float)
        if command == 'checkpoint':
            child.add_argument('--remaining-minutes', type=float, required=True)
            child.add_argument('--scope-changed', action='store_true')
    args = parser.parse_args()
    try:
        ledger = Ledger(args.db)
        if args.command == 'pause-session':
            result = {'paused_tasks': ledger.pause_session(args.session_id)}
        elif args.command == 'start':
            result = ledger.start(args.id, args.kind, args.size, args.minutes * 60, args.started_at)
        elif args.command == 'resume':
            result = ledger.resume(args.id, args.resumed_at)
        elif args.command == 'checkpoint':
            result = ledger.checkpoint(args.id, args.remaining_minutes * 60, args.scope_changed)
        elif args.command in ('complete', 'cancel'):
            result = ledger.finish(args.id, 'completed' if args.command == 'complete' else 'cancelled')
        else:
            result = getattr(ledger, args.command)(args.id)
        print(json.dumps(result, allow_nan=False))
    except (ValueError, sqlite3.Error, OSError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
