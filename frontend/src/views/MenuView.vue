<template>
  <div class="menu-page">
    <nav class="top-navbar">
      <div class="navbar-brand">
        <h2>Restaurante UV</h2>
      </div>
      <div class="navbar-menu">
        <span class="user-info">
          {{ user ? user.email : "Modo invitado" }}
        </span>
        <button v-if="user" class="btn-nav" @click="handleLogout">
          Cerrar Sesion
        </button>
        <router-link v-else class="btn-nav" to="/login">
          Iniciar Sesion
        </router-link>
      </div>
    </nav>

    <div class="menu-shell">
      <aside class="filters-panel">
        <div class="filters-sticky">
          <section v-if="isPrivileged" class="admin-import-card">
            <h3>Cargar carta desde imagen</h3>
            <p>
              Sube una imagen de la carta del dia. Se detectan categorias:
              <strong>
                proteinas, sopa, principios, platos especiales y economicos </strong
              >.
            </p>
            <div class="admin-import-controls">
              <div class="file-picker">
                <input
                  id="menu-image-input"
                  ref="menuImageInput"
                  type="file"
                  accept="image/*"
                  class="file-input"
                  @change="onImageSelected"
                />
                <label class="file-picker-btn" for="menu-image-input">
                  Seleccionar imagen
                </label>
                <span class="file-picker-text">
                  {{
                    selectedImage
                      ? selectedImage.name
                      : "Sin archivo seleccionado"
                  }}
                </span>
              </div>
              <button
                class="btn-primary"
                :disabled="!selectedImage || importingImage"
                @click="handleImageImport"
              >
                {{ importingImage ? "Procesando..." : "Importar carta" }}
              </button>
            </div>
            <div v-if="importSummary" class="import-summary">
              <p><strong>Fecha:</strong> {{ importSummary.fecha }}</p>
              <p>
                <strong>Proteinas:</strong> {{ importSummary.counts.proteinas }}
              </p>
              <p><strong>Sopas:</strong> {{ importSummary.counts.sopa }}</p>
              <p>
                <strong>Principios:</strong>
                {{ importSummary.counts.principios }}
              </p>
              <p>
                <strong>Especiales:</strong>
                {{ importSummary.counts.platos_especiales }}
              </p>
              <p>
                <strong>Economicos:</strong>
                {{ importSummary.counts.economicos }}
              </p>
            </div>
          </section>

          <h3>Categorias</h3>
          <button
            :class="['category-btn', { active: activeCategory === '' }]"
            @click="activeCategory = ''"
          >
            Todas
          </button>
          <button
            v-for="cat in categoryOrder"
            :key="cat"
            :class="['category-btn', { active: activeCategory === cat }]"
            @click="activeCategory = cat"
          >
            {{ categoryLabel(cat) }}
          </button>

          <div class="search-box">
            <label for="menu-search">Buscar comida</label>
            <input
              id="menu-search"
              v-model="searchTerm"
              type="text"
              placeholder="Ej: bandeja paisa"
            />
          </div>

          <button
            class="btn-order"
            :disabled="!hasSelections"
            @click="sendToOrders"
          >
            Enviar seleccion a pedidos
          </button>
        </div>
      </aside>

      <section class="menu-content">
        <div class="menu-content-scroll">
          <div class="menu-header-row">
            <h2>
              {{
                activeCategory
                  ? categoryLabel(activeCategory)
                  : "Carta completa"
              }}
            </h2>
            <p v-if="menuDate">Menu del dia: {{ menuDate }}</p>
          </div>

          <div v-if="loading" class="empty-state">Cargando menu...</div>
          <div v-else-if="visibleItems.length === 0" class="empty-state">
            No hay platos para mostrar.
          </div>

          <div v-else class="menu-grid">
            <article
              v-for="item in visibleItems"
              :key="item.id"
              :class="[
                'food-card',
                { selected: isSelected(item), disabled: isDisabled(item) },
              ]"
            >
              <img
                :src="item.imagen"
                :alt="formatDishName(item.nombre)"
                loading="lazy"
                @error="onImageError($event)"
              />

              <div class="food-card-body">
                <p v-if="showPrice(item)" class="food-price">
                  ${{ formatPrice(resolvePrice(item)) }}
                </p>
                <h4>{{ formatDishName(item.nombre) }}</h4>
                <p class="food-category">{{ categoryLabel(item.categoria) }}</p>
              </div>

              <button
                class="btn-select"
                :disabled="isDisabled(item)"
                @click="toggleSelection(item)"
              >
                {{ isSelected(item) ? "Quitar" : "Seleccionar" }}
              </button>
            </article>
          </div>
        </div>
      </section>
    </div>
  </div>

  <!-- Modal de Revisión -->
  <div v-if="showReviewModal" class="review-modal-overlay">
    <div class="review-modal">
      <div class="modal-header">
        <h3>Revisar Carta Importada</h3>
        <button class="btn-close" @click="showReviewModal = false">×</button>
      </div>
      <div class="modal-body">
        <p class="info-text">
          Verifica y edita los nombres de los platillos si es necesario antes de
          publicar.
        </p>
        <div class="review-items-list">
          <div v-for="item in draftItems" :key="item.id" class="review-item">
            <input v-model="item.nombre" type="text" class="item-name-input" />
            <span class="item-categoria">{{
              categoryLabel(item.categoria)
            }}</span>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn-secondary" @click="showReviewModal = false">
          Cancelar
        </button>
        <button
          class="btn-primary"
          :disabled="publishingMenu"
          @click="handlePublishMenu"
        >
          {{ publishingMenu ? "Publicando..." : "Publicar Carta" }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.review-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.review-modal {
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  width: 90%;
  max-width: 600px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  padding: 1.5rem;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.modal-header h3 {
  margin: 0;
  color: #1f2937;
}

.btn-close {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #6b7280;
}

.btn-close:hover {
  color: #111827;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  flex: 1;
}

.info-text {
  margin: 0 0 1rem 0;
  color: #6b7280;
  font-size: 0.9rem;
}

.review-items-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.review-item {
  display: flex;
  gap: 1rem;
  align-items: center;
  padding: 0.75rem;
  background: #f9fafb;
  border-radius: 8px;
}

.item-name-input {
  flex: 1;
  padding: 0.5rem;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 0.95rem;
}

.item-name-input:focus {
  outline: none;
  border-color: #f97316;
  box-shadow: 0 0 0 3px rgba(249, 115, 22, 0.1);
}

.item-categoria {
  padding: 0.35rem 0.75rem;
  background: #fef3c7;
  color: #92400e;
  border-radius: 4px;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid #e5e7eb;
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
}

.btn-secondary {
  padding: 0.75rem 1.5rem;
  background: #e5e7eb;
  color: #374151;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}

.btn-secondary:hover {
  background: #d1d5db;
}
</style>

<script>
import { mapActions, mapState } from "vuex";
import MenuService from "../services/MenuService";

const SPECIAL_CATEGORIES = ["platos_especiales", "economicos"];

export default {
  name: "MenuView",
  data() {
    return {
      loading: false,
      importingImage: false,
      publishingMenu: false,
      selectedImage: null,
      importSummary: null,
      menuDate: "",
      items: [],
      draftItems: [],
      showReviewModal: false,
      draftMenuId: null,
      activeCategory: "",
      searchTerm: "",
      selections: {
        sopa: null,
        principios: null,
        proteinas: null,
        platos_especiales: null,
        economicos: null,
      },
      categoryOrder: [
        "proteinas",
        "sopa",
        "principios",
        "platos_especiales",
        "economicos",
      ],
      // Parámetros capturados de la URL (QR)
      mesaNumero: null,
      codigoCupon: null,
    };
  },
  computed: {
    ...mapState(["user"]),
    isPrivileged() {
      return !!this.user?.is_admin;
    },
    sortedItems() {
      return [...this.items].sort((a, b) => a.nombre.localeCompare(b.nombre));
    },
    visibleItems() {
      const query = this.searchTerm.trim().toLowerCase();
      return this.sortedItems
        .filter((item) => {
          if (this.activeCategory && item.categoria !== this.activeCategory) {
            return false;
          }
          if (!query) {
            return true;
          }
          return item.nombre.toLowerCase().includes(query);
        })
        .sort((a, b) => a.nombre.localeCompare(b.nombre));
    },
    selectedSpecial() {
      return (
        this.getItemById(this.selections.platos_especiales) ||
        this.getItemById(this.selections.economicos)
      );
    },
    selectedProtein() {
      return this.getItemById(this.selections.proteinas);
    },
    selectedBandejaPaisa() {
      const selected = this.selectedSpecial;
      if (!selected) {
        return null;
      }
      return selected.nombre.toLowerCase().includes("bandeja paisa")
        ? selected
        : null;
    },
    hasSelections() {
      return Object.values(this.selections).some(Boolean);
    },
  },
  mounted() {
    this.fetchLatestMenu();

    // Capturar parámetros de la URL (desde QR o desde redirección externa)
    const urlParams = this.$route.query;
    if (urlParams.mesa) {
      this.mesaNumero = parseInt(urlParams.mesa);
      console.log("Mesa detectada desde QR:", this.mesaNumero);
    }
    if (urlParams.cupon) {
      this.codigoCupon = urlParams.cupon;
      console.log("Cupón detectado:", this.codigoCupon);
      this.showNotification({
        message: `¡Cupón aplicado! ${this.codigoCupon}`,
        type: "success",
      });
    }
  },
  methods: {
    ...mapActions(["logout", "showNotification"]),
    handleLogout() {
      this.logout();
      this.$router.push({ name: "Login" });
    },
    categoryLabel(category) {
      const labels = {
        proteinas: "Proteinas",
        sopa: "Sopas",
        principios: "Principios",
        platos_especiales: "Platos Especiales",
        economicos: "Economicos",
      };
      return labels[category] || category;
    },
    showPrice(item) {
      const price = this.resolvePrice(item);
      return price !== null && price !== undefined && price !== "";
    },
    resolvePrice(item) {
      if (!item) {
        return null;
      }
      return item.precio_visible ?? item.precio_base;
    },
    formatPrice(value) {
      if (value === null || value === undefined || value === "") {
        return "0";
      }
      const numeric = Number(value);
      return Number.isFinite(numeric) ? numeric.toLocaleString("es-CO") : value;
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
    getItemById(itemId) {
      if (!itemId) {
        return null;
      }
      return this.items.find((item) => item.id === itemId) || null;
    },
    isSelected(item) {
      return this.selections[item.categoria] === item.id;
    },
    isDisabled(item) {
      const selectedBandeja = this.selectedBandejaPaisa;
      if (selectedBandeja) {
        const allowSoup = item.categoria === "sopa";
        const isCurrent = item.id === selectedBandeja.id;
        return !allowSoup && !isCurrent;
      }

      const selectedSpecial = this.selectedSpecial;
      const selectedProtein = this.selectedProtein;

      if (item.categoria === "proteinas" && selectedSpecial) {
        return true;
      }

      if (SPECIAL_CATEGORIES.includes(item.categoria) && selectedProtein) {
        return true;
      }

      const selectedEspecial = this.selections.platos_especiales;
      const selectedEconomico = this.selections.economicos;

      if (item.categoria === "platos_especiales" && selectedEconomico) {
        return !this.isSelected(item);
      }

      if (item.categoria === "economicos" && selectedEspecial) {
        return !this.isSelected(item);
      }

      return false;
    },
    toggleSelection(item) {
      if (this.isDisabled(item)) {
        return;
      }

      const sameSelection = this.selections[item.categoria] === item.id;
      if (sameSelection) {
        this.selections[item.categoria] = null;
        return;
      }

      this.selections[item.categoria] = item.id;

      if (item.categoria === "proteinas") {
        this.selections.platos_especiales = null;
        this.selections.economicos = null;
      }

      if (item.categoria === "platos_especiales") {
        this.selections.proteinas = null;
        this.selections.economicos = null;
      }

      if (item.categoria === "economicos") {
        this.selections.proteinas = null;
        this.selections.platos_especiales = null;
      }

      if (item.nombre.toLowerCase().includes("bandeja paisa")) {
        this.selections.principios = null;
        this.selections.proteinas = null;
      }
    },
    async fetchLatestMenu() {
      this.loading = true;
      try {
        const response = await MenuService.getLatestMenu();
        this.menuDate = response.data.fecha;
        this.items = (response.data.items || []).filter(
          (item) => item.disponible
        );
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail ||
            "Aun no hay una carta cargada para hoy.",
          type: "error",
        });
        this.items = [];
      } finally {
        this.loading = false;
      }
    },
    onImageSelected(event) {
      this.selectedImage = event.target.files?.[0] || null;
    },
    async handleImageImport() {
      if (!this.selectedImage) {
        return;
      }

      this.importingImage = true;
      try {
        const response = await MenuService.importMenuImage(this.selectedImage);
        this.importSummary = response.data;
        this.menuDate = response.data.menu?.fecha || response.data.fecha;
        this.draftMenuId = response.data.menu_id;
        this.draftItems = JSON.parse(
          JSON.stringify(response.data.menu?.items || [])
        );
        this.showReviewModal = true;
        this.showNotification({
          message: "Carta procesada. Revisa los platillos antes de publicar.",
          type: "info",
        });
        this.selectedImage = null;
        if (this.$refs.menuImageInput) {
          this.$refs.menuImageInput.value = "";
        }
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail ||
            "No fue posible procesar la imagen del menu.",
          type: "error",
        });
      } finally {
        this.importingImage = false;
      }
    },
    async handlePublishMenu() {
      if (!this.draftMenuId || !this.draftItems.length) {
        this.showNotification({
          message: "No hay items para publicar.",
          type: "error",
        });
        return;
      }

      this.publishingMenu = true;
      try {
        const payload = {
          items: this.draftItems.map((item) => ({
            id: item.id,
            nombre: item.nombre.trim(),
          })),
        };
        const response = await MenuService.publishMenu(
          this.draftMenuId,
          payload
        );
        this.items = response.data.menu?.items || [];
        this.showReviewModal = false;
        this.draftItems = [];
        this.draftMenuId = null;
        this.showNotification({
          message: "Carta publicada correctamente.",
          type: "success",
        });
      } catch (error) {
        this.showNotification({
          message:
            error.response?.data?.detail || "No fue posible publicar la carta.",
          type: "error",
        });
      } finally {
        this.publishingMenu = false;
      }
    },
    sendToOrders() {
      const selectedItems = this.items.filter((item) =>
        Object.values(this.selections).includes(item.id)
      );

      localStorage.setItem(
        "pedido_borrador",
        JSON.stringify({
          createdAt: new Date().toISOString(),
          items: selectedItems,
          mesa: this.mesaNumero, // Mesa desde QR
          codigoCupon: this.codigoCupon, // Cupón desde URL externa
        })
      );

      this.showNotification({
        message: "Seleccion enviada a pedidos.",
        type: "success",
      });
      this.$router.push({ name: "Pedidos" });
    },
    onImageError(event) {
      // Evita loops si también falla el fallback.
      if (event.target.dataset.fallbackApplied === "1") {
        event.target.onerror = null;
        return;
      }

      event.target.dataset.fallbackApplied = "1";
      event.target.src = "/static/menu/default-food.svg";
    },
  },
};
</script>

