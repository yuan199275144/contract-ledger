<template>
  <section class="folio-deck" aria-label="合同封面浏览" :tabindex="records.length > 1 ? 0 : -1" @keydown="handleKey">
    <div ref="stage" class="fan-stage css-mode" @pointermove="tilt" @pointerleave="resetTilt">
      <template v-if="selected">
        <div class="fan-ground" aria-hidden="true"></div>
        <div class="fan-track">
          <button
            v-for="(slab, index) in slabs" :key="slab.hero ? 'summary' : slab.record.id"
            type="button" class="doc-card fan-card folio-cover"
            :class="{ 'is-hero': slab.hero, 'is-selected': !slab.hero && slab.active, 'accent-green': !slab.hero && slab.active }"
            :style="poses[index]" :data-slot="index" :aria-current="!slab.hero && slab.active ? 'true' : undefined"
            :aria-label="(slab.hero || slab.active ? '打开' : '选择') + slab.record.title"
            :tabindex="slab.hero ? 0 : -1" :title="slab.record.title"
            @click="emit(slab.hero || slab.active ? 'open' : 'select', slab.record.id)"
          >
            <span class="doc-slab">
              <span class="doc-face">
                <span class="doc-sheen" aria-hidden="true"></span>
                <span v-if="slab.hero" class="doc-hero">
                  <span class="hero-head"><span class="hero-title">{{ slab.record.title }}</span><span class="hero-go" aria-hidden="true">→</span></span>
                  <span v-if="slab.record.number" class="hero-sub">{{ slab.record.number }}</span>
                  <span class="hero-metric"><b :style="{ fontSize: metricFont }">{{ slab.record.amount || slab.record.due || '—' }}</b></span>
                  <span class="hero-cap">{{ slab.record.amount ? '签约金额' : '到期日期' }}</span>
                </span>
                <template v-else>
                  <span class="doc-page" aria-hidden="true">
                    <span class="page-head" :style="{ width: (52 + slab.record.title.length % 4 * 9) + '%' }"></span>
                    <span class="page-lines">
                      <span v-for="([a,b], line) in lines" :key="line" class="pl-row">
                        <i :style="{ width: a + '%' }"></i><i :style="{ width: b + '%' }"></i>
                      </span>
                    </span>
                  </span>
                  <span class="doc-people"><b>{{ slab.record.category || slab.record.status }}</b></span>
                  <span class="doc-label">{{ slab.record.title }}</span>
                </template>
              </span>
              <span class="doc-back" aria-hidden="true"></span>
              <span v-for="face in sides" :key="face" :class="['doc-side','side-' + face]" aria-hidden="true"></span>
            </span>
          </button>
        </div>
      </template>
      <span v-else class="folio-empty">暂无合同</span>
    </div>
    <div v-if="selected" class="folio-pager">
      <button type="button" aria-label="上一张合同" :disabled="records.length < 2" @click="step(-1)"><span aria-hidden="true">‹</span></button>
      <span class="folio-count" role="status" :aria-label="`第 ${current + 1} 份，共 ${records.length} 份`">
        <b>{{ pad(current + 1) }}</b> / {{ pad(records.length) }}
      </span>
      <button type="button" aria-label="下一张合同" :disabled="records.length < 2" @click="step(1)"><span aria-hidden="true">›</span></button>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps({
  records: { type: Array, required: true },
  selectedId: { type: Number, default: null }
})
const emit = defineEmits(['select', 'open'])
const stage = ref(null)
const size = ref({ width: 600, height: 380 })
const sides = ['l', 'r', 't', 'b']
const lines = [[58, 34], [46, 44], [62, 26], [38, 52], [54, 36], [42, 48]]
const current = computed(() => Math.max(0, props.records.findIndex(record => record.id === props.selectedId)))
const selected = computed(() => props.records[current.value])
const metricFont = computed(() => {
  const value = selected.value?.amount || selected.value?.due || ''
  return Math.min(40, 290 / Math.max(1, value.length)) + 'px'
})
const pad = value => String(value).padStart(2, '0')
const slabs = computed(() => {
  if (!selected.value) return []
  // Keep the rack readable as the ledger grows. Paging still covers every record.
  const start = Math.min(Math.floor(current.value / 9) * 9, Math.max(0, props.records.length - 9))
  const page = props.records.slice(start, start + 9)
  const rack = page.length > 2 ? [...page.slice(-2), ...page.slice(0, -2)] : page
  return [
    { hero: true, active: false, record: selected.value },
    ...rack.map(record => ({ hero: false, active: record.id === selected.value.id, record }))
  ]
})

// Original OMP long-lens geometry: 248×208 summary, 204×236 files, a common −8° pitch.
const poses = computed(() => {
  const { width, height } = size.value
  const strip = slabs.value
  const deckWidth = 204 * Math.cos(66 * Math.PI / 180)
  const heroWidth = 248 * Math.cos(28 * Math.PI / 180)
  const stepWidth = deckWidth * 0.58
  const span = heroWidth + stepWidth * Math.max(0, strip.length - 2) + deckWidth / 2
  const scale = Math.max(0.30, Math.min((width - Math.min(44, width * .085)) / span, height * .60 / 236, 1.45))
  const stepX = stepWidth * scale
  const heroX = (width - span * scale) / 2 + heroWidth * scale / 2
  const deckX = heroX + heroWidth * scale / 2
  const active = strip.findIndex(slab => slab.active)
  return strip.map((slab, i) => {
    const rank = Math.max(0, i - 1)
    const distance = i - active
    const part = !slab.hero && distance && Math.abs(distance) <= 2.5 ? .34 / distance : 0
    const x = slab.hero ? heroX : deckX + stepX * (rank + part + (slab.active ? .62 : 0))
    const y = height * .495 + (slab.hero ? -30 : 8 + rank * 1.2) * scale - (slab.active ? 22 : 0)
    const z = slab.hero ? 56 : -rank * 9 + (slab.active ? 120 : 0)
    return {
      '--x': x + 'px', '--y': y + 'px', '--z': z + 'px', '--yaw': (slab.hero ? 28 : slab.active ? 44 : 66) + 'deg',
      '--scale': scale * (slab.active ? 1.1 : 1), '--delay': -i * .55 + 's', zIndex: 1000 + z
    }
  })
})

let resizeObserver
onMounted(() => {
  resizeObserver = new ResizeObserver(([entry]) => { size.value = { width: entry.contentRect.width, height: entry.contentRect.height } })
  resizeObserver.observe(stage.value)
})
onBeforeUnmount(() => resizeObserver?.disconnect())

function tilt(event) {
  if (event.pointerType !== 'mouse') return
  const rect = stage.value.getBoundingClientRect()
  const x = ((event.clientX - rect.left) / rect.width - .5) * 2
  const y = ((event.clientY - rect.top) / rect.height - .5) * 2
  stage.value.style.setProperty('--tilt-y', (x * 3.5) + 'deg')
  stage.value.style.setProperty('--tilt-x', (-y * 2.2) + 'deg')
}
function resetTilt() {
  stage.value.style.removeProperty('--tilt-y')
  stage.value.style.removeProperty('--tilt-x')
}
function step(offset) {
  if (props.records.length > 1) emit('select', props.records[(current.value + offset + props.records.length) % props.records.length].id)
}
function handleKey(event) {
  if (props.records.length < 2 || event.altKey || event.ctrlKey || event.metaKey) return
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault()
    event.stopPropagation()
    step(event.key === 'ArrowRight' ? 1 : -1)
  }
}
</script>

<style scoped src="./contract-deck.css"></style>
