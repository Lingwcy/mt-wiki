#!/usr/bin/env python3
"""Local-only chat review server. No Wiki files are modified."""
import argparse
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import sys
import tempfile
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DEFAULT_DIR = Path.home() / 'Desktop' / '喵镇聊天记录待审核-按时段'
GROUPS = ('待审核', '格式未识别')
HTML = Path(__file__).with_name('chat_review.html')
VALID = {'pending', 'keep', 'block'}


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def sources(root):
    return {f'{group}/{p.name}': p for group in GROUPS
            for p in sorted((root / group).glob('*.txt')) if p.is_file()}


class ReviewStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ValueError('审核目录不存在')
        self.db_path = self.root / '审核进度.sqlite3'
        self.lock_file = (self.root / '.审核器.lock').open('a')
        os.chmod(self.root / '.审核器.lock', 0o600)
        try:
            fcntl.flock(self.lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock_file.close()
            raise ValueError('审核器已经运行，请使用已打开的窗口。')
        self.lock = threading.RLock()
        self.source_paths = sources(self.root)
        if not self.source_paths:
            raise ValueError('未找到审核记录')
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        os.chmod(self.db_path, 0o600)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript('''
          CREATE TABLE IF NOT EXISTS docs (key TEXT PRIMARY KEY, sha256 TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY, doc TEXT NOT NULL, line INTEGER NOT NULL,
            reason TEXT NOT NULL, content TEXT NOT NULL,
            decision TEXT NOT NULL DEFAULT 'pending',
            UNIQUE(doc, line), FOREIGN KEY(doc) REFERENCES docs(key)
          );
          CREATE INDEX IF NOT EXISTS records_doc_decision ON records(doc, decision);
          CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        ''')
        known = {r['key']: r['sha256'] for r in self.conn.execute('SELECT * FROM docs')}
        hashes = {key: digest(p) for key, p in self.source_paths.items()}
        if known and known != hashes:
            self.conn.close()
            raise ValueError('审核源文件已变化；为保护已有审核进度，已停止启动。请使用原始目录或另建审核目录。')
        if not known:
            with self.conn:
                for key, path in self.source_paths.items():
                    self.conn.execute('INSERT INTO docs VALUES (?,?)', (key, hashes[key]))
                    with path.open(encoding='utf-8') as f:
                        for lineno, line in enumerate(f, 1):
                            raw = line.rstrip('\n')
                            if raw.startswith('[') and '] ' in raw:
                                reason, content = raw[1:].split('] ', 1)
                            else:
                                reason, content = '待核对', raw
                            self.conn.execute('INSERT INTO records(doc,line,reason,content) VALUES(?,?,?,?)',
                                              (key, lineno, reason, content))
                self.conn.execute("INSERT OR IGNORE INTO meta VALUES ('revision','0')")
                self.conn.execute("INSERT OR IGNORE INTO meta VALUES ('submitted_revision','')")
        self.snapshot = self.root / '审核结果.json'

    def meta(self, key):
        r = self.conn.execute('SELECT value FROM meta WHERE key=?', (key,)).fetchone()
        return r[0] if r else ''

    def index(self):
        with self.lock:
            rows = self.conn.execute('''
              SELECT doc, COUNT(*) AS total,
                SUM(decision='pending') AS pending,
                SUM(decision='keep') AS kept, SUM(decision='block') AS blocked
              FROM records GROUP BY doc ORDER BY doc
            ''').fetchall()
            rev, submitted = self.meta('revision'), self.meta('submitted_revision')
            return {'docs': [dict(r) for r in rows], 'revision': int(rev or 0),
                    'submitted': bool(submitted) and submitted == rev,
                    'has_snapshot': self.snapshot.exists()}

    def conditions(self, params):
        doc = params.get('doc', '')
        status = params.get('status', 'all')
        query = params.get('q', '').strip()
        if doc not in self.source_paths or status not in VALID | {'all'} or len(query) > 200:
            raise ValueError('筛选条件无效')
        sql, values = 'doc = ?', [doc]
        if status != 'all':
            sql += ' AND decision = ?'
            values.append(status)
        if query:
            sql += ' AND instr(lower(content || reason), lower(?)) > 0'
            values.append(query)
        return sql, values

    def records(self, params):
        with self.lock:
            where, values = self.conditions(params)
            try:
                page = max(1, min(100000, int(params.get('page', '1'))))
                size = max(1, min(100, int(params.get('size', '30'))))
            except ValueError:
                raise ValueError('分页无效')
            count = self.conn.execute('SELECT count(*) FROM records WHERE ' + where, values).fetchone()[0]
            page = min(page, max(1, (count + size - 1) // size))
            rows = self.conn.execute(
                'SELECT id,line,reason,content,decision FROM records WHERE ' + where +
                ' ORDER BY line LIMIT ? OFFSET ?', (*values, size, (page-1)*size)).fetchall()
            return {'items': [dict(r) for r in rows], 'total': count, 'page': page, 'size': size}

    def change(self, data):
        choice = data.get('decision')
        if choice not in VALID:
            raise ValueError('审核决定无效')
        with self.lock:
            if 'ids' in data:
                ids = data['ids']
                if not isinstance(ids, list) or len(ids) > 100 or any(type(i) is not int for i in ids):
                    raise ValueError('记录列表无效')
                if not ids:
                    return 0
                placeholders = ','.join('?' for _ in ids)
                where, values = 'id IN ('+placeholders+')', ids
            else:
                where, values = self.conditions(data)
            with self.conn:
                changed = self.conn.execute(
                    'UPDATE records SET decision=? WHERE '+where+' AND decision<>?',
                    (choice, *values, choice)).rowcount
                if changed:
                    self.conn.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
            return changed

    def submit(self):
        with self.lock:
            docs = {r['key']: r['sha256'] for r in self.conn.execute('SELECT * FROM docs')}
            current = sources(self.root)
            if set(current) != set(docs) or any(digest(current[k]) != docs[k] for k in docs):
                raise ValueError('审核源文件已发生变化，无法提交；请保留原文件并联系处理。')
            index = self.index()
            # The snapshot contains references and decisions, not copies of sensitive text.
            decisions = [dict(r) for r in self.conn.execute(
                "SELECT doc,line,decision FROM records WHERE decision <> 'pending' ORDER BY doc,line")]
            snapshot = {'version': 1, 'submitted_at': now(), 'revision': index['revision'],
                        'summary': {k: sum(d[k] for d in index['docs'])
                                    for k in ('total', 'pending', 'kept', 'blocked')},
                        'source_sha256': docs, 'decisions': decisions}
            fd, path = tempfile.mkstemp(prefix='.审核结果-', dir=self.root)
            try:
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, 'w', encoding='utf8') as f:
                    json.dump(snapshot, f, ensure_ascii=False, indent=2)
                    f.write('\n')
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(path, self.snapshot)
                with self.conn:
                    self.conn.execute("UPDATE meta SET value=? WHERE key='submitted_revision'",
                                      (str(index['revision']),))
            finally:
                if os.path.exists(path):
                    os.unlink(path)
            return snapshot['summary']


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, store, token):
        self.store, self.token = store, token
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_data(self, code, body, kind='application/json; charset=utf-8'):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf8')
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        expected = f'127.0.0.1:{self.server.server_port}'
        return self.headers.get('Host') == expected and self.client_address[0] == '127.0.0.1'

    def authorized(self):
        return hmac.compare_digest(self.headers.get('X-Review-Token', ''), self.server.token)

    def do_GET(self):
        if not self.allowed():
            return self.send_data(403, {'error': '访问被拒绝'})
        parts = urlsplit(self.path)
        if parts.path == '/' + self.server.token:
            return self.send_data(200, HTML.read_bytes(), 'text/html; charset=utf-8')
        if not self.authorized():
            return self.send_data(403, {'error': '访问被拒绝'})
        try:
            if parts.path == '/api/index':
                result = self.server.store.index()
            elif parts.path == '/api/records':
                params = {k: v[-1] for k, v in parse_qs(parts.query).items()}
                result = self.server.store.records(params)
            else:
                return self.send_data(404, {'error': '未找到'})
            return self.send_data(200, result)
        except ValueError as e:
            return self.send_data(400, {'error': str(e)})

    def do_POST(self):
        if not self.allowed() or not self.authorized():
            return self.send_data(403, {'error': '访问被拒绝'})
        if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
            return self.send_data(415, {'error': '请求格式无效'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 65536:
                raise ValueError('请求大小无效')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('请求格式无效')
            if self.path == '/api/decision':
                result = {'changed': self.server.store.change(data)}
            elif self.path == '/api/submit':
                result = {'summary': self.server.store.submit()}
            else:
                return self.send_data(404, {'error': '未找到'})
            return self.send_data(200, result)
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            return self.send_data(400, {'error': str(e)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=DEFAULT_DIR)
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--open', action='store_true', help='在默认浏览器打开审核器')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        store = ReviewStore(args.directory)
        server = Server(('127.0.0.1', args.port), store, secrets.token_urlsafe(32))
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f'启动失败：{exc}', file=sys.stderr)
        return 1
    url = f'http://127.0.0.1:{server.server_port}/{server.token}'
    print(f'本机审核地址：{url}', flush=True)
    print('按 Ctrl+C 停止。审核进度保存在审核目录中。', flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.conn.close()
        store.lock_file.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
