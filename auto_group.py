"""Preview with python3 auto_group.py; pass --apply to move live Rex windows."""
import fcntl
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

REX = Path.home() / 'Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex'


def api(method, **params):
    cmd = [str(REX) if REX.exists() else 'rex', 'api', 'call', method, json.dumps(params)]
    return json.loads(subprocess.check_output(cmd, text=True))


@lru_cache(None)
def root(cwd):
    path = Path(cwd).resolve()
    for folder in (path, *path.parents):
        if (folder / '.git').exists():
            return folder
    return path


def project(sid, window, host):
    bid = window.get('focused_block_id')
    for layer in window['layers']:
        for block in layer.get('blocks') or []:
            if block['block_id'] != bid or block.get('host_id') != host:
                continue
            if block['creator_name'] != 'com.superlogical.terminal':
                continue
            proc = api('com.superlogical.terminal.process', session_id=sid, block_id=bid)
            cwd = (proc.get('foreground') or {}).get('cwd')
            if cwd and Path(cwd).is_absolute() and Path(cwd).is_dir():
                return root(cwd)


def main(apply):
    host = api('server.status')['host_id']
    labels = defaultdict(list)
    groups = defaultdict(list)
    homogeneous = defaultdict(list)
    for session in api('session.list')['sessions']:
        sid, label = session['session_id'], session['label']
        labels[label].append(sid)
        projects = set()
        for window in api('session.view', session_id=sid).get('windows') or []:
            path = project(sid, window, host)
            projects.add(path)
            if path and path.name:
                groups[path].append((sid, window['window_id'], label))
            else:
                print('Skip:', label, window['label'])
        if len(projects) == 1:
            homogeneous[projects.pop()].append((sid, label))

    names = {}
    for path in groups:
        name = path.name.strip()
        if not name or len(name) > 128 or sum(p.name.strip() == name for p in groups) > 1:
            name = name[:110] + '-' + hashlib.sha256(bytes(path)).hexdigest()[:8]
        names[path] = name
    reserved = set(names.values())
    for path, windows in groups.items():
        name = names[path]
        if len(labels[name]) > 1:
            raise ValueError('Ambiguous session: ' + name)
        dest = next(iter(labels[name]), None)
        if not dest:
            # Reuse a single-project session rather than leaving it empty.
            candidate = next(((s, l) for s, l in homogeneous[path] if l not in reserved), None)
            if candidate:
                dest, old = candidate
                print('Rename:', old, '->', name)
                if apply:
                    api('session.set_label', session_id=dest, label=name)
            else:
                print('Create:', name)
                if apply:
                    dest = api('session.create', label=name)['session_id']
        for sid, wid, label in windows:
            if sid != dest:
                print('Move:', label, wid[-8:], '->', name)
                if apply:
                    api('session.transfer_window', session_id=sid, window_id=wid, to_session_id=dest)
        print(name, len(windows), 'tab(s):', path)


if __name__ == '__main__':
    with open(__file__) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main(sys.argv[1:] == ['--apply'])
