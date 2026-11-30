export function createIssueReporter({ getContext }) {
  const dialog = document.querySelector("#issueReportDialog");
  const form = document.querySelector("#issueReportForm");
  const openButton = document.querySelector("#issueReportToggle");
  const closeButton = document.querySelector("#issueReportClose");
  const cancelButton = document.querySelector("#issueReportCancel");
  const sendButton = document.querySelector("#issueReportSend");
  const fallbackLink = document.querySelector("#issueReportFallback");
  const status = document.querySelector("#issueReportStatus");
  const contextView = document.querySelector("#issueReportContext");
  const summaryInput = document.querySelector("#issueSummary");
  const stepsInput = document.querySelector("#issueSteps");
  const categorySelect = document.querySelector("#issueCategory");
  let createdAt = "";
  let renderedContext = "";

  function renderContext() {
    const context = getContext();
    const lines = [
      `App version: ${context.version || "unknown"}`,
      `Computer: ${context.machineName || "unknown"} (${context.machineId || "unknown"})`,
      `Output format: ${context.formatName || "unknown"} (${context.formatId || "unknown"})`,
      `Run available: ${context.runAvailable ? "yes" : "no"}`
    ];
    if (context.firmwareRoles?.length) {
      lines.push("Firmware roles:");
      for (const role of context.firmwareRoles) {
        lines.push(`- ${role.title}: ${role.selected ? "selected" : "not selected"}`);
      }
    }
    renderedContext = lines.join("\n");
  }

  function buildReport() {
    const summary = summaryInput.value.trim();
    const steps = stepsInput.value.trim();
    const category = categorySelect.selectedOptions[0]?.textContent || "Other";
    return [
      "BATOCO Editor issue report",
      `Created (UTC): ${createdAt || new Date().toISOString()}`,
      "",
      renderedContext,
      "",
      `Issue type: ${category}`,
      `Summary: ${summary}`,
      "Steps to reproduce:",
      steps || "(not provided)",
      "",
      "Privacy: The editor does not add BASIC source, ROM filenames or ROM bytes to this report.",
      "Delivery: This report is only sent if you submit the issue on GitHub."
    ].join("\n");
  }

  function githubIssueUrl(report) {
    try {
      const url = new URL(dialog.dataset.issuesUrl);
      if (url.origin !== "https://github.com"
          || !/^\/[^/]+\/[^/]+\/issues\/new\/?$/.test(url.pathname)
          || url.search || url.hash) return null;
      const title = `BATOCO Editor: ${summaryInput.value.trim().replace(/\s+/g, " ").slice(0, 120)}`;
      url.searchParams.set("title", title);
      url.searchParams.set("body", report);
      return url.href;
    } catch {
      return null;
    }
  }

  function updatePreview() {
    const report = buildReport();
    contextView.textContent = report;
    const issueUrl = githubIssueUrl(report);
    fallbackLink.href = issueUrl || "#";
    fallbackLink.hidden = true;
  }

  function setStatus(message, state = "") {
    status.textContent = message;
    status.dataset.state = state;
  }

  openButton.addEventListener("click", () => {
    renderContext();
    createdAt = new Date().toISOString();
    setStatus("");
    fallbackLink.hidden = true;
    updatePreview();
    dialog.showModal();
    summaryInput.focus();
  });
  closeButton.addEventListener("click", () => dialog.close());
  cancelButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => openButton.focus());

  form.addEventListener("input", updatePreview);
  form.addEventListener("change", updatePreview);

  sendButton.addEventListener("click", () => {
    if (!form.reportValidity()) return;
    updatePreview();
    const issueUrl = githubIssueUrl(buildReport());
    if (!issueUrl) {
      setStatus("The GitHub issue destination is not configured correctly. Your report is still available below and can be downloaded.", "error");
      return;
    }

    try {
      const issueWindow = window.open(issueUrl, "_blank");
      if (!issueWindow) {
        fallbackLink.hidden = false;
        setStatus("GitHub could not be opened in a new tab. Your report is still here; use the link below or download it.", "error");
        return;
      }
      issueWindow.opener = null;
      setStatus("GitHub's issue form opened with this report. Review it there and select “Submit new issue” to send it. Your report remains here.", "success");
    } catch {
      fallbackLink.hidden = false;
      setStatus("GitHub could not be opened. Your report is still here; use the link below or download it.", "error");
    }
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!form.reportValidity()) return;

    const report = buildReport();
    updatePreview();
    const context = getContext();
    const slug = (context.machineId || "editor").toLowerCase().replace(/[^a-z0-9]+/g, "-");
    const stamp = new Date().toISOString().replace(/[:.]/g, "-");
    const url = URL.createObjectURL(new Blob([report], { type: "text/plain;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `batoco-issue-${slug}-${stamp}.txt`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    status.textContent = "Issue report downloaded. It was not sent automatically.";
  });
}
