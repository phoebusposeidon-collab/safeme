<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <div class="flex flex-wrap justify-between gap-3">
      <div>
        <h1 class="text-2xl font-black">SMS Broadcasts — Dual Authorization</h1>
        <p class="text-sm text-slate-600">Secretary stages → Chair approves/denies → gateway sends → per-recipient log. Outbound-only.</p>
      </div>
      <button v-if="isSecretary" @click="showStage=true" class="bg-amber-600 text-white px-4 py-2 rounded-lg font-bold">+ Stage Broadcast</button>
    </div>

    <div class="mt-4 grid lg:grid-cols-3 gap-4">
      <div class="lg:col-span-2 bg-white rounded-xl shadow border overflow-hidden">
        <div class="p-4 border-b flex flex-wrap gap-2 items-center justify-between">
          <h3 class="font-bold">Broadcasts</h3>
          <select v-model="filterApproval" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white">
            <option value="">All</option><option>Pending</option><option>Approved</option><option>Denied</option>
          </select>
        </div>
        <div v-if="loading" class="p-8 text-center text-sm text-slate-500">Loading...</div>
        <div v-else class="divide-y">
          <div v-for="s in broadcasts" :key="s.sms_id" class="p-4 hover:bg-slate-50">
            <div class="flex flex-wrap justify-between gap-2">
              <div>
                <div class="font-bold">{{ s.subject }}</div>
                <div class="text-xs text-slate-500">{{ s.barangay_name }} · {{ new Date(s.created_at).toLocaleString() }} · by {{ s.initiated_by_username }}</div>
                <div class="text-sm text-slate-700 mt-1 whitespace-pre-wrap">{{ s.message_body }}</div>
                <div class="mt-2 flex flex-wrap gap-2">
                  <span class="text-xs font-bold px-2 py-1 rounded-full bg-cyan-100 text-cyan-700 border">{{ s.recipient_type }}</span>
                  <span :class="approvalCls(s.approval_status)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ s.approval_status }}</span>
                  <span :class="statusCls(s.status)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ s.status }}</span>
                  <span class="text-xs bg-slate-100 px-2 py-1 rounded-full">Recipients: {{ s.total_recipients }} · Sent: {{ s.sent_count }} · Failed: {{ s.failed_count }}</span>
                </div>
              </div>
              <div v-if="isChair && s.approval_status==='Pending'" class="flex flex-col gap-2">
                <button @click="approve(s)" class="bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-bold">Approve & Send</button>
                <button @click="deny(s)" class="border px-4 py-2 rounded-lg text-sm font-semibold">Deny</button>
              </div>
              <div v-else-if="s.approval_status==='Approved'" class="text-xs">
                <button @click="loadLogs(s)" class="border px-3 py-1.5 rounded-lg bg-white">View Logs →</button>
              </div>
            </div>
          </div>
          <div v-if="broadcasts.length===0" class="p-8 text-center text-sm text-slate-500">No broadcasts.</div>
        </div>
      </div>

      <div class="bg-white rounded-xl shadow border p-5">
        <h3 class="font-bold">How it works</h3>
        <ol class="mt-3 text-sm space-y-2 list-decimal list-inside text-slate-700">
          <li><span class="font-semibold">Stage:</span> Secretary selects scope (All / High / Medium / Low / Custom) and composes message.</li>
          <li><span class="font-semibold">Authorize:</span> BDRRMC Chair must explicitly approve or deny — no auto-send.</li>
          <li><span class="font-semibold">Send:</span> System pulls validated contacts, sends via gateway abstraction, logs per-recipient.</li>
          <li><span class="font-semibold">Fallback:</span> Households with no number flagged for siren activation (logged, hardware out of scope).</li>
        </ol>
        <div class="mt-4 bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs text-amber-800">
          <span class="font-bold">RBAC:</span> Kagawad/Tanod, BHW, Resident cannot stage or authorize. MDRRMO read-only.
        </div>
        <div class="mt-4">
          <h4 class="font-bold text-sm">Gateway</h4>
          <p class="text-xs text-slate-600">Provider: <span class="font-mono bg-slate-100 px-1 rounded">mock</span> (sandbox). Swap to Semaphore/Twilio via interface without touching business logic.</p>
        </div>
      </div>
    </div>

    <!-- Logs drawer -->
    <div v-if="selectedSms" class="mt-6 bg-white rounded-xl shadow border overflow-hidden">
      <div class="p-4 border-b flex justify-between items-center">
        <h3 class="font-bold">Per-Recipient Logs — {{ selectedSms.subject }}</h3>
        <button @click="selectedSms=null" class="text-sm border px-3 py-1 rounded-lg">Close</button>
      </div>
      <div v-if="logsLoading" class="p-4 text-sm text-slate-500">Loading logs...</div>
      <div v-else class="overflow-auto max-h-[400px]">
        <table class="w-full text-sm">
          <thead class="bg-slate-50 text-xs text-slate-600"><tr><th class="text-left px-4 py-2">Household</th><th class="text-left px-4 py-2">Contact</th><th class="text-left px-4 py-2">Status</th><th class="text-left px-4 py-2">Response</th><th class="text-left px-4 py-2">Siren?</th></tr></thead>
          <tbody>
            <tr v-for="l in logs" :key="l.log_id" class="border-t"><td class="px-4 py-2">{{ l.household_number || l.household || '—' }}</td><td class="px-4 py-2 font-mono text-xs">{{ l.contact_number }}</td><td class="px-4 py-2"><span :class="l.delivery_status==='Delivered'?'bg-emerald-100 text-emerald-700':'bg-red-100 text-red-700'" class="text-xs font-bold px-2 py-1 rounded-full">{{ l.delivery_status }}</span></td><td class="px-4 py-2 text-xs text-slate-600">{{ l.gateway_response }}</td><td class="px-4 py-2 text-center">{{ l.siren_fallback ? '🔔 Yes' : '—' }}</td></tr>
            <tr v-if="logs.length===0"><td colspan="5" class="px-4 py-8 text-center text-slate-500">No logs yet.</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Stage modal -->
    <div v-if="showStage" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6 max-h-[90vh] overflow-auto">
        <h3 class="font-bold text-lg">Stage SMS Broadcast</h3>
        <form @submit.prevent="stage" class="mt-4 space-y-3 text-sm">
          <select v-model="stageForm.barangay" required class="w-full border rounded-lg px-3 py-2"><option value="">Select barangay *</option><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option></select>
          <input v-model="stageForm.subject" required placeholder="Subject" class="w-full border rounded-lg px-3 py-2" />
          <textarea v-model="stageForm.message_body" required rows="4" placeholder="Message body" class="w-full border rounded-lg px-3 py-2"></textarea>
          <select v-model="stageForm.recipient_type" class="w-full border rounded-lg px-3 py-2">
            <option>All</option><option>High</option><option>Medium</option><option>Low</option><option>Custom</option>
          </select>
          <div v-if="stageForm.recipient_type==='Custom'" class="border rounded-xl p-3 bg-slate-50">
            <div class="text-xs font-bold">Select households (Custom)</div>
            <div class="mt-2 max-h-40 overflow-auto space-y-1">
              <label v-for="h in customHouseholds" :key="h.household_id" class="flex items-center gap-2 bg-white border rounded-lg px-2 py-1"><input type="checkbox" :value="h.household_id" v-model="stageForm.custom_households" /> <span class="text-xs">{{ h.household_number }} — {{ h.head_of_family }} ({{ h.evacuation_priority }})</span></label>
            </div>
            <button type="button" @click="loadCustom" class="mt-2 text-xs text-cyan-700 underline">Load households for selected barangay</button>
          </div>
          <div v-if="stageErr" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ stageErr }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showStage=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-amber-600 text-white px-4 py-2 rounded-lg font-bold">Stage for Approval</button></div>
          <p class="text-xs text-slate-500">Staging does not send. Chair must approve.</p>
        </form>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import api from '@/api/client.js'
