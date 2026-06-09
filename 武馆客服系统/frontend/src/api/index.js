import axios from 'axios'

const API_BASE = 'http://localhost:8000/api/v1'

export async function sendMessage(message, conversationId) {
  const cid = conversationId || crypto.randomUUID()
  return fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': 'wuguan-kefu-2026-secret-key',
    },
    body: JSON.stringify({ message, conversation_id: cid }),
  }).then(resp => ({ resp, cid }))
}

export function getConversations() {
  return axios.get(`${API_BASE}/conversations`, {
    headers: { 'X-API-Key': 'wuguan-kefu-2026-secret-key' },
  })
}

export function getConversation(id) {
  return axios.get(`${API_BASE}/conversations/${id}`, {
    headers: { 'X-API-Key': 'wuguan-kefu-2026-secret-key' },
  })
}