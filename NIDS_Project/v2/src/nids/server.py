"""Local server for the lab mode: the website plus a set-up that really retrains. Reachable from this PC only.

python server.py     then open http://127.0.0.1:8017

GET  /api/health     what this server can do
POST /api/setup      {"labels": 200} or {"labels": 2000}: starts one set-up in the background (202), 409 if one is running
GET  /api/setup      its progress, then the scores before and after on validation flows
GET  /api/rules, /api/drift     saved results of the counting rules and of the network check
"""
import mimetypes
import threading
import time
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from base import CFG, RES, SITE, SPLIT, load

for kind, ends in {"text/javascript": (".js", ".mjs"), "application/json": (".json",), "text/css": (".css",), "image/svg+xml": (".svg",), "font/woff2": (".woff2",), "application/octet-stream": (".bin",)}.items():
    for e in ends:   # the Windows registry can hold wrong types, and browsers refuse modules with a wrong type
        mimetypes.add_type(kind, e)

HOST, PORT = CFG["server"]["host"], CFG["server"]["port"]
HERE = f"{HOST}:{PORT}"
app = FastAPI(title="NIDS lab", docs_url=None, redoc_url=None, openapi_url=None)
job, lock, thread = {"state": "idle"}, threading.Lock(), None


@app.middleware("http")
async def only_us(request: Request, call_next):
    """The Host check stops foreign names that point to this PC; the Origin check stops other sites from posting."""
    if request.headers.get("host") != HERE:
        return JSONResponse({"detail": f"open http://{HERE}"}, 403)
    if request.method not in ("GET", "HEAD") and request.headers.get("origin") != f"http://{HERE}":
        return JSONResponse({"detail": "only the page on this server may do that"}, 403)
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-cache"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


class Ask(BaseModel):
    labels: Literal[200, 2000]


def work(n):
    """Imports here, so that the page opens at once and memory is used only when needed."""
    from detector import load_model
    from setup_site import set_up

    def tell(step, share):
        job.update(step=step, progress=share)
    return set_up(n, load_model("home")[0], tell)[1]


def runner(n):
    begun = time.time()
    try:
        r = work(n)
        job.update(state="done", progress=1, step="finished", result=r)
    except Exception as e:
        job.update(state="failed", error=f"{type(e).__name__}: {e}")
    job["seconds"] = round(time.time() - begun, 1)


@app.get("/api/health")
def health():
    return {"mode": "lab", "split": SPLIT, "extras": ["setup", "rules", "drift"], "labels": [200, 2000], "setup": progress()["state"]}


@app.post("/api/setup", status_code=202)
def start(ask: Ask):
    global thread
    with lock:
        if job["state"] == "running":
            raise HTTPException(409, "a set-up is already running")
        job.clear()
        job.update(state="running", labels=ask.labels, step="starting", progress=0, started=time.time())
    thread = threading.Thread(target=runner, args=(ask.labels,), daemon=True)
    thread.start()
    return dict(job)


@app.get("/api/setup")
def progress():
    with lock:
        d = dict(job)
    if d["state"] == "running":
        d["seconds"] = round(time.time() - d["started"], 1)
    return d


@app.get("/api/{name}")
def outcome(name: Literal["rules", "drift"]):
    p = RES / f"{name}.json"
    if not p.exists():
        raise HTTPException(404, "not measured yet")
    return load(p)


app.mount("/", StaticFiles(directory=SITE, html=True, check_dir=False))

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning", access_log=False)
