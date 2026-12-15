import { useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileSpreadsheet, UploadCloud } from "lucide-react";
import GlassCard from "../ui/GlassCard";

const ALLOWED_EXTENSIONS = [".csv", ".xlsx", ".xls"];
const MAX_SIZE_BYTES = 25 * 1024 * 1024;

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function UploadDropzone({ onUpload, isUploading, progress }) {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [datasetName, setDatasetName] = useState("");
  const [localError, setLocalError] = useState(null);

  const validateAndSelect = (file) => {
    setLocalError(null);
    if (!file) return;

    const lower = file.name.toLowerCase();
    const validExt = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
    if (!validExt) {
      setLocalError("Unsupported file type. Please select a .csv, .xlsx, or .xls file.");
      return;
    }
    if (file.size === 0) {
      setLocalError("Selected file is empty.");
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setLocalError("File exceeds the 25 MB upload limit.");
      return;
    }

    setSelectedFile(file);
    if (!datasetName.trim()) {
      const stem = file.name.replace(/\.[^/.]+$/, "");
      setDatasetName(stem);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    const dropped = event.dataTransfer.files?.[0];
    validateAndSelect(dropped);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!selectedFile || isUploading) return;
    setLocalError(null);
    const ok = await onUpload(selectedFile, datasetName);
    if (ok) {
      setSelectedFile(null);
      setDatasetName("");
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  return (
    <GlassCard accent="teal" className="p-6">
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Upload Historical Sales Dataset
          </h2>
          <p className="text-xs text-slate-500">
            Supports CSV, XLSX, and XLS files up to 25 MB. Original rows are
            preserved without auto-deletion or synthetic imputation.
          </p>
        </div>
        <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-brand-teal">
          .CSV · .XLSX · .XLS
        </span>
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => !isUploading && fileInputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => {
            if ((e.key === "Enter" || e.key === " ") && !isUploading) {
              fileInputRef.current?.click();
            }
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-6 py-8 text-center transition-colors ${
            isDragging
              ? "border-brand-teal bg-brand-mint"
              : "border-slate-300 bg-slate-50/80 hover:border-brand-teal hover:bg-brand-mint/40"
          } ${isUploading ? "pointer-events-none opacity-60" : ""}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={(e) => validateAndSelect(e.target.files?.[0])}
          />

          <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-emerald-200 bg-brand-mint text-brand-teal">
            {selectedFile ? (
              <FileSpreadsheet className="h-6 w-6" />
            ) : (
              <UploadCloud className="h-6 w-6" />
            )}
          </div>

          {selectedFile ? (
            <div className="mt-3 space-y-1">
              <p className="flex items-center justify-center gap-1.5 text-sm font-medium text-slate-900">
                <CheckCircle2 className="h-4 w-4 text-brand-teal" />
                {selectedFile.name}
              </p>
              <p className="font-mono text-xs text-slate-500">
                {formatFileSize(selectedFile.size)} — click or drop to replace
              </p>
            </div>
          ) : (
            <div className="mt-3 space-y-1">
              <p className="text-sm font-medium text-slate-700">
                Drag and drop your sales file here, or{" "}
                <span className="font-semibold text-brand-teal">browse files</span>
              </p>
              <p className="text-xs text-slate-500">
                Recommended columns: date, product_id/sku, store_id, units_sold,
                unit_price, discount
              </p>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label
              htmlFor="dataset-name-input"
              className="mb-1.5 block text-xs font-medium text-slate-700"
            >
              Dataset Name (optional)
            </label>
            <input
              id="dataset-name-input"
              type="text"
              value={datasetName}
              onChange={(e) => setDatasetName(e.target.value)}
              disabled={isUploading}
              placeholder="e.g., Q4 2026 Retail Transactions"
              className="w-full rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors focus:border-brand-teal focus:ring-2 focus:ring-brand-teal/15"
            />
          </div>

          <button
            type="submit"
            disabled={!selectedFile || isUploading}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-brand-teal px-5 text-sm font-medium text-white shadow-sm transition-colors hover:bg-brand-teal-hover disabled:cursor-not-allowed disabled:opacity-40"
          >
            <UploadCloud className="h-4 w-4" />
            <span>{isUploading ? "Analyzing..." : "Upload & Profile"}</span>
          </button>
        </div>

        {isUploading && (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-600">
                {progress < 100
                  ? "Uploading file to API..."
                  : "Profiling schema & saving records to Neon PostgreSQL..."}
              </span>
              <span className="font-mono font-semibold text-brand-teal">{progress}%</span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-brand-teal transition-all duration-200"
                style={{ width: `${Math.max(progress, 8)}%` }}
              />
            </div>
          </div>
        )}

        {localError && (
          <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{localError}</span>
          </div>
        )}
      </form>
    </GlassCard>
  );
}
