<template>
  <div class="min-h-[calc(100vh-200px)] grid place-items-center px-4 py-10 bg-gradient-to-b from-cyan-50 to-white">
    <div class="w-full max-w-md bg-white rounded-2xl shadow-xl border p-8">
      <div class="text-center">
        <div class="w-12 h-12 bg-cyan-700 text-white rounded-xl grid place-items-center mx-auto font-black">SA</div>
        <h1 class="mt-3 text-xl font-black">Login to SAFE-ALERT</h1>
        <p class="text-sm text-slate-500">Baclayon BDRRM System · Cambanac & Poblacion</p>
      </div>

      <form @submit.prevent="submit" class="mt-6 space-y-4">
        <div>
          <label class="text-sm font-semibold">Username</label>
          <input v-model="username" required placeholder="e.g. secretary_cambanac" class="mt-1 w-full border rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500" />
        </div>
        <div>
          <label class="text-sm font-semibold">Password</label>
          <input v-model="password" required type="password" placeholder="••••••••" class="mt-1 w-full border rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-cyan-500" />
        </div>
        <div class="flex items-center justify-between text-xs">
          <label class="flex items-center gap-2"><input type="checkbox" v-model="showDemo" /> Show demo accounts</label>
          <button type="button" @click="showReset = !showReset" class="text-cyan-700 font-semibold hover:underline">Forgot password?</button>
        </div>
        <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">{{ error }}</div>
        <button :disabled="loading" class="w-full bg-cyan-700 text-white rounded-lg py-2.5 font-bold hover:bg-cyan-800 disabled:opacity-50 flex justify-center items-center gap-2">
          <span v-if="loading" class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
          {{ loading ? 'Signing in...' : 'Sign In' }}
        </button>
      </form>

      <div v-if="showDemo" class="mt-6 bg-slate-50 rounded-xl p-4 border text-xs">
        <div class="font-bold">Demo accounts (password: <span class="font-mono bg-white px-1 rounded border">safeme123</span>)</div>
        <div class="mt-2 grid gap-1.5 max-h-48 overflow-auto">
          <button v-for="u in demos" :key="u" @click="username=u; password='safeme123'" class="text-left flex justify-between bg-white border rounded-lg px-3 py-2 hover:bg-cyan-50">
            <span class="font-mono font-semibold">{{ u }}</span>
            <span class="text-slate-500">use →</span>
          </button>
        </div>
        <div class="mt-2 text-slate-500">Superuser: <span class="font-mono">admin / admin123</span></div>
      </div>

      <div v-if="showReset" class="mt-6 bg-amber-50 border border-amber-200 rounded-xl p-4">
        <div class="font-bold text-sm">Password Reset</div>
        <p class="text-xs text-slate-600">Enter your username and we'll generate a new password (mock SMS channel).</p>
        <div class="mt-3 flex gap-2">
          <input v-model="resetUser" placeholder="username" class="flex-1 border rounded-lg px-3 py-2 text-sm" />
          <button @click="doReset" :disabled="resetLoading" class="bg-amber-600 text-white px-4 rounded-lg font-semibold text-sm disabled:opacity-50">{{ resetLoading ? '...' : 'Reset' }}</button>
        </div>
        <div v-if="resetMsg" class="mt-2 text-sm bg-white border rounded-lg p-2">{{ resetMsg }}</div>
      </div>

      <div class="mt-6 text-center">
        <router-link to="/" class="text-sm text-slate-500 hover:text-cyan-700">← Back to public view</router-link>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'
import api from '@/api/client.js'
const router = useRouter()
const auth = useAuthStore()
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const showDemo = ref(true)
const showReset = ref(false)
const resetUser = ref('')
const resetMsg = ref('')
const resetLoading = ref(false)
const demos = ['secretary_cambanac','chair_cambanac','kagawad_cambanac','bhw_cambanac_p1','resident_cambanac','mdrrmo_officer','secretary_poblacion','chair_poblacion','resident_poblacion','admin']

async function submit(){
  error.value=''
  loading.value=true
  try{
    await auth.login(username.value.trim(), password.value)
    router.push('/dashboard')
  }catch(e){
    error.value = e.response?.data?.detail || 'Login failed'
  }finally{ loading.value=false }
}
async function doReset(){
  resetMsg.value=''
  resetLoading.value=true
  try{
    const {data}=await api.post('/auth/password-reset/', {username: resetUser.value})
    resetMsg.value = data.detail + (data.new_password ? ` — New password: ${data.new_password}` : '')
  }catch(e){ resetMsg.value = e.response?.data?.detail || 'Reset failed' }
  finally{ resetLoading.value=false }
}
</script>
