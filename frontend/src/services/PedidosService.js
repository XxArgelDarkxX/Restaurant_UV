import apiClient from "../axios";

export default {
  getResumen(payload) {
    return apiClient.post("pedidos/resumen/", payload);
  },

  createPedido(payload) {
    return apiClient.post("pedidos/", payload);
  },

  validarCupon(codigo) {
    return apiClient.post("pedidos/validar_cupon/", { codigo });
  },

  getMisPedidos() {
    return apiClient.get("pedidos/mis_pedidos/");
  },

  getCocinaTablero() {
    return apiClient.get("pedidos/cocina_tablero/");
  },

  marcarPedidoListo(pedidoId) {
    return apiClient.post(`pedidos/${pedidoId}/marcar_listo/`);
  },

  getCajaTablero(search = "") {
    const query = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiClient.get(`pedidos/caja_tablero/${query}`);
  },

  confirmarPagoEfectivo(pedidoId) {
    return apiClient.post(`pedidos/${pedidoId}/confirmar_pago/`);
  },

  ejecutarCierreJornada(force = false) {
    return apiClient.post("pedidos/cierre_jornada/", { force });
  },
};
