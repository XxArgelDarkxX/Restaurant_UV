const uiActions = {
  showNotification({ commit }, notification) {
    commit("showNotification", notification);
    if (notification.autoDismiss !== false) {
      setTimeout(() => {
        commit("hideNotification");
      }, 4000);
    }
  },

  hideNotification({ commit }) {
    commit("hideNotification");
  },

  setError({ commit }, error) {
    commit("setError", error);
  },

  clearError({ commit }) {
    commit("clearError");
  },
};

export default uiActions;
