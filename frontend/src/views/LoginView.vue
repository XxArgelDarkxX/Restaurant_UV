<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <h1>Restaurante UV</h1>
        <p>Inicia sesión en tu cuenta</p>
      </div>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="identifier">Correo o usuario</label>
          <input
            id="identifier"
            v-model="credentials.identifier"
            type="text"
            class="form-control"
            placeholder="usuario o correo institucional"
            required
            :disabled="isLoading"
          />
        </div>

        <div class="form-group">
          <label for="password">Contraseña</label>
          <input
            id="password"
            v-model="credentials.password"
            type="password"
            class="form-control"
            placeholder="••••••••"
            required
            :disabled="isLoading"
          />
        </div>

        <button
          type="submit"
          class="btn btn-primary btn-login"
          :disabled="isLoading"
        >
          <span v-if="!isLoading">Iniciar Sesión</span>
          <span v-else>Cargando...</span>
        </button>
      </form>

      <button class="btn btn-guest" type="button" @click="goAsGuest">
        Continuar como invitado
      </button>

      <div class="login-footer">
        <p>
          ¿No tienes cuenta?
          <router-link to="/register">Regístrate aquí</router-link>
        </p>
      </div>
    </div>
  </div>
</template>

<script>
import { mapActions, mapState } from "vuex";

export default {
  name: "LoginView",
  data() {
    return {
      credentials: {
        identifier: "",
        password: "",
      },
    };
  },
  computed: {
    ...mapState(["isLoading"]),
  },
  methods: {
    ...mapActions(["login", "showNotification"]),
    async handleLogin() {
      try {
        await this.login(this.credentials);
        this.showNotification({
          message: "¡Bienvenido!",
          type: "success",
        });
        this.$router.push({ name: "Dashboard" });
      } catch (error) {
        const message =
          error.response?.data?.detail ||
          error.response?.data?.non_field_errors?.[0] ||
          "Error al iniciar sesion";
        this.showNotification({
          message,
          type: "error",
        });
      }
    },
    goAsGuest() {
      this.$router.push({ name: "Dashboard" });
    },
  },
};
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  width: 100vw;
  margin: 0;
  padding: 0;
  background: linear-gradient(
    45deg,
    #ff6b35 0%,
    #ff8c42 25%,
    #d32f2f 75%,
    #b71c1c 100%
  );
  position: fixed;
  top: 0;
  left: 0;
}

.login-card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  padding: 3rem;
  width: 100%;
  max-width: 400px;
  position: relative;
  z-index: 10;
}

.login-header {
  text-align: center;
  margin-bottom: 2rem;
}

.login-header h1 {
  margin: 0 0 0.5rem 0;
  color: #333;
  font-size: 1.75rem;
}

.login-header p {
  margin: 0;
  color: #666;
  font-size: 0.95rem;
}

.form-group {
  margin-bottom: 1.5rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  color: #333;
  font-weight: 500;
  font-size: 0.9rem;
}

.form-control {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 0.95rem;
  transition: border-color 0.3s ease;
}

.form-control:focus {
  outline: none;
  border-color: #ff8c42;
  box-shadow: 0 0 0 3px rgba(255, 140, 66, 0.1);
}

.form-control:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.btn-login {
  width: 100%;
  padding: 0.75rem;
  margin-top: 1rem;
  font-weight: 600;
  border: none;
  border-radius: 4px;
  background: linear-gradient(135deg, #ff8c42 0%, #d32f2f 100%);
  color: white;
  cursor: pointer;
  transition: transform 0.2s ease;
}

.btn-guest {
  width: 100%;
  padding: 0.75rem;
  margin-top: 0.75rem;
  font-weight: 600;
  border: 1px solid #ffb88c;
  border-radius: 4px;
  background: #fff3e0;
  color: #d32f2f;
  cursor: pointer;
}

.btn-login:hover:not(:disabled) {
  transform: translateY(-2px);
}

.btn-login:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.login-footer {
  text-align: center;
  margin-top: 2rem;
  padding-top: 2rem;
  border-top: 1px solid #eee;
}

.login-footer p {
  margin: 0;
  color: #666;
  font-size: 0.9rem;
}

.login-footer a {
  color: #ff8c42;
  text-decoration: none;
  font-weight: 600;
}

.login-footer a:hover {
  text-decoration: underline;
}

@media (max-width: 480px) {
  .login-card {
    padding: 2rem;
    margin: 1rem;
  }

  .login-header h1 {
    font-size: 1.5rem;
  }
}
</style>
