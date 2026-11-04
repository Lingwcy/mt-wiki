import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const defaultArchive = path.join(root, 'docs/pages/chat')
const defaultProfiles = path.join(root, 'docs/data/player-profiles.json')
const defaultOutput = path.join(root, 'docs/public/player-chat')

/** Attribute only explicit chat lines; plugin announcements and CMI filters are not player chat. */
export function parseChatLine(line) {
  const time = line.match(/^\[(\d{2}:\d{2}:\d{2})\] (.*)$/u)
  if (!time) return null
  const text = time[2].replace(/^\[Not Secure\]\s*/u, '')
    .replace(/^\{playerTitle_use\}\s*/u, '')
  const match = text.match(/^(?:\[[^\]]*\]\s*){1,3}(?::[A-Za-z0-9_]+:\s*)*([A-Za-z0-9_]{1,32})\s*([>:])\s?(.*)$/u)
  if (!match) return null
  const [, player, , message] = match
  return { time: time[1], player, message }
}

export function generate({ archive = defaultArchive, profilesFile = defaultProfiles, output = defaultOutput } = {}) {
  const profiles = JSON.parse(fs.readFileSync(profilesFile, 'utf8')).players
  const players = new Map()
  for (const { name } of profiles) {
    if (!/^[A-Za-z0-9_]{1,32}$/.test(name)) throw new Error('Unsupported player name in snapshot')
    const key = name.toLowerCase()
    if (players.has(key)) throw new Error('Ambiguous player names in snapshot')
    players.set(key, { name, days: {} })
  }
  const files = fs.readdirSync(archive).filter(name => /^\d{4}-\d{2}-\d{2}\.md$/.test(name)).sort()
  let count = 0
  for (const file of files) {
    const date = file.slice(0, 10)
    const lines = fs.readFileSync(path.join(archive, file), 'utf8').split(/\r?\n/)
    let fence = null
    let closed = false
    for (const line of lines) {
      if (!fence) {
        const start = line.match(/^(\x60{3,})text\s*$/)
        if (start) fence = start[1]
        continue
      }
      if (line === fence) { closed = true; break }
      const entry = parseChatLine(line)
      if (!entry) continue
      const player = players.get(entry.player.toLowerCase())
      if (!player) continue
      ;(player.days[date] ??= []).push([entry.time, entry.message])
      count++
    }
    if (!fence || !closed) throw new Error('Invalid text block in archive: ' + file)
  }
  fs.mkdirSync(output, { recursive: true })
  for (const [key, player] of players) {
    fs.writeFileSync(path.join(output, key + '.json'), JSON.stringify(player))
  }
  console.log('玩家聊天索引：' + players.size + ' 位玩家，' + count + ' 条聊天，来自 ' + files.length + ' 天的归档')
  return { players: players.size, messages: count, files: files.length }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) generate()
