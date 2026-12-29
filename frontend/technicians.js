"use strict";
// Technicians page. Shared helpers are in admin-common.js.
let workers = [];

function render() {
  const q = $("search").value.toLowerCase().trim();
  const rows = workers.filter((w) => matches([w.name, w.category], q));
  const box = $("rows");
  box.replaceChildren();
  $("count").textContent = rows.length;
  if (!rows.length) return emptyRow(box, 5, "No technicians found.");
  rows.forEach((w) => {
    const row = document.createElement("tr");
    const nameCell = document.createElement("td");
    const a = document.createElement("a");
    a.href = "technician.html?id=" + w.id; a.textContent = w.name;
    nameCell.appendChild(a); row.appendChild(nameCell);
    addCell(row, w.category);
    addCell(row, `${w.load} / ${w.capacity}`);
    addCell(row, w.done);
    const st = addCell(row, w.load >= w.capacity ? "Full" : "Available");
    st.style.color = w.load >= w.capacity ? "#bd3030" : "#1f7a45";
    box.appendChild(row);
  });
}

async function load() {
  setStatus("Loading...");
  try {
    workers = (await api("/api/admin/workers")).workers;
    render();
    setStatus("");
  } catch (err) {
    setStatus(err.message, true);
  }
}

$("search").addEventListener("input", render);

$("refreshBtn").addEventListener("click", load);
(async function start() {
  if (await checkAdmin()) await load();
})();