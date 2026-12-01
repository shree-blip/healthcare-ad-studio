const state = {
  clinics: [],
  templates: [],
  clinicId: "",
  footage: null,
  voice: null,
};

const $ = (id) => document.getElementById(id);

async function api(path, options) {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "The studio could not finish that.");
    error.status = response.status;
    throw error;
  }
  return data;
}

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("login-error").textContent = "";
  try {
    await api("/api/login", {
      method: "POST",
      body: JSON.stringify({ password: $("password").value }),
    });
    $("password").value = "";
    await openDesk();
  } catch (error) {
    $("login-error").textContent = error.message;
  }
});

async function openDesk() {
  const data = await api("/api/clinics");
  state.clinics = data.clinics;
  state.templates = data.templates;
  $("login").hidden = true;
  $("desk").hidden = false;
  renderClinics();
  renderTemplates();
}

function renderClinics() {
  const box = $("clinic-cards");
  box.innerHTML = "";
  state.clinics.forEach((clinic) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "card";
    button.innerHTML = `<strong>${clinic.name}</strong><span>${clinic.city}, ${clinic.state}</span>`;
    button.addEventListener("click", () => selectClinic(clinic.id, button));
    box.appendChild(button);
  });
}

function selectClinic(id, button) {
  state.clinicId = id;
  state.footage = null;
  state.voice = null;
  document.querySelectorAll(".card").forEach((card) => card.classList.remove("selected"));
  button.classList.add("selected");
  const clinic = state.clinics.find((item) => item.id === id);
  const detail = $("clinic-detail");
  detail.hidden = false;
  const colors = clinic.colors || {};
  const swatches = ["green", "gold", "ink", "bg"].map((key) => {
    const rgb = colors[key];
    if (!rgb) return "";
    return `<span class="swatch" style="background:rgb(${rgb.join(",")})" title="${key}"></span>`;
  }).join("");
  const rules = clinic.ruleset || { unlocks: [], still_blocks: [] };
  detail.innerHTML = `
    <h3>${clinic.name}</h3>
    <p>${clinic.city}, ${clinic.state} · ${clinic.phone || "Phone not on file"}</p>
    <p>Booking line: ${clinic.cta}${clinic.cta_verified ? "" : " (confirm this wording on the site)"}</p>
    <div class="swatches">${swatches}</div>
    <p class="note">${clinic.colors_note || ""}</p>
    <p><strong>Logo slot.</strong> ${clinic.logo_lockup_png}. ${clinic.logo_note || ""}</p>
    <p><strong>Services we can talk about.</strong> ${(clinic.services || []).join(", ")}</p>
    <p class="note">${clinic.services_source || ""}</p>
    <p><strong>Lines that are safe to say.</strong> ${(clinic.allowed_claims || []).join(" · ")}</p>
    <p><strong>${rules.name}.</strong> ${(rules.unlocks || []).join(" ")}</p>
    <p class="note">${rules.scope_note || ""}</p>
    ${rules.legitscript_evidence_url ? "" : ""}
    <p><a href="${clinic.legitscript_evidence_url}" target="_blank" rel="noreferrer">Open the LegitScript checker</a></p>
  `;
  const voiceSelect = $("voice-profile");
  voiceSelect.innerHTML = "";
  (clinic.voice_profiles || []).forEach((profile) => {
    const option = document.createElement("option");
    option.value = profile.id;
    option.textContent = profile.label;
    voiceSelect.appendChild(option);
  });
  $("footage-note").textContent = "";
  $("voice-note").textContent = "";
  $("report").innerHTML = "";
  markSteps();
  document.body.style.setProperty("--accent", `rgb(${(colors.green || [141, 90, 43]).join(",")})`);
}

function renderTemplates() {
  const select = $("template");
  select.innerHTML = "";
  state.templates.forEach((template) => {
    const option = document.createElement("option");
    option.value = template.id;
    option.textContent = template.name;
    select.appendChild(option);
  });
  showTemplate();
}

function showTemplate() {
  const template = state.templates.find((item) => item.id === $("template").value);
  $("template-plain").textContent = template ? template.plain : "";
}
$("template").addEventListener("change", showTemplate);

$("footage-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!state.clinicId) {
    $("footage-note").textContent = "Pick the clinic first.";
    return;
  }
  const kind = document.querySelector("input[name=kind]:checked").value;
  const value = $("footage-value").value.trim();
  const source = $("footage-source").value;
  if (!value) return;
  const item = { kind, source, topics: ["clinic"] };
  if (kind === "link") item.url = value;
  else item.filename = value;
  state.footage = [item];
  $("footage-note").textContent = "Footage saved for this ad. Stock links will still fail the check.";
  markSteps();
});

