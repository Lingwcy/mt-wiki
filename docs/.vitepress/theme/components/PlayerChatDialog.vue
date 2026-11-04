<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { withBase } from 'vitepress'

const props = defineProps({ player: { type: Object, default: null } })
const emit = defineEmits(['close'])
const dialog = ref(null)
const dateStrip = ref(null)
const days = ref({})
const selectedDate = ref('')
const loading = ref(false)
const error = ref('')
let requestId = 0
let controller

const dates = computed(() => Object.keys(days.value).sort().reverse())
const messages = computed(() => days.value[selectedDate.value] || [])
const total = computed(() => Object.values(days.value).reduce((sum, records) => sum + records.length, 0))
const months = computed(() => [...new Set(dates.value.map(date => date.slice(0, 7)))])
const selectedMonth = computed(() => selectedDate.value.slice(0, 7))
const monthIndex = computed(() => months.value.indexOf(selectedMonth.value))
const monthDates = computed(() => dates.value.filter(date => date.startsWith(selectedMonth.value + '-')))
const monthLabel = computed(() => {
  const [year, month] = selectedMonth.value.split('-')
  return year + ' 年 ' + Number(month) + ' 月'
})
const changeMonth = direction => {
  const index = monthIndex.value + direction
  if (index < 0 || index >= months.value.length) return
  selectedDate.value = dates.value.find(date => date.startsWith(months.value[index] + '-')) || selectedDate.value
}
const activity = count => count >= 50 ? 'hot' : count >= 15 ? 'active' : 'quiet'
watch(selectedMonth, async () => {
  await nextTick()
  if (dateStrip.value) dateStrip.value.scrollLeft = 0
})
const archiveLink = computed(() => withBase('/pages/chat/' + selectedDate.value + '.html'))

watch(() => props.player, async player => {
  requestId++
  const id = requestId
  controller?.abort()
  if (!player) {
    if (dialog.value?.open) dialog.value.close()
    return
  }
  days.value = {}
  selectedDate.value = ''
  error.value = ''
  loading.value = true
  await nextTick()
  if (id !== requestId) return
  if (dialog.value && !dialog.value.open) dialog.value.showModal()
  controller = new AbortController()
  try {
    const file = encodeURIComponent(player.name.toLowerCase()) + '.json'
    const response = await fetch(withBase('/player-chat/' + file), { signal: controller.signal })
    if (!response.ok) throw new Error('聊天记录加载失败')
    const data = await response.json()
    if (id !== requestId) return
    if (data.name.toLowerCase() !== player.name.toLowerCase() || !data.days || typeof data.days !== 'object') {
      throw new Error('聊天记录格式不正确')
    }
    days.value = data.days
    selectedDate.value = dates.value[0] || ''
  } catch (e) {
    if (id === requestId && e.name !== 'AbortError') error.value = '加载失败，请稍后重试。'
  } finally {
    if (id === requestId) loading.value = false
  }
})
const close = () => emit('close')
const backdropClick = event => { if (event.target === dialog.value) close() }
</script>

<template>
  <Teleport to="body">
    <dialog ref="dialog" class="chat-dialog" aria-labelledby="player-chat-title" @close="close" @click="backdropClick">
      <div v-if="player" class="dialog-inner">
        <header class="dialog-header">
          <div>
            <h2 id="player-chat-title">{{ player.name }} 的聊天记录</h2>
            <p>按日期查看已归档的发言</p>
          </div>
          <button type="button" class="close-button" aria-label="关闭" @click="close">×</button>
        </header>
        <div v-if="loading" class="dialog-state" role="status">正在加载聊天记录…</div>
        <div v-else-if="error" class="dialog-state" role="alert">{{ error }}</div>
        <div v-else-if="!dates.length" class="dialog-state">暂未找到这位玩家的聊天记录。</div>
        <template v-else>
          <div class="date-browser">
            <div class="date-heading">
              <div class="month-control">
                <button type="button" class="month-arrow" aria-label="较早的月份" :disabled="monthIndex >= months.length - 1" @click="changeMonth(1)">‹</button>
                <span class="month-label">{{ monthLabel }}</span>
                <button type="button" class="month-arrow" aria-label="较晚的月份" :disabled="monthIndex <= 0" @click="changeMonth(-1)">›</button>
              </div>
              <span class="total-count">共 {{ total.toLocaleString('zh-CN') }} 条发言</span>
            </div>
            <div ref="dateStrip" class="date-strip" role="group" :aria-label="monthLabel + '的聊天日期'">
              <button v-for="date in monthDates" :key="date" type="button"
                class="date-button" :class="[activity(days[date].length), { selected: date === selectedDate }]"
                :aria-pressed="date === selectedDate"
                :aria-label="date + '，' + days[date].length + ' 条发言'"
                @click="selectedDate = date">
                <span class="date-day">{{ Number(date.slice(8)) }}<small>日</small><span v-if="activity(days[date].length) === 'hot'" class="flame" aria-hidden="true">🔥</span></span>
                <span class="date-count">{{ days[date].length }} 条</span>
              </button>
            </div>
          </div>
          <div class="message-list" :key="selectedDate" aria-live="polite">
            <div v-for="(message, index) in messages" :key="index" class="message">
              <time>{{ message[0] }}</time><span>{{ message[1] || '（空消息）' }}</span>
            </div>
          </div>
          <footer class="dialog-footer">
            <span>{{ selectedDate }} · {{ messages.length }} 条</span>
            <a :href="archiveLink">查看当天完整记录 ↗</a>
          </footer>
        </template>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
