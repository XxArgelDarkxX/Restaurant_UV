<template>
  <div class="dashboard-container">
    <nav class="navbar">
      <div class="navbar-brand">
        <h2>Restaurante UV</h2>
      </div>
      <div class="navbar-menu">
        <span class="user-info">
          {{ currentUser ? currentUser.email : "Modo invitado" }}
        </span>
        <button
          v-if="currentUser"
          class="btn btn-outline-danger"
          @click="handleLogout"
        >
          Cerrar Sesión
        </button>
        <router-link v-else class="btn btn-outline-primary" to="/login">
          Iniciar Sesion
        </router-link>
      </div>
    </nav>

    <div class="dashboard-content">
      <div class="welcome-section">
        <h1>Bienvenido, {{ currentUser?.first_name || "Invitado" }}</h1>
        <p>
          La autenticacion es opcional para pedidos generales. Los estudiantes
          con subsidio deben iniciar sesion.
        </p>
        <p v-if="deudaActiva" class="deuda-warning">
          Tienes una deuda pendiente de
          {{ formatMoney(currentUser.perfil.deuda_pendiente) }}. Debes pagarla
          antes de volver a pedir.
        </p>
      </div>

      <section v-if="isAdmin" class="subsidy-import-card">
        <h3>Importar subsidiados</h3>
        <p>
          Carga un archivo <strong>.csv</strong> o <strong>.xlsx</strong> con
          nombre del estudiante y columnas de lunes a sabado marcadas con X.
        </p>

        <div class="import-controls">
          <input
            ref="fileInput"
            type="file"
            accept=".csv,.xlsx"
            @change="onFileSelected"
          />
          <label class="option-check">
            <input v-model="downloadCredentials" type="checkbox" />
            Descargar credenciales (CSV)
          </label>
          <label class="option-check">
            <input v-model="sendCredentialsEmail" type="checkbox" />
            Enviar credenciales por correo (solo cuentas nuevas)
          </label>
          <button
            class="btn btn-primary"
            :disabled="!selectedFile || importing"
            @click="handleImport"
          >
            {{ importing ? "Importando..." : "Importar archivo" }}
          </button>
        </div>

        <div v-if="importResult" class="import-result">
          <p>
            <strong>Vigencia:</strong> {{ importResult.semester_start }} a
            {{ importResult.semester_end }}
          </p>
          <p><strong>Creados:</strong> {{ importResult.created_count }}</p>
          <p><strong>Actualizados:</strong> {{ importResult.updated_count }}</p>
          <p><strong>Saltados:</strong> {{ importResult.skipped_count }}</p>
          <p v-if="importResult.emails_sent">
            <strong>Correos enviados:</strong> {{ importResult.emails_sent }}
          </p>

          <div v-if="importResult.created_credentials?.length">
            <h4>Credenciales generadas</h4>
            <ul>
              <li
                v-for="item in importResult.created_credentials"
                :key="item.email"
              >
                {{ item.name }} | {{ item.email }} | {{ item.password }}
              </li>
            </ul>
          </div>

          <div v-if="importResult.errors?.length">
            <h4>Errores de filas</h4>
            <ul>
              <li
                v-for="item in importResult.errors"
                :key="`${item.line}-${item.name}`"
              >
                Linea {{ item.line }} ({{ item.name }}): {{ item.reason }}
              </li>
            </ul>
          </div>
        </div>
      </section>

      <div class="stats-grid">
        <div v-if="isAdmin" class="stat-card stat-card-estadisticas">
          <div class="stat-icon">📊</div>
          <h3>Estadísticas</h3>
          <p>Visualiza datos de ventas</p>
        </div>
        <router-link to="/menu" class="stat-card stat-card-menu stat-link">
          <div class="stat-icon">🍽️</div>
          <h3>Menú</h3>
          <p>Explora nuestros platos</p>
        </router-link>
        <router-link
          to="/pedidos"
          class="stat-card stat-card-pedidos stat-link"
        >
          <div class="stat-icon">🛎️</div>
          <h3>Pedidos</h3>
          <p>{{ isAdmin ? "Administra los pedidos" : "Realiza tu pedido" }}</p>
        </router-link>
        <div v-if="currentUser" class="stat-card stat-card-config">
          <div class="stat-icon">⚙️</div>
          <h3>Mi Perfil</h3>
          <p>
            {{
              isAdmin
                ? "Configuración del sistema"
                : "Edita tus datos personales"
            }}
          </p>
        </div>
      </div>

      <section v-if="isAdmin" class="ops-section">
        <h3>Panel de Empleados</h3>
        <div class="ops-controls">
          <button
            class="btn btn-tab"
            :class="{ active: activeOpsPanel === 'cocina' }"
            @click="activeOpsPanel = 'cocina'"
          >
            Ver pedidos cocina
          </button>
          <button
            class="btn btn-tab"
            :class="{ active: activeOpsPanel === 'caja' }"
            @click="activeOpsPanel = 'caja'"
          >
            Ver pedidos caja
          </button>
          <button class="btn btn-primary" @click="ejecutarCierreJornada">
            Ejecutar cierre de jornada (4PM)
          </button>
        </div>

        <div v-if="activeOpsPanel === 'cocina'" class="ops-panel">
          <h4>Cocina (actualización automática)</h4>
          <div class="carousel-row">
            <div
              v-for="pedido in cocinaPedidos"
              :key="`cocina-${pedido.id}`"
              class="pedido-card"
            >
              <p>
                <strong>Pedido #{{ pedido.id }}</strong>
              </p>
              <p>
                {{
                  pedido.es_para_llevar
                    ? "Para llevar"
                    : `En mesa - Mesa ${
                        pedido.mesa_numero || pedido.mesa || "N/A"
                      }`
                }}
              </p>
              <ul>
                <li
                  v-for="detalle in pedido.detalles"
                  :key="`k-${pedido.id}-${detalle.id}`"
                >
                  {{ detalle.cantidad }} x {{ detalle.item_nombre }}
                </li>
              </ul>
              <button class="btn btn-primary" @click="marcarListo(pedido.id)">
                Entregar pedido
              </button>
            </div>
            <p v-if="!cocinaPedidos.length" class="empty-text">
              No hay pedidos pendientes en cocina.
            </p>
          </div>
        </div>

        <div v-if="activeOpsPanel === 'caja'" class="ops-panel">
          <h4>Caja (solo efectivo)</h4>
          <input
            v-model="cajaSearch"
            type="text"
            class="search-input"
            placeholder="Filtrar por nombre del cliente..."
          />
          <div class="carousel-row scrollable">
            <div
              v-for="pedido in filteredCajaPedidos"
              :key="`caja-${pedido.id}`"
              class="pedido-card"
            >
              <p>
                <strong>Pedido #{{ pedido.id }}</strong>
              </p>
              <p><strong>Cliente:</strong> {{ pedido.nombre_cliente }}</p>
              <p>
                {{
                  pedido.es_para_llevar
                    ? "Para llevar"
                    : `En mesa - Mesa ${
                        pedido.mesa_numero || pedido.mesa || "N/A"
                      }`
                }}
              </p>
              <ul>
                <li
                  v-for="detalle in pedido.detalles"
                  :key="`c-${pedido.id}-${detalle.id}`"
                >
                  {{ detalle.cantidad }} x {{ detalle.item_nombre }} ({{
                    formatMoney(detalle.precio_unitario)
                  }}
                  c/u)
                </li>
              </ul>
              <p>
                <strong>Total:</strong>
                {{ formatMoney(pedido.total || pedido.precio_total) }}
              </p>
              <button class="btn btn-primary" @click="confirmarPago(pedido.id)">
                Confirmar pago
              </button>
            </div>
            <p v-if="!filteredCajaPedidos.length" class="empty-text">
              No hay pedidos en efectivo pendientes.
            </p>
          </div>
        </div>
      </section>

      <section v-if="currentUser && !isAdmin" class="historial-section">
        <h3>Pedidos</h3>
        <div class="history-grid">
          <article
            v-for="pedido in userPedidos"
            :key="`hist-${pedido.id}`"
            class="history-card"
          >
            <div class="history-top">
              <strong>Pedido #{{ pedido.id }}</strong>
              <span class="status-chip" :class="pedido.estado">{{
                pedido.estado
              }}</span>
            </div>
            <p class="history-meta">
              {{
                pedido.es_para_llevar
                  ? "Para llevar"
                  : `En mesa - Mesa ${
                      pedido.mesa_numero || pedido.mesa || "N/A"
                    }`
              }}
            </p>
            <ul>
              <li
                v-for="detalle in pedido.detalles"
                :key="`h-${pedido.id}-${detalle.id}`"
              >
                {{ detalle.cantidad }} x {{ detalle.item_nombre }}
              </li>
            </ul>
            <p>
              <strong>Total:</strong>
              {{ formatMoney(pedido.total || pedido.precio_total) }}
            </p>
            <p>
              <strong>Subsidio:</strong>
              {{ pedido.tiene_subsidio ? "Sí" : "No" }}
            </p>
            <p
              v-if="
                pedido.metodo_pago === 'efectivo' && pedido.estado !== 'pagado'
              "
              class="active-payment"
            >
              Pago activo: pendiente por confirmar en caja
            </p>
          </article>
          <p v-if="!userPedidos.length" class="empty-text">
            Aún no tienes pedidos registrados.
          </p>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import { mapState, mapActions } from "vuex";
