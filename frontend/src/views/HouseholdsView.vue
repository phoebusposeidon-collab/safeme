<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <div class="flex flex-wrap justify-between items-center gap-3">
      <div>
        <h1 class="text-2xl font-black">Households</h1>
        <p class="text-sm text-slate-600">CART classification runs automatically on create/update</p>
      </div>
      <button v-if="canCreate" @click="showCreate=true" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold hover:bg-cyan-800">+ New Household</button>
    </div>

    <!-- filters -->
    <div class="mt-4 bg-white rounded-xl shadow border p-4 flex flex-wrap gap-3 items-end">
      <div class="flex-1 min-w-[200px]">
        <label class="text-xs font-bold text-slate-600">Search</label>
        <input v-model="search" @input="debouncedLoad" placeholder="Head, household #, contact, purok" class="w-full border rounded-lg px-3 py-2 text-sm" />
      </div>
      <div>
        <label class="text-xs font-bold text-slate-600">Priority</label>
        <select v-model="priority" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
          <option value="">All</option>
          <option>High</option><option>Medium</option><option>Low</option>
        </select>
      </div>
      <div>
        <label class="text-xs font-bold text-slate-600">Purok</label>
        <select v-model="purok" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
          <option value="">All</option>
          <option v-for="p in puroks" :key="p" :value="p">{{ p }}</option>
        </select>
      </div>
      <div>
        <label class="text-xs font-bold text-slate-600">Barangay</label>
        <select v-model="barangay" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
          <option value="">All</option>
          <option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option>
        </select>
      </div>
      <button @click="load" class="bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-semibold">Filter</button>
    </div>

    <!-- BHW warning -->
    <div v-if="isBHW" class="mt-4 bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-sm text-emerald-800">
      You are assigned to <span class="font-bold">{{ auth.user.assigned_purok }}</span>. You can only update <span class="font-semibold">health indicators</span> for households in this purok. Other edits are restricted.
    </div>

    <!-- table -->
    <div class="mt-4 bg-white rounded-xl shadow border overflow-hidden">
      <div v-if="loading" class="p-8 text-center text-sm text-slate-500">Loading households...</div>
      <div v-else class="overflow-auto">
        <table class="w-full text-sm">
          <thead class="bg-slate-50 text-xs text-slate-600"><tr>
            <th class="text-left px-4 py-3">Household</th>
            <th class="text-left px-4 py-3">Purok / Barangay</th>
            <th class="text-left px-4 py-3">Members</th>
            <th class="text-left px-4 py-3">Priority</th>
            <th class="text-left px-4 py-3">Score</th>
            <th class="text-right px-4 py-3">Actions</th>
          </tr></thead>
          <tbody>
            <tr v-for="h in households" :key="h.household_id" class="border-t hover:bg-slate-50">
              <td class="px-4 py-3">
                <div class="font-bold">{{ h.household_number }}</div>
                <div class="text-xs text-slate-600">{{ h.head_of_family }}</div>
                <div class="text-xs font-mono text-slate-500">{{ h.contact_number || 'NO NUMBER' }}</div>
              </td>
              <td class="px-4 py-3"><div class="font-medium">{{ h.purok }}</div><div class="text-xs text-slate-500">{{ h.barangay_name }}</div><div class="text-xs text-slate-400 truncate max-w-[180px]">{{ h.address }}</div></td>
              <td class="px-4 py-3 text-center">{{ h.total_members }}</td>
              <td class="px-4 py-3"><PriorityBadge :priority="h.evacuation_priority" /></td>
              <td class="px-4 py-3 font-bold">{{ h.priority_score ?? '—' }}</td>
              <td class="px-4 py-3 text-right">
                <div class="flex justify-end gap-1 flex-wrap">
                  <router-link :to="`/households/${h.household_id}`" class="text-cyan-700 font-semibold hover:underline text-xs border px-2 py-1 rounded">View</router-link>
                  <button v-if="canEdit" @click="openVuln(h)" class="text-amber-700 font-semibold hover:underline text-xs border px-2 py-1 rounded">Vuln.</button>
                  <button v-if="canEdit" @click="editHousehold(h)" class="text-slate-700 hover:underline text-xs border px-2 py-1 rounded">Edit</button>
                  <button v-if="canArchive" @click="archive(h)" class="text-red-600 hover:underline text-xs border px-2 py-1 rounded">Archive</button>
                </div>
              </td>
            </tr>
            <tr v-if="households.length===0"><td colspan="6" class="px-4 py-12 text-center text-slate-500">No households found.</td></tr>
          </tbody>
        </table>
      </div>
      <div class="p-4 flex justify-between items-center border-t bg-slate-50 text-sm">
        <div>Page {{ page }} — {{ totalCount }} total</div>
        <div class="flex gap-2">
          <button :disabled="page<=1" @click="page--; load()" class="border px-3 py-1 rounded bg-white disabled:opacity-40">Prev</button>
          <button :disabled="!next" @click="page++; load()" class="border px-3 py-1 rounded bg-white disabled:opacity-40">Next</button>
        </div>
      </div>
    </div>

    <!-- Create modal -->
    <div v-if="showCreate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6 max-h-[90vh] overflow-auto">
        <h3 class="font-bold text-lg">{{ editing ? 'Edit Household' : 'New Household' }}</h3>
        <form @submit.prevent="submitCreate" class="mt-4 space-y-3 text-sm">
          <div>
            <label class="font-semibold">Barangay *</label>
            <select v-model="form.barangay" required class="w-full border rounded-lg px-3 py-2">
              <option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option>
            </select>
          </div>
          <div>
            <label class="font-semibold">Household Number *</label>
            <input v-model="form.household_number" required placeholder="e.g. CAM-0123" class="w-full border rounded-lg px-3 py-2" />
          </div>
          <div>
            <label class="font-semibold">Head of Family *</label>
            <input v-model="form.head_of_family" required class="w-full border rounded-lg px-3 py-2" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div><label class="font-semibold">Contact</label><input v-model="form.contact_number" placeholder="09..." class="w-full border rounded-lg px-3 py-2" /></div>
            <div><label class="font-semibold">Purok *</label><input v-model="form.purok" required list="puroklist" placeholder="Purok 1" class="w-full border rounded-lg px-3 py-2" /><datalist id="puroklist"><option v-for="p in puroks" :key="p" :value="p" /></datalist></div>
          </div>
          <div><label class="font-semibold">Address *</label><input v-model="form.address" required class="w-full border rounded-lg px-3 py-2" /></div>
          <div><label class="font-semibold">Total Members</label><input v-model.number="form.total_members" type="number" min="1" class="w-full border rounded-lg px-3 py-2" /></div>
          <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ error }}</div>
          <div class="flex gap-2 justify-end">
            <button type="button" @click="showCreate=false; editing=null" class="px-4 py-2 rounded-lg border">Cancel</button>
            <button type="submit" :disabled="submitting" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold disabled:opacity-50">{{ submitting ? 'Saving...' : (editing ? 'Update & Re-classify' : 'Create & Classify') }}</button>
          </div>
          <p class="text-xs text-slate-500">On save, CART will automatically compute evacuation_priority and priority_score.</p>
        </form>
      </div>
    </div>

    <!-- Vulnerability modal -->
    <div v-if="showVuln" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-xl w-full p-6 max-h-[90vh] overflow-auto">
        <h3 class="font-bold">Vulnerability Indicators — {{ vulnHousehold?.household_number }}</h3>
        <p class="text-xs text-slate-500">{{ vulnHousehold?.head_of_family }} · {{ vulnHousehold?.purok }}</p>
        <form @submit.prevent="submitVuln" class="mt-4 space-y-3 text-sm">
          <div class="grid grid-cols-2 gap-3">
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.has_senior_citizen" /> Senior citizen</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.has_pwd" /> PWD</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.has_pregnant_member" /> Pregnant</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.has_child" /> Child (minor)</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.has_solo_parent" /> Solo parent</label>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div><label class="font-semibold">House Material</label><select v-model="vulnForm.house_material" class="w-full border rounded-lg px-3 py-2"><option>Concrete</option><option>Mixed</option><option>Light</option><option>Salvaged</option></select></div>
            <div><label class="font-semibold">Roof Material</label><select v-model="vulnForm.roof_material" class="w-full border rounded-lg px-3 py-2"><option>GI Sheet</option><option>Cogon</option><option>Mixed</option><option>Concrete</option></select></div>
            <div><label class="font-semibold">Hazard Zone</label><select v-model="vulnForm.hazard_zone" class="w-full border rounded-lg px-3 py-2"><option>High</option><option>Medium</option><option>Low</option></select></div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.flood_prone" /> Flood prone</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.storm_surge_prone" /> Storm surge</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.landslide_prone" /> Landslide</label>
            <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="vulnForm.coastal_zone" /> Coastal zone</label>
          </div>
          <div v-if="vulnError" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ vulnError }}</div>
          <div v-if="vulnResult" class="bg-cyan-50 border border-cyan-200 rounded-lg p-3">
            <div class="font-bold">CART Result: <PriorityBadge :priority="vulnResult.priority" /> Score {{ vulnResult.score }}</div>
          </div>
          <div class="flex gap-2 justify-end">
            <button type="button" @click="showVuln=false" class="px-4 py-2 rounded-lg border">Close</button>
            <button type="submit" :disabled="vulnSubmitting" class="bg-amber-600 text-white px-4 py-2 rounded-lg font-bold disabled:opacity-50">{{ vulnSubmitting ? 'Saving...' : 'Save & Re-classify' }}</button>
          </div>
          <p v-if="isBHW" class="text-xs text-emerald-700">BHW: only health fields will be accepted — other fields are ignored per RBAC.</p>
        </form>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/client.js'
