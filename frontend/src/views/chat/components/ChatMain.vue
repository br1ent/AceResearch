<script setup>
import { ref, onUnmounted, onMounted, watch, computed, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { Send, Loader2, BookOpen, FileText, Lock } from '@lucide/vue'
import { useUserStore } from '@/stores/user.js'
import { useChatStore } from '@/stores/chat.js'
import { useKnowledgeStore } from '@/stores/knowledge.js'
import AvatarBox from './AvatarBox.vue'

const userStore = useUserStore()
const chatStore = useChatStore()
const knowledgeStore = useKnowledgeStore()
const route = useRoute()

const inputText = ref('')
const inputRef = ref(null)
const researchAction = ref('report')
const isAcademicSearch = computed(() => chatStore.mode === 'research' && researchAction.value === 'papers')
const isInputBusy = computed(() => chatStore.isResearching || chatStore.isSearchingPapers)
const inputPlaceholder = computed(() => {
  if (chatStore.isSearchingPapers) return '正在检索论文…'
  if (isAcademicSearch.value) return '输入论文主题或关键词…'
  if (chatStore.mode === 'research') return chatStore.isResearching ? '研究进行中...' : '输入研究主题...'
  return chatStore.isChatting ? '输入新消息打断当前回复...' : '输入消息...'
})

function focusInput() {
  nextTick(() => inputRef.value?.focus())
}

function scrollToBottom() {
  nextTick(() => {
    const el = document.querySelector('.msg-scroll-container')
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  })
}

onMounted(() => {
  focusInput()
  if (chatStore.currentConvId && chatStore.isResearching) {
    chatStore.connectWebSocket(chatStore.currentConvId)
  }
  knowledgeStore.fetchDocuments()
})
watch(() => route.path, (to) => {
  if (to === '/chat') focusInput()
})

const visibleMessages = computed(() => {
  let msgs = chatStore.messages
  if (chatStore.mode === 'chat') {
    msgs = msgs.filter(m => m.msg_type === 'text' || m.msg_type === 'report')
  }
  return [...msgs]
    .sort((a, b) => new Date(a.created_at) - new Date(b.created_at))
    .map(msg => msg.msg_type === 'academic_results' ? { ...msg, papers: JSON.parse(msg.content) } : msg)
    .concat(chatStore.pendingPaperMessages)
})

watch(visibleMessages, () => scrollToBottom(), { deep: true })

onUnmounted(() => {
  chatStore.disconnectWebSocket()
})

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || isInputBusy.value || (isAcademicSearch.value && text.length > 300)) return
  inputText.value = ''
  if (isAcademicSearch.value) {
    await chatStore.searchPapers(text)
  } else {
    await chatStore.sendMessage(text)
  }
}

function selectResearchAction(action) {
  researchAction.value = action
  focusInput()
}

function formatTime(isoStr) {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  return d.toLocaleTimeString()
}
</script>

