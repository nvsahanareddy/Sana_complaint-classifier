"use strict";
// Registered users page. Shared helpers are in admin-common.js.
let users = [];

function render() {
  const q = $("search").value.toLowerCase().trim();
  const role = $("role").value;
  const rows = users.filter((u) => (!role || u.role === role) && matches([u.name, u.email], q));
  const box = $("rows");
  box.replaceChildren();
  $("count").textContent = rows.length;
  if (!rows.length) return emptyRow(box, 5, "No users found.");
  rows.forEach((u) => {
    const row = document.createElement("tr");
    addCell(row, u.id); addCell(row, u.name); addCell(row, u.email); addCell(row, u.role); addCell(row, fmtDate(u.created_at));
    box.appendChild(row);
  });
}

async function load() {
  setStatus("Loading...");
  try {
    users = (await api("/api/admin/users")).users;
    render();
    setStatus("");
  } catch (err) {
    setStatus(err.message, true);
  }
}

$("search").addEventListener("input", render);
$("role").addEventListener("change", render);

$("refreshBtn").addEventListener("click", load);
(async function start() {
  if (await checkAdmin()) await load();
})();