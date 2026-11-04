import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from scripts.chat_review import ReviewStore, Server


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for name in ('待审核', '格式未识别'):
            (self.root / name).mkdir()
        self.path = self.root / '待审核' / '2026-01-02.txt'
        self.original = '[高频] [12:00:01] [生存]Alice> 你好\n[高频] [12:00:02] [生存]Bob> 测试\n'
        self.path.write_text(self.original)
        (self.root / '格式未识别' / '2026-01-02.txt').write_text('[聊天过滤器] 待核对\n')
        self.store = ReviewStore(self.root)

    def tearDown(self):
        self.store.conn.close()
        self.store.lock_file.close()
        self.temp.cleanup()

    def test_save_filter_submit_and_resume(self):
        doc = '待审核/2026-01-02.txt'
        rows = self.store.records({'doc': doc, 'status': 'pending'})
        self.assertEqual(rows['total'], 2)
        self.assertEqual(self.store.change({'ids': [rows['items'][0]['id']], 'decision': 'keep'}), 1)
        self.assertEqual(self.store.change({'doc': doc, 'status': 'pending', 'q': 'Bob', 'decision': 'block'}), 1)
        self.assertEqual(self.path.read_text(), self.original)
        summary = self.store.submit()
        self.assertEqual((summary['kept'], summary['blocked'], summary['pending']), (1, 1, 1))
        snapshot = json.loads((self.root / '审核结果.json').read_text())
        self.assertEqual(len(snapshot['decisions']), 2)
        self.assertNotIn('你好', json.dumps(snapshot, ensure_ascii=False))
        self.assertTrue(self.store.index()['submitted'])
        self.store.change({'ids': [rows['items'][0]['id']], 'decision': 'pending'})
        self.assertFalse(self.store.index()['submitted'])
        self.store.conn.close()
        self.store.lock_file.close()
        self.store = ReviewStore(self.root)
        self.assertEqual(self.store.records({'doc': doc, 'status': 'pending'})['total'], 1)

    def test_refuse_submit_if_original_changed(self):
        self.path.write_text('不同的数据\n')
        with self.assertRaisesRegex(ValueError, '源文件已发生变化'):
            self.store.submit()

    def test_no_second_server_store_for_same_directory(self):
        with self.assertRaisesRegex(ValueError, '已经运行'):
            ReviewStore(self.root)

    def test_http_requires_token_and_local_host(self):
        server = Server(('127.0.0.1', 0), self.store, 'test-secret')
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/api/index'
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(url)
            self.assertEqual(cm.exception.code, 403)
            req = urllib.request.Request(url, headers={'X-Review-Token': 'test-secret'})
            with urllib.request.urlopen(req) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(sum(d['total'] for d in json.load(resp)['docs']), 3)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
