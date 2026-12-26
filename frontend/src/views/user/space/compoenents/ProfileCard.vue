<script setup>
import { ref, reactive, computed } from 'vue'
import {
  Mail,
  User,
  Pencil,
  Check,
  X,
} from '@lucide/vue'
import http from '@/js/http/api.js'
import { useUserStore } from '@/stores/user.js'

const userStore = useUserStore()
const emit = defineEmits(['updated'])

const editing = ref(false)
const saving = ref(false)
const form = reactive({ username: '', email: '' })
const errorMessage = ref('')

function startEdit() {
  form.username = userStore.username
  form.email = userStore.email
  errorMessage.value = ''
  editing.value = true
}

function cancelEdit() {
  editing.value = false
  errorMessage.value = ''
}

async function saveProfile() {
  errorMessage.value = ''
  if (!form.username) { errorMessage.value = '用户名不能为空'; return }
  if (!form.email) { errorMessage.value = '邮箱不能为空'; return }

  saving.value = true
  try {
    const fd = new FormData()
    fd.append('username', form.username)
    fd.append('email', form.email)
    const res = await http.put('/api/user/profile', fd)
    if (res.data.success) {
      userStore.setUserInfo(res.data.data)
      editing.value = false
      emit('updated')
    } else {
      errorMessage.value = res.data.message
    }
  } catch (e) {
    errorMessage.value = e.response?.data?.detail || '更新失败'
  }
  saving.value = false
}

const fields = computed(() => [
  { icon: User, label: '用户名', value: userStore.username, key: 'username' },
  { icon: Mail, label: '邮箱', value: userStore.email, key: 'email' },
])
</script>

<template>
  <section aria-labelledby="profile-details-heading" class="flex flex-col gap-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 id="profile-details-heading" class="text-xl font-semibold">个人资料</h2>
      <button
        v-if="!editing"
        class="btn btn-sm bg-base-100 profile-rule shadow-none"
        @click="startEdit"
      >
        <Pencil class="size-4 profile-accent" aria-hidden="true" /> 更新资料
      </button>
    </div>

    <div>
      <div
        v-for="f in fields"
        :key="f.key"
        class="flex items-center gap-3 border-b profile-rule py-3"
      >
        <component :is="f.icon" class="size-4 shrink-0 profile-accent" aria-hidden="true" />

        <div class="flex-1 min-w-0">
          <template v-if="editing">
            <label :for="f.key" class="text-sm text-base-content/70">{{ f.label }}</label>
            <input
              :id="f.key"
              v-model="form[f.key]"
              class="input input-sm mt-1 w-full profile-rule"
            />
          </template>
          <template v-else>
            <p class="text-sm text-base-content/70">{{ f.label }}</p>
            <p class="mt-1 wrap-anywhere font-medium">{{ f.value }}</p>
          </template>
        </div>
      </div>
    </div>

    <p v-if="errorMessage" class="text-error text-sm" role="status">{{ errorMessage }}</p>

    <div v-if="editing" class="flex flex-wrap gap-2">
      <button class="btn btn-sm profile-primary" :disabled="saving" @click="saveProfile">
        <Check class="w-4 h-4" /> {{ saving ? '保存中...' : '保存' }}
      </button>
      <button class="btn btn-sm bg-base-100 profile-rule shadow-none" @click="cancelEdit">
        <X class="w-4 h-4" /> 取消
      </button>
    </div>
  </section>
</template>
