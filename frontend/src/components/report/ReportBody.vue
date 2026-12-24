<script setup>
import { computed, nextTick, ref, useId } from 'vue'
import { BookOpen, X } from '@lucide/vue'
import MarkdownIt from 'markdown-it'

const props = defineProps({
  content: { type: String, required: true },
  sources: { type: Array, default: () => [] },
})

const sourceLinks = computed(() => new Map(
  (props.sources ?? []).map(source => [source.index, sourceUrl(source)]),
))
const referenceDialog = ref(null)
const selectedReference = ref(null)
const referenceTitleId = useId()

const markdown = new MarkdownIt({ html: false })
markdown.core.ruler.after('inline', 'report_citations', (state) => {
  for (const block of state.tokens) {
    let inLink = false
    for (const token of block.children ?? []) {
      if (token.type === 'link_open' || token.type === 'link_close') inLink = token.type === 'link_open'
      if (token.type === 'text' && !inLink) token.meta = { reportText: true }
    }
  }
})
markdown.renderer.rules.text = (tokens, index, options, env) => {
  const token = tokens[index]
  const text = markdown.utils.escapeHtml(token.content)
  if (!token.meta?.reportText) return text
  return text.replace(/\[([1-9][0-9]{0,8})\]/g, (match, number) => {
    return env.sourceLinks.get(Number(number))
      ? `<button type="button" class="link link-info" data-reference-index="${number}" aria-haspopup="dialog" aria-label="查看参考文献 ${number}">[${number}]</button>`
      : match
  })
}
const renderedContent = computed(() => markdown.render(props.content, { sourceLinks: sourceLinks.value }))

function sourceUrl(source) {
  try {
    const url = new URL(source.url)
    if (['http:', 'https:'].includes(url.protocol) && !url.username && !url.password) return url.href
  } catch {
    // 旧报告可能含有不可用链接。
  }
  return null
}

async function openReference(event) {
  const button = event.target.closest('button[data-reference-index]')
  if (!button) return
  const index = Number(button.dataset.referenceIndex)
  const source = props.sources?.find(item => item.index === index)
  const url = sourceLinks.value.get(index)
  if (!source || !url) return

  selectedReference.value = { title: source.title, url }
  await nextTick()
  const dialog = referenceDialog.value
  if (dialog && !dialog.open) dialog.showModal()
}
</script>

<template>
  <div>
    <div class="report-content leading-relaxed wrap-break-word" v-html="renderedContent" @click="openReference"></div>

    <section v-if="sources?.length" class="mt-6 border-t border-base-200 pt-4">
      <h3 class="mb-2 flex items-center gap-1.5 text-sm font-semibold"><BookOpen class="h-4 w-4" /> 参考文献</h3>
      <ul class="space-y-2 text-sm">
        <li v-for="source in sources" :key="source.index">
          <a v-if="sourceLinks.get(source.index)" :href="sourceLinks.get(source.index)" target="_blank" rel="noopener noreferrer"
            class="link link-info wrap-break-word">
            [{{ source.index }}] {{ source.title }}
          </a>
          <span v-else>[{{ source.index }}] {{ source.title }}</span>
        </li>
      </ul>
    </section>

    <dialog ref="referenceDialog" class="modal" :aria-labelledby="referenceTitleId">
      <div v-if="selectedReference" class="modal-box">
        <form method="dialog">
          <button type="submit" class="btn btn-ghost btn-sm btn-circle absolute right-3 top-3" aria-label="关闭参考文献">
            <X class="h-4 w-4" />
          </button>
        </form>
        <h3 :id="referenceTitleId" class="pr-8 font-semibold wrap-break-word">{{ selectedReference.title }}</h3>
        <a :href="selectedReference.url" target="_blank" rel="noopener noreferrer" class="link link-info mt-4 inline-block text-sm">跳转原文</a>
      </div>
    </dialog>
  </div>
</template>

<style scoped>
.report-content :deep(p) { margin: 0.6rem 0; line-height: 1.8; }
.report-content :deep(h1) { font-size: 1.4rem; font-weight: 700; margin: 1.2rem 0 0.8rem; }
.report-content :deep(h2) { font-size: 1.15rem; font-weight: 600; margin: 1.2rem 0 0.6rem; border-bottom: 1px solid var(--color-base-300); padding-bottom: 0.3rem; }
.report-content :deep(h3) { font-size: 1rem; font-weight: 600; margin: 1rem 0 0.4rem; }
.report-content :deep(h4) { font-size: 0.95rem; font-weight: 600; margin: 0.8rem 0 0.3rem; }
.report-content :deep(table) { width: 100%; border-collapse: collapse; margin: 0.8rem 0; font-size: 0.9rem; }
.report-content :deep(th), .report-content :deep(td) { padding: 0.5rem 0.75rem; border: 1px solid var(--color-base-300); }
.report-content :deep(th), .report-content :deep(tr:nth-child(even) td) { background: var(--color-base-200); }
.report-content :deep(hr) { margin: 1.2rem 0; border-color: var(--color-base-300); }
.report-content :deep(ul), .report-content :deep(ol) { margin: 0.4rem 0 0.4rem 1.5rem; }
.report-content :deep(ul) { list-style-type: disc; }
.report-content :deep(ol) { list-style-type: decimal; }
.report-content :deep(li) { margin: 0.2rem 0; line-height: 1.7; }
.report-content :deep(blockquote) { border-left: 3px solid var(--color-base-300); padding-left: 0.8rem; margin: 0.6rem 0; }
</style>
