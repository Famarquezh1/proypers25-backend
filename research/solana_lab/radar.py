"""Read-only Pump program recorder. Python 3.12, websockets 16."""
import argparse
import base64
import json
import sqlite3
import struct
import time
from websockets.sync.client import connect
from websockets.exceptions import WebSocketException

PROGRAM = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P'
CREATE = bytes([27,114,169,77,222,235,99,118])
TRADE = bytes([189,219,127,211,78,230,97,238])
REQUEST = dict(jsonrpc='2.0', id=1, method='logsSubscribe',
               params=[{'mentions':[PROGRAM]}, {'commitment':'confirmed'}])


def decode(data):
    if data.startswith(CREATE):
        offset = 8
        for _ in range(3):
            offset += 4 + struct.unpack_from('<I', data, offset)[0]
        mint, _, _, creator, ts = struct.unpack_from('<32s32s32s32sq', data, offset)
        return ('create', mint.hex(), creator.hex(), ts, 0, 0, 0, 0, 0, 0)
    if data.startswith(TRADE):
        mint, sol, tokens, buy, user, ts, vs, vt, rs, rt = struct.unpack_from(
            '<32sQQ?32sqQQQQ', data, 8)
        if sol and tokens and vs and vt:
            return ('buy' if buy else 'sell', mint.hex(), user.hex(), ts,
                    sol, tokens, vs, vt, rs, rt)


def events(msg):
    result = msg['params']['result']
    value = result['value']
    if value['err'] is not None:
        return
    stack = []
    for i, line in enumerate(value['logs']):
        parts = line.split()
        if line.startswith('Program data: ') and stack and stack[-1] == PROGRAM:
            try:
                event = decode(base64.b64decode(line[14:], validate=True))
            except (ValueError, struct.error):
                continue
            if event:
                yield (value['signature'], i, result['context']['slot'], *event)
        elif len(parts) >= 3 and parts[0] == 'Program':
            if parts[2] == 'invoke':
                stack.append(parts[1])
            elif parts[2] in ('success','failed:') and stack:
                stack.pop()


def record(db, seconds):
    db.execute("""CREATE TABLE IF NOT EXISTS tape(
        sig TEXT, idx INTEGER, slot INTEGER, kind TEXT, mint TEXT, actor TEXT,
        ts INTEGER, sol INTEGER, tokens INTEGER, vs INTEGER, vt INTEGER,
        rs INTEGER, rt INTEGER, seen REAL, PRIMARY KEY(sig,idx))""")
    deadline = time.monotonic() + seconds
    delay = 2
    while time.monotonic() < deadline:
        try:
            with connect('wss://api.mainnet-beta.solana.com', open_timeout=12,
                         close_timeout=2) as ws:
                ws.send(json.dumps(REQUEST))
                if 'result' not in json.loads(ws.recv(timeout=12)):
                    raise OSError('Subscription rejected')
                while time.monotonic() < deadline:
                    msg = json.loads(ws.recv(timeout=15))
                    if msg.get('method') != 'logsNotification':
                        continue
                    delay = 2
                    now = time.time()
                    with db:
                        db.executemany('INSERT OR IGNORE INTO tape VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                       [(*row, now) for row in events(msg)])
        except (OSError, WebSocketException, ValueError) as exc:
            print('Stream gap:', type(exc).__name__, flush=True)
            time.sleep(min(delay, max(0, deadline-time.monotonic())))
            delay = min(60, delay*2)
    print(db.execute('SELECT kind,count(*),count(distinct mint) FROM tape GROUP BY kind').fetchall())
    if not db.total_changes:
        raise SystemExit('No new events recorded')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=int, default=60, metavar='1..2592000')
    parser.add_argument('--db', default='paper.sqlite')
    args = parser.parse_args()
    if not 1 <= args.seconds <= 2592000:
        parser.error('Choose 1 to 2592000 seconds')
    record(sqlite3.connect(args.db), args.seconds)
