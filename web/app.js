"use strict";

// Les données du serveur passent par textContent. Aucun contenu utilisateur
// n'est interprété comme du HTML. Le navigateur appelle la même origine.
const $ = (id) => document.getElementById(id);
const state = {
  datasets: [], selectedId: null, ingestions: [], reportId: null,
  generation: 0, datasetRequest: 0, ingestionRequest: 0, statsRequest: 0, messageContext: null,
  pollTimer: null, pollDeadlineTimer: null, pollRound: 0, pollGeneration: 0, mutationIds: new Set(),
};
const labels = { pending: "En attente", running: "En cours", succeeded: "Terminé", failed: "Échec" };
const reasons = {
  "Dataset name already exists": "Ce nom de jeu de données existe déjà.",
  "Dataset not found": "Ce jeu de données n’existe plus. Actualisez la liste.",
  "Ingestion not found": "Ce dépôt n’existe plus. Actualisez les dépôts.",
  "Ingestion cannot be retried": "Ce dépôt ne peut pas être relancé dans son état actuel.",
  "Database unavailable": "La base de données est indisponible. Réessayez après son redémarrage.",
  "Invalid header": "En-tête CSV invalide. Vérifiez le nom et l’ordre des cinq colonnes.",
  "File is not valid UTF-8": "Le fichier doit être encodé en UTF-8.",
  "No data rows": "Le fichier ne contient aucune ligne de données.",
  "Too many rows": "Le fichier dépasse la limite de 10 000 lignes de données.",
  "File too large": "Le fichier dépasse la limite de 1 Mio.",
  "Empty file": "Le fichier est vide.",
  "Expected text/csv": "Le fichier doit être envoyé au format CSV.",
  "from must be before to": "La date de début doit précéder strictement la date de fin.",
  "Processing error": "Le traitement a échoué. Consultez les journaux du worker avant une relance.",
  "Invalid co2_ppm": "CO₂ invalide (entier entre 250 et 10 000 ppm).",
  "Invalid humidity_pct": "Humidité invalide (entre 0 et 100 %).",
  "Invalid measured_at": "Date invalide : utilisez un instant ISO 8601 avec fuseau.",
  "Invalid room": "Salle invalide (1 à 30 caractères).",
  "measured_at in the future": "La mesure est datée de plus de 5 minutes dans le futur.",
  "Invalid temperature_c": "Température invalide (entre −30 et 60 °C).",
  "Expected 5 columns": "La ligne doit contenir exactement 5 colonnes.",
  "Invalid message": "Message JSON invalide : les cinq champs de mesure sont obligatoires, sans champ supplémentaire.",
};
const number = (value, decimals = 0) => value == null ? "—" : Number(value).toLocaleString("fr-FR", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
const dateText = (value) => value ? new Date(value).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }) : "—";
const current = (id, generation) => state.selectedId === id && state.generation === generation;
const isActive = (ingestion) => ["pending", "running"].includes(ingestion.status);
const isStream = (ingestion) => ingestion.status === "succeeded" && ingestion.filename.startsWith("kafka:");

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function showMessage(message, error = false, context = null) {
  state.messageContext = error ? null : context;
  const target = $(error ? "error-message" : "message");
  target.textContent = message;
  target.hidden = !message;
  if (!error) $("error-message").hidden = true;
  else $("message").hidden = true;
}
function finishIngestionNotice() {
  const context = state.messageContext;
  if (!context || context.datasetId !== state.selectedId) return;
  const item = state.ingestions.find((entry) => entry.id === context.ingestionId);
  if (!item || isActive(item)) return;
  // Ne remplacer que notre avis de réception, jamais une erreur ou une autre action.
  showMessage(`Le traitement du dépôt « ${item.filename} » est terminé. Consultez son rapport (${labels[item.status] || item.status}).`);
}
function translate(message) { return reasons[message] || String(message); }
function detailText(detail) {
  if (typeof detail === "string") return translate(detail);
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const fields = { name: "Nom du jeu", owner: "Responsable", description: "Description", filename: "Nom du fichier" };
      const key = Array.isArray(item.loc) ? item.loc.at(-1) : "Champ";
      return `${fields[key] || key} : ${item.msg || "valeur invalide"}`;
    }).join("\n");
  }
  return "La requête n’a pas pu être traitée.";
}
async function request(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12000);
  const mutation = options.method && options.method !== "GET";
  try {
    const response = await fetch(path, { ...options, signal: controller.signal, headers: { Accept: "application/json", ...options.headers } });
    // Une suppression réussie renvoie 204, sans JSON à décoder.
    if (response.status === 204) return null;
    const text = await response.text();
    let body;
    try { body = JSON.parse(text); } catch { body = null; }
    if (!response.ok) {
      const detail = body && Object.hasOwn(body, "detail") ? detailText(body.detail) : "Le serveur est indisponible ou a renvoyé une réponse inattendue.";
      const error = new Error(`HTTP ${response.status} — ${detail}`);
      error.status = response.status;
      throw error;
    }
    if (body === null) throw new Error("Le serveur n’a pas renvoyé le JSON attendu.");
    return body;
  } catch (error) {
    if (error.name === "AbortError" || error instanceof TypeError) {
      const message = error.name === "AbortError" ? "Le serveur n’a pas répondu dans les 12 secondes." : "Connexion à l’API impossible. Vérifiez que l’API et son proxy sont démarrés.";
      // Une coupure après un POST ne prouve pas l'absence de création : pas de relance automatique.
      throw new Error(message + (mutation ? " L’opération a peut-être été enregistrée : actualisez avant de la répéter." : ""));
    }
    throw error;
  } finally { clearTimeout(timer); }
}
function statusBadge(status) {
  return el("span", labels[status] || status, `status status-${Object.hasOwn(labels, status) ? status : "unknown"}`);
}
function ingestionBadge(ingestion) {
  return isStream(ingestion) ? el("span", "Flux continu", "status status-succeeded") : statusBadge(ingestion.status);
}
function setSectionState(id, message, error = false) {
  $(id).textContent = message;
  $(id).classList.toggle("section-error", error);
  $(id).setAttribute("role", error ? "alert" : "status");
}

