import { test } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { generate, parseChatLine } from '../scripts/generate-player-chat.mjs'

test('recognizes player chat formats without treating system logs as chat', () => {
  assert.deepEqual(parseChatLine('[12:34:56] [生存]Alice> hello'), { time: '12:34:56', player: 'Alice', message: 'hello' })
  assert.deepEqual(parseChatLine('[12:34:56] [Not Secure] {playerTitle_use}[⏱ 22] Alice> ok'), { time: '12:34:56', player: 'Alice', message: 'ok' })
  assert.deepEqual(parseChatLine('[12:34:56] [生存]:meow_iron: Alice: hi'), { time: '12:34:56', player: 'Alice', message: 'hi' })
  assert.equal(parseChatLine('[12:34:56] [CMI] 玩家 (Alice) 触发了 (filter) 聊天过滤器: text'), null)
  assert.equal(parseChatLine('[12:34:56] [喵镇VI] Alice 获得了奖励'), null)
})

test('indexes exact known player ids, preserving date and repeated messages', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'player-chat-test-'))
  try {
    const archives = path.join(tmp, 'archives'), out = path.join(tmp, 'out')
    fs.mkdirSync(archives)
    const profiles = path.join(tmp, 'profiles.json')
    fs.writeFileSync(profiles, JSON.stringify({ players: [{ name: 'Alice' }, { name: 'Bob' }] }))
    const fence = String.fromCharCode(96).repeat(3)
    fs.writeFileSync(path.join(archives, '2026-02-02.md'), '# Chat\n\n'+fence+'text\n[01:00:00] [生存]alice> first\n[01:00:00] [生存]alice> first\n[02:00:00] [生存]Alice2> not hers\n[02:00:01] [CMI] 玩家 (Alice) 触发了 (filter) 聊天过滤器: text\n'+fence+'\n')
    fs.writeFileSync(path.join(archives, '2026-02-01.md'), fence+'text\n[12:00:00] [⏱ 12] Alice> earlier\n'+fence+'\n')
    const stats = generate({ archive: archives, profilesFile: profiles, output: out })
    assert.equal(stats.messages, 3)
    const alice = JSON.parse(fs.readFileSync(path.join(out, 'alice.json'), 'utf8'))
    assert.deepEqual(alice.days['2026-02-02'], [['01:00:00', 'first'], ['01:00:00', 'first']])
    assert.deepEqual(alice.days['2026-02-01'], [['12:00:00', 'earlier']])
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(out, 'bob.json'), 'utf8')).days, {})
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true })
  }
})