<style scoped>
.menu-page {
  height: 100vh;
  background: #f8f8f8;
  overflow: hidden;
}

.top-navbar {
  position: sticky;
  top: 0;
  z-index: 20;
  height: 72px;
  background: linear-gradient(90deg, #f97316 0%, #fb923c 100%);
  box-shadow: 0 4px 12px rgba(211, 47, 47, 0.2);
  padding: 0 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.navbar-brand h2 {
  margin: 0;
  color: #fff;
  font-size: 1.4rem;
}

.navbar-menu {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.user-info {
  color: #fff;
  font-weight: 600;
}

.btn-nav {
  border: 2px solid #f97316;
  background: #f97316;
  color: #fff;
  border-radius: 8px;
  padding: 0.45rem 0.75rem;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
}

.btn-nav:hover {
  background: #ea580c;
  border-color: #ea580c;
  color: #fff;
}

.btn-nav:active {
  background: #c2410c;
  border-color: #c2410c;
}

.menu-shell {
  height: calc(100vh - 72px);
  padding: 1rem 1.25rem 1.25rem;
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 1.25rem;
}

.menu-shell > * {
  min-height: 0;
}

.admin-import-card {
  border: 1px solid #f3d3bf;
  border-radius: 12px;
  background: #fff7f1;
  padding: 1.25rem;
  margin-bottom: 1.5rem;
}

.admin-import-card h3 {
  margin: 0 0 0.5rem;
  color: #7c3f00;
}

.admin-import-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
}

.file-picker {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex: 1 1 320px;
  min-width: 0;
  max-width: 100%;
  width: 100%;
}

.file-input {
  position: absolute;
  inset: 0;
  opacity: 0;
  pointer-events: none;
}

.file-picker-btn {
  flex: 0 0 auto;
  border: 0;
  border-radius: 8px;
  background: #f97316;
  color: #fff;
  padding: 0.5rem 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.file-picker-btn:hover {
  background: #ea580c;
}

.file-picker-btn:active {
  background: #c2410c;
}

.file-picker-text {
  flex: 1 1 auto;
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #7c2d12;
}

.btn-primary {
  border: 0;
  border-radius: 8px;
  background: #f97316;
  color: #fff;
  padding: 0.7rem 1rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-primary:hover:not(:disabled) {
  background: #ea580c;
}

.btn-primary:active:not(:disabled) {
  background: #c2410c;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.import-summary {
  margin-top: 0.75rem;
  border-top: 1px dashed #e6b391;
  padding-top: 0.75rem;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.5rem;
}

.filters-panel {
  position: relative;
}

.filters-sticky {
  position: sticky;
  top: 0;
  background: #fff7ed;
  color: #7c2d12;
  border-radius: 12px;
  padding: 1rem;
  max-height: none;
  border-color: #666;
  border: 2px solid #f97316;
  overflow: visible;
}

.filters-sticky h3 {
  margin-top: 0;
  margin-bottom: 0.75rem;
}

.category-btn {
  width: 100%;
  text-align: left;
  border: 1px solid #f97316;
  background: #f97316;
  color: #fff;
  border-radius: 8px;
  padding: 0.6rem 0.75rem;
  margin-bottom: 0.45rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.category-btn:hover,
.category-btn.active {
  background: #ea580c;
  color: #fff;
  border-color: #ea580c;
}

.category-btn:active {
  background: #c2410c;
  border-color: #c2410c;
}

.search-box {
  margin-top: 0.9rem;
  background: #fff7ed;
  padding-top: 0.5rem;
  width: 100%;
}

.search-box label {
  font-size: 0.85rem;
  display: block;
  margin-bottom: 0.3rem;
}

.search-box input {
  width: 100%;
  box-sizing: border-box;
  max-width: 100%;
  border: 1px solid #d0b1a2;
  border-radius: 8px;
  padding: 0.55rem 0.65rem;
}

.btn-order {
  width: 100%;
  border: 0;
  border-radius: 8px;
  margin-top: 0.9rem;
  background: #f97316;
  color: #fff;
  padding: 0.7rem 0.8rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-order:hover:not(:disabled) {
  background: #ea580c;
}

.btn-order:active:not(:disabled) {
  background: #c2410c;
}

.btn-order:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.menu-content {
  min-width: 0;
  height: 100%;
  min-height: 0;
}

.menu-content-scroll {
  height: 100%;
  min-height: 0;
  overflow-y: auto;
  padding-right: 0.25rem;
  padding-left: 2.5rem;
  scrollbar-width: thin;
  scrollbar-color: #f97316 #ffe7d6;
}

.menu-content-scroll::-webkit-scrollbar {
  width: 10px;
}

.menu-content-scroll::-webkit-scrollbar-track {
  background: #ffe7d6;
  border-radius: 8px;
}

.menu-content-scroll::-webkit-scrollbar-thumb {
  background: #f97316;
  border-radius: 8px;
  border: 2px solid #ffe7d6;
}

.menu-content-scroll::-webkit-scrollbar-thumb:hover {
  background: #ea580c;
}

.menu-header-row {
  position: sticky;
  top: 0;
  z-index: 2;
  background: #f8f8f8;
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 1rem;
}

.menu-header-row h2 {
  margin: 0 0 0.35rem;
}

.menu-header-row p {
  margin: 0 0 0.6rem;
  color: #666;
}

.menu-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}

.food-card {
  border: 1px solid #eee;
  border-radius: 12px;
  overflow: hidden;
  background: #fff;
  display: flex;
  flex-direction: column;
  min-height: 360px;
}

.food-card.disabled {
  opacity: 0.55;
}

.food-card.selected {
  border-color: #ff8c42;
  box-shadow: 0 0 0 2px rgba(255, 140, 66, 0.2);
}

.food-card img {
  width: 100%;
  height: 180px;
  object-fit: cover;
}

.food-card-body {
  padding: 0.8rem;
  flex: 1;
}

.food-card-body h4 {
  margin: 0.2rem 0 0.4rem;
  font-size: 1.05rem;
}

.food-price {
  color: #d32f2f;
  font-weight: 700;
  margin: 0;
}

.food-category {
  margin: 0;
  color: #666;
  font-size: 0.85rem;
}

.btn-select {
  border: 0;
  margin: 0.8rem;
  margin-top: 0;
  border-radius: 8px;
  background: #f97316;
  color: #fff;
  padding: 0.6rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-select:hover:not(:disabled) {
  background: #ea580c;
}

.btn-select:active:not(:disabled) {
  background: #c2410c;
}

.btn-select:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.empty-state {
  border: 1px dashed #ddd;
  border-radius: 10px;
  text-align: center;
  color: #666;
  padding: 1.4rem;
}

@media (max-width: 1100px) {
  .menu-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .menu-page {
    height: auto;
    min-height: 100vh;
    overflow: auto;
  }

  .top-navbar {
    height: auto;
    padding: 0.9rem 1rem;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.65rem;
  }

  .navbar-menu {
    width: 100%;
    justify-content: space-between;
  }

  .menu-shell {
    height: auto;
    padding: 1rem;
    grid-template-columns: 1fr;
  }

  .filters-sticky {
    position: sticky;
    top: 0.75rem;
    max-height: none;
  }

  .menu-content {
    height: auto;
  }

  .menu-content-scroll {
    height: auto;
    overflow-y: visible;
    padding-right: 0;
  }

  .menu-grid {
    grid-template-columns: 1fr;
  }

  .menu-header-row {
    position: static;
  }
}
</style>