document.querySelectorAll("input[name=kind]").forEach((input) => {
  input.addEventListener("change", () => {
    const link = document.querySelector("input[name=kind]:checked").value === "link";
    $("footage-label").textContent = link ? "Link" : "File name";
    $("footage-value").placeholder = link ? "https://drive.google.com/..." : "consult-room.mp4";
  });
});

document.querySelectorAll("input[name=voice-mode]").forEach((input) => {
  input.addEventListener("change", () => {
    const reference = document.querySelector("input[name=voice-mode]:checked").value === "reference";
    $("voice-file").disabled = !reference;
    $("voice-profile").disabled = reference;
  });
});

$("voice-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!state.clinicId) {
    $("voice-note").textContent = "Pick the clinic first.";
    return;
  }
  if (!$("consent").checked) {
    $("voice-note").textContent = "Confirm written consent before this voice can be used.";
    return;
  }
  const mode = document.querySelector("input[name=voice-mode]:checked").value;
  if (mode === "profile") {
    state.voice = { mode, profile_id: $("voice-profile").value, consent_confirmed: true };
  } else {
    const filename = $("voice-file").value.trim();
    if (!filename) {
      $("voice-note").textContent = "Name the reference recording.";
      return;
    }
    state.voice = { mode, filename, consent_confirmed: true };
  }
  $("voice-note").textContent = "Voice saved. The read stays at a natural pace.";
  markSteps();
});

function markSteps() {
  $("step-clinic").classList.toggle("done", Boolean(state.clinicId));
  $("step-footage").classList.toggle("done", Boolean(state.footage));
  $("step-voice").classList.toggle("done", Boolean(state.voice));
  const ready = Boolean(state.clinicId && state.footage && state.voice);
  $("preflight").disabled = !ready;
  const current = !state.clinicId ? "step-clinic" : !state.footage ? "step-footage" : !state.voice ? "step-voice" : "step-words";
  ["step-clinic", "step-footage", "step-voice", "step-words"].forEach((id) => {
    if (id === current) $(id).setAttribute("aria-current", "step");
    else $(id).removeAttribute("aria-current");
  });
}

function packageBody(mode) {
  const clinic = state.clinics.find((item) => item.id === state.clinicId);
  const body = {
    entity_id: state.clinicId,
    mode,
    preset: "9:16",
    template_id: $("template").value,
    script: $("script").value,
    captions: $("script").value.split("\n").filter(Boolean),
    on_screen_text: clinic ? [clinic.name] : [],
    targeting: { age_min: 18, countries: ["US"], note: "Target people 18 and older." },
    landing_url: clinic ? clinic.website : "",
    footage: state.footage || [],
    voice: state.voice || {},
    logo_path: clinic ? clinic.logo_lockup_png : "",
  };
  if (mode === "export" && clinic) {
    body.end_card = { cta: clinic.cta, phone: clinic.phone, duration: 2.5, logo: false };
  }
  return body;
}

function showReport(result) {
  const box = $("report");
  box.innerHTML = "";
  const banner = document.createElement("p");
  banner.className = result.pass ? "ok" : "fail";
  banner.textContent = result.pass
    ? "Pass. Nothing in this package tripped the gate."
    : "Warning. Fix these lines before you spend. The original render command is not stopped by this page.";
  box.appendChild(banner);
  (result.failures || []).forEach((item) => box.appendChild(line("fail", item.message)));
  (result.warnings || []).forEach((item) => box.appendChild(line("flag", item.message)));
  (result.editorial || []).forEach((item) => {
    box.appendChild(line(item.score === item.max ? "ok" : "flag", `${item.label}: ${item.score}/${item.max}. ${item.notes}`));
  });
  if (result.next) box.appendChild(line("note", result.next));
}

function line(className, text) {
  const p = document.createElement("p");
  p.className = className === "note" ? "note" : className;
  p.textContent = text;
  return p;
}

$("check").addEventListener("click", async () => {
  if (!state.clinicId) {
    showReport({ pass: false, failures: [{ message: "Pick the clinic first." }] });
    return;
  }
  const result = await api("/api/check", { method: "POST", body: JSON.stringify(packageBody("draft")) });
  showReport(result);
});

$("preflight").addEventListener("click", async () => {
  const result = await api("/api/preflight", { method: "POST", body: JSON.stringify(packageBody("export")) });
  showReport(result.compliance.pass ? { ...result.compliance, editorial: result.editorial, next: result.next, pass: result.pass } : { ...result.compliance, editorial: result.editorial });
});

