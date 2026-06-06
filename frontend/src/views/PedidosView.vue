<template>
  <div class="pedidos-page">
    <nav class="top-navbar">
      <h2>Restaurante UV</h2>
      <router-link class="btn-back" to="/menu">Volver al menu</router-link>
    </nav>

    <section class="pedido-card">
      <h1>Tu pedido</h1>

      <div v-if="!orderItems.length" class="empty-state">
        <p>No tienes items en tu pedido.</p>
        <router-link to="/menu" class="btn-primary">Ir al menu</router-link>
      </div>

      <template v-else>
        <div class="line-items">
          <div v-for="line in summary.items" :key="line.item" class="line-row">
            <div class="line-left">
              <span class="emoji">{{ dishEmoji(line.nombre) }}</span>
              <span class="name">{{ formatDishName(line.nombre) }}</span>
            </div>
            <div class="line-middle">
              <button class="qty-btn" @click="changeQty(line.item, -1)">
                -
              </button>
              <span>x{{ line.cantidad }}</span>
              <button class="qty-btn" @click="changeQty(line.item, 1)">
                +
              </button>
            </div>
            <div class="line-right">{{ formatMoney(line.total_linea) }}</div>
          </div>
        </div>

        <hr />

        <div class="totals">
          <div class="row">
            <span>Subtotal</span>
            <strong>{{ formatMoney(summary.subtotal) }}</strong>
          </div>
          <div class="row">
            <span>Servicio</span>
            <strong>{{ formatMoney(summary.servicio) }}</strong>
          </div>
          <div class="row total">
            <span>TOTAL</span>
            <strong>{{ formatMoney(summary.total) }}</strong>
          </div>
        </div>

        <hr />

        <div class="contact-form">
          <h3>Datos de contacto</h3>
          <input
            v-model="form.nombre_cliente"
            type="text"
            placeholder="Nombre completo"
          />
          <input
            v-model="form.correo_contacto"
            type="email"
            placeholder="Correo de contacto"
          />
          <input
            v-model="form.telefono_contacto"
            type="text"
            placeholder="Telefono"
          />
        </div>

        <!-- Información de mesa (si viene de QR) -->
        <div
          v-if="mesaNumero && !form.es_para_llevar"
          class="info-box mesa-info"
        >
          <span class="icon">🪑</span>
          <div><strong>Mesa asignada:</strong> Mesa #{{ mesaNumero }}</div>
        </div>

        <!-- Tipo de pedido -->
        <div class="tipo-pedido-section">
          <h3>Tipo de pedido</h3>
          <label class="checkbox-option">
            <input
              v-model="form.es_para_llevar"
              type="checkbox"
              @change="onTipoPedidoChange"
            />
            <span>Para llevar (+$1,000 si tienes subsidio)</span>
          </label>
          <div v-if="!form.es_para_llevar" class="mesa-manual-section">
            <label for="mesa-select" class="mesa-label"
              >Selecciona tu mesa</label
            >
            <select
              id="mesa-select"
              v-model.number="mesaNumero"
              class="mesa-select"
              @change="onMesaManualChange"
            >
              <option :value="null">Selecciona una mesa</option>
              <option
                v-for="mesa in mesasDisponibles"
                :key="mesa"
                :value="mesa"
              >
                Mesa {{ mesa }}
              </option>
            </select>
          </div>
          <p v-if="!form.es_para_llevar && !mesaNumero" class="hint-text">
            💡 Puedes escanear QR o seleccionar manualmente tu mesa
          </p>
        </div>

        <!-- Estado del subsidio (automático) -->
        <div v-if="summary.mensaje_subsidio" class="subsidio-status">
          <div
            :class="[
              'status-badge',
              summary.tiene_subsidio ? 'active' : 'inactive',
            ]"
          >
            <span class="icon">{{ summary.tiene_subsidio ? "✓" : "ℹ️" }}</span>
            <div class="status-text">
              <strong>{{
                summary.tiene_subsidio
                  ? "Subsidio Activo"
                  : "Subsidio No Disponible"
              }}</strong>
              <p>{{ summary.mensaje_subsidio }}</p>
              <div
                v-if="summary.info_subsidio && summary.info_subsidio.dia_semana"
                class="subsidio-info"
              >
                <small
                  >Día asignado: {{ summary.info_subsidio.dia_semana }}</small
                >
                <small
                  v-if="
                    summary.info_subsidio.semestre_inicio &&
                    summary.info_subsidio.semestre_fin
                  "
                >
                  ({{ summary.info_subsidio.semestre_inicio }} -
                  {{ summary.info_subsidio.semestre_fin }})
                </small>
              </div>
            </div>
          </div>
        </div>

        <!-- Cupón de descuento -->
        <div class="cupon-section">
          <h3>¿Tienes un cupón?</h3>
          <div class="cupon-input-group">
            <input
              v-model="codigoCupon"
              type="text"
              placeholder="Ingresa el código del cupón"
              :disabled="cuponValido || summary.tiene_subsidio"
              class="cupon-input"
            />
            <button
              v-if="!cuponValido"
              class="btn-validar"
              :disabled="
                !codigoCupon || validandoCupon || summary.tiene_subsidio
              "
              @click="validarCupon"
            >
              {{ validandoCupon ? "Validando..." : "Aplicar" }}
            </button>
            <button v-else class="btn-validar success" disabled>
              ✓ Aplicado
            </button>
          </div>
          <p
            v-if="mensajeCupon"
            :class="[
              'mensaje-cupon',
              { success: cuponValido, error: !cuponValido && mensajeCupon },
            ]"
          >
            {{ mensajeCupon }}
          </p>
          <p
            v-if="summary.tiene_subsidio && cuponValido"
            class="hint-text warning"
          >
            ⚠️ No puedes usar cupón y subsidio al mismo tiempo
          </p>
        </div>

        <div class="payment-methods">
          <h3>Metodo de pago</h3>
          <label
            v-for="method in summary.metodos_pago"
            :key="method.value"
            class="radio-option"
          >
            <input
              v-model="form.metodo_pago"
              type="radio"
              :value="method.value"
            />
            {{ method.label }}
          </label>
        </div>

        <button
          class="btn-confirm"
          :disabled="confirming || !canConfirm"
          @click="confirmPedido"
        >
          {{ confirming ? "Confirmando..." : "Confirmar pedido" }}
        </button>
      </template>
    </section>
  </div>