import { useAuthStore } from '@/stores/auth.js'
const auth=useAuthStore()
const broadcasts=ref([]); const loading=ref(true); const filterApproval=ref(''); const barangays=ref([]); const showStage=ref(false); const stageErr=ref('')
const stageForm=ref({ barangay:'', subject:'', message_body:'', recipient_type:'All', custom_households: [] })
const customHouseholds=ref([]); const selectedSms=ref(null); const logs=ref([]); const logsLoading=ref(false)
const isSecretary=computed(()=> auth.role==='Barangay Secretary' || auth.user?.is_superuser)
const isChair=computed(()=> auth.role==='BDRRMC Chairperson' || auth.user?.is_superuser)
function approvalCls(s){ if(s==='Approved') return 'bg-emerald-100 text-emerald-700 border-emerald-200'; if(s==='Denied') return 'bg-red-100 text-red-700 border-red-200'; return 'bg-amber-100 text-amber-700 border-amber-200' }
function statusCls(s){ if(s==='Sent') return 'bg-emerald-100 text-emerald-700 border-emerald-200'; if(s==='Partially Sent') return 'bg-amber-100 text-amber-700 border-amber-200'; if(s==='Failed') return 'bg-red-100 text-red-700'; return 'bg-slate-100 text-slate-600' }
async function load(){
  loading.value=true
  try{
    const params={}; if(filterApproval.value) params.approval_status = filterApproval.value
    const r=await api.get('/sms-notifications/',{params}); broadcasts.value = r.data.results||r.data
    const b=await api.get('/core/barangays/'); barangays.value=b.data.results||b.data
  }catch{} finally{ loading.value=false }
}
async function loadCustom(){
  if(!stageForm.value.barangay){ alert('Select barangay first'); return }
  try{
    const r=await api.get('/households/',{params:{barangay: stageForm.value.barangay, page_size: 100}})
    customHouseholds.value = r.data.results||r.data
  }catch{}
}
async function stage(){
  stageErr.value=''
  try{
    await api.post('/sms-notifications/', stageForm.value); showStage.value=false; stageForm.value={ barangay:'', subject:'', message_body:'', recipient_type:'All', custom_households: [] }; await load()
  }catch(e){ stageErr.value = e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
async function approve(s){
  if(!confirm('Approve and send?')) return
  try{ await api.post(`/sms-notifications/${s.sms_id}/approve/`); await load() }catch(e){ alert(e.response?.data?.detail || 'Failed') }
}
async function deny(s){
  if(!confirm('Deny broadcast?')) return
  try{ await api.post(`/sms-notifications/${s.sms_id}/deny/`); await load() }catch(e){ alert('Failed') }
}
async function loadLogs(s){
  selectedSms.value=s; logsLoading.value=true
  try{ const r=await api.get('/sms-logs/',{params:{sms: s.sms_id}}); logs.value = r.data.results || r.data }catch{} finally{ logsLoading.value=false }
}
onMounted(load)
watch(()=>stageForm.value.barangay, ()=>{ customHouseholds.value=[]; stageForm.value.custom_households=[] })
</script>
