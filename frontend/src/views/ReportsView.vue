<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <h1 class="text-2xl font-black">Reports</h1>
    <p class="text-sm text-slate-600">Role-scoped: Secretary/Kagawad/Chair generate demographic & logistics; MDRRMO gets municipal compliance; BHW gets zone checklists.</p>

    <div class="mt-4 flex flex-wrap gap-2">
      <button v-for="t in tabs" :key="t.id" @click="active=t.id" :class="active===t.id?'bg-slate-900 text-white':'bg-white border'" class="px-4 py-2 rounded-lg text-sm font-semibold">{{ t.label }}</button>
      <button @click="printPage" class="ml-auto bg-cyan-700 text-white px-4 py-2 rounded-lg text-sm font-bold">Print / Save PDF</button>
    </div>

    <!-- Demographic -->
    <div v-if="active==='demo'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">Demographic Summary</h3>
      <div v-if="demoLoading" class="text-sm text-slate-500">Loading...</div>
      <div v-else>
        <div class="mt-4 grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div class="bg-slate-50 rounded-xl p-4"><div class="text-xs text-slate-500">Households</div><div class="text-2xl font-black">{{ demo.total_households }}</div></div>
          <div class="bg-slate-50 rounded-xl p-4"><div class="text-xs text-slate-500">Members</div><div class="text-2xl font-black">{{ demo.total_members }}</div></div>
          <div class="bg-red-50 rounded-xl p-4"><div class="text-xs text-red-700">High Priority</div><div class="text-2xl font-black text-red-700">{{ demo.by_priority?.find(p=>p.evacuation_priority==='High')?.count || 0 }}</div></div>
          <div class="bg-emerald-50 rounded-xl p-4"><div class="text-xs text-emerald-700">Low Priority</div><div class="text-2xl font-black text-emerald-700">{{ demo.by_priority?.find(p=>p.evacuation_priority==='Low')?.count || 0 }}</div></div>
        </div>
        <div class="mt-6 grid md:grid-cols-2 gap-6">
          <div>
            <h4 class="font-bold text-sm">By Barangay</h4>
            <table class="w-full text-sm mt-2"><thead class="text-xs text-slate-500"><tr><th class="text-left">Barangay</th><th class="text-right">Households</th></tr></thead><tbody><tr v-for="r in demo.by_barangay" :key="r.barangay__name" class="border-t"><td>{{ r.barangay__name }}</td><td class="text-right">{{ r.count }}</td></tr></tbody></table>
          </div>
          <div>
            <h4 class="font-bold text-sm">By Purok</h4>
            <table class="w-full text-sm mt-2"><thead class="text-xs text-slate-500"><tr><th class="text-left">Purok</th><th class="text-right">Count</th></tr></thead><tbody><tr v-for="r in demo.by_purok" :key="r.purok" class="border-t"><td>{{ r.purok }}</td><td class="text-right">{{ r.count }}</td></tr></tbody></table>
          </div>
        </div>
      </div>
    </div>

    <!-- Vulnerability -->
    <div v-if="active==='vuln'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">Vulnerability Statistics</h3>
      <div v-if="vulnLoading" class="text-sm text-slate-500">Loading...</div>
      <div v-else>
        <div class="grid grid-cols-3 gap-3">
          <div class="bg-red-50 border border-red-200 rounded-xl p-3 text-center"><div class="text-2xl font-black text-red-700">{{ vuln.high }}</div><div class="text-xs">High</div></div>
          <div class="bg-amber-50 border border-amber-200 rounded-xl p-3 text-center"><div class="text-2xl font-black text-amber-700">{{ vuln.medium }}</div><div class="text-xs">Medium</div></div>
          <div class="bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-center"><div class="text-2xl font-black text-emerald-700">{{ vuln.low }}</div><div class="text-xs">Low</div></div>
        </div>
        <div class="mt-6 grid md:grid-cols-2 gap-6">
          <div>
            <h4 class="font-bold text-sm">Vulnerable Sectors</h4>
            <div class="mt-2 space-y-1 text-sm">
              <div v-for="(v,k) in vuln.vulnerable_sectors" :key="k" class="flex justify-between border-b py-1"><span class="capitalize">{{ k }}</span><span class="font-bold">{{ v }}</span></div>
            </div>
          </div>
          <div>
            <h4 class="font-bold text-sm">Hazard Exposure</h4>
            <div class="mt-2 space-y-1 text-sm">
              <div v-for="(v,k) in vuln.hazard_exposure" :key="k" class="flex justify-between border-b py-1"><span class="capitalize">{{ k.replace('_',' ') }}</span><span class="font-bold">{{ v }}</span></div>
            </div>
          </div>
        </div>
        <div class="mt-6">
          <h4 class="font-bold text-sm">By Purok (High)</h4>
          <table class="w-full text-sm mt-2"><thead class="text-xs text-slate-500"><tr><th class="text-left">Purok</th><th class="text-right">Total</th><th class="text-right">High</th></tr></thead><tbody><tr v-for="r in vuln.by_purok" :key="r.purok" class="border-t"><td>{{ r.purok }}</td><td class="text-right">{{ r.total }}</td><td class="text-right font-bold text-red-700">{{ r.high }}</td></tr></tbody></table>
        </div>
      </div>
    </div>

    <!-- Centers -->
    <div v-if="active==='centers'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">Evacuation Center Logs</h3>
      <div v-if="centersLoading" class="text-sm text-slate-500">Loading...</div>
      <div v-else class="overflow-auto">
        <table class="w-full text-sm"><thead class="text-xs text-slate-500"><tr><th class="text-left">Center</th><th class="text-left">Barangay</th><th class="text-right">Capacity</th><th class="text-right">Occupied</th><th class="text-right">Available</th><th class="text-right">Rate</th><th>Status</th></tr></thead><tbody><tr v-for="c in centerLogs.centers" :key="c.center_id" class="border-t"><td>{{ c.name }}</td><td>{{ c.barangay }}</td><td class="text-right">{{ c.capacity }}</td><td class="text-right">{{ c.current_occupancy }}</td><td class="text-right">{{ c.available }}</td><td class="text-right">{{ c.occupancy_rate }}%</td><td><span class="text-xs px-2 py-1 rounded-full border" :class="c.status==='Active'?'bg-emerald-100 text-emerald-700':'bg-slate-100'">{{ c.status }}</span></td></tr></tbody></table>
      </div>
    </div>

    <!-- SMS -->
    <div v-if="active==='sms'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">SMS Transmission Records</h3>
      <div v-if="smsLoading" class="text-sm text-slate-500">Loading...</div>
      <div v-else>
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div class="bg-slate-50 rounded-xl p-3"><div class="text-xs text-slate-500">Broadcasts</div><div class="text-xl font-black">{{ sms.total_broadcasts }}</div></div>
          <div class="bg-amber-50 rounded-xl p-3"><div class="text-xs text-amber-700">Pending</div><div class="text-xl font-black text-amber-700">{{ sms.pending }}</div></div>
          <div class="bg-emerald-50 rounded-xl p-3"><div class="text-xs text-emerald-700">Sent</div><div class="text-xl font-black text-emerald-700">{{ sms.sent }}</div></div>
          <div class="bg-red-50 rounded-xl p-3"><div class="text-xs text-red-700">Recipients</div><div class="text-xl font-black text-red-700">{{ sms.total_recipients }}</div></div>
        </div>
        <div class="mt-4">
          <h4 class="font-bold text-sm">Recent</h4>
          <table class="w-full text-sm mt-2"><thead class="text-xs text-slate-500"><tr><th class="text-left">Subject</th><th>Type</th><th>Approval</th><th>Status</th><th class="text-right">Sent/Total</th></tr></thead><tbody><tr v-for="r in sms.recent" :key="r.sms_id" class="border-t"><td>{{ r.subject }}</td><td>{{ r.recipient_type }}</td><td>{{ r.approval_status }}</td><td>{{ r.status }}</td><td class="text-right">{{ r.sent_count }}/{{ r.total_recipients }}</td></tr></tbody></table>
        </div>
      </div>
    </div>

    <!-- BHW checklist -->
    <div v-if="active==='checklist'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">Zone-Specific Vulnerable-Sector Checklist <span class="text-xs font-normal text-slate-500">(BHW)</span></h3>
      <div class="mt-2 flex gap-2">
        <input v-model="checkPurok" placeholder="Purok (e.g. Purok 1)" class="border rounded-lg px-3 py-2 text-sm" />
        <button @click="loadChecklist" class="bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-semibold">Load</button>
      </div>
      <div v-if="checkLoading" class="text-sm text-slate-500 mt-2">Loading...</div>
      <div v-else class="mt-4">
        <div class="text-sm">Purok: <span class="font-bold">{{ checklist.purok || '—' }}</span> · Count: {{ checklist.count }}</div>
        <div class="mt-3 overflow-auto">
          <table class="w-full text-sm"><thead class="text-xs text-slate-500"><tr><th class="text-left">Household</th><th>Head</th><th>Priority</th><th>Flags</th><th>Contact</th></tr></thead><tbody><tr v-for="h in checklist.households" :key="h.household_number" class="border-t"><td>{{ h.household_number }}</td><td>{{ h.head }}</td><td><span class="text-xs font-bold px-2 py-1 rounded-full" :class="h.priority==='High'?'bg-red-100 text-red-700':h.priority==='Medium'?'bg-amber-100 text-amber-700':'bg-emerald-100 text-emerald-700'">{{ h.priority }}</span></td><td>{{ h.flags.join(', ') }}</td><td class="font-mono text-xs">{{ h.contact }}</td></tr></tbody></table>
        </div>
      </div>
    </div>

    <!-- Compliance -->
    <div v-if="active==='compliance'" class="mt-6 bg-white rounded-xl shadow border p-6">
      <h3 class="font-bold">Municipal Compliance Report <span class="text-xs font-normal text-slate-500">(MDRRMO)</span></h3>
      <div v-if="complianceLoading" class="text-sm text-slate-500">Loading...</div>
      <div v-else>
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div class="bg-slate-50 rounded-xl p-3"><div class="text-xs">Households</div><div class="text-xl font-black">{{ compliance.municipal_totals?.households }}</div></div>
          <div class="bg-red-50 rounded-xl p-3"><div class="text-xs text-red-700">High</div><div class="text-xl font-black text-red-700">{{ compliance.municipal_totals?.high_priority }}</div></div>
          <div class="bg-slate-50 rounded-xl p-3"><div class="text-xs">Centers</div><div class="text-xl font-black">{{ compliance.municipal_totals?.evacuation_centers }}</div></div>
          <div class="bg-slate-50 rounded-xl p-3"><div class="text-xs">Capacity</div><div class="text-xl font-black">{{ compliance.municipal_totals?.total_capacity }}</div></div>
        </div>
        <div class="mt-6">
          <h4 class="font-bold text-sm">By Barangay</h4>
          <table class="w-full text-sm mt-2"><thead class="text-xs text-slate-500"><tr><th class="text-left">Barangay</th><th class="text-right">HH</th><th class="text-right">High</th><th class="text-right">Medium</th><th class="text-right">Low</th><th class="text-right">Centers</th><th class="text-right">Capacity</th></tr></thead><tbody><tr v-for="b in compliance.barangays" :key="b.barangay" class="border-t"><td class="font-semibold">{{ b.barangay }}</td><td class="text-right">{{ b.households }}</td><td class="text-right text-red-700 font-bold">{{ b.high }}</td><td class="text-right">{{ b.medium }}</td><td class="text-right">{{ b.low }}</td><td class="text-right">{{ b.centers }}</td><td class="text-right">{{ b.capacity }}</td></tr></tbody></table>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/client.js'