</template>

<script>
import { mapActions, mapState } from "vuex";
import PedidosService from "../services/PedidosService";

export default {
  name: "PedidosView",
  data() {
    return {
      orderItems: [],
      mesaNumero: null, // Número de mesa desde QR
      codigoCupon: "", // Código de cupón desde URL externa
      cuponValido: false,
      mensajeCupon: "",
      validandoCupon: false,
      summary: {
        items: [],
        subtotal: 0,
        servicio: 0,
        total: 0,
        tiene_subsidio: false,
        mensaje_subsidio: "",
        info_subsidio: {},
        advertencias: [],
        metodos_pago: [{ value: "efectivo", label: "Efectivo" }],
      },
      form: {
        nombre_cliente: "",
        correo_contacto: "",
        telefono_contacto: "",
        metodo_pago: "efectivo",
        es_para_llevar: false, // Tipo de pedido
      },
      mesasDisponibles: Array.from({ length: 10 }, (_, index) => index + 1),
      confirming: false,
    };
  },
  computed: {
    ...mapState(["user"]),
    canConfirm() {
      return (
        this.orderItems.length > 0 &&
        this.form.nombre_cliente.trim() &&
        this.form.correo_contacto.trim() &&
        this.form.telefono_contacto.trim() &&
        (this.form.es_para_llevar || !!this.mesaNumero) &&
        this.form.metodo_pago
      );
    },
  },
  mounted() {
    this.loadDraft();
    this.prefillContactData();
    this.fetchResumen();
  },
  methods: {
    ...mapActions(["showNotification"]),
    prefillContactData() {
      if (!this.user) {
        return;
      }
      const fullName = `${this.user.first_name || ""} ${
        this.user.last_name || ""
      }`.trim();
      this.form.nombre_cliente = fullName || this.user.username || "";
      this.form.correo_contacto = this.user.email || "";
    },
    loadDraft() {
      const raw = localStorage.getItem("pedido_borrador");
      if (!raw) {
        this.orderItems = [];
        return;
      }
      try {
        const parsed = JSON.parse(raw);
        this.orderItems = (parsed.items || []).map((item) => ({
          item: item.id,
          nombre: item.nombre,
          cantidad: 1,
        }));

        // Capturar mesa y cupón del localStorage
        if (parsed.mesa) {
          this.mesaNumero = parsed.mesa;
          this.form.es_para_llevar = false; // Si tiene mesa, NO es para llevar
        }

        if (parsed.codigoCupon) {
          this.codigoCupon = parsed.codigoCupon;
          // Validar cupón automáticamente
          this.validarCupon();
        }
      } catch (error) {
        this.orderItems = [];
      }
    },
    async fetchResumen() {
      if (!this.orderItems.length) {
        return;
      }
      try {
        const payload = {
          detalles: this.orderItems.map((item) => ({
            item: item.item,
            cantidad: item.cantidad,
          })),
          es_para_llevar: this.form.es_para_llevar,
          codigo_cupon: this.cuponValido ? this.codigoCupon : "",
          mesa: this.mesaNumero,
        };
        const response = await PedidosService.getResumen(payload);
        this.summary = response.data;

        // Actualizar mensaje de cupón si viene del backend
        if (response.data.mensaje_cupon) {
          this.mensajeCupon = response.data.mensaje_cupon;
        }

        // Mostrar advertencias si hay
        if (
          response.data.advertencias &&
          response.data.advertencias.length > 0
        ) {
          response.data.advertencias.forEach((advertencia) => {
            this.showNotification({
              message: advertencia,
              type: "warning",
            });
          });
        }

        // Si hay mensaje de subsidio y no se aplicó, mostrar notificación informativa
        if (response.data.mensaje_subsidio && !response.data.tiene_subsidio) {
          this.showNotification({
            message: response.data.mensaje_subsidio,
            type: "info",
          });
        }
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail || "No se pudo calcular el resumen.",
          type: "error",
        });
      }
    },
    changeQty(itemId, delta) {
      const target = this.orderItems.find((item) => item.item === itemId);
      if (!target) {
        return;
      }
      target.cantidad = Math.max(1, target.cantidad + delta);
      this.fetchResumen();
    },
    onTipoPedidoChange() {
      if (this.form.es_para_llevar) {
        this.mesaNumero = null;
      }
      this.fetchResumen();
    },
    onMesaManualChange() {
      this.fetchResumen();
    },
    async validarCupon() {
      if (!this.codigoCupon || !this.codigoCupon.trim()) {
        this.mensajeCupon = "Por favor ingresa un código de cupón";
        this.cuponValido = false;
        return;
      }

      this.validandoCupon = true;
      try {
        const response = await PedidosService.validarCupon(
          this.codigoCupon.trim()
        );
        if (response.data.valido) {
          this.cuponValido = true;
          this.mensajeCupon = response.data.mensaje;
          // Nota: El backend automáticamente valida que no se use cupón con subsidio
          this.showNotification({
            message: response.data.mensaje,
            type: "success",
          });
          // Recalcular resumen con cupón aplicado
          this.fetchResumen();
        }
      } catch (error) {
        this.cuponValido = false;
        this.mensajeCupon = error.response?.data?.mensaje || "Cupón inválido";
        this.showNotification({
          message: this.mensajeCupon,
          type: "error",
        });
      } finally {
        this.validandoCupon = false;
      }
    },
    async confirmPedido() {
      if (!this.canConfirm) {
        return;
      }

      this.confirming = true;
      try {
        const payload = {
          nombre_cliente: this.form.nombre_cliente.trim(),
          correo_contacto: this.form.correo_contacto.trim(),
          telefono_contacto: this.form.telefono_contacto.trim(),
          es_para_llevar: this.form.es_para_llevar,
          codigo_cupon: this.cuponValido ? this.codigoCupon : "",
          mesa: this.form.es_para_llevar ? null : this.mesaNumero,
          metodo_pago: this.form.metodo_pago,
          detalles: this.orderItems.map((item) => ({
            item: item.item,
            cantidad: item.cantidad,
          })),
        };

        await PedidosService.createPedido(payload);
        localStorage.removeItem("pedido_borrador");
        this.showNotification({
          message: "Pedido confirmado correctamente.",
          type: "success",
        });
        if (this.user) {
          this.$router.push({ name: "Dashboard" });
        } else {
          this.$router.push({ name: "Menu" });
        }
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail ||
            "No fue posible confirmar el pedido.",
          type: "error",
        });
      } finally {
        this.confirming = false;
      }
    },
    formatMoney(value) {
      const numeric = Number(value || 0);
      return `$${numeric.toLocaleString("es-CO")}`;
    },
    formatDishName(value) {
      if (!value) {
        return "";
      }
      return value
        .toString()
        .trim()
        .toLowerCase()
        .split(/\s+/)
        .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
        .join(" ");
    },
    dishEmoji(name) {
      const normalized = (name || "").toLowerCase();
      if (normalized.includes("sopa") || normalized.includes("sancocho")) {
        return "🍲";
      }
      if (normalized.includes("paisa") || normalized.includes("bandeja")) {
        return "🍽️";
      }
      return "🍽️";
    },
  },
};
</script>

