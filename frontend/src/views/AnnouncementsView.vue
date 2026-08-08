<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <div class="flex flex-wrap justify-between items-center gap-3">
      <div>
        <h1 class="text-2xl font-black">Announcements & Alerts</h1>
        <p class="text-sm text-slate-600">Public and private — Secretary authors, Chair can modify during disaster</p>
      </div>
      <button v-if="canCreate" @click="showCreate=true" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">+ New Announcement</button>
    </div>

    <div class="mt-4 bg-white rounded-xl shadow border p-4 flex flex-wrap gap-3">
      <select v-model="filterPublic" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
        <option value="">All visibility</option><option value="true">Public only</option><option value="false">Private only</option>
      </select>
      <select v-model="filterCategory" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
        <option value="">All categories</option><option>Advisory</option><option>Alert</option><option>Informational</option><option>Emergency</option>
      </select>
      <button @click="load" class="border bg-white px-4 py-2 rounded-lg text-sm font-semibold">Filter</button>
    </div>

    <div v-if="loading" class="mt-4 text-sm text-slate-500">Loading...</div>
    <div v-else class="mt-4 space-y-4">
      <div v-for="a in announcements" :key="a.announcement_id" class="bg-white rounded-xl shadow border p-5">
        <div class="flex flex-wrap gap-2 items-center">
          <span v-for="cat in a.categories" :key="cat.announcement_category_id" :class="catCls(cat.category)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ cat.category }}</span>
          <span :class="a.is_public ? 'bg-emerald-100 text-emerald-700 border-emerald-200' : 'bg-slate-100 text-slate-600 border-slate-200'" class="text-xs font-bold px-2 py-1 rounded-full border">{{ a.is_public ? 'Public' : 'Private' }}</span>
          <span class="text-xs text-slate-500">{{ new Date(a.published_at).toLocaleString() }} · {{ a.barangay_name || 'Municipal' }} · by {{ a.posted_by_username }}</span>
        </div>
        <div class="font-bold mt-2 text-lg">{{ a.title }}</div>
        <div class="text-sm text-slate-700 mt-1 leading-relaxed whitespace-pre-wrap">{{ a.body }}</div>
        <div v-if="a.expires_at" class="text-xs text-slate-500 mt-2">Expires: {{ new Date(a.expires_at).toLocaleString() }}</div>
        <div v-if="canCreate" class="mt-3 flex gap-2">
          <button @click="archiveAnn(a)" class="text-xs border px-3 py-1.5 rounded-lg hover:bg-slate-50">Archive</button>
        </div>
      </div>
      <div v-if="announcements.length===0" class="bg-white rounded-xl border p-8 text-center text-sm text-slate-500">No announcements.</div>
    </div>

    <!-- Create -->
    <div v-if="showCreate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6 max-h-[90vh] overflow-auto">
        <h3 class="font-bold text-lg">New Announcement</h3>
        <form @submit.prevent="createAnn" class="mt-4 space-y-3 text-sm">
          <select v-model="form.barangay" class="w-full border rounded-lg px-3 py-2"><option :value="null">Municipal (no barangay)</option><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option></select>
          <input v-model="form.title" required placeholder="Title" class="w-full border rounded-lg px-3 py-2" />
          <textarea v-model="form.body" required rows="4" placeholder="Body" class="w-full border rounded-lg px-3 py-2"></textarea>
          <div class="grid grid-cols-2 gap-3">
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="form.is_public" /> Public</label>
            <input v-model="form.expires_at" type="datetime-local" class="border rounded-lg px-3 py-2" />
          </div>
          <div>
            <div class="font-semibold text-xs">Categories</div>
            <div class="flex flex-wrap gap-2 mt-1">
              <label v-for="c in ['Advisory','Alert','Informational','Emergency']" :key="c" class="flex items-center gap-1.5 border rounded-full px-3 py-1.5 text-xs"><input type="checkbox" :value="c" v-model="form.category_list" /> {{ c }}</label>
            </div>
          </div>
          <div v-if="err" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ err }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showCreate=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">Publish</button></div>
        </form>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/client.js'
import { useAuthStore } from '@/stores/auth.js'
const auth = useAuthStore()
const announcements=ref([]); const loading=ref(true); const barangays=ref([]); const filterPublic=ref(''); const filterCategory=ref(''); const showCreate=ref(false); const err=ref('')
const form=ref({ barangay: null, title:'', body:'', is_public:true, expires_at:'', category_list: ['Informational'] })
const canCreate = computed(()=> ['Barangay Secretary','BDRRMC Chairperson'].includes(auth.role) || auth.user?.is_superuser)
function catCls(c){ if(c==='Emergency') return 'bg-red-100 text-red-700 border-red-200'; if(c==='Alert') return 'bg-amber-100 text-amber-700 border-amber-200'; if(c==='Advisory') return 'bg-cyan-100 text-cyan-700 border-cyan-200'; return 'bg-slate-100 text-slate-700' }
async function load(){
  loading.value=true
  try{
    const params={}
    if(filterPublic.value) params.is_public = filterPublic.value
    if(filterCategory.value) params.category = filterCategory.value
    const r=await api.get('/announcements/',{params}); announcements.value = r.data.results || r.data
    const b=await api.get('/core/barangays/'); barangays.value = b.data.results||b.data
  }catch{} finally{ loading.value=false }
}
async function createAnn(){
  err.value=''
  try{
    const payload={ ...form.value, expires_at: form.value.expires_at ? new Date(form.value.expires_at).toISOString() : null }
    await api.post('/announcements/', payload); showCreate.value=false; form.value={ barangay:null, title:'', body:'', is_public:true, expires_at:'', category_list:['Informational'] }; await load()
  }catch(e){ err.value = e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
async function archiveAnn(a){
  if(!confirm('Archive?')) return
  try{ await api.delete(`/announcements/${a.announcement_id}/`); await load() }catch(e){ alert('Failed') }
}
onMounted(load)
</script>
