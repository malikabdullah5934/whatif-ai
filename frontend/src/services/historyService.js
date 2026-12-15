import apiClient from "./apiClient";

export async function getHistorySummary({ limitModels = 30 } = {}) {
  const { data } = await apiClient.get("/history/summary", {
    params: { limit_models: limitModels },
  });
  return data;
}

export async function downloadAuditExport({
  scope = "simulations",
  format = "csv",
  datasetId = null,
} = {}) {
  const params = { scope, format };
  if (datasetId) params.dataset_id = datasetId;

  const response = await apiClient.get("/history/export", {
    params,
    responseType: "blob",
  });

  const mime =
    format === "json" ? "application/json" : "text/csv;charset=utf-8;";
  const blob = new Blob([response.data], { type: mime });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `whatif-ai-${scope}-audit.${format}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}
