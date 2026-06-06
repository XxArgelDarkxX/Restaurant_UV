import authMutations from "./authMutations/authMutations";
import uiMutations from "./uiMutations/uiMutations";

const mutations = {
  ...authMutations,
  ...uiMutations,
};

export default mutations;
