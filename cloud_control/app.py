"""Small, private web control panel for the Google Colab CLI.

Run only in a private Codespaces port-forward. Set SEYKOKO_DASHBOARD_TOKEN
in the Codespace environment before starting the server.
"""
from __future__ import annotations

import hmac
import os
import re
import subprocess
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Seykoko Cloud Control")
SESSION_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}$")
GPU_TYPES = {"T4", "L4", "G4", "A100", "H100"}


def require_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.environ.get("SEYKOKO_DASHBOARD_TOKEN", "")
    if len(expected) < 32:
        raise HTTPException(status_code=503, detail="Dashboard token is not configured.")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid dashboard token.")


def run_colab(args: list[str], *, input_text: str | None = None, timeout: int = 240) -> dict:
    try:
        result = subprocess.run(
            ["colab", *args],
            input=input_text,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Colab CLI is not installed in this Codespace.")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Colab command timed out.")
    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "stdout": result.stdout[-12000:],
        "stderr": result.stderr[-6000:],
    }


def valid_session(name: str) -> str:
    if not SESSION_RE.fullmatch(name):
        raise HTTPException(status_code=422, detail="Invalid session name.")
    return name


class NewSession(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    gpu: Literal["T4", "L4", "G4", "A100", "H100"] = "T4"


class SessionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=32)


class ExecRequest(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    code: str = Field(min_length=1, max_length=20000)


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML


@app.get("/api/health")
def health(_: None = Depends(require_token)):
    return {"ok": True, "service": "Seykoko Cloud Control"}


@app.get("/api/sessions")
def sessions(_: None = Depends(require_token)):
    return run_colab(["sessions"])


@app.get("/api/status/{name}")
def status(name: str, _: None = Depends(require_token)):
    return run_colab(["status", "-s", valid_session(name)])


@app.post("/api/sessions")
def create_session(body: NewSession, _: None = Depends(require_token)):
    name = valid_session(body.name)
    return run_colab(["new", "-s", name, "--gpu", body.gpu], timeout=300)


@app.post("/api/stop")
def stop_session(body: SessionRequest, _: None = Depends(require_token)):
    return run_colab(["stop", "-s", valid_session(body.name)], timeout=180)


@app.post("/api/exec")
def execute(body: ExecRequest, _: None = Depends(require_token)):
    name = valid_session(body.name)
    return run_colab(["exec", "-s", name], input_text=body.code, timeout=1800)


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Seykoko Cloud Control</title>
<style>
:root{color-scheme:dark;font-family:system-ui,-apple-system,sans-serif;background:#10131a;color:#eef2ff}
body{margin:0 auto;padding:22px;max-width:760px}h1{font-size:25px;margin-bottom:4px}
.sub{color:#aab4c8;margin-top:0}.card{background:#1a2030;border:1px solid #30394d;border-radius:14px;padding:16px;margin:14px 0}
label{display:block;margin:10px 0 6px;color:#c5cee0}input,select,textarea{box-sizing:border-box;width:100%;padding:12px;border-radius:9px;border:1px solid #46516a;background:#101725;color:#fff;font:inherit}
textarea{min-height:130px;resize:vertical}button{padding:11px 14px;border:0;border-radius:9px;background:#4778e8;color:white;font-weight:650;margin:8px 6px 0 0}
button.secondary{background:#39445b}button.danger{background:#a83f4a}button:disabled{opacity:.5}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1019;border-radius:9px;padding:12px;min-height:48px}
.small{font-size:13px;color:#aab4c8}.row{display:flex;gap:10px;flex-wrap:wrap}.row>*{flex:1;min-width:130px}
</style></head>
<body>
<h1>☁️ Seykoko Cloud Control</h1><p class="sub">Control your Google Colab CLI sessions from iPhone.</p>
<section class="card">
<label>Dashboard access token</label><input id="token" type="password" autocomplete="off" placeholder="Paste your Codespace token">
<p class="small">Kept only in this page's memory. Never share this token.</p>
<button onclick="connect()">Connect</button><span id="connection" class="small">Not connected</span>
</section>
<section class="card">
<h3>GPU session</h3>
<div class="row"><div><label>Session name</label><input id="name" value="seykoko"></div>
<div><label>GPU type</label><select id="gpu"><option>T4</option><option>L4</option><option>G4</option><option>A100</option><option>H100</option></select></div></div>
<button onclick="createSession()">Create GPU session</button><button class="secondary" onclick="getStatus()">Check status</button><button class="secondary" onclick="listSessions()">List sessions</button><button class="danger" onclick="stopSession()">Stop session</button>
</section>
<section class="card">
<h3>Run Python on Colab</h3><label>Python code</label>
<textarea id="code">import torch
print("CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))</textarea>
<button onclick="executeCode()">Run on Colab</button>
</section>
<section class="card"><h3>Output</h3><pre id="output">Connect with your token to begin.</pre></section>
<script>
let bearer = "";
const $ = id => document.getElementById(id);
function show(v){$("output").textContent=typeof v==="string"?v:JSON.stringify(v,null,2)}
async function api(path,method="GET",body=null){
  const res=await fetch(path,{method,headers:{"Authorization":"Bearer "+bearer,"Content-Type":"application/json"},body:body?JSON.stringify(body):null});
  const data=await res.json().catch(()=>({detail:"Unexpected server response"}));
  if(!res.ok) throw new Error(data.detail||("HTTP "+res.status));
  show(data);return data;
}
async function connect(){bearer=$("token").value.trim();try{await api("/api/health");$("connection").textContent=" • Connected";}catch(e){bearer="";$("connection").textContent=" • "+e.message;}}
async function act(fn){try{await fn()}catch(e){show("Error: "+e.message)}}
function createSession(){act(()=>api("/api/sessions","POST",{name:$("name").value,gpu:$("gpu").value}))}
function getStatus(){act(()=>api("/api/status/"+encodeURIComponent($("name").value)))}
function listSessions(){act(()=>api("/api/sessions"))}
function stopSession(){if(confirm("Stop this Colab session and release its resources?"))act(()=>api("/api/stop","POST",{name:$("name").value}))}
function executeCode(){act(()=>api("/api/exec","POST",{name:$("name").value,code:$("code").value}))}
</script></body></html>"""
