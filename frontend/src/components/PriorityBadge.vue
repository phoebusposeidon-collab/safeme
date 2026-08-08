<template>
  <span :class="cls" class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold border">
    {{ label }}
  </span>
</template>
<script setup>
import { computed } from 'vue'
const props = defineProps({ priority: String })
const label = computed(()=> props.priority || 'Unclassified')
const cls = computed(()=>{
  switch(props.priority){
    case 'High': return 'bg-red-100 text-red-800 border-red-200'
    case 'Medium': return 'bg-amber-100 text-amber-800 border-amber-200'
    case 'Low': return 'bg-emerald-100 text-emerald-800 border-emerald-200'
    default: return 'bg-slate-100 text-slate-600 border-slate-200'
  }
})
</script>
