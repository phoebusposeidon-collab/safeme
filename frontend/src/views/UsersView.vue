<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-black">Manage Accounts</h1>
        <p class="text-sm text-slate-600">Barangay Secretary creates accounts, assigns roles, activates/deactivates. All users can update contact/password.</p>
      </div>
      <button @click="showCreate=true" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">+ Create User</button>
    </div>

    <div class="mt-4 bg-white rounded-xl shadow border p-4 flex flex-wrap gap-3">
      <select v-model="filterRole" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white"><option value="">All roles</option><option>Barangay Secretary</option><option>MDRRMO Officer</option><option>BDRRMC Chairperson</option><option>Barangay Kagawad-Tanod</option><option>Barangay Healthworker</option><option>Resident</option></select>
      <select v-model="filterStatus" @change="load" class="border rounded-lg px-3 py-2 text-sm bg-white"><option value="">All status</option><option>Active</option><option>Inactive</option><option>Archived</option></select>
      <button @click="load" class="border bg-white px-4 py-2 rounded-lg text-sm font-semibold">Filter</button>
      <div class="ml-auto flex gap-2">
        <input v-model="meForm.email" placeholder="My email" class="border rounded-lg px-3 py-2 text-sm" />
        <input v-model="meForm.contact_number" placeholder="My contact" class="border rounded-lg px-3 py-2 text-sm" />
        <button @click="updateMe" class="bg-slate-900 text-white px-3 py-2 rounded-lg text-sm font-semibold">Update Me</button>
      </div>
    </div>

    <div class="mt-4 bg-white rounded-xl shadow border overflow-hidden">
      <div v-if="loading" class="p-8 text-center text-sm text-slate-500">Loading...</div>
      <div v-else class="overflow-auto">
        <table class="w-full text-sm">
          <thead class="bg-slate-50 text-xs text-slate-600"><tr><th class="text-left px-4 py-3">User</th><th>Role</th><th>Barangay</th><th>Contact</th><th>Status</th><th class="text-right px-4">Actions</th></tr></thead>
          <tbody>
            <tr v-for="u in users" :key="u.user_id" class="border-t hover:bg-slate-50">
              <td class="px-4 py-3"><div class="font-bold">{{ u.username }}</div><div class="text-xs text-slate-500">{{ u.email }}</div></td>
              <td class="px-4 py-3"><span class="text-xs font-bold px-2 py-1 rounded-full bg-cyan-100 text-cyan-700 border">{{ u.role }}</span><div v-if="u.assigned_purok" class="text-xs text-slate-500">{{ u.assigned_purok }}</div></td>
              <td class="px-4 py-3">{{ u.barangay_name || '—' }}</td>
              <td class="px-4 py-3 font-mono text-xs">{{ u.contact_number || '—' }}</td>
              <td class="px-4 py-3"><span :class="u.status==='Active'?'bg-emerald-100 text-emerald-700 border-emerald-200':u.status==='Inactive'?'bg-amber-100 text-amber-700':'bg-slate-100 text-slate-600'" class="text-xs font-bold px-2 py-1 rounded-full border">{{ u.status }}</span></td>
              <td class="px-4 py-3 text-right">
                <div class="flex justify-end gap-1">
                  <button v-if="u.status!=='Active'" @click="activate(u)" class="text-xs bg-emerald-600 text-white px-2 py-1 rounded">Activate</button>
                  <button v-if="u.status==='Active'" @click="deactivate(u)" class="text-xs bg-amber-600 text-white px-2 py-1 rounded">Deactivate</button>
                  <button @click="archiveUser(u)" class="text-xs border px-2 py-1 rounded">Archive</button>
                </div>
              </td>
            </tr>
            <tr v-if="users.length===0"><td colspan="6" class="px-4 py-8 text-center text-slate-500">No users.</td></tr>
          </tbody>
        </table>
      </div>
      <div class="p-4 flex justify-between bg-slate-50 text-sm">
        <div>{{ total }} total</div>
        <div class="flex gap-2">
          <button :disabled="page<=1" @click="page--; load()" class="border px-3 py-1 rounded bg-white disabled:opacity-40">Prev</button>
          <button :disabled="!next" @click="page++; load()" class="border px-3 py-1 rounded bg-white disabled:opacity-40">Next</button>
        </div>
      </div>
    </div>

    <!-- Password change -->
    <div class="mt-6 bg-white rounded-xl shadow border p-6 max-w-md">
      <h3 class="font-bold">Change Password</h3>
      <form @submit.prevent="changePass" class="mt-3 space-y-3 text-sm">
        <input v-model="passForm.old_password" type="password" placeholder="Old password (if known)" class="w-full border rounded-lg px-3 py-2" />
        <input v-model="passForm.new_password" type="password" required placeholder="New password" class="w-full border rounded-lg px-3 py-2" />
        <div v-if="passMsg" class="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg p-2">{{ passMsg }}</div>
        <div v-if="passErr" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ passErr }}</div>
        <button type="submit" class="bg-slate-900 text-white px-4 py-2 rounded-lg font-bold">Change</button>
      </form>
    </div>

    <!-- Create modal -->
    <div v-if="showCreate" class="fixed inset-0 bg-black/50 grid place-items-center p-4 z-50">
      <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6 max-h-[90vh] overflow-auto">
        <h3 class="font-bold text-lg">Create Account</h3>
        <form @submit.prevent="createUser" class="mt-4 space-y-3 text-sm">
          <input v-model="form.username" required placeholder="Username *" class="w-full border rounded-lg px-3 py-2" />
          <input v-model="form.email" type="email" placeholder="Email" class="w-full border rounded-lg px-3 py-2" />
          <input v-model="form.contact_number" placeholder="Contact number" class="w-full border rounded-lg px-3 py-2" />
          <input v-model="form.password" required type="password" placeholder="Password *" class="w-full border rounded-lg px-3 py-2" />
          <select v-model="form.role" class="w-full border rounded-lg px-3 py-2">
            <option>Barangay Secretary</option><option>MDRRMO Officer</option><option>BDRRMC Chairperson</option><option>Barangay Kagawad-Tanod</option><option>Barangay Healthworker</option><option>Resident</option>
          </select>
          <select v-model="form.barangay" class="w-full border rounded-lg px-3 py-2"><option :value="null">No barangay (MDRRMO)</option><option v-for="b in barangays" :key="b.barangay_id" :value="b.barangay_id">{{ b.name }}</option></select>
          <input v-if="form.role==='Barangay Healthworker'" v-model="form.assigned_purok" placeholder="Assigned purok (e.g. Purok 1)" class="w-full border rounded-lg px-3 py-2" />
          <select v-model="form.status" class="w-full border rounded-lg px-3 py-2"><option>Active</option><option>Inactive</option><option>Archived</option></select>
          <div v-if="err" class="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2">{{ err }}</div>
          <div class="flex justify-end gap-2"><button type="button" @click="showCreate=false" class="border px-4 py-2 rounded-lg">Cancel</button><button type="submit" class="bg-cyan-700 text-white px-4 py-2 rounded-lg font-bold">Create</button></div>
          <p class="text-xs text-slate-500">All required fields are validated before save. RBAC enforced server-side.</p>
        </form>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/client.js'
