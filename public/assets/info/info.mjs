
import {uiText, installLanguages} from "../js/i18n.mjs";
import {createBugReport} from "../js/bug-report.mjs";
const $ = id => document.getElementById(id);
installLanguages(document.querySelector("main"));
function preview() {
  const input = {};
  for (const key of ["summary", "steps", "actual", "expected", "context"]) {
    input[key] = $("report" + key[0].toUpperCase() + key.slice(1)).value;
  }
  const text = JSON.stringify(createBugReport(input), null, 2);
  $("reportPreview").value = text;
  return text;
}
function act(download) {
  try {
    const text = preview();
    if (download) {
      const url = URL.createObjectURL(new Blob([text], {type: "application/json"}));
      const link = document.createElement("a");
      link.href = url; link.download = "ssv-bug-report.json";
      document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
    uiText($("reportStatus"), download
      ? "Download requested. Nothing was sent; keep the file for later sharing with the maintainer."
      : "Preview ready. Nothing was sent.");
  } catch (error) {
    $("reportPreview").value = "";
    uiText($("reportStatus"), error.message + " Nothing was sent.");
  }
}
$("previewReport").disabled = false;
$("downloadReport").disabled = false;
$("previewReport").addEventListener("click", () => act(false));
$("downloadReport").addEventListener("click", () => act(true));
$("reportFields").addEventListener("input", () => {
  $("reportPreview").value = "";
  uiText($("reportStatus"), "Draft changed. Preview or download to use the updated text. Nothing was sent.");
});
