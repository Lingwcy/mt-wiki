import base64
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.export_player_profiles import export, skin_hash


def value(url):
    return base64.b64encode(json.dumps({'textures': {'SKIN': {'url': url}}}).encode()).decode()


class PlayerProfilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = root / 'cmi.sqlite'
        self.skins = root / 'skins'
        self.selections = root / 'players'
        self.skins.mkdir()
        self.selections.mkdir()
        with sqlite3.connect(self.db) as conn:
            conn.execute('CREATE TABLE users (player_uuid TEXT, username TEXT, TotalPlayTime BIGINT, FakeAccount BOOLEAN)')
            conn.executemany('INSERT INTO users VALUES (?,?,?,?)', [
                ('a', 'Under', 3599999, 0),
                ('b', 'Threshold', 3600000, 0),
                ('c', 'Leader', 7200000, 0),
                ('d', 'Fake', 9000000, 1),
                ('e', 'Chosen', 5400000, 0),
            ])
        self.texture = 'a' * 64
        (self.skins / 'profile.playerskin').write_text(json.dumps({
            'uniqueId': 'online-uuid', 'lastKnownName': 'Leader',
            'value': value('http://textures.minecraft.net/texture/' + self.texture),
        }))
        (self.selections / 'e.player').write_text(json.dumps({
            'uniqueId': 'e', 'skinIdentifier': {'type': 'CUSTOM', 'identifier': 'sr-recommendation-cat'},
        }))
        self.recs = root / 'recommendations.json'
        self.recs.write_text(json.dumps({'skins': [{
            'skinId': 'cat', 'value': value('https://textures.minecraft.net/texture/' + 'b'*64),
        }]}))

    def tearDown(self):
        self.tmp.cleanup()

    def test_threshold_sort_and_server_skin_selection(self):
        result = export(self.db, self.skins, self.selections, self.recs, '2026-11-04T17:53:16+08:00')
        players = result['players']
        self.assertEqual([p['name'] for p in players], ['Leader', 'Chosen', 'Threshold'])
        self.assertEqual([p['level'] for p in players], [2, 1, 1])
        self.assertEqual(players[0]['avatarKey'], self.texture)
        self.assertEqual(players[1]['avatarKey'], 'b'*64)
        self.assertEqual(players[1]['avatarSource'], 'server-selection')
        self.assertEqual(players[2]['avatarSource'], 'player-name')
        self.assertNotIn('player_uuid', json.dumps(result))

    def test_texture_urls_are_restricted_to_mojang_host(self):
        self.assertIsNone(skin_hash(value('https://example.com/texture/' + 'a'*64)))
        self.assertIsNone(skin_hash('not base64'))

    def test_unresolved_explicit_skin_is_not_replaced_with_cached_skin(self):
        (self.selections / 'c.player').write_text(json.dumps({
            'uniqueId': 'c', 'skinIdentifier': {'type': 'CUSTOM', 'identifier': 'unknown'},
        }))
        leader = export(self.db, self.skins, self.selections, self.recs)['players'][0]
        self.assertEqual(leader['avatarKey'], 'Leader')
        self.assertEqual(leader['avatarSource'], 'player-name')


if __name__ == '__main__':
    unittest.main()
