<template>
  <nav class="bg-cyan-700 text-white shadow sticky top-0 z-40">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="flex justify-between h-14 items-center">
        <router-link to="/" class="flex items-center gap-3 font-bold text-lg tracking-tight">
          <span class="bg-white text-cyan-700 rounded-lg w-8 h-8 grid place-items-center text-sm font-black">SA</span>
          <span>SAFE-ALERT</span>
          <span class="hidden sm:inline text-cyan-200 font-normal text-sm ml-1">Baclayon BDRRM</span>
        </router-link>

        <!-- desktop -->
        <div class="hidden md:flex items-center gap-1">
          <router-link to="/" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Public</router-link>
          <router-link to="/maps" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Hazard Maps</router-link>
          <template v-if="auth.isAuthenticated">
            <router-link to="/dashboard" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm font-semibold">Dashboard</router-link>
            <router-link to="/households" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Households</router-link>
            <router-link to="/centers" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Centers</router-link>
            <router-link to="/announcements" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Announcements</router-link>
            <router-link v-if="canSms" to="/sms" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">SMS</router-link>
            <router-link to="/reports" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Reports</router-link>
            <router-link v-if="canManageUsers" to="/users" class="px-3 py-2 rounded hover:bg-cyan-600 text-sm">Users</router-link>
          </template>
        </div>

        <div class="flex items-center gap-2">
          <template v-if="auth.isAuthenticated">
            <div class="hidden sm:block text-right leading-tight">
              <div class="text-sm font-semibold">{{ auth.user.username }}</div>
              <div class="text-xs text-cyan-200">{{ auth.role }} <span v-if="auth.barangayName">· {{ auth.barangayName }}</span></div>
            </div>
            <button @click="logout" class="bg-white text-cyan-700 px-3 py-1.5 rounded-lg text-sm font-semibold hover:bg-cyan-50">Logout</button>
          </template>
          <template v-else>
            <router-link to="/login" class="bg-white text-cyan-700 px-4 py-1.5 rounded-lg text-sm font-bold hover:bg-cyan-50">Login</router-link>
          </template>
          <button @click="open = !open" class="md:hidden ml-1 p-2 rounded hover:bg-cyan-600" aria-label="Menu">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-width="2" stroke-linecap="round" d="M4 6h16M4 12h16M4 18h16"/></svg>
          </button>
        </div>
      </div>
    </div>
    <!-- mobile drawer -->
    <div v-if="open" class="md:hidden border-t border-cyan-600 bg-cyan-700">
      <div class="px-2 py-2 space-y-1">
        <router-link @click="open=false" to="/" class="block px-3 py-2 rounded hover:bg-cyan-600">Public</router-link>
        <router-link @click="open=false" to="/maps" class="block px-3 py-2 rounded hover:bg-cyan-600">Hazard Maps</router-link>
        <template v-if="auth.isAuthenticated">
          <router-link @click="open=false" to="/dashboard" class="block px-3 py-2 rounded hover:bg-cyan-600">Dashboard</router-link>
          <router-link @click="open=false" to="/households" class="block px-3 py-2 rounded hover:bg-cyan-600">Households</router-link>
          <router-link @click="open=false" to="/centers" class="block px-3 py-2 rounded hover:bg-cyan-600">Centers</router-link>
          <router-link @click="open=false" to="/announcements" class="block px-3 py-2 rounded hover:bg-cyan-600">Announcements</router-link>
          <router-link @click="open=false" v-if="canSms" to="/sms" class="block px-3 py-2 rounded hover:bg-cyan-600">SMS Broadcasts</router-link>
          <router-link @click="open=false" to="/reports" class="block px-3 py-2 rounded hover:bg-cyan-600">Reports</router-link>
          <router-link @click="open=false" v-if="canManageUsers" to="/users" class="block px-3 py-2 rounded hover:bg-cyan-600">Users</router-link>
        </template>
        <router-link @click="open=false" v-if="!auth.isAuthenticated" to="/login" class="block px-3 py-2 rounded bg-white text-cyan-700 font-bold text-center mt-2">Login</router-link>
      </div>
    </div>
  </nav>
</template>
<script setup>
import { ref, computed } from 'vue'
import { useAuthStore } from '@/stores/auth.js'
import { useRouter } from 'vue-router'
const auth = useAuthStore()
const router = useRouter()
const open = ref(false)
const canSms = computed(()=> ['Barangay Secretary','BDRRMC Chairperson','MDRRMO Officer'].includes(auth.role))
const canManageUsers = computed(()=> ['Barangay Secretary','BDRRMC Chairperson'].includes(auth.role) || auth.user?.is_superuser)
function logout(){
  auth.logout()
  router.push('/')
}
</script>