<style scoped>
.pedidos-page {
  min-height: 100vh;
  background: #f8f8f8;
  padding-bottom: 2rem;
}

.top-navbar {
  height: 72px;
  background: linear-gradient(90deg, #f97316 0%, #fb923c 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1.2rem;
}

.top-navbar h2 {
  margin: 0;
}

.btn-back {
  color: #fff;
  text-decoration: none;
  border: 1px solid rgba(255, 255, 255, 0.8);
  padding: 0.4rem 0.7rem;
  border-radius: 8px;
}

.pedido-card {
  width: min(760px, calc(100% - 2rem));
  margin: 1.2rem auto 0;
  background: #fff;
  border-radius: 14px;
  padding: 1.25rem;
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
}

h1 {
  margin: 0 0 1rem;
  color: #1f2937;
}

.line-items {
  display: grid;
  gap: 0.6rem;
}

.line-row {
  display: grid;
  grid-template-columns: 1fr auto auto;
  gap: 0.8rem;
  align-items: center;
}

.line-left {
  display: flex;
  gap: 0.45rem;
  align-items: center;
}

.line-middle {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}

.line-right {
  font-weight: 700;
  color: #111827;
}

.qty-btn {
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  width: 28px;
  height: 28px;
  cursor: pointer;
}

.totals {
  display: grid;
  gap: 0.45rem;
}

.row {
  display: flex;
  justify-content: space-between;
}

.row.total {
  font-size: 1.15rem;
  margin-top: 0.3rem;
}

.payment-methods,
.contact-form {
  margin-top: 1rem;
}

.radio-option {
  display: block;
  margin-bottom: 0.45rem;
}

.contact-form input {
  width: 100%;
  margin-bottom: 0.55rem;
  padding: 0.6rem;
  border: 1px solid #d1d5db;
  border-radius: 8px;
}

.btn-confirm,
.btn-primary {
  margin-top: 1rem;
  width: 100%;
  border: 0;
  background: #f97316;
  color: #fff;
  border-radius: 10px;
  padding: 0.75rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-confirm:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: 1.5rem 0;
}

/* Nuevas secciones */
.info-box {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  margin: 1rem 0;
  border-radius: 8px;
  font-size: 0.95rem;
}

.mesa-info {
  background: #dbeafe;
  border: 1px solid #3b82f6;
  color: #1e40af;
}

.info-box .icon {
  font-size: 1.5rem;
}

.tipo-pedido-section,
.subsidio-section,
.cupon-section {
  margin: 1.25rem 0;
}

.tipo-pedido-section h3,
.subsidio-section h3,
.cupon-section h3 {
  margin: 0 0 0.6rem;
  font-size: 1rem;
  color: #374151;
}

.checkbox-option {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 0.5rem 0;
}

.checkbox-option input[type="checkbox"] {
  width: 18px;
  height: 18px;
  cursor: pointer;
}

.checkbox-option input[type="checkbox"]:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.mesa-manual-section {
  margin-top: 0.75rem;
}

.mesa-label {
  display: block;
  font-size: 0.9rem;
  color: #374151;
  margin-bottom: 0.4rem;
}

.mesa-select {
  width: 100%;
  padding: 0.6rem;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  background: #fff;
}

.hint-text {
  margin: 0.5rem 0 0;
  font-size: 0.85rem;
  color: #6b7280;
}

.hint-text.warning {
  color: #d97706;
  font-weight: 500;
}

.cupon-input-group {
  display: flex;
  gap: 0.5rem;
  align-items: stretch;
}

.cupon-input {
  flex: 1;
  padding: 0.6rem;
  border: 1px solid #d1d5db;
  border-radius: 8px;
}

.cupon-input:disabled {
  background: #f3f4f6;
  cursor: not-allowed;
}

.btn-validar {
  padding: 0.6rem 1.2rem;
  border: none;
  border-radius: 8px;
  background: #f97316;
  color: #fff;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-validar:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-validar.success {
  background: #10b981;
}

.mensaje-cupon {
  margin: 0.5rem 0 0;
  font-size: 0.9rem;
  font-weight: 500;
}

.mensaje-cupon.success {
  color: #10b981;
}

.mensaje-cupon.error {
  color: #ef4444;
}

/* Estado del subsidio automático */
.subsidio-status {
  margin: 1.25rem 0;
}

.status-badge {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: 10px;
  border: 2px solid;
}

.status-badge.active {
  background: #d1fae5;
  border-color: #10b981;
  color: #065f46;
}

.status-badge.inactive {
  background: #fef3c7;
  border-color: #f59e0b;
  color: #78350f;
}

.status-badge .icon {
  font-size: 1.5rem;
  flex-shrink: 0;
}

.status-text {
  flex: 1;
}

.status-text strong {
  display: block;
  font-size: 1rem;
  margin-bottom: 0.3rem;
}

.status-text p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.4;
}

.subsidio-info {
  margin-top: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.subsidio-info small {
  font-size: 0.8rem;
  opacity: 0.8;
}
</style>
