<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import profiles from '../../../data/player-profiles.json'
import PlayerChatDialog from './PlayerChatDialog.vue'

const PAGE_SIZE = 36
const query = ref('')
const visibleCount = ref(PAGE_SIZE)
const loadMoreTarget = ref(null)
const brokenAvatars = ref({})
const selectedPlayer = ref(null)
let observer

const players = profiles.players.map((player, index) => ({ ...player, rank: index + 1 }))
const matched = computed(() => {
  const search = query.value.trim().toLocaleLowerCase()
  return search ? players.filter(player => player.name.toLocaleLowerCase().includes(search)) : players
})
const visible = computed(() => matched.value.slice(0, visibleCount.value))
const hasMore = computed(() => visibleCount.value < matched.value.length)
const updatedAt = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
}).format(new Date(profiles.updatedAt))
const formatNumber = value => new Intl.NumberFormat('zh-CN').format(value)
const formatDuration = seconds => {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  return formatNumber(hours) + ' 小时' + (minutes ? ' ' + minutes + ' 分钟' : '')
}
const avatarUrl = player => 'https://mc-heads.net/avatar/' + encodeURIComponent(player.avatarKey) + '/96'
const avatarDescription = player => player.avatarSource === 'server-selection'
  ? '服务器记录的皮肤'
  : player.avatarSource === 'server-cache'
    ? '服务器皮肤缓存'
    : '根据玩家名查询的头像，可能与游戏内皮肤不同'
const loadMore = () => { visibleCount.value = Math.min(visibleCount.value + PAGE_SIZE, matched.value.length) }
watch(query, () => { visibleCount.value = PAGE_SIZE })

onMounted(() => {
  if ('IntersectionObserver' in window) {
    observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting) && hasMore.value) loadMore()
    }, { rootMargin: '400px' })
    if (loadMoreTarget.value) observer.observe(loadMoreTarget.value)
  }
})
onUnmounted(() => observer?.disconnect())
</script>

<template>
  <div class="player-profiles">
    <header class="profiles-header">
      <div>
        <h1>玩家人物志</h1>
        <p>共 {{ formatNumber(players.length) }} 位玩家 · 在线时间从高到低</p>
      </div>
      <span class="snapshot-time">更新于 {{ updatedAt }}</span>
    </header>

    <div class="profiles-controls">
      <label class="search-box">
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></svg>
        <span class="visually-hidden">搜索玩家 ID</span>
        <input v-model="query" type="search" placeholder="搜索玩家 ID" autocomplete="off">
      </label>
      <span class="result-count">{{ formatNumber(matched.length) }} 位玩家</span>
    </div>

    <div v-if="visible.length" class="player-grid">
      <button v-for="player in visible" :key="player.name" type="button" class="player-card" :aria-label="'查看 ' + player.name + ' 的聊天记录'" @click="selectedPlayer = player">
        <div class="avatar">
          <img v-if="!brokenAvatars[player.name]" :src="avatarUrl(player)" :alt="player.name + ' 的头像'" :title="avatarDescription(player)" loading="lazy" referrerpolicy="no-referrer" @error="brokenAvatars[player.name] = true">
          <svg v-else viewBox="0 0 64 64" role="img" :aria-label="player.name + ' 的默认头像'">
            <rect x="8" y="8" width="48" height="48" rx="3" fill="#d6ac8c"/><path d="M8 8h48v13H8z" fill="#5f4a40"/><path d="M8 18h7v12H8zm41 0h7v12h-7z" fill="#5f4a40"/><path d="M18 30h9v8h-9zm19 0h9v8h-9z" fill="#48362f"/><path d="M25 45h14v4H25z" fill="#a36c5e"/>
          </svg>
        </div>
        <div class="player-info">
          <div class="player-name"><span class="level">⏱ {{ formatNumber(player.level) }}</span><strong :title="player.name">{{ player.name }}</strong></div>
          <span class="playtime">在线 {{ formatDuration(player.playtimeSeconds) }}</span>
        </div>
        <span class="rank">#{{ player.rank }}</span>
      </button>
    </div>
    <PlayerChatDialog :player="selectedPlayer" @close="selectedPlayer = null" />
    <div v-if="!visible.length" class="empty-state">
      没有找到这个玩家。<button type="button" @click="query = ''">查看全部</button>
    </div>

    <div ref="loadMoreTarget" class="load-more">
      <button v-if="hasMore" type="button" @click="loadMore">加载更多</button>
      <span v-else-if="matched.length">已显示全部 {{ formatNumber(matched.length) }} 位玩家</span>
    </div>
  </div>
