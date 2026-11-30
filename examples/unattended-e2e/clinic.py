"""Deliberately defective HTTP fixture for hosted repair drills. Never deploy."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import sqlite3


class Clinic(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))))
            patient = data.get('patient', '').strip()
            slot = data['slot']
            if not isinstance(slot, str) or not slot or (self.server.fixed_demo and not patient):
                raise ValueError('invalid appointment')
            self.server.db.execute('INSERT INTO appointments VALUES (?, ?)', (slot, patient))
            self.server.db.commit()
            status, payload = 201, {'patient': patient, 'slot': slot}
        except (ValueError, KeyError, TypeError, AttributeError):
            status, payload = 400, {'error': 'invalid appointment'}
        except sqlite3.IntegrityError:
            self.server.db.rollback()
            status, payload = 409, {'error': 'slot already booked'}
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        return


def serve(database, address=('127.0.0.1', 0), *, fixed_demo=False):
    server = HTTPServer(address, Clinic)
    server.fixed_demo = fixed_demo
    server.db = sqlite3.connect(database)
    server.db.execute('PRAGMA journal_mode=WAL')
    server.db.execute('PRAGMA busy_timeout=5000')
    slot_type = 'TEXT NOT NULL PRIMARY KEY' if fixed_demo else 'TEXT'
    server.db.execute(f'CREATE TABLE appointments (slot {slot_type}, patient TEXT NOT NULL)')
    print(server.server_address[1], flush=True)
    try:
        server.serve_forever()
    finally:
        server.db.close()
        server.server_close()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('database')
    parser.add_argument('--fixed-demo', action='store_true', help='Run the corrected shadow-demo candidate')
    args = parser.parse_args()
    serve(args.database, fixed_demo=args.fixed_demo)
