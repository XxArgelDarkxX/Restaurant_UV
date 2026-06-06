<template>
  <div id="app">
    <!-- Notificaciones -->
    <div
      v-if="notification.show"
      :class="['alert', `alert-${notification.type}`]"
      role="alert"
    >
      {{ notification.message }}
    </div>

    <!-- Router View -->
    <router-view />
  </div>
</template>

<script>
import { mapState } from "vuex";

export default {
  name: "App",
  computed: {
    ...mapState(["notification"]),
  },
  created() {
    // Verificar autenticación al cargar la app
    if (this.$store.state.isAuthenticated && !this.$store.state.user) {
      this.$store.dispatch("fetchUser").catch(() => {
        this.$store.dispatch("logout");
      });
    }
  },
};
</script>

<style>
html,
body {
  margin: 0;
  padding: 0;
  height: 100%;
}

#app {
  font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: 100vh;
}
</style>

<style scoped>
.alert {
  padding: 1rem;
  margin: 1rem;
  border-radius: 0.25rem;
  animation: slideDown 0.3s ease-out;
}
.alert-success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.alert-error {
  background-color: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.alert-warning {
  background-color: #fff3cd;
  color: #856404;
  border: 1px solid #ffeaa7;
}

.alert-info {
  background-color: #d1ecf1;
  color: #0c5460;
  border: 1px solid #bee5eb;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
