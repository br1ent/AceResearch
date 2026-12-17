<script setup>
import { ref, onMounted, computed } from 'vue'
import { FileText, Trash2, Loader2, BookOpen, X, Clock, ChevronLeft, ChevronRight, Search, Share2, Undo2 } from '@lucide/vue'
import http from '@/js/http/api.js'
import { marked } from 'marked'

const reports = ref([])
const loading = ref(true)
const showModal = ref(false)
const currentReport = ref(null)
const publishingId = ref(null)
const showDeleteModal = ref(false)
const deletingReport = ref(null)
const isDeleting = ref(false)

function openDeleteModal(report, event) {
  event.stopPropagation()
  deletingReport.value = report
  showDeleteModal.value = true
}

function closeDeleteModal() {
  showDeleteModal.value = false
  deletingReport.value = null
}

async function confirmDelete() {
  if (!deletingReport.value) return
  isDeleting.value = true
  try {
    const res = await http.delete(`/api/reports/${deletingReport.value.id}`)
    if (res.data?.success) {
      reports.value = reports.value.filter(r => r.id !== deletingReport.value.id)
      if (page.value > totalPages.value) page.value = Math.max(1, totalPages.value)
      closeDeleteModal()
    }
  } catch (e) { console.error('删除报告失败', e) }
  finally {
    isDeleting.value = false
  }
}

// 发布 / 取消发布到报告广场
async function toggleShare(report, event) {
  event.stopPropagation()
  publishingId.value = report.id
  try {
    if (report.shared) {
      const res = await http.delete(`/api/plaza/publish/${report.id}`)
      if (res.data?.success) { report.shared = false; report.share_id = null }
    } else {
      const res = await http.post(`/api/plaza/publish/${report.id}`)
      if (res.data?.success) { report.shared = true; report.share_id = res.data.data.share_id }
    }
  } catch (e) { console.error('发布操作失败', e) }
  finally { publishingId.value = null }
}
const searchText = ref('')

// 搜索过滤
const filteredReports = computed(() => {
  const q = searchText.value.trim().toLowerCase()
  if (!q) return reports.value
  return reports.value.filter(r => r.title.toLowerCase().includes(q))
})

// 分页
const page = ref(1)
const perPage = 10
const maxPageButtons = 5
const totalPages = computed(() => Math.max(1, Math.ceil(filteredReports.value.length / perPage)))
const pagedReports = computed(() => {
  const start = (page.value - 1) * perPage
  return filteredReports.value.slice(start, start + perPage)
})
const pageRange = computed(() => {
  const total = totalPages.value
  const half = Math.floor(maxPageButtons / 2)
  let s = Math.max(1, page.value - half)
  let e = Math.min(total, s + maxPageButtons - 1)
  if (e - s + 1 < maxPageButtons) s = Math.max(1, e - maxPageButtons + 1)
  const pages = []
  for (let i = s; i <= e; i++) pages.push(i)
  return pages
})

onMounted(fetchReports)

async function fetchReports() {
  loading.value = true
  try {
    const res = await http.get('/api/reports')
    if (res.data?.success) reports.value = res.data.data
  } catch (e) { console.error('获取报告列表失败', e) }
  finally { loading.value = false }
}

async function viewReport(report) {
  try {
    const res = await http.get(`/api/reports/${report.id}`)
    if (res.data?.success) {
      currentReport.value = res.data.data
      showModal.value = true
    }
  } catch (e) { console.error('获取报告详情失败', e) }
}

function closeModal() {
  showModal.value = false
  currentReport.value = null
}

function formatTime(isoStr) {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
}

function statusBadge(status) {
  if (status === 'completed') return 'bg-success/10 text-success'
  if (['generating','planning','awaiting_confirm'].includes(status)) return 'bg-info/10 text-info'
  return 'bg-warning/10 text-warning'
}
</script>

