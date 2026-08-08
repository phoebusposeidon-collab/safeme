<template>
  <div>
    <!-- Hero -->
    <div class="bg-gradient-to-br from-cyan-700 to-cyan-900 text-white">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 md:py-14">
        <div class="grid md:grid-cols-2 gap-8 items-center">
          <div>
            <div class="inline-flex items-center gap-2 bg-white/15 rounded-full px-3 py-1 text-xs font-semibold tracking-wide">
              <span class="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></span>
              PILOT: CAMBANAC & POBLACION · BACLAYON, BOHOL
            </div>
            <h1 class="mt-4 text-3xl md:text-4xl font-black leading-tight">SAFE-ALERT<br/><span class="text-cyan-200 text-xl md:text-2xl font-bold">Baclayon BDRRM Information System</span></h1>
            <p class="mt-4 text-cyan-100 text-sm md:text-base leading-relaxed">Centralized household vulnerability records, evacuation center monitoring, and <span class="font-semibold text-white">CART-based evacuation prioritization (High / Medium / Low)</span> with dual-authorized SMS alerts.</p>
            <div class="mt-6 flex flex-wrap gap-3">
              <router-link to="/login" class="bg-white text-cyan-800 px-5 py-2.5 rounded-lg font-bold text-sm shadow hover:bg-cyan-50">Login to Dashboard</router-link>
              <a href="#centers" class="bg-cyan-600 border border-cyan-500 text-white px-5 py-2.5 rounded-lg font-semibold text-sm hover:bg-cyan-500">View Evacuation Centers</a>
            </div>
            <div class="mt-6 grid grid-cols-3 gap-3 text-center">
              <div class="bg-white/10 rounded-xl p-3 backdrop-blur">
                <div class="text-2xl font-black">{{ stats.households || '—' }}</div>
                <div class="text-xs text-cyan-200">Households</div>
              </div>
              <div class="bg-white/10 rounded-xl p-3 backdrop-blur">
                <div class="text-2xl font-black">{{ stats.centers || '—' }}</div>
                <div class="text-xs text-cyan-200">Evac Centers</div>
              </div>
              <div class="bg-white/10 rounded-xl p-3 backdrop-blur">
                <div class="text-2xl font-black">{{ stats.hazard_maps || '—' }}</div>
                <div class="text-xs text-cyan-200">Hazard Maps</div>
              </div>
            </div>
          </div>
          <div class="bg-white rounded-2xl shadow-xl p-6 text-slate-800">
            <h3 class="font-bold text-slate-900 flex items-center gap-2">
              <span class="w-8 h-8 rounded-lg bg-red-100 grid place-items-center">⚠️</span>
              CART Evacuation Priority — How it works
            </h3>
            <p class="text-sm text-slate-600 mt-2">Every household record is automatically classified by a <span class="font-semibold">CART decision-tree</span> (Gini) on 12 indicators: senior/PWD/pregnant/child/solo-parent, house & roof material, hazard-zone, and exposure flags (flood, storm surge, landslide, coastal).</p>
            <div class="mt-4 grid grid-cols-3 gap-2 text-center text-xs font-bold">
              <div class="rounded-xl p-3 border-2 border-red-200 bg-red-50 text-red-700">HIGH<br><span class="text-lg">≥60</span><br>Immediate evacuation</div>
              <div class="rounded-xl p-3 border-2 border-amber-200 bg-amber-50 text-amber-700">MEDIUM<br><span class="text-lg">30–59</span><br>Prepare to evacuate</div>
              <div class="rounded-xl p-3 border-2 border-emerald-200 bg-emerald-50 text-emerald-700">LOW<br><span class="text-lg"><30</span><br>Monitor & standby</div>
            </div>
            <div class="mt-4 text-xs text-slate-500 bg-slate-50 rounded-lg p-3">
              <span class="font-semibold">Barrier notes:</span> No predictive AI, no live GIS, SMS is outbound-only (Semaphore/Twilio abstraction). Data is synthetic — no real PII (RA 10173).
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Quick access -->
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div class="grid md:grid-cols-3 gap-4">
        <div class="bg-white rounded-xl shadow p-5 border">
          <h4 class="font-bold flex items-center gap-2">🏚️ Hazard Exposure</h4>
          <p class="text-sm text-slate-600 mt-1">Cambanac (upland): landslide / ground shaking / typhoon. Poblacion (coastal): storm surge / liquefaction / tsunami.</p>
          <router-link to="/maps" class="inline-block mt-3 text-sm font-semibold text-cyan-700 hover:underline">View hazard maps →</router-link>
        </div>
        <div class="bg-white rounded-xl shadow p-5 border">
          <h4 class="font-bold">📢 Announcements</h4>
          <p class="text-sm text-slate-600 mt-1">Public advisories, alerts, and emergency notices from the Barangay.</p>
          <a href="#announcements" class="inline-block mt-3 text-sm font-semibold text-cyan-700 hover:underline">See announcements →</a>
        </div>
        <div class="bg-white rounded-xl shadow p-5 border">
          <h4 class="font-bold">📱 SMS Alerts</h4>
          <p class="text-sm text-slate-600 mt-1">Dual-authorized broadcasts (Secretary stages → Chair approves → gateway sends).</p>
          <router-link to="/login" class="inline-block mt-3 text-sm font-semibold text-cyan-700 hover:underline">Authorized access only →</router-link>
        </div>
      </div>

      <!-- Public Evacuation Centers -->
      <section id="centers" class="mt-8">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <h2 class="text-xl font-bold">Public Evacuation Centers</h2>
          <div class="flex gap-2">
            <select v-model="barangayFilter" class="border rounded-lg px-3 py-2 text-sm bg-white">
              <option value="">All barangays</option>
              <option value="Cambanac">Cambanac</option>
              <option value="Poblacion">Poblacion</option>
            </select>
          </div>
        </div>
        <div v-if="centersLoading" class="mt-4 text-sm text-slate-500">Loading centers...</div>
        <div v-else class="mt-4 grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div v-for="c in filteredCenters" :key="c.center_id" class="bg-white rounded-xl shadow border p-5">
            <div class="flex justify-between items-start">
              <div>
                <div class="font-bold leading-tight">{{ c.name }}</div>
                <div class="text-xs text-slate-500">{{ c.barangay_name }} · {{ c.address }}</div>
              </div>
              <span :class="statusCls(c.status)" class="text-xs font-bold px-2 py-1 rounded-full border">{{ c.status }}</span>
            </div>
            <div class="mt-3 grid grid-cols-3 gap-2 text-center">
              <div class="bg-slate-50 rounded-lg p-2">
                <div class="text-sm font-bold">{{ c.capacity }}</div>
                <div class="text-xs text-slate-500">Capacity</div>
              </div>
              <div class="bg-amber-50 rounded-lg p-2">
                <div class="text-sm font-bold">{{ c.current_occupancy }}</div>
                <div class="text-xs text-slate-500">Occupied</div>
              </div>
              <div class="bg-emerald-50 rounded-lg p-2">
                <div class="text-sm font-bold">{{ c.available_space }}</div>
                <div class="text-xs text-slate-500">Available</div>
              </div>
            </div>
            <div class="mt-3">
              <div class="h-2 bg-slate-200 rounded-full overflow-hidden">
                <div :style="{width: c.occupancy_rate + '%'}" :class="c.occupancy_rate > 80 ? 'bg-red-500' : c.occupancy_rate>50?'bg-amber-500':'bg-emerald-500'" class="h-full"></div>
              </div>
              <div class="text-xs text-slate-500 mt-1">{{ c.occupancy_rate }}% occupied</div>
            </div>
            <div class="mt-3 text-xs text-slate-600">Contact: {{ c.contact_person || '—' }} · {{ c.contact_number || '—' }}</div>
          </div>
        </div>
        <div v-if="!centersLoading && filteredCenters.length===0" class="mt-4 text-sm text-slate-500 bg-white rounded-xl p-8 text-center border">No centers found.</div>
      </section>

      <!-- Public Announcements -->
      <section id="announcements" class="mt-8">
        <h2 class="text-xl font-bold">Public Announcements</h2>
        <div v-if="annLoading" class="mt-4 text-sm text-slate-500">Loading announcements...</div>
        <div v-else class="mt-4 space-y-3">
          <div v-for="a in announcements" :key="a.announcement_id" class="bg-white rounded-xl shadow border p-5">
            <div class="flex flex-wrap gap-2 items-center">
              <span v-for="cat in a.categories" :key="cat.announcement_category_id" :class="catCls(cat.category)" class="text-xs font-bold px-2 py-1 rounded-full">{{ cat.category }}</span>
              <span class="text-xs text-slate-500">{{ new Date(a.published_at).toLocaleString() }} · {{ a.barangay_name || 'Municipal' }}</span>
            </div>
            <div class="font-bold mt-2">{{ a.title }}</div>
            <div class="text-sm text-slate-700 mt-1 leading-relaxed">{{ a.body }}</div>
          </div>
          <div v-if="announcements.length===0" class="text-sm text-slate-500 bg-white rounded-xl p-8 text-center border">No public announcements.</div>
        </div>
      </section>

      <!-- Hazard Maps public -->
      <section id="hazards" class="mt-8">
        <h2 class="text-xl font-bold">Hazard Maps (Project NOAH)</h2>
        <p class="text-sm text-slate-600">Static reference maps linking to the official Project NOAH portal — no live GIS embedding.</p>
        <div v-if="mapsLoading" class="mt-4 text-sm text-slate-500">Loading maps...</div>
        <div v-else class="mt-4 grid md:grid-cols-2 gap-4">
          <div v-for="m in hazardMaps" :key="m.map_id" class="bg-white rounded-xl shadow border p-5">
            <div class="flex justify-between">
              <span class="text-xs font-bold px-2 py-1 rounded-full border" :class="hazardCls(m.hazard_type)">{{ m.hazard_type }}</span>
              <span class="text-xs text-slate-500">{{ m.barangay_name }}</span>
            </div>
            <div class="font-bold mt-2">{{ m.map_title }}</div>
            <div class="text-sm text-slate-600 mt-1">{{ m.description }}</div>
            <div class="text-xs text-slate-500 mt-2">Source: {{ m.source }}</div>
            <a :href="m.map_url" target="_blank" class="inline-block mt-3 text-sm font-semibold text-cyan-700 bg-cyan-50 px-3 py-1.5 rounded-lg hover:bg-cyan-100">Open Project NOAH →</a>
          </div>
        </div>
      </section>

      <!-- Demo logins -->
      <section class="mt-8 bg-slate-900 rounded-2xl p-6 text-slate-100">
        <h3 class="font-bold text-white">Demo Accounts (password: safeme123)</h3>
        <p class="text-xs text-slate-400">Use these to explore role dashboards. Admin: admin / admin123</p>
        <div class="mt-4 grid md:grid-cols-3 lg:grid-cols-4 gap-3 text-xs">
          <div v-for="u in demoUsers" :key="u.user" class="bg-slate-800 rounded-xl p-3">
            <div class="font-bold text-white">{{ u.label }}</div>
            <div class="text-cyan-300 font-mono">{{ u.user }}</div>
            <div class="text-slate-400">{{ u.desc }}</div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/api/client.js'