import { useAuthStore } from '@/stores/auth.js'
import PriorityBadge from '@/components/PriorityBadge.vue'
const auth = useAuthStore()

const households = ref([])
const loading = ref(true)
const search = ref('')
const priority = ref('')
const purok = ref('')
const barangay = ref('')
const page = ref(1)
const next = ref(null)
const totalCount = ref(0)
const barangays = ref([])
const puroks = ['Purok 1','Purok 2','Purok 3','Purok 4','Purok 5','Purok 6','Purok 7','Purok 8']
const showCreate = ref(false)
const editing = ref(null)
const submitting = ref(false)
const error = ref('')
const form = ref({ barangay:'', household_number:'', head_of_family:'', contact_number:'', address:'', purok:'', total_members: 1 })
const showVuln = ref(false)
const vulnHousehold = ref(null)
const vulnForm = ref({ has_senior_citizen:false, has_pwd:false, has_pregnant_member:false, has_child:false, has_solo_parent:false, house_material:'Mixed', roof_material:'GI Sheet', hazard_zone:'Medium', flood_prone:false, storm_surge_prone:false, landslide_prone:false, coastal_zone:false })
const vulnSubmitting = ref(false)
const vulnError = ref('')
const vulnResult = ref(null)

const isBHW = computed(()=> auth.role==='Barangay Healthworker')
const canCreate = computed(()=> ['Barangay Secretary'].includes(auth.role) || auth.user?.is_superuser)
const canEdit = computed(()=> ['Barangay Secretary','Barangay Kagawad-Tanod','Barangay Healthworker'].includes(auth.role) || auth.user?.is_superuser)
const canArchive = computed(()=> ['Barangay Secretary'].includes(auth.role) || auth.user?.is_superuser)