.chat-dialog{width:min(680px,calc(100% - 32px));max-width:680px;max-height:min(78vh,760px);margin:auto;padding:0;border:1px solid var(--vp-c-divider);border-radius:12px;background:var(--vp-c-bg);color:var(--vp-c-text-1);box-shadow:0 20px 70px #0005;overflow:hidden}
.chat-dialog::backdrop{background:#0009}
.dialog-inner{display:flex;flex-direction:column;max-height:min(78vh,760px)}
.dialog-header{display:flex;justify-content:space-between;align-items:start;gap:16px;padding:22px 24px 18px;border-bottom:1px solid var(--vp-c-divider)}
.dialog-header h2{margin:0;border:0;padding:0;font-size:19px;line-height:1.4}
.dialog-header p{margin:4px 0 0;color:var(--vp-c-text-2);font-size:12px}
.close-button{width:34px;height:34px;flex:none;border-radius:7px;color:var(--vp-c-text-2);font-size:25px;line-height:1}
.close-button:hover{background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.date-browser{padding:16px 24px 15px;border-bottom:1px solid var(--vp-c-divider)}
.date-heading{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}
.month-control{display:flex;align-items:center;gap:8px}.month-label{min-width:110px;text-align:center;font-size:13px;font-weight:650;color:var(--vp-c-text-1)}
.month-arrow{width:28px;height:28px;display:grid;place-items:center;border:1px solid var(--vp-c-divider);border-radius:7px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-2);font-size:20px;line-height:1}
.month-arrow:disabled{opacity:.32;cursor:not-allowed}.month-arrow:not(:disabled):hover{color:var(--vp-c-brand-1);border-color:var(--vp-c-brand-1)}
.total-count{font-size:12px;color:var(--vp-c-text-3);white-space:nowrap}
.date-strip{display:flex;gap:8px;overflow-x:auto;overscroll-behavior-inline:contain;padding:2px 1px 8px;scrollbar-width:thin;scrollbar-color:var(--vp-c-divider) transparent}
.date-button{flex:0 0 68px;display:flex;flex-direction:column;align-items:start;gap:3px;padding:9px 10px;border:1px solid var(--vp-c-divider);border-radius:9px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);text-align:left;transition:transform .2s,border-color .2s,background-color .2s}
.date-button:hover{transform:translateY(-2px);border-color:var(--vp-c-brand-1)}
.date-button.selected{border-color:var(--vp-c-brand-1);background:var(--vp-c-brand-soft);box-shadow:0 0 0 1px var(--vp-c-brand-1)}
.date-button.hot:not(.selected){border-color:#e8784a80;background:color-mix(in srgb,#f27b43 11%,var(--vp-c-bg-soft))}
.date-button.active:not(.selected){border-color:color-mix(in srgb,var(--vp-c-brand-1) 45%,var(--vp-c-divider))}
.date-day{display:flex;align-items:center;gap:2px;white-space:nowrap;font-weight:700;font-size:17px;line-height:1.25;font-variant-numeric:tabular-nums}.date-day small{font-size:10px;font-weight:500;color:var(--vp-c-text-2)}
.date-count{font-size:11px;color:var(--vp-c-text-2);white-space:nowrap}.flame{font-size:12px;margin-left:1px}
.date-button.hot .date-count{color:#d9683e}.date-button.hot .flame{display:inline-block;animation:flame-glow 1.8s ease-in-out infinite alternate;transform-origin:bottom center}@keyframes flame-glow{from{transform:scale(.95);filter:drop-shadow(0 0 0 transparent)}to{transform:scale(1.12);filter:drop-shadow(0 0 4px #ff874baa)}}.date-button:focus-visible,.month-arrow:focus-visible,.close-button:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}
.message-list{overflow-y:auto;overscroll-behavior:contain;padding:5px 24px;min-height:120px}
.message{display:grid;grid-template-columns:72px minmax(0,1fr);gap:12px;padding:10px 0;border-bottom:1px solid var(--vp-c-divider);font-size:13px;line-height:1.6}
.message:last-child{border-bottom:0}.message time{color:var(--vp-c-text-3);font-variant-numeric:tabular-nums}.message span{white-space:pre-wrap;overflow-wrap:anywhere}
.dialog-footer{display:flex;justify-content:space-between;gap:12px;padding:14px 24px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}
.dialog-footer a{color:var(--vp-c-brand-1);text-decoration:none}.dialog-footer a:hover{text-decoration:underline}
.dialog-state{padding:65px 24px;text-align:center;color:var(--vp-c-text-2);font-size:14px}
@media(max-width:640px){.dialog-header{padding:18px}.date-browser{padding:12px 18px}.month-control{gap:4px}.month-label{min-width:92px}.date-button{flex-basis:62px}.message-list{padding:4px 18px}.dialog-footer{padding:12px 18px}.message{grid-template-columns:64px minmax(0,1fr);gap:8px}}
@media(prefers-reduced-motion:reduce){.date-button{transition:none}.date-button:hover{transform:none}.date-button.hot .flame{animation:none}}
</style>
