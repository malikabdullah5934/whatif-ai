import apiClient from "./apiClient";

export async function trainForecast({ datasetId, horizonDays = 14, productId = null }) {
  const payload = {
    dataset_id: datasetId,
    horizon_days: Number(horizonDays),
    product_id: productId || null,
  };
  const { data } = await apiClient.post("/forecast/train", payload, {
    timeout: 120000,
  });
  return data;
}

export async function listForecastRuns({ datasetId = null, limit = 20, offset = 0 } = {}) {
  const params = { limit, offset };
  if (datasetId) {
    params.dataset_id = datasetId;
  }
  const { data } = await apiClient.get("/forecast/runs", { params });
  return data;
}

export async function getForecastRun(runId) {
  const { data } = await apiClient.get(`/forecast/runs/${runId}`);
  return data;
}

export async function deleteForecastRun(runId) {
  const { data } = await apiClient.delete(`/forecast/runs/${runId}`);
  return data;
}

export async function listDatasetProducts(datasetId) {
  const { data } = await apiClient.get(`/forecast/datasets/${datasetId}/products`);
  return data;
}
