import AuthService from "../../../services/AuthService";

const authActions = {
  async login({ commit }, credentials) {
    commit("setIsLoading", true);
    try {
      const response = await AuthService.login(credentials);
      commit("setAuthToken", response.data.token);
      commit("setUser", response.data.user);
      commit("setIsAuthenticated", true);
      commit("clearError");

      return response.data;
    } catch (error) {
      commit("setError", error.response?.data?.detail || "Error en el login");
      throw error;
    } finally {
      commit("setIsLoading", false);
    }
  },

  async register({ commit }, userData) {
    commit("setIsLoading", true);
    try {
      const response = await AuthService.register(userData);
      commit("setAuthToken", response.data.token);
      commit("setUser", response.data.user);
      commit("setIsAuthenticated", true);
      commit("clearError");
      return response.data;
    } catch (error) {
      const message =
        error.response?.data?.detail ||
        error.response?.data?.non_field_errors?.[0] ||
        "Error en el registro";
      commit("setError", message);
      throw error;
    } finally {
      commit("setIsLoading", false);
    }
  },

  async fetchUser({ commit }) {
    try {
      const response = await AuthService.getUser();
      commit("setUser", response.data);
      commit("setIsAuthenticated", true);
      return response.data;
    } catch (error) {
      commit("logout");
      throw error;
    }
  },

  logout({ commit }) {
    commit("logout");
  },
};

export default authActions;
