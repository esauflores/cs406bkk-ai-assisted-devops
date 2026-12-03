"""Time a fresh 02 01 run. Run from the repository root in the Misu session."""

import argparse
import json
import re
import runpy
import shlex
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--replace", action="store_true", help="Destroy an active 02 01 playground.")
parser.add_argument("--output", type=Path, default=None, help="New directory for the run logs.")
args = parser.parse_args()
run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
out = args.output or Path("metrics") / f"02_01-fast-{run_stamp}"
out.mkdir(parents=True)
scripts = Path(".agent/skills/iximiuz-lab/scripts")
term = runpy.run_path(str(scripts / "term.py"))
readme = Path("02_deployment_fundamentals/01_deploy_artifact/README.md").read_text()
slug = "simple-artifact-deploy-cs406bkk26-7728eb05"
url = f"https://labs.iximiuz.com/tutorials/{slug}"
repo = "https://github.com/esauflores/cs406bkk-ai-assisted-devops.git"
branch = "01_build_systems/05_unit_testing"
opened = []

CREDENTIAL_SETUP = r"""
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -i ~/.ssh/jenkins laborant@target whoami
sudo -u jenkins install -d -m 700 /var/lib/jenkins/.ssh
sudo -u jenkins install -m 600 ~/.ssh/known_hosts /var/lib/jenkins/.ssh/known_hosts 2>/dev/null || sudo install -o jenkins -g jenkins -m 600 ~/.ssh/known_hosts /var/lib/jenkins/.ssh/known_hosts
python3 - <<'PY'
import base64, http.cookiejar, json, pathlib, urllib.request, xml.etree.ElementTree as ET
base = "http://localhost:8080"
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
opener.addheaders = [("Authorization", "Basic " + base64.b64encode(b"admin:admin").decode())]
crumb = json.load(opener.open(base + "/crumbIssuer/api/json"))
root = ET.Element("com.cloudbees.jenkins.plugins.sshcredentials.impl.BasicSSHUserPrivateKey")
for name, value in {"scope":"GLOBAL","id":"target-ssh","description":"02 01 deployment key","username":"laborant","passphrase":""}.items():
    ET.SubElement(root, name).text = value
source = ET.SubElement(root, "privateKeySource", {"class":"com.cloudbees.jenkins.plugins.sshcredentials.impl.BasicSSHUserPrivateKey$DirectEntryPrivateKeySource"})
ET.SubElement(source, "privateKey").text = (pathlib.Path.home()/".ssh/jenkins").read_text()
request = urllib.request.Request(base + "/credentials/store/system/domain/_/createCredentials", ET.tostring(root), {"Content-Type":"application/xml", crumb["crumbRequestField"]:crumb["crumb"]})
with opener.open(request) as response:
    print("Credential creation HTTP", response.status)
PY
"""

def mark(phase, **fields):
    row = dict(at=datetime.now(timezone.utc).isoformat(), phase=phase, **fields)
    with (out / "events.jsonl").open("a") as log:
        log.write(json.dumps(row) + "\n")
    print(phase, flush=True)

def browser(action, *args, tab=None):
    cmd = ["misu-ai-browser", action]
    if tab:
        cmd.append(f"--tab={tab}")
    return subprocess.check_output(cmd + list(args), text=True, timeout=20)

def js(tab, expression):
    return json.loads(json.loads(browser("eval", expression, tab=tab)))

def wait(fn, limit=35):
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        value = fn()
        if value:
            return value
        time.sleep(.4)
    raise RuntimeError("Timed out waiting for " + fn.__name__)

def plays():
    return js(lab, f'JSON.stringify((await (await fetch("/api/plays")).json()).filter(p=>p.tutorialName==={json.dumps(slug)}).map(p=>({{id:p.id,running:p.running,active:p.active,createdAt:p.createdAt}})))')

def control(label):
    snapshot = browser("snapshot", tab=lab)
    match = re.search(r'^\[(\d+)\] button "' + label + '"', snapshot, re.M)
    return match and match[1]

