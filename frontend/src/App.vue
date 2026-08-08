<template>
  <div class="min-h-screen flex flex-col">
    <Navbar />
    <main class="flex-1">
      <router-view />
    </main>
    <footer class="bg-slate-900 text-slate-300 text-sm">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div class="flex flex-col md:flex-row justify-between gap-4">
          <div>
            <div class="font-bold text-white">SAFE-ALERT</div>
            <div class="text-slate-400 text-xs">Barangay Disaster Risk Reduction & Management Information System — Cambanac & Poblacion, Baclayon, Bohol</div>
            <div class="mt-2 text-xs">Synthetic / anonymized data only · RA 10173 (Data Privacy Act) compliant · ERB approved</div>
          </div>
          <div class="text-xs text-slate-400">
            <div>Project NOAH hazard references: <a href="https://noah.up.edu.ph" target="_blank" class="underline text-cyan-300">noah.up.edu.ph</a></div>
            <div class="mt-1">CART evacuation prioritization · SMS dual-authorization · Role-based access</div>
            <div class="mt-1">Frontend: Vue.js + Tailwind · Backend: Django + DRF · DB: PostgreSQL</div>
          </div>
        </div>
      </div>
    </footer>
  </div>
</template>
<script setup>
import Navbar from '@/components/Navbar.vue'
</script>
