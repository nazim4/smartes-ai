"use client";

import { useEffect, useState } from "react";

type Alert = {
  id: string;
  behaviour: string;
  severity: string;
  cameraId: string;
  detectedAt: string;
  description: string | null;
  personCategory: string | null;
  snapshots: string[];
  clip: string | null;
  status: string;
};

export default function Home() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchAlerts = async () => {
    try {
      const res = await fetch("http://localhost:4000/api/ai/alerts");
      const data = await res.json();
      setAlerts(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
    const interval = setInterval(fetchAlerts, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleStatusUpdate = async (id: string, status: string) => {
    try {
      await fetch(`http://localhost:4000/api/ai/alerts/${id}/status`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      // Refresh the list immediately
      fetchAlerts();
    } catch (err) {
      console.error("Failed to update alert", err);
    }
  };

  return (
    <main className="min-h-screen bg-gray-950 text-white p-8">
      <div className="max-w-4xl mx-auto">
        <header className="mb-8 border-b border-gray-800 pb-4 flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-red-500">Security Dashboard</h1>
            <p className="text-gray-400">Smartes AI Live Feed</p>
          </div>
          <div className="bg-gray-800 px-4 py-2 rounded-full text-sm">
            {alerts.length} Total Alerts
          </div>
        </header>
        {/* Live Camera Feed Section */}
        <div className="mb-8 bg-gray-900 border border-gray-800 rounded-xl overflow-hidden shadow-lg">
          <div className="p-4 border-b border-gray-800 bg-gray-950 flex justify-between items-center">
            <h2 className="text-xl font-bold text-gray-200 flex items-center gap-3">
              <span className="w-3 h-3 rounded-full bg-red-500 animate-pulse"></span>
              LIVE: cam_demo
            </h2>
            <a 
              href="http://localhost:8000/cameras/cam_demo/live" 
              target="_blank" 
              rel="noreferrer"
              className="text-sm text-blue-400 hover:text-blue-300 underline"
            >
              Open full stream
            </a>
          </div>
          <div className="w-full bg-black flex justify-center min-h-[300px] max-h-[600px] overflow-hidden">
            <img 
              src="http://localhost:8000/cameras/cam_demo/live" 
              alt="Live Camera Feed" 
              className="w-full object-contain"
            />
          </div>
        </div>

        {loading ? (
          <div className="text-center py-20 text-gray-400 animate-pulse text-xl">
            Loading alerts...
          </div>
        ) : alerts.length === 0 ? (
          <div className="text-center py-20 text-gray-500 text-xl border border-gray-800 rounded-xl bg-gray-900">
            No alerts yet. Waiting for the AI service to trigger one.
          </div>
        ) : (
          <div className="space-y-6">
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className={`bg-gray-900 border rounded-xl overflow-hidden shadow-lg flex flex-col md:flex-row ${
                  alert.status === "PENDING" ? "border-red-900" : "border-gray-800 opacity-60"
                }`}
              >
                {/* Left Side: Snapshots */}
                <div className="md:w-1/3 bg-black flex flex-col">
                  {alert.snapshots && alert.snapshots.length > 0 ? (
                    <img
                      src={alert.snapshots[0]}
                      alt="Snapshot"
                      className="w-full h-full object-cover opacity-90 hover:opacity-100 transition-opacity"
                    />
                  ) : (
                    <div className="w-full h-48 flex items-center justify-center text-gray-600">
                      No Snapshot
                    </div>
                  )}
                </div>

                {/* Right Side: Alert Details */}
                <div className="p-6 md:w-2/3 flex flex-col justify-between">
                  <div>
                    <div className="flex justify-between items-start mb-2">
                      <h2 className="text-2xl font-bold flex items-center gap-3">
                        <span className="bg-red-500 text-white text-xs px-2 py-1 rounded uppercase tracking-wider">
                          {alert.severity}
                        </span>
                        {alert.behaviour.replace(/_/g, " ")}
                      </h2>
                      <span className="text-sm text-gray-400">
                        {new Date(alert.detectedAt).toLocaleString()}
                      </span>
                    </div>

                    <p className="text-gray-300 text-lg mb-4">
                      "{alert.description || "No description generated."}"
                    </p>

                    <div className="flex gap-4 text-sm text-gray-400 mb-6">
                      <p>Camera: <span className="text-white">{alert.cameraId}</span></p>
                      <p>Person: <span className="text-white">{alert.personCategory || "UNKNOWN"}</span></p>
                      <p>Status: <span className="text-white font-bold">{alert.status}</span></p>
                    </div>
                  </div>

                  {/* Actions */}
                  {alert.status === "PENDING" && (
                    <div className="flex gap-3 border-t border-gray-800 pt-4">
                      {alert.clip && (
                        <a
                          href={alert.clip}
                          target="_blank"
                          rel="noreferrer"
                          className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                        >
                          ▶ Watch Clip
                        </a>
                      )}
                      <button 
                        onClick={() => handleStatusUpdate(alert.id, "ACKNOWLEDGED")}
                        className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                      >
                        Acknowledge
                      </button>
                      <button 
                        onClick={() => handleStatusUpdate(alert.id, "FALSE_ALARM")}
                        className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors ml-auto"
                      >
                        False Alarm
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}