</template>

<style scoped>
.player-profiles{max-width:1200px;margin:0 auto;padding:40px 32px 64px;color:var(--vp-c-text-1)}
.profiles-header{display:flex;align-items:end;justify-content:space-between;gap:20px;margin-bottom:28px}
.profiles-header h1{font-size:30px;line-height:1.3;letter-spacing:-.02em;font-weight:700;margin:0}
.profiles-header p{margin:8px 0 0;color:var(--vp-c-text-2);font-size:14px}
.snapshot-time,.result-count{color:var(--vp-c-text-3);font-size:12px;white-space:nowrap}
.profiles-controls{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:20px}
.search-box{display:flex;align-items:center;gap:10px;width:min(340px,100%);height:42px;border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg-soft);padding:0 12px}
.search-box:focus-within{border-color:var(--vp-c-brand-1)}
.search-box svg{width:17px;height:17px;stroke:var(--vp-c-text-3);stroke-width:1.8;flex:none}
.search-box input{width:100%;min-width:0;background:transparent;border:0;outline:0;color:var(--vp-c-text-1);font:inherit;font-size:14px}
.search-box input::placeholder{color:var(--vp-c-text-3)}
.player-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.player-card{display:flex;align-items:center;gap:13px;min-width:0;padding:16px;background:var(--vp-c-bg-soft);border:1px solid var(--vp-c-divider);border-radius:10px;text-align:left;cursor:pointer;width:100%;transition:border-color .2s ease,transform .2s ease}
.player-card:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}.player-card:hover{border-color:var(--vp-c-brand-1);transform:translateY(-2px)}
.avatar{width:56px;height:56px;flex:none;display:grid;place-items:center;background:var(--vp-c-bg);border-radius:8px;overflow:hidden}
.avatar img,.avatar svg{width:48px;height:48px;image-rendering:pixelated;object-fit:contain}
.player-info{flex:1;min-width:0}.player-name{display:flex;align-items:center;gap:7px;min-width:0}.player-name strong{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px;font-weight:650}
.level{flex:none;color:var(--vp-c-brand-1);font-size:11px;font-weight:700;white-space:nowrap}
.playtime{display:block;margin-top:6px;color:var(--vp-c-text-2);font-size:12px}.rank{align-self:flex-start;color:var(--vp-c-text-3);font-size:11px}
.empty-state{text-align:center;padding:64px 16px;color:var(--vp-c-text-2);font-size:14px}.empty-state button{margin-left:8px;color:var(--vp-c-brand-1)}
.load-more{text-align:center;padding:26px 0;color:var(--vp-c-text-3);font-size:12px;min-height:72px}.load-more button{border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg-soft);padding:8px 18px;color:var(--vp-c-text-1);font-size:13px}.load-more button:hover{border-color:var(--vp-c-brand-1);color:var(--vp-c-brand-1)}
.visually-hidden{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(min-width:960px){.player-profiles{padding-top:80px}}
@media(max-width:1050px){.player-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){.player-profiles{padding:28px 20px 48px}.profiles-header{align-items:start;flex-direction:column;gap:8px;margin-bottom:22px}.profiles-header h1{font-size:26px}.profiles-controls{gap:10px}.player-grid{grid-template-columns:1fr}.player-card{padding:13px}.avatar{width:50px;height:50px}.avatar img,.avatar svg{width:44px;height:44px}}
@media(prefers-reduced-motion:reduce){.player-card{transition:none}}
</style>