const users=ref([]); const loading=ref(true); const page=ref(1); const next=ref(null); const total=ref(0); const barangays=ref([]); const filterRole=ref(''); const filterStatus=ref(''); const showCreate=ref(false); const err=ref('')
const form=ref({ username:'', email:'', contact_number:'', password:'', role:'Resident', barangay:null, assigned_purok:'', status:'Active' })
const meForm=ref({ email:'', contact_number:'' }); const passForm=ref({ old_password:'', new_password:'' }); const passMsg=ref(''); const passErr=ref('')
async function load(){
  loading.value=true
  try{
    const params={ page: page.value }
    if(filterRole.value) params.role=filterRole.value
    if(filterStatus.value) params.status=filterStatus.value
    const r=await api.get('/auth/users/',{params}); users.value=r.data.results||r.data; total.value=r.data.count||users.value.length; next.value=r.data.next
    const b=await api.get('/core/barangays/'); barangays.value=b.data.results||b.data
    const me=await api.get('/auth/me/'); meForm.value={ email: me.data.email||'', contact_number: me.data.contact_number||'' }
  }catch{} finally{ loading.value=false }
}
async function createUser(){
  err.value=''
  try{ await api.post('/auth/users/', form.value); showCreate.value=false; form.value={ username:'', email:'', contact_number:'', password:'', role:'Resident', barangay:null, assigned_purok:'', status:'Active' }; await load() }catch(e){ err.value=JSON.stringify(e.response?.data) }
}
async function activate(u){ try{ await api.post(`/auth/users/${u.user_id}/activate/`); await load() }catch{} }
async function deactivate(u){ try{ await api.post(`/auth/users/${u.user_id}/deactivate/`); await load() }catch{} }
async function archiveUser(u){ if(!confirm('Archive '+u.username+'?')) return; try{ await api.delete(`/auth/users/${u.user_id}/`); await load() }catch{} }
async function updateMe(){
  try{ await api.patch('/auth/me/update/', meForm.value); alert('Updated') }catch(e){ alert('Failed') }
}
async function changePass(){
  passMsg.value=''; passErr.value=''
  try{ const r=await api.post('/auth/change-password/', passForm.value); passMsg.value=r.data.detail + ' Token rotated.'; passForm.value={ old_password:'', new_password:'' } }catch(e){ passErr.value=e.response?.data?.detail || JSON.stringify(e.response?.data) }
}
onMounted(load)
</script>
