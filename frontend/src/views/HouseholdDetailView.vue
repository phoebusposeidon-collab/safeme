<template>
  <div class="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <router-link to="/households" class="text-sm text-cyan-700 hover:underline">← Back to households</router-link>
    <div v-if="loading" class="mt-4 text-sm text-slate-500">Loading...</div>
    <div v-else-if="!household" class="mt-4 text-sm text-slate-500">Not found.</div>
    <div v-else>
      <div class="mt-4 bg-white rounded-2xl shadow border p-6">
        <div class="flex flex-wrap justify-between gap-4">
          <div>
            <div class="text-xs text-slate-500 font-bold tracking-wide">{{ household.household_number }} · {{ household.barangay_name }}</div>
            <div class="text-2xl font-black">{{ household.head_of_family }}</div>
            <div class="text-sm text-slate-600">{{ household.address }} · {{ household.purok }} · {{ household.total_members }} members</div>
            <div class="text-sm font-mono text-slate-700 mt-1">Contact: {{ household.contact_number || 'NO NUMBER ⚠️ siren fallback' }}</div>
          </div>
          <div class="text-right">
            <PriorityBadge :priority="household.evacuation_priority" />
            <div class="text-2xl font-black mt-1">{{ household.priority_score }} <span class="text-sm font-normal text-slate-500">/100</span></div>
            <div class="text-xs text-slate-500">CART priority</div>
          </div>
        </div>
        <div v-if="household.vulnerability" class="mt-6 grid md:grid-cols-2 gap-4">
          <div class="bg-slate-50 rounded-xl p-4">
            <div class="text-xs font-bold tracking-wide">VULNERABILITY FLAGS</div>
            <div class="mt-2 flex flex-wrap gap-1.5">
              <span v-if="household.vulnerability.has_senior_citizen" class="text-xs bg-red-100 border border-red-200 text-red-700 px-2 py-1 rounded-full font-semibold">Senior</span>
              <span v-if="household.vulnerability.has_pwd" class="text-xs bg-red-100 border border-red-200 text-red-700 px-2 py-1 rounded-full font-semibold">PWD</span>
              <span v-if="household.vulnerability.has_pregnant_member" class="text-xs bg-red-100 border border-red-200 text-red-700 px-2 py-1 rounded-full font-semibold">Pregnant</span>
              <span v-if="household.vulnerability.has_child" class="text-xs bg-red-100 border border-red-200 text-red-700 px-2 py-1 rounded-full font-semibold">Child</span>
              <span v-if="household.vulnerability.has_solo_parent" class="text-xs bg-red-100 border border-red-200 text-red-700 px-2 py-1 rounded-full font-semibold">Solo Parent</span>
              <span v-if="!household.vulnerability.has_senior_citizen && !household.vulnerability.has_pwd && !household.vulnerability.has_pregnant_member && !household.vulnerability.has_child" class="text-xs text-slate-500">No vulnerable flags</span>
            </div>
            <div class="mt-3 text-sm">House: <span class="font-semibold">{{ household.vulnerability.house_material }}</span> · Roof: <span class="font-semibold">{{ household.vulnerability.roof_material }}</span> · Zone: <span class="font-semibold">{{ household.vulnerability.hazard_zone }}</span></div>
            <div class="mt-2 flex flex-wrap gap-1.5">
              <span v-if="household.vulnerability.flood_prone" class="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">Flood</span>
              <span v-if="household.vulnerability.storm_surge_prone" class="text-xs bg-cyan-100 text-cyan-700 px-2 py-0.5 rounded-full">Storm surge</span>
              <span v-if="household.vulnerability.landslide_prone" class="text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">Landslide</span>
              <span v-if="household.vulnerability.coastal_zone" class="text-xs bg-teal-100 text-teal-700 px-2 py-0.5 rounded-full">Coastal</span>
            </div>
          </div>
          <div class="bg-cyan-50 border border-cyan-200 rounded-xl p-4">
            <div class="text-xs font-bold tracking-wide text-cyan-800">EVACUATION ADVISORY</div>
            <div class="mt-2 text-sm font-bold" :class="household.evacuation_priority==='High'?'text-red-700':household.evacuation_priority==='Medium'?'text-amber-700':'text-emerald-700'">
              {{ household.evacuation_priority==='High' ? '🔴 Immediate evacuation' : household.evacuation_priority==='Medium' ? '🟡 Prepare to evacuate' : '🟢 Monitor & standby' }}
            </div>
            <div class="text-xs text-slate-700 mt-1">Priority score {{ household.priority_score }} computed by CART (Gini) on 12 features. See <router-link to="/maps" class="underline">hazard maps</router-link> for reference.</div>
          </div>
        </div>
      </div>

      <!-- Members -->
      <div class="mt-6 bg-white rounded-xl shadow border overflow-hidden">
        <div class="p-4 flex justify-between items-center border-b">
          <h3 class="font-bold">Household Members ({{ members.length }})</h3>
          <button v-if="canEdit" @click="showAdd=true" class="text-sm bg-cyan-700 text-white px-3 py-1.5 rounded-lg font-semibold">+ Add Member</button>
        </div>
        <div class="overflow-auto">
          <table class="w-full text-sm">
            <thead class="bg-slate-50 text-xs text-slate-600"><tr><th class="text-left px-4 py-2">Name</th><th class="text-left px-4 py-2">Age/Sex</th><th class="text-left px-4 py-2">Relationship</th><th class="text-left px-4 py-2">Flags</th><th v-if="canEdit" class="text-right px-4 py-2">Action</th></tr></thead>
            <tbody>
              <tr v-for="m in members" :key="m.member_id" class="border-t">
                <td class="px-4 py-2 font-medium">{{ m.full_name }}</td>
                <td class="px-4 py-2">{{ m.age }} / {{ m.sex }}</td>
                <td class="px-4 py-2">{{ m.relationship }}</td>
                <td class="px-4 py-2">
                  <span v-if="m.is_senior_citizen" class="text-xs bg-red-100 text-red-700 px-1.5 py-0.5 rounded">Senior</span>
                  <span v-if="m.is_pwd" class="text-xs bg-red-100 text-red-700 px-1.5 py-0.5 rounded ml-1">PWD</span>
                  <span v-if="m.is_pregnant" class="text-xs bg-pink-100 text-pink-700 px-1.5 py-0.5 rounded ml-1">Pregnant</span>
                  <span v-if="m.is_child" class="text-xs bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded ml-1">Child</span>
                  <span v-if="!m.is_senior_citizen && !m.is_pwd && !m.is_pregnant && !m.is_child" class="text-xs text-slate-400">—</span>
                </td>
                <td v-if="canEdit" class="px-4 py-2 text-right">
                  <button @click="removeMember(m)" class="text-xs text-red-600 hover:underline">Remove</button>
                </td>
              </tr>
              <tr v-if="members.length===0"><td colspan="5" class="px-4 py-8 text-center text-slate-500">No members.</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Add member modal -->
      <div v-if="showAdd" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
        <div class="bg-white rounded-2xl shadow-xl max-w-md w-full p-6">
          <h3 class="font-bold">Add Member</h3>
          <form @submit.prevent="addMember" class="mt-4 space-y-3 text-sm">
            <input v-model="newMember.full_name" required placeholder="Full name" class="w-full border rounded-lg px-3 py-2" />
            <div class="grid grid-cols-2 gap-3">
              <input v-model.number="newMember.age" type="number" required min="0" placeholder="Age" class="border rounded-lg px-3 py-2" />
              <select v-model="newMember.sex" class="border rounded-lg px-3 py-2"><option>Male</option><option>Female</option></select>
            </div>
            <input v-model="newMember.relationship" placeholder="Relationship (Head, Spouse, Child...)" class="w-full border rounded-lg px-3 py-2" />
            <div class="grid grid-cols-2 gap-2">
              <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="newMember.is_senior_citizen" /> Senior</label>
              <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="newMember.is_pwd" /> PWD</label>
              <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="newMember.is_pregnant" /> Pregnant</label>
              <label class="flex items-center gap-2 border rounded-lg px-3 py-2"><input type="checkbox" v-model="newMember.is_child" /> Child</label>
            </div>
            <div v-if="addError" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ addError }}</div>
            <div class="flex justify-end gap-2">
              <button type="button" @click="showAdd=false" class="px-4 py-2 rounded-lg border">Cancel</button>
              <button type="submit" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">Add</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/api/client.js'
