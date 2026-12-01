<template>
  <section class="folio-deck" aria-label="合同封面浏览" :tabindex="records.length ? 0 : -1">
    <div ref="stage" class="fan-stage css-mode"
      @pointermove="movePointer" @pointerdown="startDrag" @pointerup="endDrag" @pointercancel="cancelDrag"
      @pointerleave="leaveStage" @click="activate" @wheel="wheel">
      <template v-if="records.length">
        <div class="fan-ground" aria-hidden="true"></div>
        <div class="fan-track">
          <button v-for="(record, i) in slabs" :key="record?.id ?? 'summary'" type="button"
            class="doc-card fan-card folio-cover" :data-slot="i"
            :class="{ 'is-hero': i === 0, 'is-selected': i === selectedSlot, 'accent-green': record && record.id === accentId, 'is-hover': i === hover }"
            :aria-current="i === selectedSlot ? 'true' : undefined"
            :aria-label="record ? '选择' + record.title : '查看台账表格'" :tabindex="i === 0 || i === selectedSlot ? 0 : -1">
            <span class="doc-slab">
              <span class="doc-face">
                <span class="doc-sheen" aria-hidden="true"></span>
                <span v-if="!record" class="doc-hero">
                  <span class="hero-head"><span class="hero-title">{{ sample ? '示例档案' : '合同档案' }}</span><span class="hero-go" aria-hidden="true">→</span></span>
                  <span class="hero-sub">档案总览</span>
                  <span class="hero-metric"><b>{{ records.length }}</b><i>份</i></span>
                  <span class="hero-cap">{{ sample ? '本页示例' : '本页合同' }}</span>
                </span>
                <template v-else>
                  <span class="doc-page" aria-hidden="true">
                    <span class="page-head" :style="{ width: (52 + record.title.length % 4 * 9) + '%' }"></span>
                    <span class="page-lines">
                      <span v-for="([a,b], line) in lines" :key="line" class="pl-row"><i :style="{ width: a + '%' }"></i><i :style="{ width: b + '%' }"></i></span>
                    </span>
                  </span>
                  <span class="doc-people"><b>{{ record.category || record.status }}</b></span>
                  <span class="doc-label">{{ record.title }}</span>
                </template>
              </span>
              <span class="doc-back" aria-hidden="true"></span>
              <span v-for="face in sides" :key="face" :class="['doc-side','side-' + face]" aria-hidden="true"></span>
            </span>
          </button>
        </div>
        <span ref="tip" class="card-tip" role="tooltip" :hidden="!hoverRecord">{{ tipText }}</span>
      </template>
      <span v-else class="folio-empty">暂无合同</span>
    </div>
    <div v-if="records.length" class="folio-pager">
      <button type="button" aria-label="上一张合同" :disabled="current === 0" @click="step(-1)"><span aria-hidden="true">‹</span></button>
      <span class="folio-count" role="status" :aria-label="`第 ${current + 1} 份，共 ${records.length} 份`">
        <b>{{ pad(current + 1) }}</b> / {{ pad(records.length) }}
      </span>
      <button type="button" aria-label="下一张合同" :disabled="current === records.length - 1" @click="step(1)"><span aria-hidden="true">›</span></button>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  records: { type: Array, required: true },
  selectedId: { type: Number, default: null },
  sample: { type: Boolean, default: false }
})
const emit = defineEmits(['select', 'overview'])
const stage = ref(null)
const tip = ref(null)
const hover = ref(-1)
const lines = [[58, 34], [46, 44], [62, 26], [38, 52], [54, 36], [42, 48]]
const sides = ['l','r','t','b']
const pad = value => String(value).padStart(2, '0')
const current = computed(() => Math.max(0, props.records.findIndex(record => record.id === props.selectedId)))
const start = computed(() => Math.min(Math.floor(current.value / 9) * 9, Math.max(0, props.records.length - 9)))
const slabs = computed(() => props.records.length ? [null, ...props.records.slice(start.value, start.value + 9)] : [])
const selectedSlot = computed(() => current.value - start.value + 1)
const hoverRecord = computed(() => slabs.value[hover.value])
const tipText = computed(() => {
  const r = hoverRecord.value
  return r ? [r.category, r.status, r.party, r.due].filter(Boolean).join(' · ') : ''
})
const accentId = computed(() => {
  const now = new Date()
  const today = [now.getFullYear(),pad(now.getMonth() + 1),pad(now.getDate())].join('-')
  let nearest = null
  for (const r of props.records) {
    if (['active','生效中'].includes(r.status) && r.due >= today && (!nearest || r.due < nearest.due)) nearest = r
  }
  return nearest?.id
})

