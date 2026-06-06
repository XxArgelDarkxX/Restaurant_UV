// src/router/index.js
import { createRouter, createWebHistory } from "vue-router";
import store from "../store";

// Views
import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import DashboardView from "../views/DashboardView.vue";
import MenuView from "../views/MenuView.vue";
import PedidosView from "../views/PedidosView.vue";
import NotFoundView from "../views/NotFoundView.vue";

const routes = [
  {
    path: "/",
    redirect: "/dashboard",
  },
  {
    path: "/login",
    name: "Login",
    component: LoginView,
    meta: {
      requiresAuth: false,
      layout: "blank",
    },
  },
  {
    path: "/dashboard",
    name: "Dashboard",
    component: DashboardView,
  },
  {
    path: "/menu",
    name: "Menu",
    component: MenuView,
  },
  {
    path: "/pedidos",
    name: "Pedidos",
    component: PedidosView,
  },
  {
    path: "/register",
    name: "Register",
    component: RegisterView,
    meta: {
      requiresAuth: false,
      layout: "blank",
    },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "NotFound",
    component: NotFoundView,
    meta: {
      layout: "blank",
    },
  },
];

const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes,
});

// Guard de navegación para verificar autenticación
router.beforeEach((to, from, next) => {
  const isAuthenticated = !!store.state.authToken;
  const requiresAuth = to.matched.some((record) => record.meta.requiresAuth);

  if (requiresAuth && !isAuthenticated) {
    // Redirige a login si la ruta requiere autenticación
    next({ name: "Login", query: { redirect: to.fullPath } });
  } else if (["/login", "/register"].includes(to.path) && isAuthenticated) {
    // Redirige a dashboard si ya está autenticado
    next({ name: "Dashboard" });
  } else {
    next();
  }
});

export default router;