import SubsidyService from "../services/SubsidyService";
import PedidosService from "../services/PedidosService";

export default {
  name: "DashboardView",
  data() {
    return {
      selectedFile: null,
      importing: false,
      importResult: null,
      downloadCredentials: true,
      sendCredentialsEmail: false,
      userPedidos: [],
      cocinaPedidos: [],
      cajaPedidos: [],
      cajaSearch: "",
      activeOpsPanel: "cocina",
      pollIntervalId: null,
    };
  },
  computed: {
    ...mapState(["user"]),
    currentUser() {
      return this.user;
    },
    isAdmin() {
      return !!this.currentUser?.is_admin;
    },
    deudaActiva() {
      return !!this.currentUser?.perfil?.bloqueado_por_deuda;
    },
    filteredCajaPedidos() {
      const normalized = (this.cajaSearch || "").trim().toLowerCase();
      if (!normalized) {
        return this.cajaPedidos;
      }
      return this.cajaPedidos.filter((pedido) =>
        (pedido.nombre_cliente || "").toLowerCase().startsWith(normalized)
      );
    },
  },
  mounted() {
    this.refreshDashboardData();
    this.pollIntervalId = setInterval(this.refreshDashboardData, 5000);
  },
  beforeUnmount() {
    if (this.pollIntervalId) {
      clearInterval(this.pollIntervalId);
    }
  },
  methods: {
    ...mapActions(["logout", "showNotification"]),
    async refreshDashboardData() {
      if (!this.currentUser) {
        return;
      }
      try {
        if (!this.isAdmin) {
          const [misPedidosResponse] = await Promise.all([
            PedidosService.getMisPedidos(),
          ]);
          this.userPedidos = misPedidosResponse.data || [];
        } else {
          this.userPedidos = [];
        }

        if (this.isAdmin) {
          const [cocinaResponse, cajaResponse] = await Promise.all([
            PedidosService.getCocinaTablero(),
            PedidosService.getCajaTablero(),
          ]);
          this.cocinaPedidos = cocinaResponse.data || [];
          this.cajaPedidos = cajaResponse.data || [];
        }
      } catch (error) {
        this.showNotification({
          message: "No se pudo actualizar el tablero de pedidos.",
          type: "error",
        });
      }
    },
    handleLogout() {
      this.logout();
      this.showNotification({
        message: "Sesión cerrada correctamente",
        type: "success",
      });
      this.$router.push({ name: "Login" });
    },
    onFileSelected(event) {
      const file = event.target.files?.[0] || null;
      this.selectedFile = file;
      this.importResult = null;
    },
    async handleImport() {
      if (!this.selectedFile) {
        return;
      }

      this.importing = true;
      try {
        const response = await SubsidyService.importSubsidies(
          this.selectedFile,
          {
            downloadCredentials: this.downloadCredentials,
            sendCredentialsEmail: this.sendCredentialsEmail,
          }
        );
        this.importResult = response.data;

        if (
          this.downloadCredentials &&
          response.data.credentials_csv &&
          response.data.credentials_file_name
        ) {
          this.downloadCredentialsCsv(
            response.data.credentials_csv,
            response.data.credentials_file_name
          );
        }

        this.showNotification({
          message: "Subsidios importados correctamente",
          type: "success",
        });

        if (response.data.email_errors?.length) {
          this.showNotification({
            message: `Se presentaron ${response.data.email_errors.length} errores al enviar correos.`,
            type: "error",
          });
        }

        this.selectedFile = null;
        if (this.$refs.fileInput) {
          this.$refs.fileInput.value = "";
        }
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail || "No se pudo importar el archivo",
          type: "error",
        });
      } finally {
        this.importing = false;
      }
    },
    downloadCredentialsCsv(csvContent, fileName) {
      const blob = new Blob([csvContent], {
        type: "text/csv;charset=utf-8;",
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", fileName);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    },
    async marcarListo(pedidoId) {
      try {
        await PedidosService.marcarPedidoListo(pedidoId);
        this.showNotification({
          message: "Pedido marcado como entregado y enviado a caja si aplica.",
          type: "success",
        });
        this.refreshDashboardData();
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail ||
            "No se pudo marcar el pedido como listo.",
          type: "error",
        });
      }
    },
    async confirmarPago(pedidoId) {
      try {
        await PedidosService.confirmarPagoEfectivo(pedidoId);
        this.showNotification({
          message: "Pago confirmado correctamente.",
          type: "success",
        });
        this.refreshDashboardData();
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail || "No se pudo confirmar el pago.",
          type: "error",
        });
      }
    },
    async ejecutarCierreJornada() {
      try {
        const response = await PedidosService.ejecutarCierreJornada(false);
        this.showNotification({
          message: `${response.data.detail}. Pedidos con deuda: ${response.data.pedidos_con_deuda}`,
          type: "info",
        });
        this.refreshDashboardData();
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail ||
            "No se pudo ejecutar el cierre de jornada.",
          type: "error",
        });
      }
    },
    formatMoney(value) {
      const numeric = Number(value || 0);
      return `$${numeric.toLocaleString("es-CO")}`;
    },
  },
};
</script>