const DEG = Math.PI / 180
const PERSPECTIVE = 5200
const layout = { width: 0, height: 0, scale: 1, step: 0, heroX: 0, deckX: 0 }
let cards = [], frame = 0, previousTime = 0, time = 0, cursor = 1
let tiltX = 0, tiltY = 0, aimX = 0, aimY = 0
const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
let resizeObserver
const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n))

// The same pose and ray-plane inverse drive painting, hit testing and the tip anchor.
function poseAt(i, hoverAmt, focusAmt, part = true) {
  const hero = i === 0, rank = Math.max(0, i - 1)
  let x = hero ? layout.heroX : layout.deckX + rank * layout.step + focusAmt * .62 * layout.step
  const d = i - cursor
  if (!hero && part && Math.abs(d) > .5 && Math.abs(d) <= 2.5) x += .34 / d * layout.step
  const drift = motion.matches ? 0 : Math.sin(time * .5 + i * .55) * 1.6
  const y = layout.height * .495 + drift + (hero ? -30 : 8 + rank * 1.2) * layout.scale - hoverAmt * 8 - focusAmt * 22
  const z = (hero ? 56 : -rank * 9) + hoverAmt * 26 + focusAmt * 120
  const yaw = (hero ? 28 : 66) - hoverAmt * 6 - focusAmt * 22 + tiltY * 3.5 + (motion.matches ? 0 : Math.sin(time * .18) * .5)
  const pitch = -8 + tiltX * 2.2 + (motion.matches ? 0 : Math.sin(time * .22) * .3)
  return { x,y,z,yaw,pitch, scale: layout.scale * (1 + hoverAmt * .03 + focusAmt * .1),
    cosY: Math.cos(yaw * DEG), sinY: Math.sin(yaw * DEG), cosX: Math.cos(pitch * DEG), sinX: Math.sin(pitch * DEG) }
}
function project(p, px, py) {
  const x = px * p.cosY
  const z = -px * p.sinY
  const y = py * p.cosX - z * p.sinX
  const depth = py * p.sinX + z * p.cosX + p.z
  const ratio = PERSPECTIVE / Math.max(240, PERSPECTIVE - depth)
  return { x: (x + p.x - layout.width / 2) * ratio + layout.width / 2,
           y: (y + p.y - layout.height / 2) * ratio + layout.height / 2 }
}
function depthAt(card, sx, sy) {
  const p = card.pose
  if (!p) return null
  const a = p.cosY, b = p.sinY * p.sinX, c = p.cosX, d = -p.sinY * p.cosX, e = p.sinX
  const m00 = -sx*d - PERSPECTIVE*a, m01 = -sx*e
  const m10 = -sy*d - PERSPECTIVE*b, m11 = -sy*e - PERSPECTIVE*c
  const det = m00*m11 - m01*m10
  if (Math.abs(det) < .000001) return null
  const r0 = PERSPECTIVE * (p.x - layout.width / 2) - sx * (PERSPECTIVE - p.z)
  const r1 = PERSPECTIVE * (p.y - layout.height / 2) - sy * (PERSPECTIVE - p.z)
  const px = (r0*m11 - m01*r1)/det, py = (m00*r1 - r0*m10)/det
  if (Math.abs(px) > card.width * p.scale / 2 || Math.abs(py) > card.height * p.scale / 2) return null
  return d * px + e * py + p.z
}
function pickAt(event) {
  const rect = stage.value.getBoundingClientRect()
  const sx = event.clientX - rect.left - layout.width/2, sy = event.clientY - rect.top - layout.height/2
  let best = -1, bestDepth = -Infinity
  cards.forEach((card, i) => {
    const depth = depthAt(card,sx,sy)
    if (depth != null && depth > bestDepth) { best = i; bestDepth = depth }
  })
  return best
}
function measure() {
  const rect = stage.value.getBoundingClientRect()
  layout.width = rect.width; layout.height = rect.height
  const hw = 248 * Math.cos(28 * DEG), dw = 204 * Math.cos(66 * DEG)
  const n = Math.max(3, cards.length)
  const span = hw + dw * .58 * (n - 2) + dw / 2
  layout.scale = clamp(Math.min(rect.height * .6 / 236, (rect.width - 44) / span), .30, 1.45)
  layout.step = dw * layout.scale * .58
  layout.heroX = (rect.width - span * layout.scale) / 2 + hw * layout.scale / 2
  layout.deckX = layout.heroX + hw * layout.scale / 2
  for (let pass=0; cards.length && pass<2; pass++) {
    let left=Infinity, right=-Infinity
    cards.forEach((card,i) => {
      const p=poseAt(i,0,0,false), w=card.width*p.scale/2, h=card.height*p.scale/2
      for (const px of [-w,w]) for (const py of [-h,h]) {
        const {x}=project(p,px,py)
        left=Math.min(left,x); right=Math.max(right,x)
      }
    })
    const shift=(rect.width - (right-left))/2 - left - rect.width*.02
    layout.heroX+=shift; layout.deckX+=shift
  }
}
function syncCards() {
  if (!stage.value) return
  const old = new Map(cards.map(c => [c.el,c]))
  cards = [...stage.value.querySelectorAll('.fan-card')].map((el,i) =>
    old.get(el) || { el, width:i?204:248, height:i?236:208, hover:0, focus:0, pose:null })
  hover.value = -1
  hoverPoint = null
  cursor = selectedSlot.value
  measure()
}
function draw(now) {
  const dt = previousTime ? Math.min(6,(now-previousTime)*.06) : 1
  previousTime = now
  time += dt*.0165
  const ease = base => motion.matches ? 1 : 1 - Math.pow(base,dt)
  tiltX += ((motion.matches?0:aimX)-tiltX)*ease(.84)
  tiltY += ((motion.matches?0:aimY)-tiltY)*ease(.84)
  cursor += (selectedSlot.value-cursor)*ease(.89)
  cards.forEach((card,i) => {
    card.hover += ((i===hover.value?1:0)-card.hover)*ease(.82)
    card.focus += ((i===selectedSlot.value?1:0)-card.focus)*ease(.89)
    const p=card.pose=poseAt(i,card.hover,card.focus)
    const emph=Math.max(card.hover,card.focus)
    card.el.style.transform = `translate(-50%, -50%) translate3d(${p.x.toFixed(2)}px, ${p.y.toFixed(2)}px, ${p.z.toFixed(2)}px) rotateX(${p.pitch.toFixed(2)}deg) rotateY(${p.yaw.toFixed(2)}deg) scale(${p.scale.toFixed(3)})`
    card.el.style.zIndex = Math.round(1000+p.z)
    card.el.style.filter = `drop-shadow(0 0 5px rgba(226,238,252,${(.1+emph*.12).toFixed(2)})) drop-shadow(${(10+i*.8).toFixed(1)}px ${(14+emph*8).toFixed(1)}px ${16+i}px rgba(0,0,0,${(.34+emph*.12).toFixed(2)}))`
  })
  if (hoverRecord.value && tip.value && cards[hover.value]?.pose) {
    const card=cards[hover.value], p=card.pose, y=-card.height*p.scale/2, x=card.width*p.scale/2
    const left=project(p,-x,y), right=project(p,x,y)
    tip.value.style.left = (left.x+right.x)/2 + 'px'
    tip.value.style.top = Math.min(left.y,right.y) + 'px'
  }
  frame = requestAnimationFrame(draw)
}

