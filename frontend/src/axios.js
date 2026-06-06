// src/axios.js
import axios from "axios";
import store from "./store";

const apiClient = axios.create({
  baseURL: process.env.VUE_APP_PUBLIC_URL,
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(
  (config) => {
    const token = store.state.authToken;
    if (token) {
      config.headers.Authorization = `Token ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response && [401, 403].includes(error.response.status)) {
      store.commit("logout");
    }
    return Promise.reject(error);
  }
);

export default apiClient;
