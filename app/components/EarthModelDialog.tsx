"use client";

import { FormEvent, useState } from "react";
import { X } from "lucide-react";

type Props = {
  taskId: string;
  onClose: () => void;
  onSubmit: (taskId: string, inputs: Record<string, number>) => Promise<void>;
  busy: boolean;
};

export function EarthModelDialog({ taskId, onClose, onSubmit, busy }: Props) {
  const [scenarioError, setScenarioError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const inputs: Record<string, number> = {};
    for (const [key, value] of form.entries()) {
      if (String(value).trim() !== "") inputs[key] = Number(value);
    }
    const hasPessimistic = inputs.pessimistic_learners !== undefined;
    const hasOptimistic = inputs.optimistic_learners !== undefined;
    if (hasPessimistic !== hasOptimistic) {
      setScenarioError("Enter both pessimistic and optimistic learner counts, or leave both blank.");
      return;
    }
    setScenarioError("");
    await onSubmit(taskId, inputs);
  }

  return <div className="modal-backdrop" onMouseDown={event => event.target === event.currentTarget && onClose()}>
    <form className="modal earth-model-modal" onSubmit={submit}>
      <button type="button" className="modal-x" onClick={onClose} aria-label="Close"><X size={18}/></button>
      <div className="eyebrow">EARTH · FINANCIAL MODEL · {taskId}</div>
      <h2>Model course feasibility</h2>
      <p>Calculations use only the values entered here. No demand or cost assumptions are added.</p>
      <div className="earth-model-fields">
        <label>Course price (₹)<input name="course_price_inr" type="number" min="0" step="0.01" required/></label>
        <label>Base learners<input name="learners" type="number" min="0" step="1" required/></label>
        <label>Marketing spend (₹)<input name="marketing_spend_inr" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Instructor hours<input name="instructor_hours" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Instructor rate/hour (₹)<input name="instructor_hourly_rate_inr" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Platform costs (₹)<input name="platform_costs_inr" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Other fixed costs (₹)<input name="other_fixed_costs_inr" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Variable cost/learner (₹)<input name="variable_cost_per_learner_inr" type="number" min="0" step="0.01" defaultValue="0"/></label>
        <label>Qualified leads (optional)<input name="qualified_leads" type="number" min="0" step="1"/></label>
        <label>Pessimistic learners (optional)<input name="pessimistic_learners" type="number" min="0" step="1"/></label>
        <label>Optimistic learners (optional)<input name="optimistic_learners" type="number" min="0" step="1"/></label>
      </div>
      {scenarioError && <div className="notice error">{scenarioError}</div>}
      <div className="modal-actions">
        <button type="button" className="secondary" onClick={onClose}>Cancel</button>
        <button className="primary" disabled={busy}>{busy ? "Calculating…" : "Calculate and queue MARS review"}</button>
      </div>
    </form>
  </div>;
}