let debounceTimer=null
function debouncedLoad(){ clearTimeout(debounceTimer); debounceTimer=setTimeout(()=>{ page.value=1; load()},400)}

async function loadBarangays(){
  try{ const r=await api.get('/core/barangays/'); barangays.value=r.data.results||r.data; if(barangays.value.length && !form.value.barangay) form.value.barangay=barangays.value[0].barangay_id }catch{}
}
async function load(){
  loading.value=true
  try{
    const params={ page: page.value, search: search.value||undefined, priority: priority.value||undefined, purok: purok.value||undefined, barangay: barangay.value||undefined }
    const r=await api.get('/households/',{params})
    households.value = r.data.results || r.data
    totalCount.value = r.data.count || households.value.length
    next.value = r.data.next
  }catch(e){ console.error(e) } finally{ loading.value=false }
}
function editHousehold(h){
  editing.value=h
  form.value={ barangay:h.barangay, household_number:h.household_number, head_of_family:h.head_of_family, contact_number:h.contact_number, address:h.address, purok:h.purok, total_members:h.total_members }
  showCreate.value=true
}
async function submitCreate(){
  error.value=''; submitting.value=true
  try{
    if(editing.value){
      await api.patch(`/households/${editing.value.household_id}/`, form.value)
    }else{
      await api.post('/households/', form.value)
    }
    showCreate.value=false; editing.value=null
    form.value={ barangay: barangays.value[0]?.barangay_id||'', household_number:'', head_of_family:'', contact_number:'', address:'', purok:'', total_members:1 }
    await load()
  }catch(e){ error.value = e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Failed' }
  finally{ submitting.value=false }
}
async function archive(h){
  if(!confirm(`Archive ${h.household_number}?`)) return
  try{ await api.delete(`/households/${h.household_id}/`); await load() }catch(e){ alert('Failed: '+ (e.response?.data?.detail||e.message)) }
}
async function openVuln(h){
  vulnHousehold.value=h
  vulnError.value=''; vulnResult.value=null
  try{
    const r=await api.get(`/households/${h.household_id}/vulnerability/`)
    // r.data is either vulnerability object or wrapper with vulnerability+household
    const data = r.data.vulnerability || r.data
    Object.assign(vulnForm.value, data)
  }catch{
    // use defaults
    vulnForm.value={ has_senior_citizen:false, has_pwd:false, has_pregnant_member:false, has_child:false, has_solo_parent:false, house_material:'Mixed', roof_material:'GI Sheet', hazard_zone:'Medium', flood_prone:false, storm_surge_prone:false, landslide_prone:false, coastal_zone:false }
  }
  showVuln.value=true
}
async function submitVuln(){
  vulnError.value=''; vulnResult.value=null; vulnSubmitting.value=true
  try{
    const r=await api.patch(`/households/${vulnHousehold.value.household_id}/vulnerability/`, vulnForm.value)
    vulnResult.value={ priority: r.data.household?.evacuation_priority, score: r.data.household?.priority_score }
    await load()
  }catch(e){ vulnError.value = e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Failed' }
  finally{ vulnSubmitting.value=false }
}
onMounted(async()=>{ await loadBarangays(); await load() })
</script>
