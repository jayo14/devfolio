import { useEffect, useRef, useState } from "react";
import { AlertCircle, ArrowLeft, Check, Loader2, RefreshCw } from "lucide-react";
import { useAdminStore } from "../lib/adminStore.js";

/** Re-captures cover images of saved projects, one at a time (each needs a browser). */
export default function MagicImageRefresh({ onBack }) {
  const projects = useAdminStore((s) => s.projects);
  const refreshProjectImages = useAdminStore((s) => s.refreshProjectImages);
  const eligible = projects.filter((p) => p.liveUrl?.trim());

  const [skipped, setSkipped] = useState(() => new Set());
  const [results, setResults] = useState({});
  const [running, setRunning] = useState(false);
  const stopRef = useRef(false);

  // Closing the wizard stops the queue after the project in flight.
  useEffect(() => {
    stopRef.current = false;
    return () => {
      stopRef.current = true;
    };
  }, []);

  const selected = eligible.filter((p) => !skipped.has(p.id));

  const toggle = (id) => {
    const next = new Set(skipped);
    if (!next.delete(id)) next.add(id);
    setSkipped(next);
  };

  const setResult = (id, result) => setResults((all) => ({ ...all, [id]: result }));

  const run = async () => {
    stopRef.current = false;
    setRunning(true);
    setResults({});
    for (const project of selected) {
      if (stopRef.current) break;
      setResult(project.id, { status: "processing" });
      try {
        await refreshProjectImages(project.id);
        setResult(project.id, { status: "completed", message: "Images updated" });
      } catch (err) {
        setResult(project.id, { status: "failed", message: err.message });
      }
    }
    setRunning(false);
  };

  return (
    <div className="magic-phase-pipeline">
      <div className="magic-pipeline-header">
        <h3>Refresh project images</h3>
        <p>
          Screenshots each live site and replaces its cover and slider images. Untick any project
          whose current image you want to keep. A failed capture leaves the project unchanged.
        </p>
      </div>

      <div className="magic-step-list">
        {eligible.map((project) => {
          const result = results[project.id];
          return (
            <label key={project.id} className={`magic-step-row is-${result?.status || "pending"}`}>
              <div className="magic-step-icon">
                {result?.status === "processing" && <Loader2 size={16} className="animate-spin text-accent" />}
                {result?.status === "completed" && <Check size={16} className="text-green-400" />}
                {result?.status === "failed" && <AlertCircle size={16} className="text-red-400" />}
                {!result && (
                  <input
                    type="checkbox"
                    checked={!skipped.has(project.id)}
                    disabled={running}
                    onChange={() => toggle(project.id)}
                  />
                )}
              </div>
              <div className="magic-step-details">
                <strong className="magic-step-label">{project.title}</strong>
                <p className="magic-step-msg">{result?.message || project.liveUrl}</p>
              </div>
            </label>
          );
        })}
        {eligible.length === 0 && <p className="magic-step-msg">No project has a live URL.</p>}
      </div>

      <div className="admin-modal-actions pt-4">
        {running ? (
          <button type="button" onClick={() => (stopRef.current = true)} className="outline-button">
            Stop after current
          </button>
        ) : (
          <button type="button" onClick={onBack} className="outline-button">
            <ArrowLeft size={16} /> Back
          </button>
        )}
        <button type="button" onClick={run} disabled={running || !selected.length} className="admin-primary-btn">
          <RefreshCw size={16} /> {running ? "Refreshing…" : `Refresh ${selected.length} projects`}
        </button>
      </div>
    </div>
  );
}
