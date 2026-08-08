<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <div class="flex flex-wrap justify-between items-center gap-3">
      <div>
        <h1 class="text-2xl font-black">Evacuation Centers</h1>
        <p class="text-sm text-slate-600">Cambanac (5 upland) · Poblacion (7 coastal) — live occupancy</p>
      </div>
      <button v-if="canCreate" @click="showCreate=true" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">+ New Center</button>
    </div>

    <div class="mt-4 grid md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div v-for="c in centers" :key="c.center_id" class="bg-white rounded-xl shadow border p-5">
        <div class="flex justify-between items-start">
          <div>
            <div class="font-bold">{{ c.name }}</div>
            <div class="text-xs text-slate-500">{{ c.barangay_name }} · {{ c.address }}</div>
          </div>
          <span :class="statusCls(c.status)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ c.status }}</span>
        </div>
        <div class="mt-3 grid grid-cols-3 gap-2 text-center">
          <div class="bg-slate-50 rounded-lg p-2"><div class="text-lg font-black">{{ c.capacity }}</div><div class="text-xs text-slate-500">Capacity</div></div>
          <div class="bg-amber-50 rounded-lg p-2"><div class="text-lg font-black">{{ c.current_occupancy }}</div><div class="text-xs text-slate-500">Occupied</div></div>
          <div class="bg-emerald-50 rounded-lg p-2"><div class="text-lg font-black">{{ c.available_space }}</div><div class="text-xs text-slate-500">Available</div></div>
        </div>
        <div class="mt-3 h-2 bg-slate-200 rounded-full overflow-hidden"><div :style="{width: c.occupancy_rate+'%'}" :class="c.occupancy_rate>80?'bg-red-500':c.occupancy_rate>50?'bg-amber-500':'bg-emerald-500'" class="h-full"></div></div>
        <div class="text-xs text-slate-500 mt-1">{{ c.occupancy_rate }}% · Contact: {{ c.contact_person }} · {{ c.contact_number }}</div>
        <div v-if="canEdit" class="mt-4 flex gap-2">
          <button @click="openUpdate(c)" class="flex-1 bg-slate-900 text-white text-sm py-2 rounded-lg font-semibold">Update Occupancy</button>
          <button v-if="canCreate" @click="archiveCenter(c)" class="text-sm border px-3 py-2 rounded-lg">Archive</button>
        </div>
        <div v-else class="mt-3 text-xs text-slate-500">Read-only — field updates require Kagawad/Tanod or Secretary.</div>
      </div>
    </div>
    <div v-if="centers.length===0 && !loading" class="mt-8 bg-white rounded-xl border p-8 text-center text-sm text-slate-500">No centers.</div>
    <div v-if="loading" class="mt-4 text-sm text-slate-500">Loading...</div>

    <!-- Create modal -->
    <div v-if="showCreate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-md w-full p-6">
        <h3 class="font-bold">New Evacuation Center</h3>
        <form @submit.prevent="createCenter" class="mt-4 space-y-3 text-sm">
          <select v-model="form.barangay" required class="w-full border rounded-lg px-3 py-2"><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option></select>
          <input v-model="form.name" required placeholder="Name" class="w-full border rounded-lg px-3 py-2" />
          <input v-model="form.address" required placeholder="Address" class="w-full border rounded-lg px-3 py-2" />
          <div class="grid grid-cols-2 gap-3">
            <input v-model.number="form.capacity" type="number" required min="1" placeholder="Capacity" class="border rounded-lg px-3 py-2" />
            <select v-model="form.status" class="border rounded-lg px-3 py-2"><option>Active</option><option>Inactive</option><option>Under Maintenance</option></select>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <input v-model="form.contact_person" placeholder="Contact person" class="border rounded-lg px-3 py-2" />
            <input v-model="form.contact_number" placeholder="Contact number" class="border rounded-lg px-3 py-2" />
          </div>
          <div v-if="err" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ err }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showCreate=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">Create</button></div>
        </form>
      </div>
    </div>

    <!-- Update occupancy modal -->
    <div v-if="showUpdate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-md w-full p-6">
        <h3 class="font-bold">Update — {{ updating.name }}</h3>
        <form @submit.prevent="submitUpdate" class="mt-4 space-y-3 text-sm">
          <div><label class="font-semibold">Current Occupancy (0-{{ updating.capacity }})</label><input v-model.number="updForm.current_occupancy" type="number" :min="0" :max="updating.capacity" class="w-full border rounded-lg px-3 py-2" /></div>
          <div><label class="font-semibold">Status</label><select v-model="updForm.status" class="w-full border rounded-lg px-3 py-2"><option>Active</option><option>Inactive</option><option>Under Maintenance</option></select></div>
          <div><label class="font-semibold">Contact Person</label><input v-model="updForm.contact_person" class="w-full border rounded-lg px-3 py-2" /></div>
          <div><label class="font-semibold">Contact Number</label><input v-model="updForm.contact_number" class="w-full border rounded-lg px-3 py-2" /></div>
          <div v-if="updErr" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ updErr }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showUpdate=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-emerald-600 text-white px-4 py-2 rounded-lg font-bold">Save</button></div>
          <p class="text-xs text-slate-500">Kagawad/Tanod manages occupancy, resources, facility condition, and status. Secretary/Chair can modify during active disaster.</p>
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
const centers = ref([]); const loading=ref(true); const barangays=ref([])
const showCreate=ref(false); const err=ref(''); const form=ref({ barangay:'', name:'', address:'', capacity: 100, status:'Active', contact_person:'', contact_number:'' })
const showUpdate=ref(false); const updating=ref({}); const updForm=ref({}); const updErr=ref('')
const canCreate = computed(()=> auth.role==='Barangay Secretary' || auth.user?.is_superuser)
const canEdit = computed(()=> ['Barangay Secretary','Barangay Kagawad-Tanod','BDRRMC Chairperson'].includes(auth.role) || auth.user?.is_superuser)
function statusCls(s){ if(s==='Active') return 'bg-emerald-100 text-emerald-700 border-emerald-200'; if(s==='Under Maintenance') return 'bg-amber-100 text-amber-700 border-amber-200'; return 'bg-slate-100 text-slate-600 border-slate-200' }
async function load(){
  loading.value=true
  try{
    const r=await api.get('/evacuation-centers/'); centers.value = r.data.results || r.data
    const b=await api.get('/core/barangays/'); barangays.value = b.data.results||b.data; if(barangays.value.length && !form.value.barangay) form.value.barangay=barangays.value[0].barangay_id
  }catch{} finally{ loading.value=false }
}
async function createCenter(){
  err.value=''
  try{ await api.post('/evacuation-centers/', form.value); showCreate.value=false; form.value={ barangay: barangays.value[0]?.barangay_id||'', name:'', address:'', capacity:100, status:'Active', contact_person:'', contact_number:'' }; await load() }catch(e){ err.value=e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
function openUpdate(c){ updating.value=c; updForm.value={ current_occupancy:c.current_occupancy, status:c.status, contact_person:c.contact_person, contact_number:c.contact_number }; showUpdate.value=true; updErr.value='' }
async function submitUpdate(){
  updErr.value=''
  try{ await api.post(`/evacuation-centers/${updating.value.center_id}/update-occupancy/`, updForm.value); showUpdate.value=false; await load() }catch(e){ updErr.value=e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
async function archiveCenter(c){
  if(!confirm('Archive '+c.name+'?')) return
  try{ await api.delete(`/evacuation-centers/${c.center_id}/`); await load() }catch(e){ alert('Failed') }
}
onMounted(load)
</script>
