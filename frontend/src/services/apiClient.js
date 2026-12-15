import axios from "axios";

const rawUrl = (import.meta.env.VITE_API_BASE_URL || "").trim();
const API_BASE_URL =
  rawUrl.startsWith("http")
    ? rawUrl.replace(/\/+$/, "")
    : import.meta.env.PROD
    ? "https://whatif-ai-api-production.up.railway.app/api/v1"
    : "http://127.0.0.1:8000/api/v1";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.message ||
      "Unable to reach the WhatIf AI backend service.";
    return Promise.reject(new Error(message));
  }
);

export { API_BASE_URL };
export default apiClient;
