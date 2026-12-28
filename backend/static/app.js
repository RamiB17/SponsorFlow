const $ = selector => document.querySelector(selector);
const statuses = {
  prospect: "Prospect", contacted: "Contacted", in_discussion: "In discussion",
  confirmed: "Confirmed", declined: "Declined"
};
const search = $("#search"), statusFilter = $("#status"), due = $("#due");
const dialog = $("#sponsorDialog"), form = $("#editor"), fields = form.elements;
const cards = document.querySelectorAll(".cards button");
let sponsors = [], editing = null, ready = false;
for (const [key, label] of Object.entries(statuses)) {
  statusFilter.add(new Option(label, key));
  fields.namedItem("status").add(new Option(label, key));
}

function dayKey() {
  const now = new Date();
  return [now.getFullYear(), String(now.getMonth()+1).padStart(2,"0"),
    String(now.getDate()).padStart(2,"0")].join("-");
}

function schedule(value, today) {
  if (!value) return "unscheduled";
  return value < today ? "overdue" : value === today ? "today" : "upcoming";
}

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function sponsorRow(s, today) {
  const row = document.createElement("tr");
  const company = element("div", "", "company");
  const initials = s.name.split(" ").slice(0,2).map(word => word[0]).join("").toUpperCase();
  company.append(element("span", initials, "avatar"), element("strong", s.name));
  row.insertCell().append(company);
  if (s.amount_cents) company.lastChild.append(element("small", money(s.amount_cents)));
  const contact = row.insertCell();
  contact.append(element("div", s.contact_name || s.email || "—"));
  if (s.contact_name && s.email) contact.append(element("small", s.email));
  row.insertCell().append(element("span", statuses[s.status], "badge " + s.status));
  const when = schedule(s.follow_up, today);
  const label = s.follow_up ? new Date(s.follow_up+"T12:00").toLocaleDateString("en-US",
    {month:"short",day:"numeric",year:"numeric"}) : "Unscheduled";
  const cell = row.insertCell();
  cell.append(element("span", label, when));
  if (when === "overdue" || when === "today") cell.append(element("small", when === "today" ? "Due today" : "Overdue", when));
  const edit = element("button", "Edit", "edit");
  edit.setAttribute("aria-label", "Edit " + s.name);
  edit.onclick = () => openForm(s);
  row.insertCell().append(edit);
  return row;
}

// Filter the local list so the overview always shows totals across all sponsors.
function render() {
  const today = dayKey();
  $("#date").textContent = new Date().toLocaleDateString("en-US",
    {weekday:"long",month:"long",day:"numeric",year:"numeric"});
  if (!ready) return;
  const term = search.value.trim().toLowerCase().replace(/\s+/g, " ");
  const counts = {all:sponsors.length, discussion:0, today:0, overdue:0};
  const matches = sponsors.filter(s => {
    const when = schedule(s.follow_up, today);
    if (s.status === "in_discussion") counts.discussion++;
    if (when === "today" || when === "overdue") counts[when]++;
    return (!statusFilter.value || statusFilter.value === s.status)
      && (!due.value || due.value === when)
      && [s.name,s.contact_name,s.email].some(v => v?.toLowerCase().replace(/\s+/g," ").includes(term));
  });
  if (due.value) matches.sort((a,b) => (a.follow_up || "").localeCompare(b.follow_up || ""));
  for (const card of cards) {
    card.querySelector("b").textContent = counts[card.dataset.key];
  }
  visible = matches;
  $("#export").disabled = !matches.length;
  showFunding();
  $("#count").textContent = matches.length + " of " + sponsors.length;
  $("tbody").replaceChildren(...matches.map(s => sponsorRow(s, today)));
  $("#empty").hidden = !!matches.length;
  $("#empty").textContent = sponsors.length ? "No matches. Try clearing the filters." : "Add your first sponsor to start tracking outreach.";
}

function filter(key) {
  search.value = "";
  statusFilter.value = key === "discussion" ? "in_discussion" : "";
  due.value = ["today","overdue"].includes(key) ? key : "";
  render();
}
cards.forEach(card => card.onclick = () => filter(card.dataset.key));
$("#reset").onclick = () => filter("all");
[search,statusFilter,due].forEach(input => input.oninput = render);

async function load() {
  try {
    const [response, funding] = await Promise.all([fetch("/sponsors"), fetch("/funding")]);
    if (!funding.ok) throw new Error();
    target = (await funding.json()).goal_cents;
    $("#setGoal").disabled = false;
    if (!response.ok) throw new Error();
    sponsors = await response.json();
    ready = true;
    render();
  } catch {
    $("#message").textContent = "Could not refresh the list. Check the server and reload this page.";
    if (!ready) $("#empty").textContent = "Sponsor list unavailable.";
  }
}

