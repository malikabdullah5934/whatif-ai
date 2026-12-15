import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Database,
  FileSpreadsheet,
  RefreshCw,
  Trash2,
} from "lucide-react";
import GlassCard from "../components/ui/GlassCard";
import StatusBadge from "../components/ui/StatusBadge";
import UploadDropzone from "../components/data/UploadDropzone";
import QualityReportPanel from "../components/data/QualityReportPanel";
import MissingValuesChart from "../components/data/MissingValuesChart";
import ColumnsTable from "../components/data/ColumnsTable";
import DatasetPreviewTable from "../components/data/DatasetPreviewTable";
import {
  deleteDataset,
  getDatasetPreview,
  getDatasetProfile,
  listDatasets,
  uploadDataset,
} from "../services/datasetService";

const TABS = [
  { id: "quality", label: "Data Quality Report" },
  { id: "columns", label: "Column Diagnostics" },
  { id: "preview", label: "Raw Data Preview" },
];

export default function DataUploadPage() {
  const [datasets, setDatasets] = useState([]);
  const [listLoading, setListLoading] = useState(true);
  const [selectedId, setSelectedId] = useState(null);

  const [profile, setProfile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);

  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [activeTab, setActiveTab] = useState("quality");
  const [errorBanner, setErrorBanner] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const loadDatasetDetails = useCallback(async (datasetId, offset = 0) => {
    if (!datasetId) {
      setProfile(null);
      setPreview(null);
      return;
    }
    setDetailLoading(true);
    setErrorBanner(null);
    try {
      const [profileData, previewData] = await Promise.all([
        getDatasetProfile(datasetId),
        getDatasetPreview(datasetId, { limit: 25, offset }),
      ]);
      setProfile(profileData);
      setPreview(previewData);
    } catch (err) {
      setErrorBanner(err.message);
    } finally {
      setDetailLoading(false);
    }
  }, []);

  const loadDatasets = useCallback(
    async (preferredId = null) => {
      setListLoading(true);
      setErrorBanner(null);
      try {
        const res = await listDatasets({ limit: 50, offset: 0 });
        const items = res.items || [];
        setDatasets(items);

        const nextId =
          preferredId ||
          (items.some((d) => d.id === selectedId) ? selectedId : items[0]?.id) ||
          null;
        setSelectedId(nextId);
        if (nextId) {
          await loadDatasetDetails(nextId, 0);
        } else {
          setProfile(null);
          setPreview(null);
        }
      } catch (err) {
        setErrorBanner(err.message);
      } finally {
        setListLoading(false);
      }
    },
    [selectedId, loadDatasetDetails]
  );

  useEffect(() => {
    loadDatasets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async (file, name) => {
    setIsUploading(true);
    setUploadProgress(0);
    setErrorBanner(null);
    try {
      const result = await uploadDataset(file, name, setUploadProgress);
      const newId = result.dataset.id;
      setActiveTab("quality");
      await loadDatasets(newId);
      return true;
    } catch (err) {
      setErrorBanner(err.message);
      return false;
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
    }
  };

  const handleSelectDataset = async (datasetId) => {
    setSelectedId(datasetId);
    await loadDatasetDetails(datasetId, 0);
  };

  const handlePreviewPageChange = async (nextOffset) => {
    if (!selectedId) return;
    setPreviewLoading(true);
    try {
      const previewData = await getDatasetPreview(selectedId, {
        limit: 25,
        offset: nextOffset,
      });
      setPreview(previewData);
    } catch (err) {
      setErrorBanner(err.message);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleDelete = async (event, datasetId) => {
    event.stopPropagation();
    setDeletingId(datasetId);
    setErrorBanner(null);
    try {
      await deleteDataset(datasetId);
      const remaining = datasets.filter((d) => d.id !== datasetId);
      const nextId = remaining[0]?.id || null;
      setSelectedId(nextId);
      await loadDatasets(nextId);
    } catch (err) {
      setErrorBanner(err.message);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {errorBanner && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{errorBanner}</span>
        </div>
      )}

      {/* Upload Dropzone */}
      <UploadDropzone
        onUpload={handleUpload}
        isUploading={isUploading}
        progress={uploadProgress}
      />

      {/* Saved Datasets Selector */}
      <GlassCard className="p-5">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-brand-teal" />
            <h3 className="text-sm font-semibold text-slate-900">
              Ingested Datasets
            </h3>
            <span className="font-mono text-xs text-slate-500">
              ({datasets.length})
            </span>
          </div>

          <button
            type="button"
            onClick={() => loadDatasets(selectedId)}
            disabled={listLoading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:border-brand-teal hover:bg-slate-50 hover:text-slate-900 disabled:opacity-50"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 text-brand-teal ${
                listLoading ? "animate-spin" : ""
              }`}
            />
            Refresh
          </button>
        </div>

        {listLoading && datasets.length === 0 ? (
          <p className="mt-4 text-xs text-slate-500">Loading datasets...</p>
        ) : datasets.length === 0 ? (
          <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-6 text-center text-xs text-slate-500">
            No datasets uploaded yet. Upload a CSV, XLSX, or XLS sales file above
            to generate your first Data Intelligence report.
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {datasets.map((ds) => {
              const isSelected = ds.id === selectedId;
              return (
                <div
                  key={ds.id}
                  onClick={() => handleSelectDataset(ds.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      handleSelectDataset(ds.id);
                    }
                  }}
                  className={`cursor-pointer rounded-xl border p-4 transition-colors ${
                    isSelected
                      ? "border-emerald-300 bg-brand-mint/70 ring-1 ring-emerald-500/20"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="flex items-center gap-1.5 truncate text-sm font-semibold text-slate-900">
                        <FileSpreadsheet className="h-4 w-4 shrink-0 text-brand-teal" />
                        <span className="truncate">{ds.name}</span>
                      </p>
                      <p className="mt-0.5 truncate font-mono text-[11px] text-slate-500">
                        {ds.original_filename} · {ds.file_format.toUpperCase()}
                      </p>
                    </div>

                    <button
                      type="button"
                      onClick={(e) => handleDelete(e, ds.id)}
                      disabled={deletingId === ds.id}
                      className="rounded-md p-1.5 text-slate-400 transition-colors hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
                      title="Delete dataset"
                      aria-label={`Delete ${ds.name}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div className="mt-3 flex items-center justify-between text-xs">
                    <span className="font-mono text-slate-600">
                      {ds.row_count.toLocaleString()} rows × {ds.column_count} cols
                    </span>
                    <StatusBadge
                      variant={ds.status === "ready" ? "online" : "pending"}
                      label={
                        ds.quality_score !== null && ds.quality_score !== undefined
                          ? `Score ${ds.quality_score.toFixed(0)}`
                          : ds.status
                      }
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </GlassCard>

      {/* Active Dataset Intelligence Tabs */}
      {selectedId && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-3">
            {TABS.map((tab) => {
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`rounded-lg border px-4 py-2 text-xs font-medium transition-colors ${
                    active
                      ? "border-emerald-200 bg-brand-mint text-brand-teal"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          {detailLoading ? (
            <GlassCard className="p-8 text-center text-xs text-slate-500">
              Loading data intelligence report...
            </GlassCard>
          ) : (
            <>
              {activeTab === "quality" && profile && (
                <div className="space-y-6">
                  <QualityReportPanel profile={profile} />
                  <MissingValuesChart columns={profile.columns} />
                </div>
              )}

              {activeTab === "columns" && profile && (
                <ColumnsTable columns={profile.columns} />
              )}

              {activeTab === "preview" && (
                <DatasetPreviewTable
                  preview={preview}
                  loading={previewLoading}
                  onPageChange={handlePreviewPageChange}
                />
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