function renderDatasets() {
  // Un rafraîchissement ne doit pas renvoyer le focus clavier au début de la page.
  const focusedId = document.activeElement?.dataset.datasetId;
  let focusTarget = null;
  $("datasets").replaceChildren();
  $("datasets-count").textContent = number(state.datasets.length);
  setSectionState("datasets-state", state.datasets.length ? "" : "Aucun jeu de données. Créez votre premier jeu ci-dessous.");
  state.datasets.forEach((dataset) => {
    const button = el("button", undefined, "dataset-button");
    button.type = "button";
    button.dataset.datasetId = dataset.id;
    if (dataset.id === focusedId) focusTarget = button;
    button.setAttribute("aria-pressed", String(dataset.id === state.selectedId));
    button.append(el("strong", dataset.name), el("span", `${dataset.owner} · ${number(dataset.measurement_count)} mesure(s)`));
    button.addEventListener("click", () => selectDataset(dataset.id));
    const item = el("li"); item.append(button); $("datasets").append(item);
  });
  focusTarget?.focus({ preventScroll: true });
}
function renderDatasetHeader() {
  const dataset = state.datasets.find((item) => item.id === state.selectedId);
  if (!dataset) return;
  $("dataset-title").textContent = dataset.name;
  $("dataset-description-text").textContent = dataset.description || "";
  $("dataset-description-text").hidden = !dataset.description;
  $("dataset-owner-text").textContent = `Responsable : ${dataset.owner}`;
  $("dataset-created").textContent = `Créé le ${dateText(dataset.created_at)}`;
  $("dataset-measurements").textContent = `${number(dataset.measurement_count)} mesure(s) enregistrée(s)`;
}
async function loadDatasets() {
  const requestId = ++state.datasetRequest;
  setSectionState("datasets-state", "Chargement des jeux de données…");
  $("datasets").setAttribute("aria-busy", "true");
  try {
    const datasets = await request("/api/datasets");
    if (requestId !== state.datasetRequest) return false;
    state.datasets = datasets;
    if (state.selectedId && !datasets.some((item) => item.id === state.selectedId)) clearSelection();
    renderDatasets(); renderDatasetHeader();
    return true;
  } catch (error) {
    if (requestId === state.datasetRequest) setSectionState("datasets-state", error.message, true);
    return false;
  } finally {
    if (requestId === state.datasetRequest) $("datasets").setAttribute("aria-busy", "false");
  }
}
function stopPolling() {
  clearTimeout(state.pollTimer);
  clearTimeout(state.pollDeadlineTimer);
  state.pollTimer = null; state.pollDeadlineTimer = null;
  state.pollGeneration += 1;
}
function clearSelection() {
  stopPolling();
  state.generation += 1;
  state.selectedId = null; state.ingestions = []; state.reportId = null;
  $("dataset-detail").hidden = true; $("welcome").hidden = false;
}
async function selectDataset(id) {
  stopPolling();
  state.generation += 1;
  state.selectedId = id; state.ingestions = []; state.reportId = null;
  $("stats-form").reset(); $("upload-form").reset();
  $("poll-status").hidden = true; $("ingestion-report").hidden = true;
  $("stats-table").hidden = true; $("ingestions-table").hidden = true;
  $("dataset-detail").hidden = false; $("welcome").hidden = true;
  renderDatasets(); renderDatasetHeader();
  await Promise.all([loadIngestions(true), loadStats()]);
}
function renderIngestions() {
  const focusedId = document.activeElement?.dataset.ingestionId;
  let focusTarget = null;
  const body = $("ingestions-body"); body.replaceChildren();
  $("ingestions-table").hidden = !state.ingestions.length;
  setSectionState("ingestions-state", state.ingestions.length ? "" : "Aucun dépôt pour ce jeu.");
  state.ingestions.forEach((item) => {
    const row = el("tr");
    row.classList.toggle("report-selected", item.id === state.reportId);
    row.append(el("td", item.filename), el("td", dateText(item.created_at)));
    const status = el("td"); status.append(ingestionBadge(item)); row.append(status);
    row.append(el("td", item.rows_accepted == null ? "Rapport en attente" : `${number(item.rows_accepted)} acceptée(s) · ${number(item.rows_rejected)} rejetée(s) · ${number(item.rows_duplicate)} doublon(s)`));
    const action = el("td");
    const button = el("button", "Voir le rapport", "button small-button secondary");
    button.type = "button"; button.setAttribute("aria-label", `Voir le rapport de ${item.filename}`);
    button.dataset.ingestionId = item.id;
    if (item.id === focusedId) focusTarget = button;
    button.setAttribute("aria-pressed", String(item.id === state.reportId));
    button.addEventListener("click", () => { state.reportId = item.id; renderIngestions(); renderReport(); });
    action.append(button); row.append(action); body.append(row);
  });
  focusTarget?.focus({ preventScroll: true });
}
function renderReport() {
  const item = state.ingestions.find((entry) => entry.id === state.reportId);
  $("ingestion-report").hidden = !item;
  if (!item) return;
  const stream = isStream(item);
  $("report-filename").textContent = item.filename;
  $("report-title").textContent = stream ? "Rapport du flux" : "Rapport du dépôt";
  $("report-status").replaceChildren(ingestionBadge(item));
  $("report-counts").replaceChildren();
  [[stream ? "Messages lus" : "Lignes lues", item.rows_total], ["Acceptées", item.rows_accepted], ["Rejetées", item.rows_rejected], ["Doublons", item.rows_duplicate]].forEach(([label, count]) => {
    const box = el("div"); box.append(el("span", label), el("strong", number(count))); $("report-counts").append(box);
  });
  $("report-message").textContent = stream ? `Rapport cumulatif du flux. Dernier message traité le ${dateText(item.finished_at)}. Cliquez sur « Actualiser les dépôts » pour voir les nouvelles mesures. Un message relu peut être compté comme doublon, sans ajouter de mesure.` : item.error_message ? translate(item.error_message) : isActive(item) ? "Le traitement n’est pas terminé. Les compteurs seront disponibles à la fin." : `Traitement terminé le ${dateText(item.finished_at)}. Les doublons n’ajoutent aucune mesure.`;
  const errors = Array.isArray(item.errors) ? item.errors : [];
  $("report-errors").hidden = !errors.length;
  $("errors-body").replaceChildren();
  $("errors-heading").textContent = stream ? "Erreurs de messages" : "Erreurs de lignes";
  $("errors-position").textContent = stream ? "Message reçu" : "Ligne";
  $("errors-caption").textContent = stream ? "Premières erreurs du flux, dans l’ordre de réception" : "Premières erreurs du fichier";
  $("errors-note").textContent = `${number(errors.length)} erreur(s) détaillée(s) affichée(s), dans la limite des 20 premières. Le compteur « Rejetées » concerne ${stream ? "tous les messages invalides. Le numéro suit l’ordre de réception, qui peut différer de l’ordre d’envoi entre les salles." : "toutes les lignes invalides."}`;
  errors.forEach((error) => { const row = el("tr"); row.append(el("td", error.line), el("td", translate(error.reason))); $("errors-body").append(row); });
  $("retry-button").hidden = item.status !== "failed";
  $("retry-button").disabled = state.mutationIds.has(item.id);
}
async function loadIngestions(restartPolling = false) {
  const id = state.selectedId, generation = state.generation, requestId = ++state.ingestionRequest;
  if (!id) return;
  setSectionState("ingestions-state", "Chargement des dépôts…");
  try {
    const ingestions = await request(`/api/datasets/${id}/ingestions`);
    if (!current(id, generation) || requestId !== state.ingestionRequest) return;
    state.ingestions = ingestions;
    if (!state.reportId || !ingestions.some((item) => item.id === state.reportId)) state.reportId = ingestions[0]?.id || null;
    renderIngestions(); renderReport();
    if (restartPolling) startPolling();
  } catch (error) {
    if (current(id, generation) && requestId === state.ingestionRequest) setSectionState("ingestions-state", error.message, true);
  }
}
function startPolling() {
  stopPolling(); state.pollRound = 0;
  if (!state.ingestions.some(isActive)) { $("poll-status").hidden = true; finishIngestionNotice(); return; }
  const id = state.selectedId, generation = state.generation, pollGeneration = state.pollGeneration;
  $("poll-status").textContent = "Suivi automatique toutes les 2 secondes, pendant 2 minutes maximum.";
  $("poll-status").hidden = false;
  const expired = () => {
    if (!current(id, generation) || pollGeneration !== state.pollGeneration) return;
    stopPolling();
    $("poll-status").textContent = "Le suivi automatique est arrêté après 2 minutes. Le dépôt peut toujours être en attente : vérifiez que le worker fonctionne, puis cliquez sur « Actualiser les dépôts ».";
  };
  state.pollDeadlineTimer = setTimeout(expired, 120000);
  const poll = async () => {
    if (!current(id, generation) || pollGeneration !== state.pollGeneration) return;
    state.pollRound += 1;
    let changed = false;
    const pending = state.ingestions.filter(isActive);
    const results = await Promise.allSettled(pending.map((item) => request(`/api/ingestions/${item.id}`)));
    if (!current(id, generation) || pollGeneration !== state.pollGeneration) return;
    let failed = false;
    results.forEach((result, index) => {
      if (result.status === "fulfilled") {
        const existing = state.ingestions.findIndex((item) => item.id === pending[index].id);
        if (existing >= 0) { changed ||= !isActive(result.value); state.ingestions[existing] = result.value; }
      } else {
        failed = true;
        $("poll-status").textContent = `${result.reason.message} Utilisez « Actualiser les dépôts » pour reprendre le suivi.`;
      }
    });
    renderIngestions(); renderReport();
    finishIngestionNotice();
    if (changed) await Promise.all([loadDatasets(), loadStats()]);
    if (!current(id, generation) || pollGeneration !== state.pollGeneration) return;
    if (failed) { stopPolling(); return; }
    if (!state.ingestions.some(isActive)) {
      stopPolling();
      $("poll-status").textContent = "Tous les dépôts suivis ont été traités. Consultez leur rapport.";
      return;
    }
    if (state.pollRound >= 60) { expired(); return; }
    state.pollTimer = setTimeout(poll, 2000);
  };
  state.pollTimer = setTimeout(poll, 2000);
}
function statsQuery() {
  const params = new URLSearchParams();
  const room = $("filter-room").value.trim();
  const from = $("filter-from").value, to = $("filter-to").value;
  const fromDate = from ? new Date(from) : null, toDate = to ? new Date(to) : null;
  if ((fromDate && Number.isNaN(fromDate.getTime())) || (toDate && Number.isNaN(toDate.getTime()))) throw new Error("Saisissez des dates valides.");
  if (fromDate && toDate && fromDate >= toDate) throw new Error("La date de début doit précéder strictement la date de fin.");
  if (room) params.set("room", room);
  // datetime-local est dans le fuseau du navigateur ; l'API reçoit un instant UTC.
  if (fromDate) params.set("from", fromDate.toISOString());
  if (toDate) params.set("to", toDate.toISOString());
  return params.toString();
}
async function loadStats() {
  const id = state.selectedId, generation = state.generation, requestId = ++state.statsRequest;
  if (!id) return;
  $("stats-table").hidden = true; $("stats-summary").textContent = "";
  setSectionState("stats-state", "Chargement des indicateurs…");
  try {
    const query = statsQuery();
    const result = await request(`/api/datasets/${id}/stats${query ? `?${query}` : ""}`);
    if (!current(id, generation) || requestId !== state.statsRequest) return;
    const rooms = result.rooms;
    $("stats-body").replaceChildren();
    setSectionState("stats-state", rooms.length ? "" : "Aucune mesure ne correspond à ce filtre.");
    $("stats-table").hidden = !rooms.length;
    $("stats-summary").textContent = `${number(rooms.length)} salle(s) · ${number(rooms.reduce((sum, item) => sum + item.measurements, 0))} mesure(s)`;
    rooms.forEach((room) => {
      const row = el("tr");
      [room.room, number(room.measurements), number(room.co2_avg, 1), number(room.co2_min), number(room.co2_max), number(room.temperature_avg, 1), number(room.humidity_avg, 1), dateText(room.last_measured_at)].forEach((value) => row.append(el("td", value)));
      $("stats-body").append(row);
    });
  } catch (error) {
    if (current(id, generation) && requestId === state.statsRequest) setSectionState("stats-state", error.message, true);
  }
}

