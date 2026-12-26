<script setup>
import { nextTick, ref } from 'vue'
import { Upload, User } from '@lucide/vue'
import Croppie from 'croppie'
import 'croppie/croppie.css'
import http from '@/js/http/api.js'
import { useUserStore } from '@/stores/user.js'

const userStore = useUserStore()
const emit = defineEmits(['updated'])

const uploading = ref(false)
const fileInput = ref(null)
const cropModal = ref(null)
const croppieContainer = ref(null)
let croppie = null

function onFileChange(e) {
  const file = e.target.files[0]
  e.target.value = ''
  if (!file) return

  const reader = new FileReader()
  reader.onload = () => openCropModal(reader.result)
  reader.readAsDataURL(file)
}

async function openCropModal(dataUrl) {
  cropModal.value.showModal()
  await nextTick()

  if (!croppie) {
    croppie = new Croppie(croppieContainer.value, {
      viewport: { width: 200, height: 200, type: 'square' },
      boundary: { width: 260, height: 300 },
      enableOrientation: true,
      enforceBoundary: true,
    })
  }

  croppie.bind({ url: dataUrl })
}

async function doCrop() {
  if (!croppie) return

  uploading.value = true
  try {
    const base64 = await croppie.result({ type: 'base64', size: 'viewport' })
    const blob = await fetch(base64).then(r => r.blob())

    const form = new FormData()
    form.append('file', blob, 'avatar.png')

    const res = await http.post('/api/user/avatar', form)
    if (res.data.success) {
      userStore.photo = res.data.data.photo
      emit('updated')
    }
  } catch (e) {
    console.error(e)
  } finally {
    uploading.value = false
    cropModal.value.close()
  }
}

function cancelCrop() {
  cropModal.value.close()
}
</script>

<template>
  <div class="flex flex-col items-center gap-4">
    <button
      type="button"
      class="group flex cursor-pointer flex-col items-center gap-3 rounded-lg px-2 py-1"
      @click="fileInput?.click()"
    >
      <span class="relative block size-28 overflow-hidden rounded-full border profile-rule bg-base-100">
        <img v-if="userStore.photo" :src="userStore.photo" alt="" class="size-full object-cover" />
        <span v-else class="profile-accent flex h-full items-center justify-center">
          <User class="size-11" aria-hidden="true" />
        </span>
        <span class="absolute inset-0 flex items-center justify-center bg-black/50 opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100">
          <Upload class="size-6 text-white" aria-hidden="true" />
        </span>
      </span>
      <span class="text-sm font-medium profile-accent group-hover:underline">更换头像</span>
    </button>

    <input ref="fileInput" type="file" accept="image/*" class="hidden" @change="onFileChange" />

    <dialog ref="cropModal" class="modal" aria-label="裁剪头像">
      <div class="modal-box transition-none max-w-xs">
        <button class="btn btn-circle btn-sm btn-ghost float-end" aria-label="关闭裁剪" @click="cancelCrop">✕</button>

        <div ref="croppieContainer" class="flex flex-col justify-center my-4"></div>

        <div class="modal-action">
          <button class="btn profile-primary" :disabled="uploading" @click="doCrop">
            {{ uploading ? '保存中...' : '确认裁剪' }}
          </button>
          <button class="btn btn-outline" @click="cancelCrop">取消</button>
        </div>
      </div>
    </dialog>
  </div>
</template>