function choose(index) {
  const target=clamp(index,0,props.records.length-1)
  if (props.records[target] && target !== current.value) emit('select',props.records[target].id)
}
function step(delta) { choose(current.value+delta) }

let hoverPoint = null
let drag = null
let pendingButton = null
let wheelAcc = 0
function startDrag(event) {
  if (event.button !== 0 || !event.isPrimary || drag) return
  // A card can move under a stationary pointer while the hover animation settles.
  const samePoint = event.pointerType !== 'touch' && hoverPoint?.pointer === event.pointerId
    && hoverPoint.x === event.clientX && hoverPoint.y === event.clientY
  const slot = samePoint && hover.value >= 0 ? hover.value : pickAt(event)
  pendingButton = null
  drag = { pointer: event.pointerId, x: event.clientX, y: event.clientY, steps: 0,
    moved: false, button: cards[slot]?.el }
  stage.value.setPointerCapture(event.pointerId)
}
function beyondTap(event) {
  return Math.hypot(event.clientX - drag.x, event.clientY - drag.y) > 6
}
function movePointer(event) {
  const rect=stage.value.getBoundingClientRect()
  aimX=clamp(((event.clientY-rect.top)/rect.height-.5)*.9,-1,1)
  aimY=clamp(((event.clientX-rect.left)/rect.width-.5)*.9,-1,1)
  if (drag && event.pointerId===drag.pointer) {
    if (beyondTap(event)) drag.moved = true
    const steps=-Math.round((event.clientX-drag.x)/Math.max(24,layout.step*.6))
    if (steps!==drag.steps) { step(steps-drag.steps); drag.steps=steps }
  } else if (event.pointerType !== 'touch') {
    hover.value=pickAt(event)
    hoverPoint = { pointer: event.pointerId, x: event.clientX, y: event.clientY }
  }
}
function leaveStage() { aimX=0; aimY=0; hover.value=-1; hoverPoint=null }
function endDrag(event) {
  if (!drag || drag.pointer!==event.pointerId) return
  pendingButton = !drag.moved && !beyondTap(event) ? drag.button : null
  if (stage.value.hasPointerCapture(event.pointerId)) stage.value.releasePointerCapture(event.pointerId)
  drag=null
  if (event.pointerType==='touch') leaveStage()
}
function cancelDrag(event) {
  if (!drag || drag.pointer !== event.pointerId) return
  endDrag(event)
  pendingButton = null
  leaveStage()
}
function activate(event) {
  const button = event.detail === 0 ? event.target.closest('.fan-card') : pendingButton
  pendingButton = null
  if (!button || !stage.value.contains(button)) return
  const i = Number(button.dataset.slot)
  if (i===0) emit('overview')
  else if (i>0 && slabs.value[i]) choose(start.value+i-1)
}
function wheel(event) {
  if (event.ctrlKey || props.records.length<2) return
  event.preventDefault()
  const delta=event.deltaY+event.deltaX
  if (!delta) return
  if (Math.sign(delta)!==Math.sign(wheelAcc)) wheelAcc=0
  wheelAcc+=delta
  if (Math.abs(wheelAcc)>=90) { step(wheelAcc>0?1:-1); wheelAcc=0 }
}
function handleKey(event) {
  if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || !props.records.length) return
  if (event.target.closest?.('input,textarea,select,[contenteditable="true"],[role="combobox"],[role="dialog"],.el-popper')) return
  if ([...document.querySelectorAll('[role="dialog"]')].some(el=>el.getClientRects().length)) return
  if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return
  event.preventDefault()
  if (event.key==='Home') choose(0)
  else if (event.key==='End') choose(props.records.length-1)
  else step(event.key==='ArrowRight'?1:-1)
}
watch(() => slabs.value.map(r => r?.id ?? 'hero').join('/'), syncCards, {flush:'post'})
onMounted(() => {
  syncCards()
  resizeObserver=new ResizeObserver(measure)
  resizeObserver.observe(stage.value)
  window.addEventListener('keydown',handleKey)
  frame=requestAnimationFrame(draw)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  resizeObserver?.disconnect()
  window.removeEventListener('keydown',handleKey)
})
</script>

<style scoped src="./contract-deck.css"></style>
