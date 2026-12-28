// Build one self-contained demo from an explicit list of frontend assets.
import {readFileSync, writeFileSync, mkdirSync} from "node:fs";
const read = path => readFileSync(new URL(path, import.meta.url), "utf8");
const asset = name => read("../backend/static/" + name);
const template = asset("index.html");
if (!template.includes('id="setGoal"')) throw Error("Install SponsorFlow Step 5 before building the demo.");
const app = asset("app.js").replaceAll("fetch(", "demoRequest(");
const html = template
  .replace(/<link rel="icon".*?>/, () => '<link rel="icon" href="data:image/svg+xml,' + encodeURIComponent(asset("mark.svg")) + '">')
  .replace(/<link rel="stylesheet".*?>/, () => "<style>" + asset("style.css") + "</style>")
  .replace(/<script src=.*?<\/script>/, "")
  .replace(/<span class="local">.*?<\/a>/, '<span class="local">Interactive demo</span><button id="resetDemo">Reset demo</button>')
  .replace('<main class="wrap">','<main class="wrap"><p style="color:#476568;font-size:14px">Demo workspace · Fictional sponsors · Changes stay in this browser. Use sample data only.</p>')
  .replace("Check the server", "Check browser storage")
  .replace("</body>", () => "<script>\n" + read("sample.js") + "\n" + app.replaceAll("Check the server","Check browser storage") + "\n</script></body>");
if (/fetch\s*\(|\/static\/|href="\/docs"|<script src=/.test(html)) throw Error("Unexpected network dependency");
const output = new URL("./public/",import.meta.url);
mkdirSync(output,{recursive:true});
writeFileSync(new URL("index.html", output), html);
console.log("Demo ready in demo/public/index.html");
