import apiClient from "./apiClient";

export async function fetchBackendHealth() {
  const { data } = await apiClient.get("/health");
  return data;
}
