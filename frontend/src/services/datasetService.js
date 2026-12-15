import apiClient from "./apiClient";

export async function uploadDataset(file, name, onUploadProgress) {
  const formData = new FormData();
  formData.append("file", file);
  if (name && name.trim()) {
    formData.append("name", name.trim());
  }

  const { data } = await apiClient.post("/datasets/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 120000,
    onUploadProgress: (progressEvent) => {
      if (!onUploadProgress || !progressEvent.total) return;
      const pct = Math.min(
        100,
        Math.round((progressEvent.loaded * 100) / progressEvent.total)
      );
      onUploadProgress(pct);
    },
  });
  return data;
}

export async function listDatasets({ limit = 20, offset = 0 } = {}) {
  const { data } = await apiClient.get("/datasets", {
    params: { limit, offset },
  });
  return data;
}

export async function getDataset(datasetId) {
  const { data } = await apiClient.get(`/datasets/${datasetId}`);
  return data;
}

export async function getDatasetProfile(datasetId) {
  const { data } = await apiClient.get(`/datasets/${datasetId}/profile`);
  return data;
}

export async function getDatasetPreview(
  datasetId,
  { limit = 25, offset = 0 } = {}
) {
  const { data } = await apiClient.get(`/datasets/${datasetId}/preview`, {
    params: { limit, offset },
  });
  return data;
}

export async function deleteDataset(datasetId) {
  const { data } = await apiClient.delete(`/datasets/${datasetId}`);
  return data;
}
