import base64
import sqlite3
import struct
import unittest
from unittest.mock import patch
import json
from radar import PROGRAM, CREATE, TRADE, events, record
from paper import replay


def sample(start, mint, exit=True):
    def row(t, side, actor, price, reserve=5):
        return (mint+str(t),0,1,side,mint,actor,t,500000000,2000,
                price*10**9,10**14,reserve*10**9,10**13,t+start)
    return [row(0,'create','maker',30),row(1,'buy','a',30),
            row(3,'buy','b',31),row(5,'buy','c',32),
            row(11,'buy','d',33),row(13,'buy','e',34),
            row(73,'sell','f',42,5 if exit else 0)]


def message():
    data = TRADE+struct.pack('<32sQQ?32sqQQQQ',b'x',1,1,True,b'y',1,1,1,1,1)
    logs = [f'Program {PROGRAM} invoke [1]', 'Program data: '+base64.b64encode(data).decode(),
            f'Program {PROGRAM} success']
    return dict(method='logsNotification',params=dict(result=dict(context=dict(slot=1),
                value=dict(signature='sig',err=None,logs=logs))))


class Lab(unittest.TestCase):
    def test_filter(self):
        msg = message()
        self.assertEqual(list(events(msg))[0][3],'buy')
        value = msg['params']['result']['value']
        value['err'] = 'failed'
        self.assertFalse(list(events(msg)))
        value['err'] = None
        value['logs'][0] = 'Program other invoke [1]'
        self.assertFalse(list(events(msg)))

    def test_duplicate(self):
        db = sqlite3.connect(':memory:')
        with patch('radar.connect') as connect, patch('radar.time.monotonic',side_effect=[0,0,0,0,4,4]):
            ws = connect.return_value.__enter__.return_value
            ws.recv.side_effect = ['{"result":1}',json.dumps(message()),json.dumps(message())]
            record(db,3)
            self.assertEqual(db.execute('select count(*) from tape').fetchone()[0],1)

    def test_history(self):
        rows = sum([sample(i*100,str(i)) for i in range(4)],[])
        result = replay(rows,100)
        self.assertEqual(result,replay(rows,100))
        self.assertEqual(result['books']['volume']['sold'],4)
        for key in ['wallet','combined']:
            self.assertEqual(result['books'][key]['buys'],1)
            self.assertEqual(result['books'][key]['sold'],1)
            self.assertEqual(next(x[1] for x in result['audit'] if x[2]==key),'3')

    def test_no_exit(self):
        for rows in [sample(0,'a',False),sample(0,'a')[:-1]+sample(100,'b')[:1]]:
            book = replay(rows,100)['books']['volume']
            self.assertEqual((book['cash'],book['failed']),(190,1))

    def test_open(self):
        self.assertEqual(replay(sample(0,'a')[:-1],100)['books']['volume']['open'],1)

    def test_concentration(self):
        rows = sample(0,'a')
        rows[1] = (*rows[1][:5],'maker',*rows[1][6:])
        self.assertEqual(replay(rows,100)['eligible'],0)
