<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <h1 class="text-2xl font-black">Hazard Maps — Project NOAH</h1>
    <p class="text-sm text-slate-600">Static reference maps per barangay. Links out to the official DOST Project NOAH portal (no live GIS embedding).</p>

    <div v-if="canUpload" class="mt-4 flex justify-end">
      <button @click="showCreate=true" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">+ Upload Map</button>
    </div>

    <div class="mt-4 bg-white rounded-xl shadow border p-4 flex flex-wrap gap-3">
      <select v-model="filterBarangay" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
        <option value="">All barangays</option><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option>
      </select>
      <select v-model="filterHazard" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
        <option value="">All hazards</option><option>Flood</option><option>Storm Surge</option><option>Landslide</option><option>Earthquake</option>
      </select>
      <button @click="load" class="border bg-white px-4 py-2 rounded-lg text-sm font-semibold">Filter</button>
    </div>

    <div v-if="loading" class="mt-4 text-sm text-slate-500">Loading...</div>
    <div v-else class="mt-4 grid md:grid-cols-2 gap-4">
      <div v-for="m in maps" :key="m.map_id" class="bg-white rounded-xl shadow border p-5">
        <div class="flex justify-between">
          <span :class="hazardCls(m.hazard_type)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ m.hazard_type }}</span>
          <span class="text-xs text-slate-500">{{ m.barangay_name }}</span>
        </div>
        <div class="font-bold mt-2">{{ m.map_title }}</div>
        <div class="text-sm text-slate-600 mt-1">{{ m.description }}</div>
        <div class="text-xs text-slate-500 mt-2">Source: {{ m.source }} · Uploaded: {{ new Date(m.uploaded_at || m.uploadedAt || Date.now()).toLocaleDateString() }}<span v-if="m.uploaded_by_username"> by {{ m.uploaded_by_username }}</span></div>
        <a :href="m.map_url" target="_blank" class="inline-block mt-3 text-sm font-semibold text-cyan-700 bg-cyan-50 px-3 py-1.5 rounded-lg hover:bg-cyan-100">Open Project NOAH →</a>
        <div v-if="canUpload" class="mt-3 flex gap-2">
          <button @click="removeMap(m)" class="text-xs border px-3 py-1 rounded-lg">Archive</button>
        </div>
      </div>
      <div v-if="maps.length===0" class="md:col-span-2 bg-white rounded-xl border p-8 text-center text-sm text-slate-500">No hazard maps.</div>
    </div>

    <div v-if="showCreate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6">
        <h3 class="font-bold">Upload Hazard Map</h3>
        <form @submit.prevent="createMap" class="mt-4 space-y-3 text-sm">
          <select v-model="form.barangay" required class="w-full border rounded-lg px-3 py-2"><option value="">Barangay *</option><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option></select>
          <input v-model="form.map_title" required placeholder="Map title" class="w-full border rounded-lg px-3 py-2" />
          <select v-model="form.hazard_type" class="w-full border rounded-lg px-3 py-2"><option>Flood</option><option>Storm Surge</option><option>Landslide</option><option>Earthquake</option></select>
          <input v-model="form.source" placeholder="Source (e.g. Project NOAH)" class="w-full border rounded-lg px-3 py-2" />
          <input v-model="form.map_url" required type="url" placeholder="https://noah.up.edu.ph/..." class="w-full border rounded-lg px-3 py-2" />
          <textarea v-model="form.description" rows="3" placeholder="Description" class="w-full border rounded-lg px-3 py-2"></textarea>
          <div v-if="err" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ err }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showCreate=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">Upload</button></div>
        </form>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/client.js'
import { useAuthStore } from '@/stores/auth.js'
const auth=useAuthStore()
const maps=ref([]); const loading=ref(true); const barangays=ref([]); const filterBarangay=ref(''); const filterHazard=ref(''); const showCreate=ref(false); const err=ref('')
const form=ref({ barangay:'', map_title:'', hazard_type:'Flood', source:'Project NOAH (DOST)', map_url:'https://noah.up.edu.ph/know-your-hazards', description:'' })
const canUpload = computed(()=> auth.isAuthenticated && (['Barangay Secretary','BDRRMC Chairperson'].includes(auth.role) || auth.user?.is_superuser))
function hazardCls(h){ const m={Flood:'bg-blue-100 text-blue-700 border-blue-200','Storm Surge':'bg-cyan-100 text-cyan-700 border-cyan-200',Landslide:'bg-amber-100 text-amber-700 border-amber-200',Earthquake:'bg-orange-100 text-orange-700 border-orange-200'}; return m[h]||'bg-slate-100 text-slate-600' }
async function load(){
  loading.value=true
  try{
    let url = auth.isAuthenticated ? '/hazard-maps/' : '/public/hazard-maps/'
    const params={}
    if(filterBarangay.value) params.barangay = filterBarangay.value
    if(filterHazard.value) params.hazard_type = filterHazard.value
    const r=await api.get(url,{params}); maps.value = r.data.results||r.data
    if(auth.isAuthenticated){ const b=await api.get('/core/barangays/'); barangays.value=b.data.results||b.data } else { try{ const pub=await api.get('/core/public-stats/'); barangays.value=[{barangay_id:'Cambanac', name:'Cambanac'},{barangay_id:'Poblacion', name:'Poblacion'}] }catch{} }
  }catch{} finally{ loading.value=false }
}
async function createMap(){
  err.value=''
  try{ await api.post('/hazard-maps/', form.value); showCreate.value=false; form.value={ barangay:'', map_title:'', hazard_type:'Flood', source:'Project NOAH (DOST)', map_url:'https://noah.up.edu.ph/know-your-hazards', description:'' }; await load() }catch(e){ err.value = JSON.stringify(e.response?.data) }
}
async function removeMap(m){
  if(!confirm('Archive?')) return
  try{ await api.delete(`/hazard-maps/${m.map_id}/`); await load() }catch{}
}
onMounted(load)
</script>