const tabs=[
  {id:'demo', label:'Demographic'},
  {id:'vuln', label:'Vulnerability'},
  {id:'centers', label:'Centers'},
  {id:'sms', label:'SMS Records'},
  {id:'checklist', label:'BHW Checklist'},
  {id:'compliance', label:'Compliance (MDRRMO)'},
]
const active=ref('demo')
const demo=ref({}); const demoLoading=ref(true)
const vuln=ref({}); const vulnLoading=ref(true)
const centerLogs=ref({centers:[]}); const centersLoading=ref(true)
const sms=ref({}); const smsLoading=ref(true)
const checklist=ref({}); const checkPurok=ref('Purok 1'); const checkLoading=ref(false)
const compliance=ref({}); const complianceLoading=ref(true)
function printPage(){ window.print() }
async function loadAll(){
  try{ const r=await api.get('/reports/demographic/'); demo.value=r.data }catch{} finally{ demoLoading.value=false }
  try{ const r=await api.get('/reports/vulnerability/'); vuln.value=r.data }catch{} finally{ vulnLoading.value=false }
  try{ const r=await api.get('/reports/evacuation-centers/'); centerLogs.value=r.data }catch{} finally{ centersLoading.value=false }
  try{ const r=await api.get('/reports/sms/'); sms.value=r.data }catch{} finally{ smsLoading.value=false }
  try{ const r=await api.get('/reports/compliance/'); compliance.value=r.data }catch{} finally{ complianceLoading.value=false }
  await loadChecklist()
}
async function loadChecklist(){
  checkLoading.value=true
  try{ const r=await api.get('/reports/zone-checklist/',{params:{purok: checkPurok.value}}); checklist.value=r.data }catch{} finally{ checkLoading.value=false }
}
onMounted(loadAll)
</script>