import { useAuthStore } from '@/stores/auth.js'
import PriorityBadge from '@/components/PriorityBadge.vue'
const route = useRoute()
const auth = useAuthStore()
const household = ref(null)
const members = ref([])
const loading = ref(true)
const showAdd = ref(false)
const addError = ref('')
const newMember = ref({ full_name:'', age: 25, sex:'Male', relationship:'Member', is_senior_citizen:false, is_pwd:false, is_pregnant:false, is_child:false })
const canEdit = computed(()=> ['Barangay Secretary','Barangay Kagawad-Tanod'].includes(auth.role) || auth.user?.is_superuser)

async function load(){
  loading.value=true
  try{
    const r=await api.get(`/households/${route.params.id}/`)
    household.value=r.data
    const m=await api.get('/household-members/',{params:{household: route.params.id}})
    members.value = m.data.results || m.data
  }catch(e){ console.error(e) } finally{ loading.value=false }
}
async function addMember(){
  addError.value=''
  try{
    await api.post('/household-members/', { ...newMember.value, household: route.params.id })
    showAdd.value=false
    newMember.value={ full_name:'', age:25, sex:'Male', relationship:'Member', is_senior_citizen:false, is_pwd:false, is_pregnant:false, is_child:false }
    await load()
  }catch(e){ addError.value = e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
async function removeMember(m){
  if(!confirm('Remove '+m.full_name+'?')) return
  try{ await api.delete(`/household-members/${m.member_id}/`); await load() }catch(e){ alert('Failed') }
}
onMounted(load)
</script>
