// This script is bundled only into the standalone demo.
const demoKey = "sponsorflow.sample.v1";
function relativeDate(offset) {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
}
function sampleWorkspace() {
  const records = [
    ["Alder Health","Sam Rivera","in_discussion",0,1200],
    ["Birch Research","Avery Lee","confirmed",7,2500],
    ["Cedar Medical","Em Quinn","contacted",-2,750],
    ["Elm Street Labs","Riley Chen","prospect",null,0],
    ["Harbour Data","Alex Singh","confirmed",10,1500],
    ["Juniper Devices","Maya Park","in_discussion",3,2000],
    ["Pineview Studio","Noah Bell","declined",null,0],
    ["Willow Systems","Rowan Fox","confirmed",12,800]
  ];
  return {goal_cents:800000, sponsors:records.map(([name,contact_name,status,offset,amount],i)=>({
    id:i+1, name, contact_name, status, amount_cents:amount*100,
    email:contact_name.split(" ")[0].toLowerCase()+"@example.org",
    last_contact:status==="prospect" ? null : relativeDate(-7),
    follow_up:offset===null ? null : relativeDate(offset),
    notes:i===0 ? "Send the event schedule and discuss the workshop package." : ""
  }))};
}
let sample = sampleWorkspace();
try {
  const saved = JSON.parse(localStorage.getItem(demoKey));
  if (Array.isArray(saved?.sponsors)) sample = saved;
} catch { /* Browser storage can be disabled for local files. */ }
function persistDemo() {
  try {localStorage.setItem(demoKey, JSON.stringify(sample));}
  catch { /* Changes still work in memory for this session. */ }
}
document.querySelector("#resetDemo").onclick = () => {
  if (!confirm("Replace your demo edits with the original fictional sponsors?")) return;
  sample = sampleWorkspace();
  persistDemo();
  location.reload();
};
function demoResponse(body, ok=true) {
  const result = JSON.parse(JSON.stringify(body));
  return {ok, json: async () => result};
}
async function demoRequest(path, options={}) {
  const data = JSON.parse(options.body || "{}");
  if (path === "/funding") {
    if (options.method === "PUT") {
      sample.goal_cents = data.goal_cents;
      persistDemo();
    }
    return demoResponse({goal_cents:sample.goal_cents});
  }
  if (path === "/sponsors" && !options.method) {
    return demoResponse([...sample.sponsors].sort((a,b)=>a.name.localeCompare(b.name)));
  }
  const url = new URL(path, "https://demo.invalid");
  const editingId = Number(url.pathname.split("/")[2]);
  const current = sample.sponsors.find(s=>s.id===editingId);
  if (options.method === "DELETE") {
    if (!current || current.name !== url.searchParams.get("expected_name"))
      return demoResponse({detail:"Sponsor missing or changed."}, false);
    sample.sponsors = sample.sponsors.filter(s => s.id !== editingId);
    persistDemo();
    return demoResponse(null);
  }
  if (options.method==="PATCH" && !current) return demoResponse({detail:"Sponsor missing."}, false);
  const updated = {...current,...data};
  if (!updated.name) return demoResponse({detail:"Enter a company name."},false);
  updated.name = updated.name.trim().replace(/\s+/g," ");
  if (sample.sponsors.some(s=>s.id!==editingId && s.name.toLowerCase()===updated.name.toLowerCase()))
    return demoResponse({detail:"This sponsor is already listed."},false);
  if (updated.last_contact && updated.follow_up && updated.last_contact > updated.follow_up)
    return demoResponse({detail:"Follow-up must be on or after the last contact."},false);
  if (current) Object.assign(current,updated);
  else {
    updated.id = sample.sponsors.reduce((max, s) => Math.max(max, s.id), 0) + 1;
    sample.sponsors.push(updated);
  }
  persistDemo();
  return demoResponse(updated);
}
