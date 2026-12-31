"""Chronological research replay. No account, keys, or trading API."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import sqlite3


def replay(rows, usd, seed=25):
    books = {name: dict(cash=200., buys=0, sold=0, failed=0, missed=0)
             for name in ('volume', 'wallet', 'combined', 'random')}
    launches, history, audit = {}, defaultdict(Counter), []
    counts = Counter()
    end = 0
    for row in rows:
        sig, idx, slot, side, mint, actor, _, amount, _, vs, vt, rs, rt, now = row
        if now < end:
            raise ValueError('Non-monotonic arrival time')
        end = now
        if side == 'create':
            launches.setdefault(mint, dict(start=now, creator=actor, buyers=Counter(),
                sells=0, measured=False, decision=False, orders={}, positions={}))
            continue
        x = launches.get(mint)
        if not x:
            continue
        age = now - x['start']
        if age <= 10:
            if side == 'buy':
                x['buyers'][actor] += amount
            else:
                x['sells'] += amount
            x.setdefault('first', vs/vt)
            continue
        if not x['decision']:
            x['decision'] = True
            buyers = x['buyers']
            total = sum(buyers.values())
            if (age <= 15 and len(buyers) >= 3 and max(buyers.values()) <= .6*total
                and buyers[x['creator']] <= .3*total and rs >= 500_000_000 and rt):
                counts['eligible'] += 1
                volume = total - x['sells'] >= 1_000_000_000 and vs/vt > x['first']
                proven = sum(history[b]['n'] >= 3 and 3*history[b]['wins'] >= 2*history[b]['n']
                             for b in buyers if b != x['creator'])
                wallet = proven >= 2
                draw = int(hashlib.sha256(f'{seed}/{mint}'.encode()).hexdigest(),16) % 2
                flags = dict(volume=volume, wallet=wallet, combined=volume and wallet,
                             random=bool(draw))
                x['orders'] = {k:now for k,v in flags.items() if v}
                audit.append([now, mint, 'signal', flags, sig])
        if age >= 70 and not x['measured'] and 'first' in x:
            x['measured'] = True
            if age <= 80:
                for b in x['buyers']:
                    history[b].update(n=1, wins=int(vs/vt >= 1.2*x['first']))
        for k, when in list(x['orders'].items()):
            if now-when < 2:
                continue
            del x['orders'][k]
            book = books[k]
            raw = 9.95 * .975 / usd * 1e9
            qty = int(vt*raw/(vs+raw))
            if now-when > 7 or book['cash'] < 10 or not 0 < qty <= rt:
                book['missed'] += 1
                continue
            book['cash'] -= 10
            book['buys'] += 1
            x['positions'][k] = now, qty
            audit.append([now,mint,k,'buy',qty,sig])
        for k, (when,qty) in list(x['positions'].items()):
            if now-when < 60:
                continue
            del x['positions'][k]
            out = vs*qty/(vt+qty)
            ok = now-when <= 70 and out <= rs
            proceeds = max(0,out*usd/1e9*.975-.05) if ok else 0
            books[k]['cash'] += proceeds
            books[k]['sold' if ok else 'failed'] += 1
            audit.append([now,mint,k,'sell' if ok else 'failed',proceeds,sig])
    for mint,x in launches.items():
        for k,when in x['orders'].items():
            books[k]['missed' if end-when > 7 else 'pending'] = books[k].get(
                'missed' if end-when > 7 else 'pending',0)+1
        for k,(when,_) in x['positions'].items():
            status = 'failed' if end-when > 70 else 'open'
            books[k][status] = books[k].get(status,0)+1
            audit.append([end,mint,k,status,0])
    return dict(launches=len(launches),eligible=counts['eligible'],fixed_usd_per_sol=usd,
                books=books,audit=audit)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('db')
    p.add_argument('--usd',type=float,required=True)
    p.add_argument('--seed',type=int,default=25)
    args = p.parse_args()
    if not 0 < args.usd < float('inf'):
        p.error('Positive finite scenario rate required')
    db = sqlite3.connect(f'file:{args.db}?mode=ro',uri=True)
    print(json.dumps(replay(db.execute('SELECT * FROM tape ORDER BY rowid'),args.usd,args.seed)))
