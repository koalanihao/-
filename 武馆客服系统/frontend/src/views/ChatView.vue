<template>
  <div class="chat-container">
    <el-container style="height: 100vh">
      <el-aside width="260px" class="sidebar">
        <div class="sidebar-header">
          <h3>🐉 龙威武馆</h3>
          <el-button type="primary" size="small" @click="newChat">新对话</el-button>
        </div>
        <div class="conv-list">
          <div
            v-for="c in conversations"
            :key="c.id"
            :class="['conv-item', { active: c.id === currentConvId }]"
            @click="selectConv(c.id)"
          >
            <div class="conv-title">{{ c.title || '新会话' }}</div>
            <div class="conv-time">{{ formatTime(c.updated_at) }}</div>
          </div>
        </div>
      </el-aside>

      <el-main class="chat-main">
        <div class="messages" ref="msgBox">
          <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
            <div class="msg-content" v-html="renderContent(m.content)"></div>
          </div>
          <div v-if="loading" class="msg assistant">
            <div class="msg-content typing">思考中...</div>
          </div>
        </div>

        <div class="input-area">
          <el-input
            v-model="input"
            placeholder="输入您的问题..."
            @keyup.enter="send"
            :disabled="loading"
            size="large"
          >
            <template #append>
              <el-button @click="send" :disabled="loading" type="primary">发送</el-button>
            </template>
          </el-input>
        </div>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, watch } from 'vue'
import { sendMessage, getConversations, getConversation } from '../api'

const input = ref('')
const messages = ref([])
const conversations = ref([])
const currentConvId = ref(null)
const loading = ref(false)
const msgBox = ref(null)

function newChat() {
  currentConvId.value = null
  messages.value = [{ role: 'assistant', content: '您好！我是龙威武馆的智能客服 **小龙** 🐉\n\n有什么可以帮您的吗？' }]
}

function renderContent(text) {
  return text.replace(/\n/g, '<br>').replace(/\*\*(.+?)\*\*/g, '<b></b>')
}

function formatTime(t) {
  if (!t) return ''
  return new Date(t).toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

async function loadConversations() {
  try {
    const res = await getConversations()
    conversations.value = res.data
  } catch (e) {}
}

async function selectConv(id) {
  currentConvId.value = id
  try {
    const { getConversation } = await import('../api')
    const res = await getConversation(id)
    messages.value = res.data.messages || []
    scrollDown()
  } catch (e) {
    messages.value = []
  }
}

function scrollDown() {
  nextTick(() => {
    if (msgBox.value) msgBox.value.scrollTop = msgBox.value.scrollHeight
  })
}

async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text })
  input.value = ''
  loading.value = true
  scrollDown()

  try {
    const { resp, cid } = await sendMessage(text, currentConvId.value)
    if (!resp.ok) throw new Error('Request failed')

    if (!currentConvId.value) {
      currentConvId.value = cid
      await loadConversations()
    }

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let content = ''
    messages.value.push({ role: 'assistant', content: '' })

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      for (const line of decoder.decode(value, { stream: true }).split('\n')) {
        if (line.startsWith('data: ') && line.slice(6) !== '[DONE]') {
          content += line.slice(6)
          messages.value[messages.value.length - 1].content = content
          scrollDown()
        }
      }
    }
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '网络出错了，请稍后再试。' })
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (!currentConvId.value) messages.value.push({ role: 'assistant', content: '您好！我是龙威武馆的智能客服 **小龙** 🐉\n\n有什么可以帮您的吗？' })
  loadConversations()
})
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
.sidebar { background: #1a1a2e; color: #e0e0e0; display: flex; flex-direction: column; }
.sidebar-header { padding: 16px; border-bottom: 1px solid #333; display: flex; justify-content: space-between; align-items: center; }
.sidebar-header h3 { font-size: 16px; color: #fff; }
.conv-list { flex: 1; overflow-y: auto; }
.conv-item { padding: 10px 16px; cursor: pointer; border-bottom: 1px solid #2a2a3e; }
.conv-item:hover { background: #2a2a3e; }
.conv-item.active { background: #409eff33; border-left: 3px solid #409eff; }
.conv-title { font-size: 13px; color: #ccc; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.conv-time { font-size: 11px; color: #666; margin-top: 4px; }
.chat-main { display: flex; flex-direction: column; background: #f5f5f5; }
.messages { flex: 1; overflow-y: auto; padding: 20px; max-width: 800px; margin: 0 auto; width: 100%; }
.msg { margin-bottom: 16px; display: flex; }
.msg.user { justify-content: flex-end; }
.msg-content { max-width: 75%; padding: 12px 16px; border-radius: 12px; font-size: 14px; line-height: 1.6; }
.msg.user .msg-content { background: #409eff; color: #fff; }
.msg.assistant .msg-content { background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
.typing { color: #999; font-style: italic; }
.input-area { padding: 16px 20px; background: #fff; border-top: 1px solid #eee; max-width: 800px; margin: 0 auto; width: 100%; }
</style>