function openForm(s) {
  editing = s;
  $("#deleteSponsor").hidden = !s;
  form.reset();
  $("#error").textContent = $("#message").textContent = "";
  $("#title").textContent = s ? "Edit sponsor" : "Add sponsor";
  fields.namedItem("name").readOnly = !!s;
  fields.namedItem("status").value = "prospect";
  if (s) for (const [key,value] of Object.entries(s)) {
    const field = fields.namedItem(key);
    if (field) field.value = key === "amount_cents" ? (value / 100).toFixed(2) : value ?? "";
  }
  dialog.showModal();
}
$("#add").onclick = () => openForm(null);
$("#close").onclick = $("#cancel").onclick = () => dialog.close();
$("#deleteSponsor").onclick = async () => {
  const sponsor = editing;
  if (!sponsor || $("#save").disabled) return;
  if (!confirm('Delete “' + sponsor.name + '” and its contact details, notes and funding record? This cannot be undone.')) return;
  $("#save").disabled = $("#deleteSponsor").disabled = true;
  try {
    const response = await fetch("/sponsors/" + sponsor.id +
      "?expected_name=" + encodeURIComponent(sponsor.name), {method: "DELETE"});
    if (!response.ok) {
      $("#error").textContent = "Could not delete this sponsor. Refresh the list and check the record.";
      return;
    }
    if (editing === sponsor) dialog.close();
    sponsors = sponsors.filter(item => item.id !== sponsor.id);
    render();
    $("#message").textContent = sponsor.name + " deleted.";
    await load();
  } catch {
    $("#error").textContent = "Could not confirm deletion. Refresh the list before retrying.";
  } finally {
    $("#save").disabled = $("#deleteSponsor").disabled = false;
  }
};
form.onsubmit = async event => {
  event.preventDefault();
  const data = {};
  for (const [key,value] of new FormData(form)) {
    const clean = key === "amount_cents" ? cents(value.trim() || "0") : value.trim() || null;
    if (key === "amount_cents" && clean === null) return $("#error").textContent = moneyError;
    if (!editing || (key !== "name" && editing[key] !== clean)) data[key] = clean;
  }
  if (!Object.keys(data).length) return dialog.close();
  if (data.name === null) return $("#error").textContent = "Enter a company name.";
  if (data.last_contact && data.follow_up && data.follow_up < data.last_contact)
    return $("#error").textContent = "Follow-up must be on or after the last contact.";
  $("#save").disabled = $("#deleteSponsor").disabled = true;
  try {
    const response = await fetch(editing ? "/sponsors/" + editing.id : "/sponsors", {
      method: editing ? "PATCH" : "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify(data)
    });
    const result = await response.json();
    if (!response.ok) {
      $("#error").textContent = Array.isArray(result.detail) ? result.detail[0].msg : result.detail;
      return;
    }
    dialog.close();
    $("#message").textContent = result.name + " saved.";
    filter("all");
    await load();
  } catch {
    $("#error").textContent = "Could not confirm the save. Check the server and refresh before retrying.";
  } finally {
    $("#save").disabled = $("#deleteSponsor").disabled = false;
  }
};

let target = 0, visible = [];
const moneyError = "Use a positive CAD amount or zero, up to 999999999.99, without commas.";
const currency = new Intl.NumberFormat("en-CA", {style:"currency", currency:"CAD"});
const money = value => currency.format(value / 100) + " CAD";

function cents(text) {
  if (!/^\d{1,9}(\.\d{1,2})?$/.test(text)) return null;
  const [whole, part = ""] = text.split(".");
  return Number(whole) * 100 + Number(part.padEnd(2, "0"));
}

function showFunding() {
  const confirmed = sponsors.reduce((sum, s) =>
    sum + (s.status === "confirmed" ? s.amount_cents : 0), 0);
  $("#total").textContent = money(confirmed);
  $("#setGoal").textContent = target ? "Edit goal" : "Set goal";
  $("#progress").value = target ? Math.min(1, confirmed / target) : 0;
  $("#remaining").textContent = !target ? "Set a goal to track confirmed commitments."
    : confirmed >= target ? "Goal reached · " + money(target) + " target"
    : money(target - confirmed) + " left to reach " + money(target);
  const bars = $("#bars");
  bars.replaceChildren();
  for (const [key,label] of Object.entries(statuses)) {
    const count = sponsors.filter(s => s.status === key).length;
    const row = element("div", "", "barRow");
    const track = element("div", "", "track");
    const fill = element("span", "", key);
    fill.style.width = 100 * count / (sponsors.length || 1) + "%";
    track.append(fill);
    row.append(element("span", label), track, element("b", count));
    bars.append(row);
  }
}

const goalDialog = $("#goalDialog");
$("#setGoal").onclick = () => {
  $("#goal").value = target ? (target / 100).toFixed(2) : "";
  $("#goalError").textContent = "";
  goalDialog.showModal();
};
$("#cancelGoal").onclick = () => goalDialog.close();
$("#goalForm").onsubmit = async event => {
  event.preventDefault();
  const value = cents($("#goal").value.trim());
  if (value === null) return $("#goalError").textContent = moneyError;
  try {
    const response = await fetch("/funding", {
      method:"PUT", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({goal_cents:value})
    });
    if (!response.ok) throw new Error();
    target = (await response.json()).goal_cents;
    showFunding();
    goalDialog.close();
  } catch {
    $("#goalError").textContent = "Could not save the goal. Check the server and retry.";
  }
};

// Escape quotes and prevent user-entered text from becoming spreadsheet formulas.
function csvCell(value) {
  let text = String(value ?? "");
  if (/^[\s\u0000-\u001f]*[=+@-]/.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"', '""') + '"';
}
function csvText(rows) {
  const data = [["Company","Contact","Email","Status","Amount (CAD)","Last contact","Follow-up","Notes"]];
  for (const s of rows) {
    data.push([s.name, s.contact_name, s.email, statuses[s.status],
      (s.amount_cents / 100).toFixed(2), s.last_contact, s.follow_up, s.notes]);
  }
  return data.map(row => row.map(csvCell).join(",")).join("\r\n");
}
$("#export").onclick = () => {
  const file = new Blob(["\uFEFF", csvText(visible)], {type:"text/csv;charset=utf-8"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = "sponsors-" + dayKey() + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
};

render();
load();
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !dialog.open && !goalDialog.open) load();
});
