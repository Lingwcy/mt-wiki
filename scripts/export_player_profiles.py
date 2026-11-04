#!/usr/bin/env python3
"""Export a minimal player directory from an offline CMI SQLite snapshot.

Optional SkinsRestorer FILE storage directories improve avatar accuracy.
Only player names, playtime and public avatar identifiers are exported.
"""
import argparse
import base64
import binascii
import datetime
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

HOUR_MS = 3_600_000
SKIN_HASH = re.compile(r'^[0-9a-fA-F]{32,128}$')


def skin_hash(value):
    try:
        data = json.loads(base64.b64decode(value, validate=True))
        url = urlsplit(data['textures']['SKIN']['url'])
        if url.scheme not in ('http', 'https') or url.hostname != 'textures.minecraft.net':
            return None
        match = re.fullmatch(r'/texture/([0-9a-fA-F]{32,128})', url.path)
        return match.group(1).lower() if match else None
    except (ValueError, TypeError, KeyError, binascii.Error, UnicodeDecodeError):
        return None


def load_skin_data(skin_dir, player_dir, recommendations):
    by_name, by_uuid, selections, recommended = {}, {}, {}, {}
    if skin_dir:
        for p in sorted(skin_dir.glob('*.playerskin')):
            item = json.loads(p.read_text(encoding='utf8'))
            texture = skin_hash(item.get('value', ''))
            if texture:
                if item.get('lastKnownName'):
                    by_name[item['lastKnownName'].casefold()] = texture
                if item.get('uniqueId'):
                    by_uuid[item['uniqueId'].lower()] = texture
    if player_dir:
        for p in sorted(player_dir.glob('*.player')):
            item = json.loads(p.read_text(encoding='utf8'))
            if item.get('uniqueId'):
                selections[item['uniqueId'].lower()] = item.get('skinIdentifier') or {}
    if recommendations:
        data = json.loads(recommendations.read_text(encoding='utf8'))
        for item in data.get('skins', []):
            texture = skin_hash(item.get('value', ''))
            if texture and item.get('skinId'):
                recommended['sr-recommendation-' + item['skinId']] = texture
    return by_name, by_uuid, selections, recommended


def avatar_for(uuid, name, data):
    by_name, by_uuid, selections, recommended = data
    selected = selections.get(uuid.lower())
    if selected:
        identifier = str(selected.get('identifier', ''))
        if selected.get('type') == 'CUSTOM':
            texture = recommended.get(identifier)
        elif selected.get('type') == 'PLAYER':
            texture = by_uuid.get(identifier.lower())
        else:
            texture = None
        if texture:
            return texture, 'server-selection'
        # An explicit but unresolved selection must not be replaced by another
        # player's cached skin; name lookup is clearly marked as an estimate.
        return name, 'player-name'
    texture = by_name.get(name.casefold())
    return (texture, 'server-cache') if texture else (name, 'player-name')


def export(database, skin_dir=None, player_dir=None, recommendations=None, as_of=None):
    uri = database.resolve().as_uri() + '?mode=ro'
    conn = sqlite3.connect(uri, uri=True)
    try:
        result = conn.execute('PRAGMA quick_check').fetchone()
        if result is None or result[0] != 'ok':
            raise ValueError('CMI 数据库校验失败')
        rows = conn.execute('''
            SELECT player_uuid, username, TotalPlayTime, FakeAccount
            FROM users WHERE TotalPlayTime >= ? AND (FakeAccount IS NULL OR FakeAccount = 0)
            ORDER BY TotalPlayTime DESC, username COLLATE NOCASE ASC
        ''', (HOUR_MS,)).fetchall()
    finally:
        conn.close()
    skins = load_skin_data(skin_dir, player_dir, recommendations)
    profiles = []
    seen = set()
    for uuid, name, total_ms, _ in rows:
        if not isinstance(uuid, str) or not isinstance(name, str) or not name.strip():
            raise ValueError('在线时间达标的玩家缺少 UUID 或 ID，已停止导出')
        if any(ord(c) < 32 for c in name) or len(name) > 64:
            raise ValueError('玩家 ID 含异常字符，已停止导出')
        if uuid.lower() in seen:
            raise ValueError('发现重复的玩家 UUID，已停止导出')
        seen.add(uuid.lower())
        key, source = avatar_for(uuid, name, skins)
        profiles.append({
            'name': name,
            'level': int(total_ms // HOUR_MS),
            'playtimeSeconds': int(total_ms // 1000),
            'avatarKey': key,
            'avatarSource': source,
        })
    if as_of is None:
        as_of = datetime.datetime.fromtimestamp(database.stat().st_mtime, datetime.timezone.utc).isoformat(timespec='seconds')
    else:
        datetime.datetime.fromisoformat(as_of)
    return {'updatedAt': as_of, 'minHours': 1, 'players': profiles}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--skin-dir', type=Path)
    parser.add_argument('--player-dir', type=Path)
    parser.add_argument('--recommendations', type=Path)
    parser.add_argument('--as-of', help='采集时间（带时区的 ISO 8601 时间）')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = export(args.database, args.skin_dir, args.player_dir, args.recommendations, args.as_of)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_name('.' + args.output.name + '.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    tmp.replace(args.output)
    counts = {}
    for item in result['players']:
        k = item['avatarSource']
        counts[k] = counts.get(k, 0) + 1
    print(f"导出 {len(result['players'])} 名玩家；头像来源：{counts}；快照：{result['updatedAt']}")


if __name__ == '__main__':
    main()