const stats = ref({})
const centers = ref([])
const centersLoading = ref(true)
const announcements = ref([])
const annLoading = ref(true)
const hazardMaps = ref([])
const mapsLoading = ref(true)
const barangayFilter = ref('')

const demoUsers = [
  { label: 'Barangay Secretary', user:'secretary_cambanac', desc:'Cambanac · Full CRUD' },
  { label: 'BDRRMC Chair', user:'chair_cambanac', desc:'Cambanac · Approve SMS' },
  { label: 'Kagawad/Tanod', user:'kagawad_cambanac', desc:'Field validation · Centers' },
  { label: 'BHW Purok 1', user:'bhw_cambanac_p1', desc:'Health indicators only' },
  { label: 'Resident', user:'resident_cambanac', desc:'Own household read-only' },
  { label: 'MDRRMO Officer', user:'mdrrmo_officer', desc:'Municipal read-only both barangays' },
  { label: 'Secretary Poblacion', user:'secretary_poblacion', desc:'Poblacion · Full CRUD' },
  { label: 'Chair Poblacion', user:'chair_poblacion', desc:'Poblacion · Approve SMS' },
]

const filteredCenters = computed(()=>{
  if(!barangayFilter.value) return centers.value
  return centers.value.filter(c=> (c.barangay_name||'').toLowerCase().includes(barangayFilter.value.toLowerCase()))
})