<style scoped>
.dashboard-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #fff5f0 0%, #ffe8dc 50%, #ffd4c4 100%);
  position: relative;
}

.dashboard-container::before {
  content: "";
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image: url("https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=1920&q=80");
  background-size: cover;
  background-position: center;
  background-attachment: fixed;
  opacity: 0.05;
  z-index: 0;
  pointer-events: none;
}

.navbar {
  background: linear-gradient(135deg, #ff8c42 0%, #ff6b35 100%);
  box-shadow: 0 4px 12px rgba(211, 47, 47, 0.2);
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: relative;
  z-index: 10;
}

.navbar-brand h2 {
  margin: 0;
  color: white;
  font-size: 1.5rem;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.navbar-menu {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.user-info {
  color: white;
  font-weight: 500;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.btn-outline-danger {
  border: 2px solid white;
  color: white;
  background: transparent;
}

.btn-outline-primary {
  border: 2px solid white;
  color: white;
  background: transparent;
  text-decoration: none;
}

.btn-outline-primary:hover {
  background: white;
  color: #ff6b35;
}

.btn-outline-danger:hover {
  background: white;
  color: #d32f2f;
}

.dashboard-content {
  padding: 3rem 2rem;
  position: relative;
  z-index: 1;
}

.subsidy-import-card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(255, 107, 53, 0.15);
  padding: 2rem;
  margin-bottom: 2rem;
  border: 2px solid #ffe8dc;
}

.subsidy-import-card h3 {
  margin-top: 0;
  color: #d32f2f;
  font-size: 1.5rem;
}

.import-controls {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}

.option-check {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.92rem;
  color: #4b5563;
}

.btn-primary {
  border: 0;
  background: linear-gradient(135deg, #ff8c42 0%, #d32f2f 100%);
  color: white;
  padding: 0.75rem 1.5rem;
  font-size: 1rem;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(211, 47, 47, 0.3);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.import-result {
  margin-top: 1rem;
  background: #fff5f0;
  border: 2px solid #ffb88c;
  border-radius: 8px;
  padding: 1.5rem;
}

.welcome-section {
  margin-bottom: 3rem;
  padding: 2rem;
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(255, 107, 53, 0.15);
  border-left: 6px solid #ff8c42;
}

.welcome-section h1 {
  color: #d32f2f;
  margin: 0 0 0.5rem 0;
  font-size: 2.25rem;
}

.welcome-section p {
  color: #666;
  margin: 0;
  font-size: 1.05rem;
}

.deuda-warning {
  margin-top: 0.8rem;
  color: #991b1b;
  font-weight: 700;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 2rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 2.5rem;
  box-shadow: 0 4px 20px rgba(255, 107, 53, 0.12);
  text-align: center;
  transition: all 0.3s ease;
  cursor: pointer;
  border: 2px solid transparent;
  position: relative;
  overflow: hidden;
}

.stat-link {
  text-decoration: none;
}

.stat-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #ff8c42 0%, #d32f2f 100%);
  transform: scaleX(0);
  transition: transform 0.3s ease;
}

.stat-card:hover::before {
  transform: scaleX(1);
}

.stat-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 28px rgba(255, 107, 53, 0.25);
  border-color: #ffe8dc;
}

.stat-card-estadisticas:hover {
  border-color: #ff6b35;
}

.stat-card-menu:hover {
  border-color: #ff8c42;
}

.stat-card-pedidos:hover {
  border-color: #d32f2f;
}

.stat-card-config:hover {
  border-color: #b71c1c;
}

.stat-icon {
  font-size: 3rem;
  margin-bottom: 1rem;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
}

.stat-card h3 {
  margin: 0 0 0.5rem 0;
  color: #333;
  font-size: 1.4rem;
  font-weight: 700;
}

.stat-card p {
  margin: 0;
  color: #666;
  font-size: 0.95rem;
}

.ops-section,
.historial-section {
  margin-top: 2rem;
  background: #fff;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 4px 20px rgba(255, 107, 53, 0.12);
}

.ops-controls {
  display: flex;
  gap: 0.8rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}

.btn-tab {
  border: 2px solid #ff8c42;
  background: #fff;
  color: #b45309;
}

.btn-tab.active {
  background: #ff8c42;
  color: #fff;
}

.ops-panel h4 {
  margin-top: 0.3rem;
}

.carousel-row {
  display: flex;
  gap: 1rem;
  overflow-x: auto;
  padding-bottom: 0.8rem;
}

.carousel-row.scrollable {
  max-height: 520px;
  overflow-y: auto;
  flex-wrap: wrap;
}

.pedido-card {
  min-width: 280px;
  max-width: 320px;
  border: 1px solid #fed7aa;
  border-radius: 10px;
  background: #fff7ed;
  padding: 1rem;
}

.pedido-card ul {
  margin: 0.5rem 0;
  padding-left: 1rem;
}

.search-input {
  width: 100%;
  max-width: 420px;
  margin-bottom: 1rem;
  padding: 0.6rem;
  border: 1px solid #d1d5db;
  border-radius: 8px;
}

.history-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
}

.history-card {
  border: 1px solid #fed7aa;
  border-radius: 10px;
  background: #fffaf5;
  padding: 1rem;
}

.history-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.status-chip {
  border-radius: 20px;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.2rem 0.6rem;
  text-transform: capitalize;
  background: #e5e7eb;
  color: #374151;
}

.status-chip.pagado {
  background: #dcfce7;
  color: #166534;
}

.status-chip.pendiente,
.status-chip.en_cocina,
.status-chip.entregado {
  background: #fef3c7;
  color: #92400e;
}

.history-meta {
  color: #4b5563;
}

.active-payment {
  color: #b45309;
  font-weight: 700;
}

.empty-text {
  color: #6b7280;
  margin: 0.2rem 0;
}

@media (max-width: 768px) {
  .navbar {
    flex-direction: column;
    gap: 1rem;
  }

  .navbar-menu {
    width: 100%;
    justify-content: space-between;
  }

  .dashboard-content {
    padding: 2rem 1rem;
  }

  .welcome-section h1 {
    font-size: 1.5rem;
  }

  .stats-grid {
    grid-template-columns: 1fr;
    gap: 1rem;
  }

  .pedido-card {
    min-width: 100%;
  }
}
</style>