<template>
  <main class="flex-1 px-5 py-8 max-w-4xl mx-auto w-full">
    <h1 class="text-2xl font-semibold mb-4 flex items-center gap-2">
      <FileText class="w-6 h-6" /> 我的报告
      <span v-if="reports.length" class="text-sm font-normal text-base-content/40">共 {{ reports.length }} 篇</span>
    </h1>

    <div class="relative mb-4" v-if="reports.length > 0 || searchText">
      <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-base-content/40" />
      <input v-model="searchText" type="text" class="input input-bordered w-full pl-10" placeholder="搜索报告标题..." @input="page = 1" />
    </div>

    <div v-if="loading" class="flex justify-center py-16"><Loader2 class="w-6 h-6 animate-spin text-base-content/40" /></div>

    <div v-else-if="reports.length === 0" class="text-center py-16 text-base-content/40">
      <FileText class="w-12 h-12 mx-auto mb-3 opacity-30" />
      <p>暂无报告，进入研究模式发起研究后可查看报告</p>
    </div>

    <template v-else>
      <div v-if="filteredReports.length === 0" class="text-center py-8 text-base-content/40">
        <p>没有匹配 "{{ searchText }}" 的报告</p>
      </div>
      <template v-else>
        <div class="flex flex-col gap-3">
          <div v-for="report in pagedReports" :key="report.id"
            class="card bg-base-100 shadow-sm border border-base-200 hover:shadow-md transition-shadow cursor-pointer"
            @click="viewReport(report)">
            <div class="card-body py-3 px-5">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3 min-w-0 flex-1">
                  <BookOpen class="w-5 h-5 shrink-0 text-info" />
                  <div class="min-w-0 flex-1">
                    <p class="font-medium truncate">{{ report.title }}</p>
                    <p class="text-xs text-base-content/40 flex items-center gap-1 mt-0.5"><Clock class="w-3 h-3" /> {{ formatTime(report.created_at) }}</p>
                  </div>
                </div>
                <span class="text-xs px-2 py-0.5 rounded-full shrink-0 ml-3" :class="statusBadge(report.status)">
                  {{ report.status === 'completed' ? '已完成' : report.status }}
                </span>
                <button class="btn btn-ghost btn-xs gap-1 ml-2 shrink-0" :class="report.shared ? 'text-success' : 'text-base-content/50'"
                  @click="toggleShare(report, $event)" :title="report.shared ? '已从广场发布，点击取消发布' : '发布到报告广场'" :disabled="publishingId === report.id">
                  <Loader2 v-if="publishingId === report.id" class="w-4 h-4 animate-spin" />
                  <Undo2 v-else-if="report.shared" class="w-4 h-4" />
                  <Share2 v-else class="w-4 h-4" />
                  <span class="text-xs">{{ report.shared ? '已发布' : '发布' }}</span>
                </button>
                <button class="btn btn-ghost btn-xs btn-square ml-2 shrink-0" @click="openDeleteModal(report, $event)" title="删除">
                  <Trash2 class="w-4 h-4 text-error" />
                </button>
              </div>
            </div>
          </div>
        </div>

        <div class="flex items-center justify-center gap-1 mt-6">
          <button class="btn btn-ghost btn-sm" :disabled="page <= 1" @click="page = Math.max(1, page - 1)"><ChevronLeft class="w-4 h-4" /></button>
          <button v-for="p in pageRange" :key="p" class="btn btn-sm min-w-[36px]" :class="p === page ? 'btn-neutral' : 'btn-ghost'" @click="page = p">{{ p }}</button>
          <button class="btn btn-ghost btn-sm" :disabled="page >= totalPages" @click="page = Math.min(totalPages, page + 1)"><ChevronRight class="w-4 h-4" /></button>
          <span class="text-xs text-base-content/40 ml-3">第 {{ page }} / {{ totalPages }} 页</span>
        </div>
      </template>
    </template>

    <!-- 删除确认模态框 -->
    <div v-if="showDeleteModal" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50" @click.self="closeDeleteModal">
      <div class="card bg-base-100 shadow-xl max-w-sm w-full mx-4">
        <div class="card-body">
          <h3 class="card-title text-lg">确认删除</h3>
          <p class="text-sm text-base-content/70 py-2">
            确定删除报告 <strong>"{{ deletingReport?.title }}"</strong> 吗？此操作不可撤销。
          </p>
          <div class="card-actions justify-end gap-2 mt-2">
            <button class="btn bg-base-300 text-base-content border-none hover:bg-base-300/80" @click="closeDeleteModal">
              取消
            </button>
            <button class="btn btn-error" :disabled="isDeleting" @click="confirmDelete">
              <Loader2 v-if="isDeleting" class="w-4 h-4 animate-spin" />
              <Trash2 v-else class="w-4 h-4" />
              确认删除
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 报告详情模态框 -->
    <div v-if="showModal && currentReport" class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4" @click.self="closeModal">
      <div class="bg-base-100 rounded-lg shadow-2xl w-full max-w-6xl flex flex-col" style="height: 90vh; max-height: 90vh;">
        <div class="flex items-center justify-between px-6 py-3 border-b border-base-200 shrink-0">
          <h2 class="text-lg font-semibold truncate pr-4">{{ currentReport.title }}</h2>
          <button class="btn btn-ghost btn-sm btn-circle shrink-0" @click="closeModal"><X class="w-5 h-5" /></button>
        </div>
        <div class="overflow-y-auto px-6 py-5" style="flex: 1; min-height: 0;">
          <div class="report-content leading-relaxed break-words" v-html="marked(currentReport.content)"></div>
          <div v-if="currentReport.sources && currentReport.sources.length" class="mt-6 pt-4 border-t border-base-200">
            <h3 class="text-sm font-semibold mb-2 flex items-center gap-1.5"><BookOpen class="w-4 h-4" /> 参考资料</h3>
            <div v-for="s in currentReport.sources" :key="s.index" class="text-xs text-base-content/60 py-1.5 flex items-start gap-2">
              <span class="shrink-0">[{{ s.index }}]</span>
              <div class="min-w-0">
                <a :href="s.url" target="_blank" rel="noopener" class="link link-info break-all">{{ s.title }}</a>
                <p v-if="s.summary" class="mt-0.5 text-base-content/45 leading-relaxed">{{ s.summary }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.report-content :deep(p) { margin: 0.6rem 0; line-height: 1.8; }
.report-content :deep(h1) { font-size: 1.4rem; font-weight: 700; margin: 1.2rem 0 0.8rem; }
.report-content :deep(h2) { font-size: 1.15rem; font-weight: 600; margin: 1.2rem 0 0.6rem; border-bottom: 1px solid hsl(var(--bc) / 0.15); padding-bottom: 0.3rem; }
.report-content :deep(h3) { font-size: 1rem; font-weight: 600; margin: 1rem 0 0.4rem; }
.report-content :deep(h4) { font-size: 0.95rem; font-weight: 600; margin: 0.8rem 0 0.3rem; }
.report-content :deep(table) { width: 100%; border-collapse: collapse; margin: 0.8rem 0; font-size: 0.9rem; }
.report-content :deep(th) { background: hsl(var(--b2)); padding: 0.5rem 0.75rem; border: 1px solid hsl(var(--bc) / 0.2); font-weight: 600; text-align: left; }
.report-content :deep(td) { padding: 0.4rem 0.75rem; border: 1px solid hsl(var(--bc) / 0.15); }
.report-content :deep(tr):nth-child(even) td { background: hsl(var(--b2) / 0.5); }
.report-content :deep(hr) { margin: 1.2rem 0; border-color: hsl(var(--bc) / 0.1); }
.report-content :deep(ul), .report-content :deep(ol) { margin: 0.4rem 0 0.4rem 1.5rem; }
.report-content :deep(li) { margin: 0.2rem 0; line-height: 1.7; }
.report-content :deep(blockquote) { border-left: 3px solid hsl(var(--bc) / 0.3); padding-left: 0.8rem; margin: 0.6rem 0; color: hsl(var(--bc) / 0.7); }
</style>
