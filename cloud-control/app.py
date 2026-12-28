import os, subprocess, threading
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

TOKEN = os.environ.get("DASHBOARD_TOKEN", "")
KEYRING_PASSWORD = os.environ.get("KEYRING_CRYPTFILE_PASSWORD", "")
if len(TOKEN) < 24:
    raise RuntimeError("Set DASHBOARD_TOKEN to a random secret of at least 24 characters")
if len(KEYRING_PASSWORD) < 24:
    raise RuntimeError("Set KEYRING_CRYPTFILE_PASSWORD to a separate random secret of at least 24 characters")

KEYRING_PATH = Path(os.environ.get("KEYRING_CRYPTFILE_PATH", "/data/colab-keyring.cfg"))
KEYRING_PATH.parent.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Seykoko Cloud Control", docs_url=None, redoc_url=None)
auth_proc = None
_auth_output = []
auth_lock = threading.Lock()

class CreateSession(BaseModel):
    gpu: str = "T4"
    name: str = "seykoko"

class AuthCode(BaseModel):
    code: str

def guard(x_dashboard_token: str | None):
    if not x_dashboard_token or x_dashboard_token != TOKEN:
        raise HTTPException(401, "Invalid dashboard token")

def run_colab(args, timeout=90):
    try:
        p = subprocess.run(["colab", *args], text=True, capture_output=True, timeout=timeout, cwd="/app")
        return {"ok": p.returncode == 0, "output": (p.stdout + p.stderr)[-12000:], "code": p.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "output": "Command timed out; check the session state.", "code": 124}

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("/app/index.html").read_text()

@app.get("/api/health")
def health(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    return {"ok": True, "service": "Seykoko Cloud Control"}

@app.post("/api/auth/start")
def auth_start(x_dashboard_token: str | None = Header(default=None)):
    global auth_proc, _auth_output
    guard(x_dashboard_token)
    with auth_lock:
        if auth_proc and auth_proc.poll() is None:
            raise HTTPException(409, "Authentication is already running")
        _auth_output = []
        env = os.environ.copy()
        env["KEYRING_CRYPTFILE_PASSWORD"] = KEYRING_PASSWORD
        auth_proc = subprocess.Popen(["colab", "sessions"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, cwd="/app", env=env)
        def reader(proc):
            for line in proc.stdout:
                with auth_lock:
                    _auth_output.append(line.rstrip())
                    del _auth_output[:-80]
        threading.Thread(target=reader, args=(auth_proc,), daemon=True).start()
    return {"ok": True, "message": "Open the Google authorization URL shown in Auth status, approve access, then paste the one-time code here."}

@app.get("/api/auth/status")
def auth_status(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    with auth_lock:
        return {"running": bool(auth_proc and auth_proc.poll() is None), "output": _auth_output[-30:]}

@app.post("/api/auth/code")
def auth_code(body: AuthCode, x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    with auth_lock:
        if not auth_proc or auth_proc.poll() is not None or not auth_proc.stdin:
            raise HTTPException(409, "Start authentication first")
        auth_proc.stdin.write(body.code.strip() + "\\n")
        auth_proc.stdin.flush()
    return {"ok": True, "message": "Code submitted; refresh Auth status."}

@app.get("/api/sessions")
def sessions(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    return run_colab(["sessions"])

@app.get("/api/usage")
def usage(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    return run_colab(["usage"])

@app.post("/api/sessions")
def create(body: CreateSession, x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    gpu = body.gpu.upper()
    if gpu not in {"T4", "L4", "G4", "A100", "H100"}:
        raise HTTPException(400, "Unsupported GPU type")
    name = "".join(c for c in body.name if c.isalnum() or c in "-_")[:32]
    if not name:
        raise HTTPException(400, "Invalid session name")
    return run_colab(["new", "-s", name, "--gpu", gpu], timeout=180)

@app.get("/api/status")
def status(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    return run_colab(["status"])

@app.post("/api/stop")
def stop(x_dashboard_token: str | None = Header(default=None)):
    guard(x_dashboard_token)
    return run_colab(["stop"])
