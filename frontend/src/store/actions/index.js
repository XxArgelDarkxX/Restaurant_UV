import authActions from "./authAction/authActions";
import uiActions from "./uiAction/uiActions";

const actions = {
  ...authActions,
  ...uiActions,
};

export default actions;
