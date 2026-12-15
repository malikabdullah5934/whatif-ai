import apiClient from "./apiClient";

export async function runSimulation(payload) {
  const { data } = await apiClient.post("/simulations/run", payload, {
    timeout: 60000,
  });
  return data;
}

export async function listSimulations({
  datasetId = null,
  modelRunId = null,
  limit = 20,
  offset = 0,
} = {}) {
  const params = { limit, offset };
  if (datasetId) params.dataset_id = datasetId;
  if (modelRunId) params.model_run_id = modelRunId;
  const { data } = await apiClient.get("/simulations", { params });
  return data;
}

export async function getSimulation(simulationId) {
  const { data } = await apiClient.get(`/simulations/${simulationId}`);
  return data;
}

export async function deleteSimulation(simulationId) {
  const { data } = await apiClient.delete(`/simulations/${simulationId}`);
  return data;
}
