import { createStore } from "vuex";
import state from "./state";
import mutations from "./mutations";
import actions from "./actions";

const store = createStore({
  state,
  mutations,
  actions,
  getters: {
    isAuthenticated: (state) => state.isAuthenticated,
    isLoading: (state) => state.isLoading,
    currentUser: (state) => state.user,
    hasError: (state) => state.error !== null,
  },
});

export default store;
