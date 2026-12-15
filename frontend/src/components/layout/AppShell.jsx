import { useCallback, useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";
import { fetchBackendHealth } from "../../services/healthService";

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [healthState, setHealthState] = useState({
    status: "checking",
    loading: true,
    data: null,
    error: null,
    checkedAt: null,
  });

  const checkHealth = useCallback(async () => {
    setHealthState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const data = await fetchBackendHealth();
      setHealthState({
        status: data?.status === "ok" ? "online" : "offline",
        loading: false,
        data,
        error: null,
        checkedAt: new Date().toLocaleTimeString(),
      });
    } catch (err) {
      setHealthState({
        status: "offline",
        loading: false,
        data: null,
        error: err.message,
        checkedAt: new Date().toLocaleTimeString(),
      });
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return (
    <div className="flex min-h-screen bg-canvas text-slate-900">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          onMenuClick={() => setSidebarOpen(true)}
          healthState={healthState}
          onRefreshHealth={checkHealth}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet context={{ healthState, onRefreshHealth: checkHealth }} />
        </main>
      </div>
    </div>
  );
}
