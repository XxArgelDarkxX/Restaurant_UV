// src/services/AuthService.js
import apiClient from "../axios";

export default {
  login(payload) {
    return apiClient.post("/auth/login/", payload);
  },
  register(payload) {
    return apiClient.post("/auth/register/", payload);
  },
  getUser() {
    return apiClient.get("/auth/me/");
  },
};
