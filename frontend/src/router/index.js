import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'

const PublicView = () => import('@/views/PublicView.vue')
const LoginView = () => import('@/views/LoginView.vue')
const DashboardView = () => import('@/views/DashboardView.vue')
const HouseholdsView = () => import('@/views/HouseholdsView.vue')
const CentersView = () => import('@/views/CentersView.vue')
const AnnouncementsView = () => import('@/views/AnnouncementsView.vue')
const SmsView = () => import('@/views/SmsView.vue')
const MapsView = () => import('@/views/MapsView.vue')
const ReportsView = () => import('@/views/ReportsView.vue')
const UsersView = () => import('@/views/UsersView.vue')
const HouseholdDetailView = () => import('@/views/HouseholdDetailView.vue')

const routes = [
  { path: '/', name: 'public', component: PublicView, meta: { public: true } },
  { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
  { path: '/dashboard', name: 'dashboard', component: DashboardView, meta: { requiresAuth: true } },
  { path: '/households', name: 'households', component: HouseholdsView, meta: { requiresAuth: true } },
  { path: '/households/:id', name: 'household-detail', component: HouseholdDetailView, meta: { requiresAuth: true } },
  { path: '/centers', name: 'centers', component: CentersView, meta: { requiresAuth: true } },
  { path: '/announcements', name: 'announcements', component: AnnouncementsView, meta: { requiresAuth: true } },
  { path: '/sms', name: 'sms', component: SmsView, meta: { requiresAuth: true, roles: ['Barangay Secretary','BDRRMC Chairperson','MDRRMO Officer'] } },
  { path: '/maps', name: 'maps', component: MapsView, meta: { requiresAuth: false } },
  { path: '/reports', name: 'reports', component: ReportsView, meta: { requiresAuth: true } },
  { path: '/users', name: 'users', component: UsersView, meta: { requiresAuth: true, roles: ['Barangay Secretary','BDRRMC Chairperson'] } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() { return { top: 0 } }
})

router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return next('/login')
  }
  if (to.meta.roles && auth.isAuthenticated) {
    if (!to.meta.roles.includes(auth.role) && auth.role !== 'MDRRMO Officer') {
      // allow MDRRMO everywhere; otherwise check
      // For SMS, only Secretary/Chair/MDRRMO; resident/BHW/Kagawad blocked
      if (!to.meta.roles.includes(auth.role)) {
        return next('/dashboard')
      }
    }
  }
  if (to.name === 'login' && auth.isAuthenticated) {
    return next('/dashboard')
  }
  next()
})

export default router
