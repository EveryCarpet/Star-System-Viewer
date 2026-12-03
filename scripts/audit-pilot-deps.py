"""Check pinned runtime versions against OSV; sends package names/versions only."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]
packages = []
for line in (root / "backend/requirements-pilot.txt").read_text().splitlines():
    if line.strip() and not line.startswith("#"):
        name, version = line.split(";")[0].strip().split("==")
        packages.append({"package":{"name":name,"ecosystem":"PyPI"},"version":version})
request = Request("https://api.osv.dev/v1/querybatch",
                  data=json.dumps({"queries":packages}).encode(),
                  headers={"Content-Type":"application/json","User-Agent":"SSV-release-audit/1"})
with urlopen(request, timeout=30) as response:
    results = json.load(response)["results"]
if len(results) != len(packages) or any(result.get("next_page_token") for result in results):
    raise RuntimeError("Incomplete OSV response; do not treat this audit as passing.")
findings = [{"package":package["package"]["name"],"version":package["version"],"vulnerabilities":result["vulns"]}
            for package,result in zip(packages,results) if result.get("vulns")]
print(json.dumps({"checked_packages":len(packages), "findings":findings},indent=2))
raise SystemExit(bool(findings))
