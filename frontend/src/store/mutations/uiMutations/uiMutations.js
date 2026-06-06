const uiMutations = {
  setIsLoading(state, value) {
    state.isLoading = value;
  },

  showNotification(state, { message, type = "info" }) {
    state.notification = {
      show: true,
      message,
      type,
    };
  },

  hideNotification(state) {
    state.notification.show = false;
  },

  setError(state, error) {
    state.error = error;
  },

  clearError(state) {
    state.error = null;
  },
};

export default uiMutations;
