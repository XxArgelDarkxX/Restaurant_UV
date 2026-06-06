<template>
  <div class="register-container">
    <div class="register-card">
      <div class="register-header">
        <h1>Crear cuenta</h1>
        <p>Registro opcional para estudiantes con subsidio</p>
      </div>

      <form @submit.prevent="handleRegister">
        <div class="form-grid">
          <div class="form-group">
            <label for="first_name">Nombre</label>
            <input
              id="first_name"
              v-model="form.first_name"
              type="text"
              class="form-control"
              required
              :disabled="isLoading"
            />
          </div>

          <div class="form-group">
            <label for="last_name">Apellido</label>
            <input
              id="last_name"
              v-model="form.last_name"
              type="text"
              class="form-control"
              :disabled="isLoading"
            />
          </div>
        </div>

        <div class="form-group">
          <label for="email">Correo institucional</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            class="form-control"
            placeholder="nombre@correounivalle.edu.co"
            required
            :disabled="isLoading"
          />
        </div>

        <div class="form-group">
          <label for="username">Usuario (opcional)</label>
          <input
            id="username"
            v-model="form.username"
            type="text"
            class="form-control"
            :disabled="isLoading"
          />
        </div>

        <div class="form-group">
          <label for="password">Contrasena</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            class="form-control"
            minlength="8"
            required
            :disabled="isLoading"
          />
        </div>

        <button class="btn btn-register" type="submit" :disabled="isLoading">
          <span v-if="!isLoading">Registrarme</span>
          <span v-else>Creando...</span>
        </button>
      </form>

      <div class="register-footer">
        <router-link to="/login">Ya tengo cuenta</router-link>
        <button class="btn-link" @click="goAsGuest" type="button">
          Continuar como invitado
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { mapActions, mapState } from "vuex";

export default {
  name: "RegisterView",
  data() {
    return {
      form: {
        first_name: "",
        last_name: "",
        email: "",
        username: "",
        password: "",
      },
    };
  },
  computed: {
    ...mapState(["isLoading"]),
  },
  methods: {
    ...mapActions(["register", "showNotification"]),
    async handleRegister() {
      try {
        await this.register(this.form);
        this.showNotification({
          message: "Cuenta creada correctamente",
          type: "success",
        });
        this.$router.push({ name: "Dashboard" });
      } catch (error) {
        const message =
          error.response?.data?.detail ||
          error.response?.data?.non_field_errors?.[0] ||
          error.response?.data?.email?.[0] ||
          error.response?.data?.username?.[0] ||
          "No se pudo crear la cuenta";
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
.register-container {
  min-height: 100vh;
  display: grid;
  place-items: center;
  background: linear-gradient(120deg, #0f766e 0%, #164e63 100%);
  padding: 1rem;
}

.register-card {
  width: 100%;
  max-width: 540px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 14px 30px rgba(0, 0, 0, 0.15);
  padding: 2rem;
}

.register-header {
  margin-bottom: 1.5rem;
}

.register-header h1 {
  margin: 0 0 0.35rem;
}

.register-header p {
  margin: 0;
  color: #4b5563;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-group {
  margin-bottom: 1rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.35rem;
  font-weight: 600;
}

.form-control {
  width: 100%;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  padding: 0.65rem 0.75rem;
}

.btn-register {
  width: 100%;
  padding: 0.75rem;
  border: 0;
  border-radius: 6px;
  background: #0f766e;
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}

.register-footer {
  margin-top: 1rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.btn-link {
  border: 0;
  background: transparent;
  color: #0f766e;
  font-weight: 600;
  cursor: pointer;
}

@media (max-width: 640px) {
  .form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