<template>
  <div class="flex flex-col h-full">
    <div v-if="visibleMessages.length === 0" class="flex-1 flex flex-col items-center justify-center px-6">
      <template v-if="chatStore.mode === 'research'">
        <h2 class="text-2xl font-bold mb-2">{{ userStore.username }}，今天想研究些什么领域？</h2>
        <p v-if="isAcademicSearch" class="text-base-content/50 text-center max-w-md">输入主题或关键词，我会查找最多 5 篇相关论文以供你参考</p>
        <p v-else class="text-base-content/50 text-center max-w-md">请输入一个研究主题，我将为你规划研究任务、搜索资料并生成报告</p>
      </template>
      <template v-else-if="chatStore.mode === 'knowledge'">
        <h2 class="text-2xl font-bold mb-2">📁 文献库检索</h2>
        <p class="text-base-content/50 text-center max-w-md">基于你上传的文献内容进行问答</p>
        <router-link :to="{ name: 'documents-index' }" class="btn btn-outline btn-sm btn-ghost mt-4 gap-2">
          <BookOpen class="w-4 h-4" /> 管理文献
        </router-link>
      </template>
      <template v-else>
        <h2 class="text-2xl font-bold mb-2">👋 {{ userStore.username }}，有什么想聊的？</h2>
        <p class="text-base-content/50 text-center max-w-md">直接和我对话吧！需要深度研究时可以随时切换到研究模式</p>
      </template>
    </div>

    <!-- 消息列表 -->
    <div v-if="visibleMessages.length > 0" class="msg-scroll-container flex-1 overflow-y-auto px-6 py-4 space-y-4">
      <div v-if="chatStore.hasMore" class="flex justify-center">
        <button class="btn btn-ghost btn-sm text-base-content/50" @click="chatStore.loadMore()" :disabled="chatStore.isLoadingMore">
          <Loader2 v-if="chatStore.isLoadingMore" class="w-4 h-4 animate-spin" /><span v-else>加载更早的消息</span>
        </button>
      </div>

      <div v-for="(msg, i) in visibleMessages" :key="i" class="flex gap-3 items-start"
        :class="msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'">
        <AvatarBox :role="msg.role" />
        <div class="min-w-0 rounded-2xl px-4 py-2.5" :class="{
          'max-w-[92%] sm:max-w-[80%]': msg.msg_type === 'academic_results',
          'max-w-[70%]': msg.msg_type !== 'academic_results',
          'bg-success/20 rounded-tr-md': msg.role === 'user',
          'bg-base-200 rounded-tl-md': msg.role !== 'user',
          'border border-info/30 bg-info/5': msg.msg_type === 'agent_status' || msg.msg_type === 'academic_search_pending',
          'border border-warning/30 bg-warning/5': msg.msg_type === 'error',
        }">
          <p v-if="msg.msg_type === 'academic_search_pending'" class="flex items-center gap-2 text-sm" role="status">
            <Loader2 class="w-4 h-4 shrink-0 animate-spin text-info" aria-hidden="true" />
            <span>{{ msg.content }}</span>
          </p>
          <template v-else-if="msg.msg_type === 'academic_results'">
            <p v-if="!msg.papers.length" class="text-sm">OpenAlex 暂未找到相关论文，可以换一组关键词试试。</p>
            <template v-else>
              <p class="text-sm font-semibold">从 OpenAlex 找到 {{ msg.papers.length }} 篇相关论文</p>
              <ol class="mt-2 space-y-3 list-decimal pl-5 text-sm">
                <li v-for="(paper, index) in msg.papers" :key="index" class="break-words">
                  <a v-if="paper.url" :href="paper.url" target="_blank" rel="noopener noreferrer"
                    class="link link-primary font-medium">{{ paper.title }}</a>
                  <span v-else class="font-medium">{{ paper.title }}</span>
                  <p class="mt-1 text-xs text-base-content/65">
                    {{ paper.authors.slice(0, 4).join('、') || '作者未收录' }}{{ paper.authors.length > 4 ? ' 等' : '' }}
                    · {{ paper.year || '年份未收录' }}
                  </p>
                  <p class="mt-1 text-base-content/80">摘要节选：{{ paper.abstract || '暂无摘要' }}</p>
                  <p class="mt-1">推荐理由：{{ paper.recommendation || '暂未生成' }}</p>
                </li>
              </ol>
            </template>
          </template>
          <p class="text-sm whitespace-pre-wrap" v-else-if="msg.msg_type === 'report'">
            <span class="text-base-content/70">{{ msg.content }}</span>
          </p>
          <template v-else-if="msg.msg_type === 'plan_ready' && msg.plan">
            <p class="text-sm font-semibold mb-1"><FileText class="w-4 h-4 inline-block mr-1" />研究方案已生成</p>
            <p class="text-xs text-base-content/50">包含 {{ msg.plan.outline?.length || 0 }} 个章节，{{ msg.plan.subtasks?.length || 0 }} 个子任务</p>
            <p class="text-xs text-base-content/40 mt-1">右侧面板可查看完整方案</p>
            <div class="mt-2" v-if="!msg._revised">
              <button class="btn btn-sm btn-neutral" @click="chatStore.openPlanPanel()">查看方案</button>
            </div>
            <div v-if="msg._revised" class="mt-1 text-xs text-base-content/40">已提交修改，正在生成新方案...</div>
          </template>
          <p v-else class="text-sm whitespace-pre-wrap">{{ msg.content }}<span v-if="chatStore.isChatting && msg.role === 'assistant' && i === visibleMessages.length - 1" class="animate-pulse">▌</span></p>
          <p class="text-xs mt-1 text-base-content/40 text-right">{{ formatTime(msg.created_at) }}</p>
        </div>
      </div>

      <!-- 研究进度气泡 -->
      <div v-if="chatStore.mode === 'research' && chatStore.isResearching" class="flex gap-3 items-start">
        <AvatarBox role="assistant" />
        <div class="bg-base-200 rounded-2xl rounded-tl-md px-4 py-3 max-w-[70%] min-w-[260px]">
          <div class="flex items-center gap-2 mb-2">
            <Loader2 class="w-4 h-4 animate-spin text-info shrink-0" />
            <span class="text-sm text-base-content/70">{{ chatStore.researchMessage || '处理中...' }}</span>
          </div>
          <div class="flex items-center gap-2">
            <div class="flex-1 bg-base-300 rounded-full h-2">
              <div class="bg-info h-2 rounded-full transition-all duration-500 ease-out" :style="{ width: chatStore.researchProgress + '%' }"></div>
            </div>
            <span class="text-xs text-base-content/40 shrink-0">{{ Math.round(chatStore.researchProgress) }}%</span>
          </div>
          <p class="text-[10px] text-base-content/30 mt-2">研究进行中，请不要离开此页面</p>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="border-t border-base-200 p-4">
      <div v-if="chatStore.mode === 'research'" class="max-w-4xl mx-auto mb-2 flex items-center justify-center gap-2" role="group" aria-label="研究操作">
        <button type="button" class="btn btn-sm rounded-full"
          :class="researchAction === 'report' ? 'btn-neutral' : 'btn-ghost'"
          :aria-pressed="researchAction === 'report'" :disabled="isInputBusy" @click="selectResearchAction('report')">
          <FileText class="w-4 h-4" /> 研究报告生成
        </button>
        <button type="button" class="btn btn-sm rounded-full"
          :class="isAcademicSearch ? 'btn-neutral' : 'btn-ghost'"
          :aria-pressed="isAcademicSearch" :disabled="isInputBusy" @click="selectResearchAction('papers')">
          <BookOpen class="w-4 h-4" /> 学术论文检索
        </button>
      </div>
      <div class="max-w-4xl mx-auto flex gap-2">
        <input v-model="inputText" ref="inputRef" type="text" class="input input-bordered w-full rounded-full pl-4"
          :placeholder="inputPlaceholder" :maxlength="isAcademicSearch ? 300 : undefined"
          :disabled="isInputBusy" @keydown.enter="sendMessage" />
        <button class="btn btn-neutral btn-circle shrink-0" aria-label="发送"
          :disabled="!inputText.trim() || isInputBusy || (isAcademicSearch && inputText.length > 300)" @click="sendMessage">
          <Loader2 v-if="chatStore.isSearchingPapers" class="w-4 h-4 animate-spin" />
          <Send v-else class="w-4 h-4" />
        </button>
      </div>
    </div>
  </div>
</template>