def terminal(label):
    browser("click", wait(lambda: control(label)), tab=lab)
    origin = wait(lambda: js(lab, 'JSON.stringify([...document.querySelectorAll("iframe")].find(f=>f.getClientRects().length && f.src.includes("-shell.")) ? new URL([...document.querySelectorAll("iframe")].find(f=>f.getClientRects().length && f.src.includes("-shell.")).src).origin : "")'))
    tid = json.loads(browser("open", origin + "/").splitlines()[0])["tab"]
    opened.append(tid)
    term["screen"].__globals__["USE"] = tid
    wait(lambda: re.search(fr"laborant@{label}:", term["screen"]()), 15)
    return tid

def shell(tid, source, limit=35):
    term["screen"].__globals__["USE"] = tid
    term["cmd_run_text"]("(\nset -eu\n" + source.strip() + "\n) && echo LAB_STEP_OK\n")
    status, screen = term["wait_for"](limit)
    if status != "prompt" or "LAB_STEP_OK" not in screen.splitlines():
        raise RuntimeError(screen)
    return screen

def build_post(path, body="", content_type="application/x-www-form-urlencoded"):
    result = js(jenkins, f'''const c=await (await fetch("/crumbIssuer/api/json")).json();
const r=await fetch({json.dumps(path)},{{method:"POST",headers:{{[c.crumbRequestField]:c.crumb,"Content-Type":{json.dumps(content_type)}}},body:{json.dumps(body)}}});
JSON.stringify({{status:r.status, error:r.ok?"":(await r.text()).slice(0,600)}})''')
    if result["status"] not in (200, 201):
        raise RuntimeError(result)

lab = json.loads(browser("open", url).splitlines()[0])["tab"]
prior = plays()
active = next((p for p in prior if p.get("running") or p.get("active")), None)
if active and not args.replace:
    raise SystemExit("02 01 already has an active playground. Use --replace to destroy it.")
if active:
    power = wait(lambda: js(lab, 'JSON.stringify(document.querySelector("button:has(svg.text-red-600)")?.getAttribute("data-misu-ref")||"")') if browser("snapshot",tab=lab) else "")
    browser("click", power, tab=lab)
    browser("click", wait(lambda: control("DESTROY")), tab=lab)
    wait(lambda: all(p["id"]!=active["id"] or not (p.get("running") or p.get("active")) for p in plays()))
    mark("prior_play_destroyed", id=active["id"])

browser("click", wait(lambda: control("(?:START TUTORIAL|START AGAIN)")), tab=lab)
play = wait(lambda: next((p for p in plays() if p["id"] not in {x["id"] for x in prior}), None))
mark("play_created", **play)

browser("open", url)
wait(lambda: control("Jenkins"))
subprocess.run(["python3", str(scripts / "jenkins-ui.py"), "open"], check=True, timeout=40)
jenkins = runpy.run_path(str(scripts / "jenkins-ui.py"))["state"]()[0]
opened.append(jenkins)
build_post("/job/seedRemote/buildWithParameters", f"REPO={repo}&BRANCH={branch}")
mark("seed_queued")

target = terminal("target")
target_info = shell(target, "sudo -n cat /etc/ssh/ssh_host_ed25519_key.pub\ncat /proc/sys/kernel/random/boot_id")
host_key = re.search(r"(?m)^ssh-ed25519 [A-Za-z0-9+/=]+", target_info)[0]
boot_id = re.search(r"(?m)^[0-9a-f]{8}(?:-[0-9a-f]+){4}$", target_info)[0]
source = terminal("jenkins")

setup = """
install -d -m 700 ~/.ssh
touch ~/.ssh/known_hosts
grep -qxF HOST_LINE ~/.ssh/known_hosts || printf '%s\n' HOST_LINE >> ~/.ssh/known_hosts
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes laborant@target whoami
""".replace("HOST_LINE", shlex.quote("target " + host_key))
setup = setup.replace("printf '%s\n'", "printf '%s\\n'")
cred_present = js(jenkins, 'JSON.stringify((await fetch("/credentials/store/system/domain/_/credential/target-ssh/api/json")).ok)')
unit = re.search(r"(sudo tee /etc/systemd/system/main.service .*?\nUNIT)\n", readme, re.S)[1]
if not cred_present:
    setup += "test -f ~/.ssh/jenkins || ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/jenkins\ncat ~/.ssh/jenkins.pub\n"