function statusCls(s){
  if(s==='Active') return 'bg-emerald-100 text-emerald-700 border-emerald-200'
  if(s==='Under Maintenance') return 'bg-amber-100 text-amber-700 border-amber-200'
  return 'bg-slate-100 text-slate-600 border-slate-200'
}
function catCls(c){
  if(c==='Emergency') return 'bg-red-100 text-red-700 border border-red-200'
  if(c==='Alert') return 'bg-amber-100 text-amber-700 border border-amber-200'
  if(c==='Advisory') return 'bg-cyan-100 text-cyan-700 border border-cyan-200'
  return 'bg-slate-100 text-slate-700 border'
}
function hazardCls(h){
  const m={Flood:'bg-blue-100 text-blue-700 border-blue-200','Storm Surge':'bg-cyan-100 text-cyan-700 border-cyan-200',Landslide:'bg-amber-100 text-amber-700 border-amber-200',Earthquake:'bg-orange-100 text-orange-700 border-orange-200'}
  return m[h] || 'bg-slate-100 text-slate-600 border-slate-200'
}

async function loadAll(){
  try{ const r=await api.get('/core/public-stats/'); stats.value=r.data }catch{}
  try{ const r=await api.get('/public/evacuation-centers/'); centers.value=r.data }catch{} finally{ centersLoading.value=false}
  try{ const r=await api.get('/public/announcements/'); announcements.value=r.data }catch{} finally{ annLoading.value=false}
  try{ const r=await api.get('/public/hazard-maps/'); hazardMaps.value=r.data }catch{} finally{ mapsLoading.value=false}
}
onMounted(loadAll)
</script>
