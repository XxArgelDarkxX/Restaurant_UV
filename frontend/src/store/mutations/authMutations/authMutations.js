const authMutations = {
  setAuthToken(state, token) {
    state.authToken = token;
    localStorage.setItem("auth_token", token);
  },

  setUser(state, user) {
    state.user = user;
  },

  setIsAuthenticated(state, value) {
    state.isAuthenticated = value;
  },

  logout(state) {
    state.authToken = null;
    state.user = null;
    state.isAuthenticated = false;
    localStorage.removeItem("auth_token");
  },
};

export default authMutations;