$("create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("create-button"); if (button.disabled) return;
  button.disabled = true;
  const payload = { name: $("dataset-name").value.trim(), owner: $("dataset-owner").value.trim(), description: $("dataset-description").value.trim() || null };
  try {
    const dataset = await request("/api/datasets", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    $("create-form").reset();
    showMessage(`Le jeu « ${dataset.name} » a été créé.`);
    if (await loadDatasets()) await selectDataset(dataset.id);
  } catch (error) { showMessage(error.message, true); }
  finally { button.disabled = false; }
});
$("delete-dataset").addEventListener("click", async () => {
  const dataset = state.datasets.find((item) => item.id === state.selectedId);
  if (!dataset || $("delete-dataset").disabled) return;
  if (!window.confirm(`Supprimer « ${dataset.name} » ? Ses dépôts et ses mesures seront définitivement supprimés.`)) return;
  const button = $("delete-dataset"); button.disabled = true;
  try {
    await request(`/api/datasets/${dataset.id}`, { method: "DELETE" });
    if (state.selectedId === dataset.id) clearSelection();
    showMessage(`Le jeu « ${dataset.name} » et ses données ont été supprimés.`);
    await loadDatasets();
  } catch (error) { showMessage(error.message, true); }
  finally { button.disabled = false; }
});
$("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = state.selectedId, generation = state.generation;
  const file = $("csv-file").files[0], button = $("upload-button");
  if (!id || !file || button.disabled) return;
  if (!file.size) { showMessage("Le fichier est vide.", true); return; }
  if (file.size > 1048576) { showMessage("Le fichier dépasse la limite de 1 Mio.", true); return; }
  button.disabled = true;
  try {
    const params = new URLSearchParams({ filename: file.name });
    const ingestion = await request(`/api/datasets/${id}/ingestions?${params}`, { method: "POST", headers: { "Content-Type": "text/csv" }, body: file });
    showMessage(`Le fichier « ${file.name} » a été reçu. Il est en attente de traitement.`, false, { datasetId: id, ingestionId: ingestion.id });
    if (current(id, generation)) {
      $("upload-form").reset(); state.reportId = ingestion.id;
      await loadIngestions(true);
    }
  } catch (error) { showMessage(error.message, true); }
  finally { button.disabled = false; }
});
$("retry-button").addEventListener("click", async () => {
  const item = state.ingestions.find((entry) => entry.id === state.reportId);
  const id = state.selectedId, generation = state.generation;
  if (!item || item.status !== "failed" || state.mutationIds.has(item.id)) return;
  state.mutationIds.add(item.id); $("retry-button").disabled = true;
  try {
    await request(`/api/ingestions/${item.id}/retry`, { method: "POST" });
    showMessage(`Le dépôt « ${item.filename} » est remis en attente. Le même fichier sera retraité ; une erreur de format persistera si le contenu est inchangé.`, false, { datasetId: id, ingestionId: item.id });
    if (current(id, generation)) await loadIngestions(true);
  } catch (error) { showMessage(error.message, true); }
  finally { state.mutationIds.delete(item.id); renderReport(); }
});
$("stats-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("filter-button").disabled = true;
  try { await loadStats(); } finally { $("filter-button").disabled = false; }
});
$("reset-filters").addEventListener("click", async () => { $("stats-form").reset(); await loadStats(); });
$("refresh-ingestions").addEventListener("click", async () => {
  const button = $("refresh-ingestions"); button.disabled = true;
  try { await Promise.all([loadIngestions(true), loadDatasets(), loadStats()]); }
  finally { button.disabled = false; }
});
$("refresh-all").addEventListener("click", async () => {
  const button = $("refresh-all"); button.disabled = true;
  try {
    await loadDatasets();
    if (state.selectedId) await Promise.all([loadIngestions(true), loadStats()]);
    await loadVersion();
  } finally { button.disabled = false; }
});
async function loadVersion() {
  try { const result = await request("/api/version"); $("version").textContent = `API · ${result.version}`; }
  catch { $("version").textContent = "API indisponible"; }
}
try { $("timezone-note").textContent = `Dates saisies et affichées dans le fuseau ${Intl.DateTimeFormat().resolvedOptions().timeZone}. La date de début est incluse ; la date de fin est exclue.`; } catch { /* Le texte HTML reste utilisable. */ }
window.addEventListener("pagehide", stopPolling);
void loadDatasets();
void loadVersion();