info = shell(source, setup)
if not cred_present:
    deploy_key = shlex.quote(re.search(r"(?m)^ssh-ed25519 [A-Za-z0-9+/=]+ [^\s]+", info)[0])
    unit = f"""chmod 600 ~/.ssh/authorized_keys
grep -qxF {deploy_key} ~/.ssh/authorized_keys || printf '\\n%s\\n' {deploy_key} >> ~/.ssh/authorized_keys
""" + unit
shell(target, unit + "\nsudo -n systemctl daemon-reload\nsudo -n systemctl enable main.service")
if not cred_present:
    shell(source, CREDENTIAL_SETUP)
else:
    shell(source, """sudo -n install -d -m 700 -o jenkins -g jenkins /var/lib/jenkins/.ssh
sudo -n install -m 600 -o jenkins -g jenkins ~/.ssh/known_hosts /var/lib/jenkins/.ssh/known_hosts""")
mark("ssh_and_systemd_ready", reused_credential=cred_present)

def config():
    return js(jenkins, '''const r=await fetch("/job/myapp/config.xml");JSON.stringify(r.ok?await r.text():null)''')

root = ET.fromstring(wait(config))
root.remove(root.find("definition"))
definition = ET.SubElement(root, "definition", {"class":"org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition"})
pipeline = subprocess.check_output(["git","show",f"origin/{branch}:Jenkinsfile"], text=True)
pipeline = re.sub(r"    triggers \{.*?\n    \}", "    options {\n        skipDefaultCheckout()\n        disableConcurrentBuilds()\n    }", pipeline, count=1, flags=re.S)
checkout = f"        stage('Checkout') {{ steps {{ git branch: '{branch}', url: '{repo}' }} }}\n"
pipeline = pipeline.replace("    stages {\n", "    stages {\n" + checkout)
pos = pipeline.rfind("    }")
stage = readme.split(chr(96)*3 + "groovy\n")[1].split(chr(96)*3)[0]
pipeline = pipeline[:pos] + stage + pipeline[pos:]
ET.SubElement(definition, "script").text = pipeline
ET.SubElement(definition, "sandbox").text = "true"
build_post("/job/myapp/config.xml", ET.tostring(root, encoding="unicode"), "application/xml")
build_post("/job/myapp/build")
mark("deploy_queued")

def completed():
    return js(jenkins, '''const r=await fetch("/job/myapp/lastBuild/api/json?tree=number,result,building,duration,timestamp");const b=r.ok?await r.json():null;JSON.stringify(b?.result?b:null)''')

result = wait(completed, 60)
console = js(jenkins, 'JSON.stringify(await (await fetch("/job/myapp/lastBuild/consoleText")).text())')
(out / "jenkins.log").write_text(console)
if result["result"] != "SUCCESS" or "Service restarted and running binary matches the build." not in console:
    raise RuntimeError(console[-4500:])
mark("deploy_verified", build=result)

shell(target, "sudo -n systemd-run --on-active=3s --unit=verify-lab-reboot /usr/bin/systemctl reboot")
check = f"""
for attempt in $(seq 1 30); do
    if ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=1 laborant@target 'set -eu
        id=$(cat /proc/sys/kernel/random/boot_id)
        test "$id" != "{boot_id}"
        echo "$id"
        systemctl is-enabled main.service
        systemctl is-active main.service
        curl -fsS http://localhost:4444/
    ' 2>/dev/null; then
        exit 0
    fi
    sleep 1
done
exit 1
"""
reboot = shell(source, check, 40)
(out / "reboot.log").write_text(reboot + "\n")
mark("reboot_verified", previous_boot_id=boot_id)
browser("click", wait(lambda: control("App")), tab=lab)
for tid in reversed(opened):
    browser("close-tab", tab=tid)
