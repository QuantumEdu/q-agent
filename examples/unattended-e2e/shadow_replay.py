"""Compare two isolated HTTP/SQLite instances of the clinic example."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener


CASES = (
    ('first booking', 'Patient A', '10:00', 201),
    ('blank patient', '   ', '11:00', 400),
    ('duplicate slot', 'Patient B', '10:00', 409),
    ('empty slot', 'Patient B', '', 400),
    ('next booking', 'Patient C', '12:00', 201),
)
LOCAL_HTTP = build_opener(ProxyHandler({}))


@contextmanager
def clinic(database, *flags):
    command = [sys.executable, str(Path(__file__).with_name('clinic.py')), str(database), *flags]
    with ThreadPoolExecutor(max_workers=1) as reader, subprocess.Popen(
        command, stdout=subprocess.PIPE, text=True,
    ) as server:
        try:
            port = int(reader.submit(server.stdout.readline).result(timeout=5))
            yield f'http://127.0.0.1:{port}/appointments'
        finally:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def book(url, patient, slot):
    request = Request(url, data=json.dumps({'patient': patient, 'slot': slot}).encode(),
                      headers={'Content-Type': 'application/json'})
    try:
        response = LOCAL_HTTP.open(request, timeout=3)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def bookings(database):
    with closing(sqlite3.connect(f'{database.as_uri()}?mode=ro', uri=True)) as db:
        return db.execute('SELECT slot, patient FROM appointments ORDER BY slot, patient').fetchall()


def main():
    totals = {name: {'http_matches': 0, 'state_matches': 0, 'rejected_writes': 0}
              for name in ('base', 'candidate')}
    expected_bookings = []
    with tempfile.TemporaryDirectory(prefix='clinic-shadow.') as directory:
        databases = {name: Path(directory) / f'{name}.sqlite3' for name in totals}
        with clinic(databases['base']) as base, clinic(databases['candidate'], '--fixed-demo') as candidate:
            for label, patient, slot, expected_status in CASES:
                if expected_status == 201:
                    expected_bookings.append((slot, patient))
                    expected_body = {'patient': patient, 'slot': slot}
                else:
                    reason = 'slot already booked' if expected_status == 409 else 'invalid appointment'
                    expected_body = {'error': reason}
                for name, url in (('base', base), ('candidate', candidate)):
                    before = bookings(databases[name])
                    status, body = book(url, patient, slot)
                    after = bookings(databases[name])
                    totals[name]['http_matches'] += (status, body) == (expected_status, expected_body)
                    totals[name]['state_matches'] += after == sorted(expected_bookings)
                    totals[name]['rejected_writes'] += expected_status >= 400 and after != before
                    print(f'{label} | {name} | HTTP {status} | saved bookings {len(after)}')

    print(json.dumps(totals, sort_keys=True))
    return int(totals['candidate'] != {
        'http_matches': len(CASES), 'state_matches': len(CASES), 'rejected_writes': 0,
    })


if __name__ == '__main__':
    sys.exit(main())
