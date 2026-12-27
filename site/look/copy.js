// A button that copies the line above it.
document.querySelectorAll("[data-copy]").forEach((b) => {
  b.onclick = async () => {
    const line = document.getElementById(b.dataset.copy);
    try { await navigator.clipboard.writeText(line.textContent); b.textContent = "Copied"; }
    catch { getSelection().selectAllChildren(line); b.textContent = "Selected"; }
    setTimeout(() => (b.textContent = "Copy"), 1800);
  };
});
