import { useEffect, useRef, useState } from "react";
import { AlertCircle, ArrowLeft, Check, Loader2, RefreshCw } from "lucide-react";
import { useAdminStore } from "../lib/adminStore.js";

/** Refreshes images and/or technologies of saved projects, one at a time. */
export default function MagicImageRefresh({ onBack }) {
  const projects = useAdminStore((s) => s.projects);
  const refreshProjectImages = useAdminStore((s) => s.refreshProjectImages);
  const refreshProjectTechnologies = useAdminStore((s) => s.refreshProjectTechnologies);
  const [doImages, setDoImages] = useState(true);
  const [doTech, setDoTech] = useState(true);
  const [repoUrls, setRepoUrls] = useState({});
  // Images need a live site; technologies only need a repository.
  const eligible = doTech ? projects : projects.filter((p) => p.liveUrl?.trim());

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
      const done = [];
      const errors = [];
      if (doTech) {
        try {
          const updated = await refreshProjectTechnologies(project.id, repoUrls[project.id]);
          done.push(`${updated.technologies.length} technologies`);
        } catch (err) {
          errors.push(`Technologies: ${err.message}`);
        }
      }
      if (doImages && project.liveUrl?.trim()) {
        try {
          await refreshProjectImages(project.id);
          done.push("images updated");
        } catch (err) {
          errors.push(`Images: ${err.message}`);
        }
      }
      setResult(project.id, {
        status: errors.length ? "failed" : "completed",
        message: [...done, ...errors].join(" · "),
      });
    }
    setRunning(false);
  };

  return (
    <div className="magic-phase-pipeline">
      <div className="magic-pipeline-header">
        <h3>Refresh existing projects</h3>
        <p>
          Images are replaced with fresh screenshots of the live site. Technologies found in the
          GitHub repository are added to the existing list. A failed step leaves that data unchanged.
        </p>
        <div className="mt-3 flex justify-center gap-6 text-sm">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={doImages} disabled={running} onChange={(e) => setDoImages(e.target.checked)} />
            Images
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={doTech} disabled={running} onChange={(e) => setDoTech(e.target.checked)} />
            Technologies
          </label>
        </div>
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
                {result?.message?.includes("Technologies:") && (
                  <input
                    type="text"
                    value={repoUrls[project.id] || ""}
                    onChange={(e) => setRepoUrls({ ...repoUrls, [project.id]: e.target.value })}
                    placeholder="https://github.com/owner/repo (several: separate with commas)"
                    className="admin-input mt-2"
                  />
                )}
              </div>
            </label>
          );
        })}
        {eligible.length === 0 && <p className="magic-step-msg">No projects to refresh.</p>}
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
        <button type="button" onClick={run} disabled={running || !selected.length || !(doImages || doTech)} className="admin-primary-btn">
          <RefreshCw size={16} /> {running ? "Refreshing…" : `Refresh ${selected.length} projects`}
        </button>
      </div>
    </div>
  );
}
