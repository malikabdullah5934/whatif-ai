import apiClient from "./apiClient";

export async function runOptimization(payload) {
  const { data } = await apiClient.post("/optimizer/run", payload, {
    timeout: 60000,
  });
  return data;
}

export async function listOptimizations({
  datasetId = null,
  modelRunId = null,
  limit = 20,
  offset = 0,
} = {}) {
  const params = { limit, offset };
  if (datasetId) params.dataset_id = datasetId;
  if (modelRunId) params.model_run_id = modelRunId;
  const { data } = await apiClient.get("/optimizer", { params });
  return data;
}

export async function getOptimization(optimizationId) {
  const { data } = await apiClient.get(`/optimizer/${optimizationId}`);
  return data;
}

export async function deleteOptimization(optimizationId) {
  const { data } = await apiClient.delete(`/optimizer/${optimizationId}`);
  return data;
}

export async function explainModelRun(modelRunId, { horizonDays = null } = {}) {
  const params = {};
  if (horizonDays) params.horizon_days = horizonDays;
  const { data } = await apiClient.get(`/optimizer/explain/${modelRunId}`, {
    params,
  });
  return data;
}
