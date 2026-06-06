import authState from "./authState/authState";
import uiState from "./uiState/uiState";

const state = {
  ...authState,
  ...uiState,
};

export default state;
