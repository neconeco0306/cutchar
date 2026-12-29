import json, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(H, '..', 'cutchar.py')
def run(*a): r = subprocess.run([sys.executable, C, '--json', '--tests', *a], capture_output=True, text=True); return r.returncode, r.stdout
bad = 0
for d in ('bad', 'good'):
    for f in sorted(os.listdir(os.path.join(H, d))):
        p = os.path.join(H, d, f); want = {i for i, l in enumerate(open(p, encoding='utf-8'), 1) if re.search(r'(//|#) BAD', l)}
        code, o = run(p); got = {x['line'] for x in json.loads(o)['findings']}
        ok = got == want and code == (1 if want else 0); bad += not ok
        print('ok ' if ok else 'NG ', d + '/' + f, 'missed', sorted(want - got), 'extra', sorted(got - want))
for d, want in (('more-bad', True), ('more-good', False)):
    ng = 0
    for f in sorted(os.listdir(os.path.join(H, d))):
        ok = (run(os.path.join(H, d, f))[0] == 1) == want; bad += not ok; ng += not ok
        if not ok: print('NG ', d + '/' + f)
    print('NG ' if ng else 'ok ', d, len(os.listdir(os.path.join(H, d))), 'files')
p = os.path.join(H, 'broken.tmp.py'); open(p, 'w').write('def x(:\n  a.recv(9).decode()\n'); code, o = run(p); o = json.loads(o); os.remove(p); bad += len(o['unread']) != 1 or code != 2; print('syntax error is reported', len(o['unread']), 'exit', code)
c = subprocess.run([sys.executable, C, 'no-such-path'], capture_output=True).returncode; bad += c != 2
print('usage error', c); sys.exit(1 if bad else 0)
