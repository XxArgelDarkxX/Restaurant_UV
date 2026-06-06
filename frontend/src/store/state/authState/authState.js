const authState = {
  authToken: localStorage.getItem("auth_token") || null,
  user: null,
  isAuthenticated: !!localStorage.getItem("auth_token"),
};

export default authState;
