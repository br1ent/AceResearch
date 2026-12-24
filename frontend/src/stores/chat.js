import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import http, { getAccessToken } from '@/js/http/api.js'

export const useChatStore = defineStore('chat', () => {
  const conversations = ref([])
  const currentConvId = ref(null)
  const messages = ref([])
  const mode = ref('research')
  const ws = ref(null)
  const wsConnected = ref(false)
  const isResearching = ref(false)
  const researchProgress = ref(0)
  const researchMessage = ref('')
  const researchingConvId = ref(null)  // 跟踪哪个对话有正在运行的研究
  const isChatting = ref(false)
  const planReportId = ref(null)  // 当前待确认的研究方案
  const currentPlan = ref(null)   // {report_title, outline, subtasks, report_id}
  const planPanelOpen = ref(false)
  const conversationView = ref(0)
  const paperSearch = ref(null)
  const isSearchingPapers = computed(() => paperSearch.value !== null)
  const pendingPaperMessages = computed(() =>
    paperSearch.value?.view === conversationView.value ? paperSearch.value.messages : [],
  )

  // ---- 模式切换 ----
  function switchMode(newMode, force = false) {
    if (!force && (isResearching.value || isChatting.value)) return
    conversationView.value++
    mode.value = newMode
    currentConvId.value = null
    messages.value = []
    currentPlan.value = null
    if (force) {
      _abortController?.abort()
      _abortController = null
      isResearching.value = false
      researchingConvId.value = null
      researchProgress.value = 0
      researchMessage.value = ''
    }
  }

  // ---- 对话列表 ----
  async function fetchConversations() {
    try {
      const res = await http.get('/api/chat/conversations')
      if (res.data?.success) conversations.value = res.data.data
    } catch (e) { console.error('获取对话列表失败', e) }
  }

  async function createConversation(title = '新对话', convMode = 'research') {
    try {
      const res = await http.post('/api/chat/conversations', { title, mode: convMode })
      if (res.data?.success) {
        conversations.value.unshift(res.data.data)
        return res.data.data
      }
    } catch (e) { console.error('创建对话失败', e) }
    return null
  }

  // ---- 消息 ----
  async function fetchMessages(convId) {
    if (convId == null) return
    try {
      const res = await http.get(`/api/chat/conversations/${convId}/messages`, { params: { limit: 30 } })
      if (res.data?.success) {
        messages.value = res.data.data
        currentConvId.value = convId
        hasMore.value = res.data.data.length >= 30
      }
    } catch (e) { console.error('获取消息失败', e) }
  }

  function addMessage(msg) { messages.value.push(msg) }

  const hasMore = ref(false)
  const isLoadingMore = ref(false)

  async function loadMore() {
    if (!hasMore.value || isLoadingMore.value || !currentConvId.value) return
    isLoadingMore.value = true
    try {
      const offset = messages.value.length
      const res = await http.get(`/api/chat/conversations/${currentConvId.value}/messages`, { params: { offset, limit: 30 } })
      if (res.data?.success && res.data.data.length > 0) {
        messages.value = [...res.data.data, ...messages.value]
        hasMore.value = res.data.data.length >= 30
      } else { hasMore.value = false }
    } catch (e) { console.error('加载更多消息失败', e) }
    finally { isLoadingMore.value = false }
  }

  // ---- WebSocket ----
  function connectWebSocket(convId) {
    disconnectWebSocket()
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const wsUrl = `${protocol}//${host}/ws/${convId}?token=${encodeURIComponent(getAccessToken())}`

    ws.value = new WebSocket(wsUrl)
    ws.value.onopen = () => { wsConnected.value = true }
    ws.value.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        switch (data.type) {
          case 'agent_status':
            isResearching.value = true; researchProgress.value = data.progress; researchMessage.value = data.message; break
          case 'agent_task':
            isResearching.value = true
            researchMessage.value = data.task
            researchProgress.value = data.progress || researchProgress.value
            break
          case 'report_completed':
            isResearching.value = false; researchProgress.value = 100; researchMessage.value = '报告已生成完成'; researchingConvId.value = null
            addMessage({ id: Date.now(), role: 'assistant', content: data.summary || '📄 研究报告已生成', msg_type: 'report', created_at: new Date().toISOString(), metadata_json: JSON.stringify({ report_id: data.report_id }) })
            break
          case 'error':
            isResearching.value = false; researchingConvId.value = null
            addMessage({ id: Date.now(), role: 'assistant', content: `❌ ${data.message || '研究过程发生错误'}`, msg_type: 'error', created_at: new Date().toISOString() })
            break
          case 'plan_ready':
            isResearching.value = false
            planReportId.value = data.report_id
            currentPlan.value = {
              report_id: data.report_id,
              report_title: data.report_title || '',
              outline: data.outline || [],
              subtasks: data.subtasks || [],
            }
            planPanelOpen.value = true
            addMessage({ id: Date.now(), role: 'assistant', content: '', msg_type: 'plan_ready', created_at: new Date().toISOString(), plan: { report_id: data.report_id, outline: data.outline, subtasks: data.subtasks } })
            break
          case 'pong': break
        }
      } catch (e) { /* ignore */ }
    }
    ws.value.onerror = () => { wsConnected.value = false }
    ws.value.onclose = () => { wsConnected.value = false }
  }

  function disconnectWebSocket() {
    if (ws.value) { ws.value.close(); ws.value = null }
    wsConnected.value = false
  }

  // ---- 发送消息 ----
  async function sendMessage(text) {
    if (isResearching.value || isSearchingPapers.value) return null
    // 如果正在聊天，打断当前回复
    if (isChatting.value) {
      _abortStream()
    }
    return mode.value === 'research' ? _startResearch(text) : _sendChat(text)
  }

  async function searchPapers(query) {
    if (mode.value !== 'research' || isResearching.value || isSearchingPapers.value) return
    const view = conversationView.value
    const created_at = new Date().toISOString()
    const question = { role: 'user', content: query, msg_type: 'text', created_at }
    paperSearch.value = {
      view,
      messages: [
        question,
        {
          role: 'assistant',
          content: '正在帮您检索相关论文，请稍等片刻...',
          msg_type: 'academic_search_pending',
          created_at,
        },
      ],
    }
    try {
      const res = await http.post('/api/chat/research/papers', {
        conversation_id: currentConvId.value,
        query,
      })
      const { conversation_id, messages: exchange } = res.data.data
      if (view === conversationView.value) {
        currentConvId.value = conversation_id
        messages.value.push(...exchange)
      }
    } catch (e) {
      if (view === conversationView.value) {
        const detail = e.response?.data?.detail
        addMessage(question)
        addMessage({
          id: Date.now(),
          role: 'assistant',
          content: typeof detail === 'string' ? detail : '学术检索失败，请稍后重试',
          msg_type: 'error',
          created_at: new Date().toISOString(),
        })
      }
      return
    } finally {
      paperSearch.value = null
    }
    await fetchConversations()
  }

  let _abortController = null

  function _abortStream() {
    if (_abortController) {
      _abortController.abort()
      _abortController = null
    }
    isChatting.value = false
  }

  async function _startResearch(topic) {
    isResearching.value = true; researchProgress.value = 0; researchMessage.value = '正在启动研究...'
    try {
      const res = await http.post('/api/chat/send', { conversation_id: currentConvId.value, message: topic, mode: 'research' })
      if (res.data?.success) {
        const { conversation_id } = res.data.data
        if (currentConvId.value !== conversation_id) {
          currentConvId.value = conversation_id
          messages.value = []
        }
        researchingConvId.value = conversation_id
        connectWebSocket(conversation_id)
        addMessage({ id: Date.now(), role: 'user', content: topic, msg_type: 'text', created_at: new Date().toISOString() })
        addMessage({ id: Date.now() + 1, role: 'assistant', content: '🔍 正在分析研究主题...', msg_type: 'agent_status', created_at: new Date().toISOString() })
        await fetchConversations()
        return res.data.data
      }
    } catch (e) {
      console.error('发起研究失败', e)
      const detail = e.response?.data?.detail || e.response?.data?.message || '系统错误，请稍后重试'
      isResearching.value = false; researchMessage.value = '发起研究失败，请重试'; researchingConvId.value = null
      addMessage({ id: Date.now(), role: 'assistant', content: `❌ ${detail}`, msg_type: 'error', created_at: new Date().toISOString() })
    }
    return null
  }

  function updateLastMessage(content) {
    // 更新最后一条消息的内容（流式追加 token）
    if (messages.value.length > 0) {
      const last = messages.value[messages.value.length - 1]
      last.content = content
    }
  }

  async function _sendChat(text) {
    isChatting.value = true
    // 用户消息
    const userMsgId = Date.now()
    addMessage({ id: userMsgId, role: 'user', content: text, msg_type: 'text', created_at: new Date().toISOString() })
    // 占位：空的助手消息，后续流式填充
    const assistantMsgId = Date.now() + 1
    addMessage({ id: assistantMsgId, role: 'assistant', content: '', msg_type: 'text', created_at: new Date().toISOString() })

    try {
      _abortController = new AbortController()
      const baseUrl = ''
      const res = await fetch(`${baseUrl}/api/chat/send/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAccessToken()}`,
        },
        signal: _abortController.signal,
        body: JSON.stringify({
          conversation_id: currentConvId.value,
          message: text,
          mode: mode.value,
        }),
      })

      if (!res.ok) {
        let detail = `HTTP ${res.status}`
        try {
          const errData = await res.json()
          detail = errData?.detail || errData?.message || detail
        } catch { /* ignore */ }
        throw new Error(detail)
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let fullText = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        // 处理 SSE 行：每行格式为 "data: {...}\n"
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''  // 最后一段不完整，保留

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6)
            try {
              const data = JSON.parse(jsonStr)
              if (data.type === 'token') {
                fullText += data.content
                updateLastMessage(fullText)
              } else if (data.type === 'meta') {
                currentConvId.value = data.conversation_id
              }
            } catch (e) { /* skip malformed */ }
          }
        }
      }

      // 流结束，刷新对话列表
      await fetchConversations()
    } catch (e) {
      console.error('聊天失败', e)
      updateLastMessage(`❌ ${e.message || '请求失败，请稍后重试'}`)
    } finally {
      isChatting.value = false
    }
  }

  // ---- 选择对话 ----
  async function selectConversation(conv) {
    if (!conv || !conv.id) return
    if (currentConvId.value !== conv.id) conversationView.value++
    currentConvId.value = conv.id
    mode.value = conv.mode || 'research'
    await fetchMessages(conv.id)
    if (conv.mode !== 'research') return
    // 如果切回正在研究的对话，恢复进度；否则重置
    if (conv.id === researchingConvId.value && isResearching.value) {
      connectWebSocket(conv.id)
    } else {
      isResearching.value = false
      researchProgress.value = 0
      researchMessage.value = ''
      connectWebSocket(conv.id)
    }
  }

  // ---- 确认研究方案 -------
  async function confirmResearch() {
    const rid = planReportId.value
    const cid = currentConvId.value
    if (!rid || !cid) return
    planReportId.value = null
    isResearching.value = true
    researchProgress.value = 25
    researchMessage.value = '正在搜索资料...'
    researchingConvId.value = currentConvId.value
    currentPlan.value = null
    addMessage({ id: Date.now(), role: 'user', content: '✅ 确认方案，开始研究', msg_type: 'text', created_at: new Date().toISOString() })
    addMessage({ id: Date.now() + 1, role: 'assistant', content: '🔍 正在搜索资料...', msg_type: 'agent_status', created_at: new Date().toISOString() })
    try {
      await http.post('/api/chat/research/confirm', { conversation_id: cid, report_id: rid })
    } catch (e) {
      console.error('确认失败', e)
      isResearching.value = false
    }
  }

  // ---- 重命名对话 ----
  async function renameConversation(convId, title) {
    try {
      const res = await http.post(`/api/chat/conversations/${convId}/title`, { title })
      if (res.data?.success) {
        const conv = conversations.value.find(c => c.id === convId)
        if (conv) conv.title = res.data.data.title
        return true
      }
    } catch (e) {
      console.error('重命名对话失败', e)
    }
    return false
  }

  // ---- 删除对话 ----
  async function deleteConversation(convId) {
    if (!convId) return
    try {
      const res = await http.delete(`/api/chat/conversations/${convId}`)
      if (res.data?.success) {
        conversations.value = conversations.value.filter(c => c.id !== convId)
        if (currentConvId.value === convId) {
          conversationView.value++
          currentConvId.value = null
          messages.value = []
        }
      }
    } catch (e) {
      console.error('删除对话失败', e)
    }
  }

  // ---- 修订研究方案 -------
  async function revisePlan(reportId, feedback) {
    const cid = currentConvId.value
    if (!reportId || !cid || !feedback) return
    addMessage({ id: Date.now(), role: 'user', content: `✏️ 修改意见：${feedback}`, msg_type: 'text', created_at: new Date().toISOString() })
    addMessage({ id: Date.now() + 1, role: 'assistant', content: '🔄 正在根据反馈调整研究方案...', msg_type: 'agent_status', created_at: new Date().toISOString() })
    try {
      await http.post('/api/chat/research/revise', { conversation_id: cid, report_id: reportId, feedback })
    } catch (e) {
      console.error('修订失败', e)
    }
  }

  function openPlanPanel() { planPanelOpen.value = true }
  function closePlanPanel() { planPanelOpen.value = false }

  function resetStore() {
    conversationView.value++
    conversations.value = []
    currentConvId.value = null
    messages.value = []
    disconnectWebSocket()
    isResearching.value = false
    isChatting.value = false
  }

  return {
    conversations, currentConvId, messages, currentPlan, mode, switchMode,
    isResearching, researchProgress, researchMessage, isChatting, isSearchingPapers, pendingPaperMessages, wsConnected,
    planReportId, confirmResearch, revisePlan,
    planPanelOpen, openPlanPanel, closePlanPanel,
    fetchConversations, createConversation, fetchMessages, addMessage,
    sendMessage, searchPapers, selectConversation, connectWebSocket, disconnectWebSocket,
    deleteConversation, renameConversation, loadMore, resetStore,
  }
})
