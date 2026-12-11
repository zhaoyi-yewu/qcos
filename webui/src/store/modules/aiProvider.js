/**
 * Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
 *
 * qcos is licensed under Mulan PSL v2.
 * You can use this software according to the terms and conditions
 * of the Mulan PSL v2.
 * You may obtain a copy of Mulan PSL v2 at:
 *         http://license.coscl.org.cn/MulanPSL2
 * THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
 *     WITHOUT WARRANTIES OF ANY KIND,
 * EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
 * MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
 * See the Mulan PSL v2 for more details.
 */

import { defineStore } from 'pinia'
import { useConfigStore } from '@/store/modules/config'
import { useUserStore } from '@/store/modules/user'

const STORAGE_KEY = 'qcos.ai-agent-providers'

function loadProfiles() {
  try {
    const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
    return value && typeof value === 'object' && !Array.isArray(value)
      ? value
      : {}
  } catch {
    return {}
  }
}

function currentOwnerKey() {
  const userStore = useUserStore()
  const configStore = useConfigStore()
  const identity = userStore.name || userStore.userId || 'anonymous'
  return JSON.stringify([configStore.activeEndpointName || 'default', identity])
}

function createProfileId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  return `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

export const PROVIDER_OPTIONS = [
  { label: 'OpenAI Compatible', value: 'openai_compatible' },
  { label: 'OpenAI', value: 'openai' },
  { label: 'Anthropic', value: 'anthropic' }
]

export const useAiProviderStore = defineStore('aiProvider', {
  state: () => ({
    profilesByOwner: loadProfiles()
  }),

  getters: {
    profiles(state) {
      return state.profilesByOwner[currentOwnerKey()] || []
    },
    customModels() {
      return this.profiles.map(profile => {
        const id = `custom-${profile.id}`
        return {
          id,
          display_name: profile.name,
          model: profile.model,
          provider: profile.provider,
          supports_vision: !!profile.supportsVision,
          context_window: Number(profile.contextWindow) || 0,
          source: 'custom',
          customConfig: {
            id,
            display_name: profile.name,
            provider: profile.provider,
            base_url: profile.baseUrl || '',
            api_key: profile.apiKey || '',
            model: profile.model,
            reasoning_effort: profile.reasoningEffort || '',
            context_window: Number(profile.contextWindow) || 0,
            vision_enabled: !!profile.supportsVision
          }
        }
      })
    }
  },

  actions: {
    persist() {
      try {
        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify(this.profilesByOwner)
        )
      } catch (error) {
        throw new Error(`浏览器存储失败：${error.message || '未知错误'}`)
      }
    },
    addProfile(profile) {
      const ownerKey = currentOwnerKey()
      const profiles = [...this.profiles, {
        ...profile,
        id: createProfileId()
      }]
      this.profilesByOwner[ownerKey] = profiles
      this.persist()
      return profiles[profiles.length - 1]
    },
    updateProfile(profileId, profile) {
      const ownerKey = currentOwnerKey()
      const profiles = this.profiles.map(item => (
        item.id === profileId ? { ...profile, id: profileId } : item
      ))
      this.profilesByOwner[ownerKey] = profiles
      this.persist()
    },
    removeProfile(profileId) {
      const ownerKey = currentOwnerKey()
      this.profilesByOwner[ownerKey] = this.profiles.filter(
        item => item.id !== profileId
      )
      this.persist()
    }
  }
})
