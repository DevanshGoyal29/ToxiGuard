const reportButton = document.getElementById("incident-report");
const reportOutput = document.getElementById("incident-output");
reportButton.addEventListener("click", async () => {
  reportButton.disabled = true;
  reportOutput.textContent = "Generating retrospective report...";
  try {
    const response = await fetch("/api/incident-report", {method:"POST"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Report unavailable");
    const r = data.report;
    reportOutput.textContent = [
      data.notice, "Model: " + data.model,
      "Snapshot: " + data.evidence.scenario + " at " + data.evidence.simulation_seconds + "s",
      r.summary, ...r.findings.map(f => f.observation + " [" + f.evidence_ids.join(", ") + "]"),
      "Limitations: " + r.limitations.join("; "),
      "Source evidence:", JSON.stringify(data.evidence.records, null, 2)
    ].join("\n\n");
  } catch (e) { reportOutput.textContent = e.message; }
  finally { reportButton.disabled = false; }
});
