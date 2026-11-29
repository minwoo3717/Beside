"""Beside inference service — FastAPI stub (internal API, called only by the Spring real worker).

[구현됨] request/response schemas, GET /healthz, passthrough mode (BESIDE_SAMPLE_GLB) for wiring tests,
         AnimalLift inference (animallift_runner.py) + OBJ/PNG -> GLB via tools/convert_asset.py.

Model mode (set BESIDE_ANIMALLIFT_DIR, run in the AnimalLift Python env):
    BESIDE_ANIMALLIFT_DIR=C:/beside/AnimalLift uvicorn app:app --host 127.0.0.1 --port 8001
  optional: BESIDE_ANIMALLIFT_CKPT (default <dir>/ckpt/latest.pt), BESIDE_DEVICE (cuda), BESIDE_NFE, BESIDE_CFG_SCALE,
            BESIDE_WORK_DIR (default ./work), BESIDE_VAE_LOCAL_PATH
  Spring on Windows, this service in WSL2 Ubuntu: BESIDE_PATH_MAP='C:\\=/mnt/c/' and BESIDE_WORK_DIR=/mnt/c/beside/work
  rigging: BESIDE_RIG_TEMPLATE=<rigged template .glb> -> skeleton + Idle/Walk/Sit/TailWag/HeadTilt on every result
  fur maps (GLB_SPEC §4.1): on by default; BESIDE_EMBED_HAIR=0 leaves them out of the GLB (no extras.beside)
  converter extras, opt-in (default off: the GLB stays as GLB_SPEC §4/§4.1 describe, tools/convert_asset.py docstring):
            BESIDE_HAIR_META=<AnimalLift>/assets/hair_map_meta_uvanchor.npz (fur maps from guide texels, bare nose/pads),
            BESIDE_PAD_TEXTURE=1 (uv.png green background filled; the rigged GLB then gets texture_padded.png too)
  swapping the model (no Spring/Unity change):
            BESIDE_MODEL_DIR (alias of BESIDE_ANIMALLIFT_DIR), BESIDE_MODEL_NAME (modelVersion label, default animallift-baseline),
            BESIDE_RUNNER (module:Class, default animallift_runner:AnimalLiftRunner), BESIDE_FORWARD_AXIS (+x for SMAL/AnimalLift)
  The model loads in the background at startup; /healthz modelLoaded turns true when ready, /infer answers 503 until then.
  A load that fails is not retried: /healthz loadError names it until the service is restarted.

Run (GPU PC; Spring runs on the same host, so 127.0.0.1 is enough — scripts/run_real.ps1 does this):
    pip install -r requirements.txt
    uvicorn app:app --host 127.0.0.1 --port 8001
Passthrough (no model yet, returns a fixed sample GLB so Spring's real worker can be integrated first):
    BESIDE_SAMPLE_GLB=/path/to/sample.glb uvicorn app:app --host 127.0.0.1 --port 8001
  load-test knobs (passthrough only, read per request, all unset = the instant answer above; README '패스스루 부하 설정'):
            BESIDE_PASSTHROUGH_DELAY_MS + _JITTER_MS (simulated generation time), _SLOTS (concurrent generations, default 1),
            _FAIL_RATE (0..1) / _FAIL_TOKEN (photo name substring) -> 500 INFERENCE_FAILED, _SLOW_TOKEN + _SLOW_MS

Two transfer modes (README '전송 모드', docs/CONTRACT.md 6.1):
  path   POST /infer with absolute paths (Spring on the same PC or a shared volume).
  upload POST /infer/upload with the photo files, GET /artifacts/{jobId}/base.glb, DELETE /artifacts/{jobId}
         (Spring on a cloud VM, this service on the GPU PC over Tailscale: no shared disk).
  BESIDE_INFERENCE_TOKEN=<secret>: /infer, /infer/upload and /artifacts/* then need the X-Inference-Token header
         (401 otherwise); /healthz stays open. Set it whenever the service listens beyond 127.0.0.1.
  GET /healthz also answers tokenOk (only when X-Inference-Token is sent: would /infer take it) and busyForMs (age
         of the oldest predict / simulated generation still running, 0 when idle) for Spring's monitor alerts, and
         loadError (why the model failed to load, one short line without paths; null while loading or loaded),
         and instanceId (random per process start: a new value means this service restarted, failure drill FD16b),
         and codeCommit (2026-11-28: the git commit this process started from, BESIDE_CODE_COMMIT or git rev-parse
         HEAD at startup, null when unknown; the demo Pod silently starts an older commit when its fetch fails).
  DELETE /artifacts/{jobId} also cancels a run of that job still on this machine (Spring gave up on it): the run
         stops at its next step and removes whatever it wrote after the DELETE (README 'DELETE /artifacts/{jobId}').
  BESIDE_WORK_SWEEP_MINUTES=<N> (default unset = off): at startup and every min(N, 10) minutes, remove
         {WORK_DIR}/<jobId> folders untouched for N minutes that no run is using (leftovers of a killed service).

Logs (README '로그', 2026-11-26): stderr, "<UTC time> <LEVEL> <logger> <message>", INFO and up. Every job request
(/infer, /infer/upload, /artifacts/*) gets an INFO "request ..." line, every failure answer a WARNING (or the ERROR
with the traceback where one is logged), and every line logged while a request runs ends with "rid=<X-Request-Id>
trace=<trace id of traceparent>" when Spring sent them (docs/CONTRACT.md §6). The token is never logged.

Spans (2026-11-27, off unless BESIDE_OTLP_URL is set; start_pod.sh sets it with BESIDE_TELEMETRY_VM): every job request
that passed the token check is a SERVER span named by its route ("POST /infer/upload", "GET /artifacts/{jobId}/{name}")
under the traceparent Spring sent, with children beside.inference.save-photos / lock-wait / predict / convert / rig /
simulate (passthrough knobs). OTLP/JSON to the VM's Alloy -> Tempo through BESIDE_TELEMETRY_PROXY, from a background
thread (otlp_spans.py); flags 00 records nothing. A request the token check refused (401) has no span.
"""
from __future__ import annotations

import contextlib
import contextvars
import errno
import hmac
import itertools
import json
import logging
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, ValidationError

import otlp_spans

SAMPLE_GLB = os.environ.get("BESIDE_SAMPLE_GLB")  # passthrough mode when set
ANIMALLIFT_DIR = os.environ.get("BESIDE_MODEL_DIR") or os.environ.get("BESIDE_ANIMALLIFT_DIR")  # model mode when set
# Swappable model: "module:Class" implementing the runner interface (see RUNNER_INTERFACE in animallift_runner.py).
RUNNER_SPEC = os.environ.get("BESIDE_RUNNER", "animallift_runner:AnimalLiftRunner")
MODEL_NAME = os.environ.get("BESIDE_MODEL_NAME", "animallift-baseline")      # goes into modelVersion / job_runs
FORWARD_AXIS = os.environ.get("BESIDE_FORWARD_AXIS", "+x")                   # head axis of the model's OBJ output
# Optional: rigged template GLB (SMAL-derived, keep out of git). When set, every result gets its skeleton + clips
# (tools/rig_transfer.py). If the transfer fails or the rigged GLB is over the GLB_SPEC §1 size limit, the static GLB
# is delivered, the job does not fail.
RIG_TEMPLATE = os.environ.get("BESIDE_RIG_TEMPLATE")
# Fur maps inside the GLB (GLB_SPEC §4.1) whenever the model writes hair.npz; "0" turns them off (the app then draws
# no server fur). Off-switch for a device problem without changing the Pod's code (GLB_SPEC §4.1 '알려진 점').
EMBED_HAIR = (os.environ.get("BESIDE_EMBED_HAIR") or "1").strip() != "0"
# Opt-in converter extras from the branch Unity (2d2e235); unset = convert's defaults, so the GLB does not change.
HAIR_META = (os.environ.get("BESIDE_HAIR_META") or "").strip() or None
PAD_TEXTURE = (os.environ.get("BESIDE_PAD_TEXTURE") or "").strip() == "1"

# Spring on Windows + this service in WSL2 Ubuntu on the same PC: translate paths both ways.
#   BESIDE_PATH_MAP="C:\\=/mnt/c/"   (several pairs separated by ';')
# imagePaths from Spring "C:\beside\...\x.jpg" -> "/mnt/c/beside/.../x.jpg"; glbPath back to "C:\...".
PATH_MAP = [tuple(pair.split("=", 1)) for pair in os.environ.get("BESIDE_PATH_MAP", "").split(";") if "=" in pair]


def _to_local(path: str) -> str:
    for win, nix in PATH_MAP:
        if path.lower().startswith(win.lower()):
            return nix + path[len(win):].replace("\\", "/")
    return path


def _to_remote(path: str) -> str:
    for win, nix in PATH_MAP:
        if path.startswith(nix):
            return win + path[len(nix):].replace("/", "\\")
    return path
WORK_DIR = pathlib.Path(os.environ.get("BESIDE_WORK_DIR", "work")).resolve()
# Shared secret for /infer, /infer/upload and /artifacts/* (header X-Inference-Token). Unset or empty: no check.
# Surrounding whitespace is dropped, as Spring does with inference.token, so a stray newline in an env file still matches.
INFERENCE_TOKEN = (os.environ.get("BESIDE_INFERENCE_TOKEN") or "").strip() or None
JOB_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")   # both modes: jobId names a folder under WORK_DIR
ARTIFACTS = frozenset({"base.glb"})             # files GET /artifacts/{jobId}/{name} may serve
MAX_PHOTOS = 10
MODEL = None             # AnimalLiftRunner, loaded once in the background at startup
MODEL_ERROR: Optional[str] = None       # a failed load, in full: /infer's 503 message (behind the token) and the log
MODEL_LOAD_ERROR: Optional[str] = None  # the same, short and without paths or the token: the open /healthz loadError
LOAD_ERROR_MAX = 200                    # characters of loadError
# Anything with a slash or backslash (POSIX, Windows, relative paths) up to a space or quote: where files are stays in
# the log, /healthz (open) says only what went wrong.
_PATHISH = re.compile(r"""(?:[A-Za-z]:|[\w.~-]+)?[\\/][^\s'"]*""")
MODEL_LOCK = threading.Lock()  # one GPU job at a time (Spring also limits to inference.max-concurrency=1)
# /healthz instanceId: new at every process start. Spring gives up on a request still in flight to an earlier
# instance (a stopped and restarted Pod never answers it, failure drill FD16b) instead of waiting out its timeout.
INSTANCE_ID = uuid.uuid4().hex[:12]
# /healthz codeCommit (2026-11-28): the commit this process started from, set once at startup (_code_commit). The demo
# Pod's start command fetches, then checks out the frozen tag; a failed fetch starts the volume's older commit silently.
CODE_COMMIT_FORMAT = re.compile(r"[0-9a-fA-F]{7,40}")
GIT_TIMEOUT_S = 2
CODE_COMMIT: Optional[str] = None

log = logging.getLogger("beside.inference")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))   # convert_asset.py


# --------------------------------------------------------------------------- logging (README '로그')
# Before 2026-11-26 no logger here had a handler: only WARNING and up reached stderr, through Python's last-resort
# handler (message only, no time, no level), so routine lines were logged as warnings and failure answers not at all.
# Now one stderr handler (the Pod's inference.log) for beside.* (INFO and up) and the converter's warnings:
#   2026-11-26T01:02:03.456Z WARNING beside.inference job <id>: 503 INFERENCE_UNAVAILABLE ... rid=<id>-1 trace=<32 hex>
# rid / trace: the X-Request-Id ("<jobId>-<attempt>") and the trace id of the W3C traceparent Spring sends with every job
# request (docs/CONTRACT.md §6), on every line these loggers write while that request runs. Spring logs the job run
# with jobId and attempt as separate fields and the same trace id (Tempo), so the two logs can be matched. Header values
# of another form are not logged (log injection). uvicorn's own access line keeps its format (no rid, query kept).
# beside.timing (BESIDE_REQUEST_TIMING) keeps its own message-only line: docs/perf parses that format.
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
REQUEST_ID_FORMAT = re.compile(r"[A-Za-z0-9._-]{1,128}")
# version-traceid-parentid-flags, lowercase hex; version ff and all-zero ids are invalid (W3C Trace Context)
TRACEPARENT_FORMAT = re.compile(r"(?!ff)[0-9a-f]{2}-(?!0{32})([0-9a-f]{32})-(?!0{16})[0-9a-f]{16}-[0-9a-f]{2}")
_REQUEST_ID: "contextvars.ContextVar[Optional[str]]" = contextvars.ContextVar("beside_request_id", default=None)
_TRACE_ID: "contextvars.ContextVar[Optional[str]]" = contextvars.ContextVar("beside_trace_id", default=None)


def _request_id_of(value: Optional[str]) -> Optional[str]:
    """X-Request-Id when it is plain ([A-Za-z0-9._-]{1,128}, what Spring sends), else None."""
    return value if value is not None and REQUEST_ID_FORMAT.fullmatch(value) else None


def _traceparent_of(value: Optional[str]) -> Optional[str]:
    """A valid W3C traceparent header as it was sent, else None."""
    return value if value is not None and TRACEPARENT_FORMAT.fullmatch(value) else None


def _trace_id_of(traceparent: Optional[str]) -> Optional[str]:
    return traceparent.split("-")[1] if traceparent else None


class _RequestContextFilter(logging.Filter):
    """Puts the running request's rid / trace on each record (request_id, trace_id; None outside a request). A value
    passed with extra= is kept (the token check logs before the request context is set)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = _REQUEST_ID.get()
        if not hasattr(record, "trace_id"):
            record.trace_id = _TRACE_ID.get()
        return True


class _LogFormatter(logging.Formatter):
    """LOG_FORMAT with the time in UTC (ISO 8601, ms, Z) and " rid=... trace=..." after the message when known."""

    def formatTime(self, record: logging.LogRecord, datefmt: Optional[str] = None) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + ".%03dZ" % record.msecs

    def formatMessage(self, record: logging.LogRecord) -> str:
        text = super().formatMessage(record)
        for key, value in (("rid", getattr(record, "request_id", None)), ("trace", getattr(record, "trace_id", None))):
            if value:
                text += f" {key}={value}"
        return text


REQUEST_CONTEXT = _RequestContextFilter()
LOG_HANDLER = logging.StreamHandler(sys.stderr)
LOG_HANDLER.setFormatter(_LogFormatter(LOG_FORMAT))
LOG_HANDLER.addFilter(REQUEST_CONTEXT)        # records of beside.* children and the converter
log.addFilter(REQUEST_CONTEXT)                # records of this logger carry it before any handler (tests read them)
logging.getLogger("beside").setLevel(logging.INFO)
for _name in ("beside", "convert_asset"):     # convert_asset keeps its own level (root's WARNING)
    _logger = logging.getLogger(_name)
    _logger.addHandler(LOG_HANDLER)
    _logger.propagate = False                 # one line each, also when a host configures the root logger

app = FastAPI(
    title="Beside Inference Service (internal)",
    version="0.1.0",
    description="Internal-only. Contract: generation/inference_service/README.md. Not called by Unity.",
)


def _needs_token(path: str) -> bool:
    return path == "/infer" or path.startswith("/infer/") or path == "/artifacts" or path.startswith("/artifacts/")


def _printable(text: str, limit: int = 200) -> str:
    """A request path or id as one log line: printable ASCII only (a decoded %0A would start a fake line), cut."""
    return re.sub(r"[^\x20-\x7e]", "?", text)[:limit]


def _header(scope, name: bytes) -> Optional[str]:
    for key, value in scope.get("headers") or ():
        if key == name:
            return value.decode("latin-1")
    return None


# Span names: the route, not the path (no job ids in names). Paths no route takes keep only their first segment.
_ROUTES = ((re.compile(r"/infer"), "/infer"), (re.compile(r"/infer/upload"), "/infer/upload"),
           (re.compile(r"/artifacts/[^/]+/[^/]+"), "/artifacts/{jobId}/{name}"),
           (re.compile(r"/artifacts/[^/]+"), "/artifacts/{jobId}"))


def _route_of(path: str) -> str:
    for pattern, route in _ROUTES:
        if pattern.fullmatch(path):
            return route
    return "/infer/*" if path.startswith("/infer") else "/artifacts/*"


class _RequestContext:
    """Pure ASGI middleware, inside the token check: rid / trace of the request for every line logged while it runs
    (contextvars follow FastAPI's thread pool), and one INFO line per job request (the paths the token guards):
    "request <METHOD> <path> client=<ip>:<port> traceparent=<header or ->" (+ rid / trace). /healthz gets no line:
    Spring polls it every 15 s. Neither the token nor the query string is logged.
    With span export on (otlp_spans), each job request is also a SERVER span: route, status code, rid; the endpoint adds
    jobId / attempt, and the steps of the run are its children. It ends when the answer has been handed on."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        traceparent = _traceparent_of(_header(scope, b"traceparent"))
        rid_token = _REQUEST_ID.set(_request_id_of(_header(scope, b"x-request-id")))
        trace_token = _TRACE_ID.set(_trace_id_of(traceparent))
        path = scope.get("path", "")
        method = scope.get("method", "-")
        span = otlp_spans.server_span(f"{method} {_route_of(path)}", traceparent) if _needs_token(path) else None
        span_token = otlp_spans.CURRENT.set(span)
        status = []

        async def send_recording_status(message):
            if message["type"] == "http.response.start":
                status.append(message["status"])
            await send(message)

        try:
            if _needs_token(path):
                client = scope.get("client") or ("-", "-")
                log.info("request %s %s client=%s:%s traceparent=%s", method, _printable(path),
                         client[0], client[1], traceparent or "-")
            if span is None:
                await self.app(scope, receive, send)
            else:
                span.set(**{"http.request.method": method, "http.route": _route_of(path),
                            "beside.request_id": _REQUEST_ID.get()})
                await self.app(scope, receive, send_recording_status)
        except BaseException as e:
            if span is not None:
                span.fail(otlp_spans.describe(e))
            raise
        finally:
            if span is not None:
                code = status[0] if status else 500   # an exception: Starlette answers 500 outside this layer
                span.set(**{"http.response.status_code": code})
                if code >= 500 and span.error is None:
                    span.fail(str(code))
                span.end()
            otlp_spans.CURRENT.reset(span_token)
            _TRACE_ID.reset(trace_token)
            _REQUEST_ID.reset(rid_token)


# Added before the token check below, so it runs inside it (and inside _RequestTiming): user middleware added later
# wraps what was added earlier.
app.add_middleware(_RequestContext)


def _span_job(job_id: str) -> None:
    """jobId on the request's span, and the attempt when X-Request-Id is Spring's "<jobId>-<attempt>"."""
    rid = _REQUEST_ID.get() or ""
    number = rid[len(job_id) + 1:] if rid.startswith(job_id + "-") else ""
    otlp_spans.current().set(jobId=_printable(job_id, 64), attempt=int(number) if number.isdigit() else None)


def _token_matches(given: str) -> bool:
    """True when /infer would take this X-Inference-Token value: no token configured (no check) or the same value
    (constant-time compare). The token check below and /healthz tokenOk both use it, so tokenOk predicts the 401."""
    if not INFERENCE_TOKEN:
        return True
    return hmac.compare_digest(given.encode("utf-8"), INFERENCE_TOKEN.encode("utf-8"))


@app.middleware("http")
async def _check_token(request: Request, call_next):
    """X-Inference-Token, checked before the body is read (an unauthenticated upload is never stored).

    The path is the one the router matches (scope["path"]), not request.url.path: that one is rebuilt from the Host
    header, so a Host such as "a?" or "a/b" would hide /artifacts/... from this check on older Starlette versions.
    """
    path = request.scope.get("path", "")
    if INFERENCE_TOKEN and _needs_token(path):
        if not _token_matches(request.headers.get("x-inference-token", "")):
            # Neither token (sent or expected) is logged; rid / trace come from the headers, the context is not set yet.
            traceparent = _traceparent_of(request.headers.get("traceparent"))
            log.warning("%s %s: 401 INFERENCE_UNAVAILABLE %s X-Inference-Token", request.method, _printable(path),
                        "wrong" if "x-inference-token" in request.headers else "missing",
                        extra={"request_id": _request_id_of(request.headers.get("x-request-id")),
                               "trace_id": _trace_id_of(traceparent)})
            return JSONResponse(
                status_code=401,
                content={"detail": {"code": "INFERENCE_UNAVAILABLE", "message": "missing or wrong X-Inference-Token"}},
            )
    return await call_next(request)


# --------------------------------------------------------------------------- per-request timing (load tests, opt-in)
# BESIDE_REQUEST_TIMING=1 writes one stderr line per HTTP request with the times this service can see. 2026-11-19
# load test round 3 (docs/perf/load/2026-11-19_vm-3rd.md section 4): with two jobs at once the response/GLB download
# after conversion grew from 1.9 s to 4.3~6.7 s; these lines say when this side answered and handed the bytes over,
# so the rest of Spring's time is the path (tailscaled, the tailnet, the VM). Off by default: no middleware, no output.
REQUEST_TIMING = (os.environ.get("BESIDE_REQUEST_TIMING") or "").strip() == "1"
timing_log = logging.getLogger("beside.timing")


class _RequestTiming:
    """Pure ASGI middleware, the outermost user middleware (inside Starlette's ServerErrorMiddleware), so it wraps the
    token check and sees the raw body chunks.

    One line per request: "timing <method> <path> <status> client=<ip>:<port> in=<request body bytes>
    body_ms=<last request body chunk received> start_ms=<response headers handed to the server> end_ms=<last response
    chunk handed to the server> gone_ms=<client disconnect seen> out=<response body bytes> err=<exception> at=<UTC
    arrival>". Times are ms from the arrival of the request (headers read); "-" when it did not happen: body_ms for a
    request without body bytes, start_ms/end_ms for an exception (status 500, sent by Starlette outside this layer).
    end_ms is when uvicorn took the last chunk, not when the bytes left the machine: on Linux a GLB of ~1.3 MB fits in
    the socket buffers (and on the Pod in the userspace tailscaled reading the loopback), so end_ms - start_ms is about
    0 there. The transfer time is Spring's: its receive end minus this line's arrival + end_ms. An answer finished after
    the client left is logged like a normal one (uvicorn drops it silently); uvicorn then writes no access-log line.
    On the Pod, client is 127.0.0.1:<port tailscaled opened>: the same port again means a reused tailnet connection."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        t0, wall = time.perf_counter(), time.time()
        rec = {"in": 0, "out": 0, "status": None, "body": None, "start": None, "end": None, "gone": None}

        async def timed_receive():
            message = await receive()
            if message["type"] == "http.request":
                chunk = len(message.get("body", b""))
                rec["in"] += chunk
                if chunk and not message.get("more_body", False) and rec["body"] is None:
                    rec["body"] = time.perf_counter()
            elif message["type"] == "http.disconnect" and rec["end"] is None and rec["gone"] is None:
                rec["gone"] = time.perf_counter()
            return message

        async def timed_send(message):
            if message["type"] == "http.response.start":
                rec["status"], rec["start"] = message["status"], time.perf_counter()
            elif message["type"] == "http.response.body":
                rec["out"] += len(message.get("body", b""))
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                rec["end"] = time.perf_counter()

        error = "-"
        try:
            await self.app(scope, timed_receive, timed_send)
        except BaseException as exc:   # logged, then raised unchanged (Starlette answers 500 outside this layer)
            error = type(exc).__name__
            raise
        finally:
            def ms(t):
                return "-" if t is None else f"{(t - t0) * 1000:.1f}"

            client = scope.get("client") or ("-", "-")
            status = rec["status"] or (500 if error != "-" else "-")
            at = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(wall)) + f".{int(wall % 1 * 1000):03d}Z"
            # The path is percent-decoded (%0A is a real newline, %20 a space) and this line is on by default on the Pod
            # (start_pod.sh): printable ASCII with no space, so it stays one line with the fields docs/perf parsers split
            path = _printable(scope.get("path", "-")).replace(" ", "?")
            timing_log.info("timing %s %s %s client=%s:%s in=%d body_ms=%s start_ms=%s end_ms=%s gone_ms=%s out=%d "
                            "err=%s at=%s", scope.get("method", "-"), path, status, client[0],
                            client[1], rec["in"], ms(rec["body"]), ms(rec["start"]), ms(rec["end"]), ms(rec["gone"]),
                            rec["out"], error, at)


if REQUEST_TIMING:
    _timing_handler = logging.StreamHandler(sys.stderr)
    _timing_handler.setFormatter(logging.Formatter("%(message)s"))
    timing_log.addHandler(_timing_handler)
    timing_log.setLevel(logging.INFO)
    timing_log.propagate = False
    app.add_middleware(_RequestTiming)   # added after _check_token, so it wraps it


def _short_load_error(e: BaseException) -> str:
    """/healthz loadError: '<ExceptionType>: <message>' on one line of at most LOAD_ERROR_MAX characters, every path
    replaced by <path> and the token by <token> (failure drill FD18: a wrong BESIDE_ANIMALLIFT_CKPT)."""
    try:
        message = str(e)
    except Exception:  # noqa: BLE001  a broken __str__ still leaves the type
        message = ""
    if INFERENCE_TOKEN:
        message = message.replace(INFERENCE_TOKEN, "<token>")
    message = " ".join(_PATHISH.sub("<path>", message).split())
    return (f"{type(e).__name__}: {message}" if message else type(e).__name__)[:LOAD_ERROR_MAX]


def _load_model() -> None:
    global MODEL, MODEL_ERROR, MODEL_LOAD_ERROR
    try:
        import importlib

        module_name, _, class_name = RUNNER_SPEC.partition(":")
        runner_cls = getattr(importlib.import_module(module_name), class_name)

        started = time.perf_counter()
        MODEL = runner_cls(
            ANIMALLIFT_DIR,
            model_name=MODEL_NAME,
            checkpoint=os.environ.get("BESIDE_ANIMALLIFT_CKPT") or None,
            device=os.environ.get("BESIDE_DEVICE", "cuda"),
            nfe=int(os.environ["BESIDE_NFE"]) if os.environ.get("BESIDE_NFE") else None,
            cfg_scale=float(os.environ["BESIDE_CFG_SCALE"]) if os.environ.get("BESIDE_CFG_SCALE") else None,
            vae_local_path=os.environ.get("BESIDE_VAE_LOCAL_PATH") or None,
        )
        log.info("model loaded in %.1fs on %s (%s via %s)", time.perf_counter() - started, MODEL.device, MODEL.version, RUNNER_SPEC)
    except Exception as e:  # noqa: BLE001  keep serving /healthz so the problem is visible
        MODEL_ERROR = f"{type(e).__name__}: {e}"
        MODEL_LOAD_ERROR = _short_load_error(e)
        log.exception("model failed to load (%s)", RUNNER_SPEC)


def _code_commit() -> Optional[str]:
    """/healthz codeCommit, lowercase: BESIDE_CODE_COMMIT when it is 7-40 hex characters, else git rev-parse HEAD of
    the checkout holding this file; None when that fails too. Logs one line, without paths and without an ignored value."""
    given = (os.environ.get("BESIDE_CODE_COMMIT") or "").strip()
    if CODE_COMMIT_FORMAT.fullmatch(given):
        log.info("code commit %s (BESIDE_CODE_COMMIT)", given.lower())
        return given.lower()
    note = "; BESIDE_CODE_COMMIT ignored: not 7-40 hex characters" if given else ""
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(pathlib.Path(__file__).resolve().parent),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=GIT_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        failure = f"timed out after {GIT_TIMEOUT_S} s"
    except (OSError, subprocess.SubprocessError) as e:   # no git on PATH
        failure = type(e).__name__
    else:
        head = (done.stdout or "").strip()
        if done.returncode == 0 and CODE_COMMIT_FORMAT.fullmatch(head):
            log.info("code commit %s (git rev-parse HEAD%s)", head.lower(), note)
            return head.lower()
        failure = f"exit {done.returncode}" if done.returncode else "not a commit id"
    log.warning("code commit unknown (git rev-parse HEAD: %s%s)", failure, note)
    return None


@app.on_event("startup")
def _startup() -> None:
    global CODE_COMMIT
    CODE_COMMIT = _code_commit()
    if otlp_spans.EXPORTER is not None:
        log.info("spans on: OTLP/JSON to %s (proxy %s, deployment.environment %s)", otlp_spans.EXPORTER.url,
                 otlp_spans.EXPORTER.proxy or "none", otlp_spans.EXPORTER.environment)
    if ANIMALLIFT_DIR and not SAMPLE_GLB:
        threading.Thread(target=_load_model, name="animallift-load", daemon=True).start()
    minutes = _sweep_minutes()
    if minutes > 0:
        threading.Thread(target=_sweep_loop, args=(minutes,), name="work-sweep", daemon=True).start()


# --------------------------------------------------------------------------- schemas (contract v0)


class InferOptions(BaseModel):
    hair: bool = Field(default=False, description="Accepted and ignored; Spring always sends false. Kept for the shape "
                       "of this internal contract: the hair variant ({jobId}/hair.glb) left API v1 (REVIEW_CHECKLIST #4, "
                       "2026-11-21) and is not planned. The shell fur maps go inside base.glb (extras.beside, GLB_SPEC 4.1) whenever the model writes "
                       "hair.npz (AnimalLift: every job), whatever this flag")


class InferRequest(BaseModel):
    # Same pattern as upload mode: _run builds WORK_DIR / jobId, and '../x' or an absolute id would leave WORK_DIR.
    jobId: str = Field(..., pattern=JOB_ID.pattern,
                       description="Spring job id ([A-Za-z0-9-]{1,64}); names {WORK_DIR}/{jobId}, used in logs")
    imagePaths: List[str] = Field(..., min_length=1, max_length=10, description="Absolute paths readable by this service")
    options: InferOptions = Field(default_factory=InferOptions)


class InferMetrics(BaseModel):
    """Names are fixed by docs/METRICS.md section 2."""

    inferMs: Optional[int] = None
    gpuPeakMB: Optional[int] = None
    modelParams: Optional[int] = None
    outputVertices: Optional[int] = None
    outputTriangles: Optional[int] = None
    convertMs: Optional[int] = None


class InferResponse(BaseModel):
    glbPath: str = Field(..., description="Absolute path of {jobId}/base.glb (same host as Spring, which copies it to storage/results/{jobId}/base.glb)")
    hairGlbPath: Optional[str] = Field(default=None, description="Always null, kept for the shape of this internal "
                                       "contract: no hair variant GLB is made (REVIEW_CHECKLIST #4, 2026-11-21); the "
                                       "fur maps are inside base.glb (extras.beside)")
    metrics: InferMetrics
    passthrough: bool = Field(default=False, description="True when the sample GLB was returned instead of a real result")
    modelVersion: Optional[str] = Field(
        default=None,
        description="Model/weights that produced the GLB, e.g. animallift-baseline@<commit>. Optional (contract v0 addition, "
        "2026-10-06); None in passthrough. Spring stores it per run (job_runs.model_version) to tell baseline from improved models.",
    )


class InferUploadRequest(BaseModel):
    """The `request` part of POST /infer/upload; the photos come as file parts."""

    jobId: str = Field(..., pattern=JOB_ID.pattern, description="Spring job id ([A-Za-z0-9-]{1,64}); names {WORK_DIR}/{jobId}")
    options: InferOptions = Field(default_factory=InferOptions)


class InferUploadResponse(InferResponse):
    glbUrl: str = Field(..., description="GLB path relative to this service, /artifacts/{jobId}/base.glb; Spring GETs it from its inference.base-url")


class HealthResponse(BaseModel):
    status: str
    device: str
    modelLoaded: bool
    passthrough: bool
    # Additions of 2026-11-20 (docs/CONTRACT.md section 6): Spring's InferenceHealthMonitor alerts on them.
    tokenOk: Optional[bool] = Field(
        default=None,
        description="Only when the request carries X-Inference-Token: whether /infer would take it (true also when "
        "the service checks no token). null without the header. /healthz itself never answers 401.",
    )
    busyForMs: int = Field(
        default=0,
        description="ms since the oldest model predict or passthrough simulated generation still running began; "
        "0 when none runs. Waiting for MODEL_LOCK or a passthrough slot does not count.",
    )
    # Addition of 2026-11-20 (failure drill FD18): tells a failed model load from one still loading.
    loadError: Optional[str] = Field(
        default=None,
        description="Why the model failed to load: exception type and a short one-line message, paths and the token "
        "left out (the full text is in the service log). null while it loads, once it is loaded, in passthrough and "
        "with no model configured. modelLoaded stays false and status ok, as before; the service does not retry.",
    )
    # Addition of 2026-11-20 (failure drill FD16b): which process answered.
    instanceId: str = Field(
        default="",
        description="Random id of this service process, new at every start (12 hex characters). A request Spring sent "
        "to an earlier instance will never be answered: Spring then gives up on it instead of waiting out its timeout.",
    )
    # Addition of API v1.2 (review/api-v1.1 merged 2026-11-21): which model a failed run belongs to.
    modelVersion: Optional[str] = Field(
        default=None,
        description="Version of the loaded model, as /infer reports it for a run whose rigging did not succeed: never "
        "+rig, which /infer adds only when that job's rigging succeeded (REVIEW_CHECKLIST #18). None while no model is "
        "loaded. Spring records it on failed runs so job_runs can tell which model a failure belongs to.",
    )
    # Addition of 2026-11-28 (demo freeze): which commit the service runs.
    codeCommit: Optional[str] = Field(
        default=None,
        description="Git commit this service process started from, lowercase hex: BESIDE_CODE_COMMIT when it is 7-40 "
        "hex characters, else git rev-parse HEAD of the checkout holding app.py, looked up once at startup (2 s "
        "timeout). null when neither works (no git, not a checkout, timeout). Uncommitted changes do not show.",
    )


# --------------------------------------------------------------------------- helpers


def _device() -> str:
    try:
        import torch  # type: ignore

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:  # torch not installed on this machine
        return "unknown"


def _safe_photo_name(index: int, filename: Optional[str]) -> str:
    """"00_dog.jpg": no directory part, ASCII letters/digits/._- only (image loaders choke on Korean paths)."""
    base = re.split(r"[\\/]", filename or "")[-1]
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base).lstrip(".")[:100] or "photo"
    return f"{index:02d}_{base}"


def _job_dir(job_id: str) -> pathlib.Path:
    """{WORK_DIR}/{jobId} for an id that matches JOB_ID; 404 otherwise, so no path ever leaves WORK_DIR."""
    if not JOB_ID.match(job_id):
        raise _not_found(job_id, "job id not of the form [A-Za-z0-9-]{1,64}")
    job_dir = WORK_DIR / job_id
    if job_dir.resolve().parent != WORK_DIR:
        raise _not_found(job_id, "job folder outside the work dir")
    return job_dir


@dataclass
class _Result:
    """What one inference produced, before each endpoint shapes its answer."""

    glb: pathlib.Path           # the GLB on this machine (the sample itself in passthrough)
    metrics: InferMetrics
    passthrough: bool
    model_version: Optional[str]


def _inference_failed(message: str) -> HTTPException:
    """500 {code: INFERENCE_FAILED, message}: the model failure answer. The passthrough failure knobs reuse it so a
    load test sees exactly what Spring sees when the model fails (Spring records detail.code: README error table)."""
    return HTTPException(status_code=500, detail={"code": "INFERENCE_FAILED", "message": message})


def _failure(job_id: str, status: int, code: str, message: str) -> HTTPException:
    """The contract's {code, message} error answer (README error table), logged at WARNING as
    "job <id>: <status> <code> <message>". For answers nothing else logs; a model failure logs its traceback instead."""
    log.warning("job %s: %d %s %s", job_id, status, code, message)
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _not_found(job_id: str, what: str) -> HTTPException:
    """404 of /artifacts (Spring's GLB download then fails CONVERSION_FAILED), logged at WARNING."""
    log.warning("job %s: 404 %s", _printable(job_id, 64), what)
    return HTTPException(status_code=404, detail="no such artifact")


@app.exception_handler(RequestValidationError)
async def _invalid_request(request: Request, exc: RequestValidationError):
    """422 of a request FastAPI refused before an endpoint ran (path mode body: jobId pattern, imagePaths): logged at
    WARNING with what was wrong, then FastAPI's own answer, unchanged."""
    log.warning("%s %s: 422 invalid request %s", request.method, _printable(request.scope.get("path", "")),
                _printable(json.dumps([{"loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()], default=str), 300))
    return await request_validation_exception_handler(request, exc)


# --------------------------------------------------------------------------- job attempts: DELETE cancels a run
# Spring sends DELETE /artifacts/{jobId} when it is done with a job, also when it gave up waiting (inference.timeout-ms)
# or lost the connection. The run it gave up on is still here: waiting for MODEL_LOCK, inside MODEL.predict (which
# cannot be interrupted) or converting. Before this, such a run converted anyway, and convert_asset's makedirs
# recreated the deleted folder (2026-11-19 F1b-real: 3 folders left on the Pod's volume, one DELETE answered 500).
# Now every POST registers an attempt of its jobId; DELETE marks it cancelled and a retry (a new POST of the same
# jobId) replaces it. A run checks between its steps that it is still the job's attempt and otherwise stops with the
# model failure answer (nobody reads it), and a cancelled run removes the job folder again when it ends.

_JOBS_GUARD = threading.Lock()        # guards _CURRENT, _CANCELLED and every job folder removal (DELETE, cleanup, sweep)
_CURRENT: dict = {}                   # jobId -> number of the attempt that may still write {WORK_DIR}/{jobId}
# jobId -> number of the attempt a DELETE took away while it ran (until it ends or a retry registers). Kept apart from
# "no entry in _CURRENT": that also happens when a newer attempt of the job finished, and that attempt's folder (its
# base.glb before Spring's GET, path mode's kept outputs) must survive an older attempt that ends later.
_CANCELLED: dict = {}
_ATTEMPT_NUMBERS = itertools.count(1)
_REMOVE_TRIES = 3                     # rmtree tries when a run still writes into the folder
_REMOVE_PAUSE_S = 0.05


@dataclass(frozen=True)
class _Attempt:
    """One POST /infer or POST /infer/upload of a job, registered by _job_attempt."""

    job_id: str
    number: int

    def state(self) -> str:
        """'live', 'cancelled' (DELETE /artifacts since, no retry since) or 'superseded' (a newer POST of the same
        jobId since, whether that attempt still runs or already ended)."""
        with _JOBS_GUARD:
            return self._state_locked()

    def _state_locked(self) -> str:
        if _CURRENT.get(self.job_id) == self.number:
            return "live"
        if _CANCELLED.get(self.job_id) == self.number:
            return "cancelled"
        return "superseded"


def _deleted_during_run(job_id: str, at: str) -> HTTPException:
    log.warning("job %s: work folder deleted during the run (DELETE /artifacts after the client gave up), stopping %s, "
                "answering INFERENCE_FAILED", job_id, at)
    return _inference_failed("job work folder deleted during the run (client gave up, DELETE /artifacts)")


def _stop_if_cancelled(attempt: Optional[_Attempt], at: str) -> None:
    """Raises the model failure answer when attempt is no longer its job's attempt, so the run writes nothing more.
    attempt None (tests calling _run directly): no check."""
    if attempt is None:
        return
    state = attempt.state()
    if state == "cancelled":
        raise _deleted_during_run(attempt.job_id, at)
    if state == "superseded":
        log.warning("job %s: a newer attempt of the same job started during the run, stopping %s, "
                    "answering INFERENCE_FAILED", attempt.job_id, at)
        raise _inference_failed("a newer attempt of the same job started during the run")


def _remove_job_dir(job_dir: pathlib.Path) -> bool:
    """rmtree that survives a run still writing into the folder (call with _JOBS_GUARD held). A file created while
    rmtree walks makes it fail with 'Directory not empty' (F1b-real, answered 500), so try again. True when the folder
    was there and is gone; raises the last error if it is still there after _REMOVE_TRIES tries."""
    if not job_dir.exists():
        return False
    error: Optional[OSError] = None
    for tries in range(1, _REMOVE_TRIES + 1):
        try:
            shutil.rmtree(job_dir)
        except OSError as e:   # ENOTEMPTY: a writer added a file; ENOENT: an entry vanished during the walk
            error = e
        if not job_dir.exists():
            return True
        if tries < _REMOVE_TRIES:
            time.sleep(_REMOVE_PAUSE_S)
    raise error or OSError(errno.ENOTEMPTY, "job folder came back after removal", str(job_dir))


@contextlib.contextmanager
def _job_attempt(job_id: str):
    """Registers a new attempt of job_id for the with block (it takes over from an older attempt of the same job).
    On exit a live attempt is forgotten; a cancelled one (DELETE and no retry since) removes the job folder again,
    because the steps it cannot interrupt (MODEL.predict, a conversion under way) may have written after the DELETE.
    A superseded one removes nothing: the folder is the newer attempt's, also when that attempt already ended."""
    with _JOBS_GUARD:
        attempt = _Attempt(job_id, next(_ATTEMPT_NUMBERS))
        _CURRENT[job_id] = attempt.number
        _CANCELLED.pop(job_id, None)   # the retry takes the folder over from a cancelled attempt
    try:
        yield attempt
    finally:
        with _JOBS_GUARD:
            state = attempt._state_locked()
            if state == "live":
                del _CURRENT[job_id]
            elif state == "cancelled":
                del _CANCELLED[job_id]
                try:
                    if _remove_job_dir(WORK_DIR / job_id):
                        log.warning("job %s: removed what the cancelled run wrote after DELETE /artifacts", job_id)
                except OSError:
                    log.exception("job %s: could not remove the work folder of a cancelled run", job_id)


def _sweep_minutes() -> float:
    """BESIDE_WORK_SWEEP_MINUTES as a number of minutes; unset, empty, unreadable or <= 0 = 0 (no sweep)."""
    raw = (os.environ.get("BESIDE_WORK_SWEEP_MINUTES") or "").strip()
    if not raw:
        return 0.0
    try:
        return max(0.0, float(raw))
    except ValueError:
        log.warning("BESIDE_WORK_SWEEP_MINUTES=%r is not a number, no sweep", raw)
        return 0.0


def _newest_mtime(folder: pathlib.Path) -> float:
    newest = folder.stat().st_mtime
    for root, dirs, files in os.walk(folder):
        for name in dirs + files:
            try:
                newest = max(newest, os.stat(os.path.join(root, name)).st_mtime)
            except OSError:   # removed meanwhile
                pass
    return newest


def _sweep_work_dir(max_age_s: float, now: Optional[float] = None) -> List[str]:
    """Removes the {WORK_DIR}/<jobId> folders whose newest entry is older than max_age_s and that no run is using.
    The backstop for folders nothing else removes: the service killed mid-run, a DELETE that never arrived."""
    now = time.time() if now is None else now
    removed: List[str] = []
    if not WORK_DIR.is_dir():
        return removed
    for job_dir in sorted(WORK_DIR.iterdir()):
        if job_dir.is_symlink() or not job_dir.is_dir() or not JOB_ID.match(job_dir.name):
            continue
        try:
            if now - _newest_mtime(job_dir) < max_age_s:
                continue
        except OSError:   # the folder itself went away
            continue
        with _JOBS_GUARD:
            if job_dir.name in _CURRENT:
                continue
            try:
                if _remove_job_dir(job_dir):
                    removed.append(job_dir.name)
            except OSError:
                log.exception("work sweep: could not remove %s", job_dir)
    if removed:
        log.info("work sweep: removed %d job folder(s) untouched for %.0f min: %s",
                 len(removed), max_age_s / 60, ", ".join(removed))
    return removed


def _sweep_loop(minutes: float) -> None:
    log.info("work sweep on: job folders untouched for %.0f min are removed", minutes)
    while True:
        try:
            _sweep_work_dir(minutes * 60)
        except Exception:  # noqa: BLE001  keep sweeping
            log.exception("work sweep failed")
        time.sleep(min(minutes, 10.0) * 60)


# --------------------------------------------------------------------------- busy clock: /healthz busyForMs
# FD13 (2026-11-20 failure drills): /healthz answers UP while a predict hangs, so Spring kept sending jobs that each
# timed out after inference.timeout-ms. Every MODEL.predict call and every passthrough simulated generation registers
# here for exactly as long as it runs (inside MODEL_LOCK / the slot, so waiting for them does not count), whatever
# its attempt's state: a predict Spring gave up on still holds the GPU. busyForMs is the age of the oldest one.

_BUSY_GUARD = threading.Lock()    # guards _BUSY
_BUSY: dict = {}                  # work number -> time.monotonic() when it began (insertion order = start order)
_BUSY_NUMBERS = itertools.count(1)


@contextlib.contextmanager
def _busy_work():
    """Registers one piece of GPU work (or its passthrough stand-in) for the with block, also when it raises."""
    with _BUSY_GUARD:
        number = next(_BUSY_NUMBERS)
        _BUSY[number] = time.monotonic()
    try:
        yield
    finally:
        with _BUSY_GUARD:
            del _BUSY[number]


def _busy_for_ms(now: Optional[float] = None) -> int:
    """ms since the oldest registered work began (now: a time.monotonic() value, for tests); 0 when none runs."""
    with _BUSY_GUARD:
        oldest = min(_BUSY.values(), default=None)
    if oldest is None:
        return 0
    now = time.monotonic() if now is None else now
    return max(0, int((now - oldest) * 1000))


# --------------------------------------------------------------------------- passthrough load-test knobs
# Passthrough only (BESIDE_SAMPLE_GLB). They turn the instant sample answer into a simulated GPU: a generation time,
# a bounded number of concurrent generations, failures and slow jobs (docs: README '패스스루 부하 설정').
# Read on every request, so a test or a restarted stub can change them; all unset = no sleep and no slot wait, the
# passthrough answers as fast as before (scripts/perf measures that path).


@dataclass
class _Knobs:
    delay_ms: int      # BESIDE_PASSTHROUGH_DELAY_MS: simulated generation time
    jitter_ms: int     # BESIDE_PASSTHROUGH_JITTER_MS: + uniform 0..jitter on top of delay
    slots: int         # BESIDE_PASSTHROUGH_SLOTS: concurrent simulated generations (1 = one GPU)
    fail_rate: float   # BESIDE_PASSTHROUGH_FAIL_RATE: chance 0..1 of INFERENCE_FAILED
    fail_token: str    # BESIDE_PASSTHROUGH_FAIL_TOKEN: first photo name contains it -> INFERENCE_FAILED
    slow_token: str    # BESIDE_PASSTHROUGH_SLOW_TOKEN: first photo name contains it -> sleep slow_ms instead
    slow_ms: int       # BESIDE_PASSTHROUGH_SLOW_MS

    @property
    def active(self) -> bool:
        """False when nothing would be simulated (SLOTS alone bounds nothing): the plain passthrough answer."""
        return bool(self.delay_ms or self.jitter_ms or self.fail_rate or self.fail_token
                    or (self.slow_token and self.slow_ms))


def _env_number(name: str, cast, default, low, high=None):
    """BESIDE_PASSTHROUGH_<name> as cast, clamped to [low, high]; unset or empty = default, unreadable = default + log."""
    raw = (os.environ.get("BESIDE_PASSTHROUGH_" + name) or "").strip()
    if not raw:
        return default
    try:
        value = cast(raw)
    except ValueError:
        log.warning("BESIDE_PASSTHROUGH_%s=%r is not a number, using %s", name, raw, default)
        return default
    value = max(low, value)
    return value if high is None else min(high, value)


def _passthrough_knobs() -> _Knobs:
    return _Knobs(
        delay_ms=_env_number("DELAY_MS", int, 0, 0),
        jitter_ms=_env_number("JITTER_MS", int, 0, 0),
        slots=_env_number("SLOTS", int, 1, 1),
        fail_rate=_env_number("FAIL_RATE", float, 0.0, 0.0, 1.0),
        fail_token=os.environ.get("BESIDE_PASSTHROUGH_FAIL_TOKEN") or "",
        slow_token=os.environ.get("BESIDE_PASSTHROUGH_SLOW_TOKEN") or "",
        slow_ms=_env_number("SLOW_MS", int, 0, 0),
    )


_SLOTS_GUARD = threading.Lock()
_SLOTS: Optional[threading.BoundedSemaphore] = None
_SLOTS_SIZE = 0


def _passthrough_slots(size: int) -> threading.BoundedSemaphore:
    """The semaphore that bounds simulated generations, made on first use and remade when SLOTS changes (a run still
    holding the old one releases the old one, so for a moment old + new may overlap; the knob is for tests)."""
    global _SLOTS, _SLOTS_SIZE
    with _SLOTS_GUARD:
        if _SLOTS is None or _SLOTS_SIZE != size:
            _SLOTS, _SLOTS_SIZE = threading.BoundedSemaphore(size), size
        return _SLOTS


def _sleep(seconds: float) -> None:
    """time.sleep behind a name the tests replace."""
    time.sleep(seconds)


def _simulate_generation(job_id: str, image_paths: List[str], attempt: Optional[_Attempt] = None) -> Optional[int]:
    """The knobs' simulated generation for one passthrough run. None when no knob is set (nothing happens), otherwise
    the generation time in ms (the time inside a slot, not the wait for one, as inferMs excludes MODEL_LOCK waits).
    Raises the model failure answer for FAIL_TOKEN / FAIL_RATE, after the generation time like a failing model, and
    for a job cancelled while it waited for a slot (no sleep, like a model run cancelled while waiting for MODEL_LOCK)."""
    knobs = _passthrough_knobs()
    if not knobs.active:
        return None
    with otlp_spans.span("beside.inference.simulate", jobId=job_id):   # slot wait + simulated time, like lock + predict
        return _simulated(job_id, image_paths, attempt, knobs)


def _simulated(job_id: str, image_paths: List[str], attempt: Optional[_Attempt], knobs: _Knobs) -> int:
    name = re.split(r"[\\/]", image_paths[0])[-1]   # the first photo's file name (upload mode: 00_<sanitized name>)
    slow = bool(knobs.slow_token and knobs.slow_ms and knobs.slow_token in name)
    slots = _passthrough_slots(knobs.slots)
    asked = time.perf_counter()
    with slots:
        _stop_if_cancelled(attempt, "before the simulated generation")
        waited_ms = int((time.perf_counter() - asked) * 1000)
        if slow:
            sleep_ms = float(knobs.slow_ms)
        else:
            sleep_ms = knobs.delay_ms + (random.uniform(0, knobs.jitter_ms) if knobs.jitter_ms else 0)
        started = time.perf_counter()
        with _busy_work():   # /healthz busyForMs: the FD13 drill's stuck run is this sleep
            if sleep_ms > 0:
                _sleep(sleep_ms / 1000)
        if knobs.fail_token and knobs.fail_token in name:
            failure = "fail token"
        elif knobs.fail_rate and random.random() < knobs.fail_rate:
            failure = "fail rate"
        else:
            failure = None
        generation_ms = int((time.perf_counter() - started) * 1000)
    tags = [tag for tag in (failure, "slow token" if slow else None) if tag]
    outcome = ("failed" if failure else "ok") + (f" ({', '.join(tags)})" if tags else "")
    # A simulated failure is the model failure answer, which logs no other line: WARNING then, INFO otherwise.
    log.log(logging.WARNING if failure else logging.INFO,
            "job %s: passthrough sim %d ms (planned %.0f), slot wait %d ms of %d slot(s), outcome %s",
            job_id, generation_ms, sleep_ms, waited_ms, knobs.slots, outcome)
    if failure:
        raise _inference_failed(f"passthrough simulated failure (BESIDE_PASSTHROUGH_{failure.replace(' ', '_').upper()})")
    return generation_ms


def _run(job_id: str, image_paths: List[str], options: InferOptions, attempt: Optional[_Attempt] = None) -> _Result:
    """The body of /infer, shared with /infer/upload: local image paths in, the GLB on this machine out.
    Raises HTTPException with the contract's {code, message} detail (README error table). With an attempt (both
    endpoints), stops between steps once DELETE /artifacts or a retry took the job away from it (_stop_if_cancelled)."""
    _stop_if_cancelled(attempt, "before the run")
    for image in image_paths:
        if not pathlib.Path(image).is_file():
            raise _failure(job_id, 400, "INFERENCE_FAILED", f"image not found: {image}")

    if SAMPLE_GLB:
        started = time.perf_counter()
        sample = pathlib.Path(SAMPLE_GLB)
        if not sample.is_file():
            raise _failure(job_id, 500, "CONVERSION_FAILED", f"BESIDE_SAMPLE_GLB not found: {SAMPLE_GLB}")
        simulated_ms = _simulate_generation(job_id, image_paths, attempt)   # None unless a BESIDE_PASSTHROUGH_* knob is set
        return _Result(
            glb=sample.resolve(),
            metrics=InferMetrics(inferMs=simulated_ms if simulated_ms is not None else int((time.perf_counter() - started) * 1000),
                                 convertMs=0),
            passthrough=True,
            model_version=None,
        )

    if not ANIMALLIFT_DIR:
        raise _failure(job_id, 501, "INFERENCE_UNAVAILABLE",
                       "No model configured. Set BESIDE_ANIMALLIFT_DIR (model) or BESIDE_SAMPLE_GLB (passthrough).")
    if MODEL is None:
        msg = f"AnimalLift failed to load: {MODEL_ERROR}" if MODEL_ERROR else "AnimalLift is still loading"
        raise _failure(job_id, 503, "INFERENCE_UNAVAILABLE", msg)

    from convert_asset import ConversionError, convert

    job_dir = WORK_DIR / job_id
    raw_dir = job_dir / "raw"
    image = image_paths[0]   # AnimalLift is single-image; extra photos are ignored for now
    if len(image_paths) > 1:
        log.info("job %s: %d photos, using the first one", job_id, len(image_paths))

    with contextlib.ExitStack() as gpu:
        with otlp_spans.span("beside.inference.lock-wait", jobId=job_id):
            gpu.enter_context(MODEL_LOCK)
        _stop_if_cancelled(attempt, "before the model")   # waited here after its client gave up: no GPU time for it
        try:
            with _busy_work(), otlp_spans.span("beside.inference.predict", jobId=job_id) as predicting:   # busyForMs
                pred = MODEL.predict(image, str(raw_dir))
                predicting.set(inferMs=pred.infer_ms, gpuPeakMB=pred.gpu_peak_mb)
        except Exception as e:  # noqa: BLE001  OOM, unreadable image, model errors
            _stop_if_cancelled(attempt, "after a model error")   # e.g. its folder was deleted under it
            log.exception("job %s: inference failed", job_id)
            raise _inference_failed(f"{type(e).__name__}: {e}")

    _stop_if_cancelled(attempt, "before conversion")
    glb = job_dir / "base.glb"
    extras = {}   # only what is switched on: with nothing set the call (and the GLB) is the same as before
    if HAIR_META:
        extras["hair_meta"] = HAIR_META   # unreadable: convert warns and keeps the raw fur maps
    if PAD_TEXTURE:
        extras["padded_texture"] = True
    try:
        with otlp_spans.span("beside.inference.convert", jobId=job_id) as converting:
            # make_dirs=False: a job folder that DELETE removed during the conversion is not recreated
            m = convert(str(pred.mesh_obj), str(pred.uv_png), str(glb), str(job_dir / "base.metrics.json"),
                        hair_npz=str(pred.hair_npz) if pred.hair_npz and EMBED_HAIR else None, forward_axis=FORWARD_AXIS,
                        make_dirs=False, **extras)
            converting.set(tris=m["triangles"], bytes=m["bytes"])
    except ConversionError as e:
        _stop_if_cancelled(attempt, "after a conversion error")
        raise _failure(job_id, 500, "CONVERSION_FAILED", str(e))
    except Exception as e:  # noqa: BLE001
        _stop_if_cancelled(attempt, "after a conversion error")
        log.exception("job %s: conversion crashed", job_id)
        raise HTTPException(status_code=500, detail={"code": "CONVERSION_FAILED", "message": f"{type(e).__name__}: {e}"})

    rigged = False
    if RIG_TEMPLATE:
        from convert_asset import MAX_GLB_BYTES
        from rig_transfer import RigError, transfer

        _stop_if_cancelled(attempt, "before rigging")
        rig_started = time.perf_counter()
        tmp = job_dir / "base.rigged.glb"
        padded = job_dir / "texture_padded.png"   # convert wrote it only with BESIDE_PAD_TEXTURE=1
        texture = padded if PAD_TEXTURE and padded.is_file() else pred.uv_png
        try:
            with otlp_spans.span("beside.inference.rig", jobId=job_id) as rigging:
                info = transfer(str(glb), str(texture), RIG_TEMPLATE, str(tmp))
                rigging.set(bytes=info["bytes"], joints=info["joints"])
                # the rigged file (template skin + clips + uv.png) never went through convert's size check
                if info["bytes"] > MAX_GLB_BYTES:
                    raise RigError(f"rigged GLB {info['bytes']} bytes > limit {MAX_GLB_BYTES}")
            os.replace(tmp, glb)
            m["bytes"] = info["bytes"]
            m["convertMs"] += int((time.perf_counter() - rig_started) * 1000)
            rigged = True
            log.info("job %s: rigged (%d joints, clips %s)", job_id, info["joints"], ",".join(info["clips"]))
        except (RigError, Exception) as e:  # noqa: BLE001  static model is still a valid result
            log.warning("job %s: rig transfer skipped: %s", job_id, e)
            if tmp.exists():
                tmp.unlink()
        if rigged:   # base.metrics.json describes the GLB served (GLB_SPEC §5); convert wrote the static one's
            try:
                with open(job_dir / "base.metrics.json", "w") as f:   # no makedirs: a DELETEd folder stays gone
                    json.dump(m, f)
            except OSError as e:   # folder removed meanwhile: _stop_if_cancelled below answers
                log.warning("job %s: could not rewrite base.metrics.json after rigging: %s", job_id, e)

    _stop_if_cancelled(attempt, "before answering")   # the GLB it would point to is gone or is the retry's
    log.info("job %s: infer %d ms, convert %d ms, %d tris, %d bytes", job_id, pred.infer_ms, m["convertMs"], m["triangles"], m["bytes"])
    return _Result(
        glb=glb.resolve(),
        metrics=InferMetrics(inferMs=pred.infer_ms, gpuPeakMB=pred.gpu_peak_mb, modelParams=MODEL.model_params,
                             outputVertices=m["vertices"], outputTriangles=m["triangles"], convertMs=m["convertMs"]),
        passthrough=False,
        model_version=(MODEL.version + ("+rig" if rigged else ""))[:128],
    )


# --------------------------------------------------------------------------- endpoints


@app.get("/healthz", response_model=HealthResponse)
def healthz(request: Request) -> HealthResponse:
    """Open (no token needed) and always 200 while the service answers. X-Inference-Token, when sent, is only
    compared (tokenOk), never echoed or logged."""
    given = request.headers.get("x-inference-token")
    return HealthResponse(
        status="ok",
        device=_device(),
        modelLoaded=MODEL is not None,  # false while loading or after a load error (loadError, and the service log)
        passthrough=bool(SAMPLE_GLB),
        tokenOk=None if given is None else _token_matches(given),
        busyForMs=_busy_for_ms(),
        loadError=None if MODEL is not None else MODEL_LOAD_ERROR,
        instanceId=INSTANCE_ID,
        # No +rig: /infer adds it only when that job's rigging succeeded (REVIEW_CHECKLIST #18), which a failed run never did.
        modelVersion=MODEL.version[:128] if MODEL is not None else None,
        codeCommit=CODE_COMMIT,
    )


@app.post("/infer", response_model=InferResponse)
def infer(request: InferRequest) -> InferResponse:
    """Path mode: Spring and this service share a filesystem."""
    _span_job(request.jobId)
    request.imagePaths = [_to_local(p) for p in request.imagePaths]
    with _job_attempt(request.jobId) as attempt:
        result = _run(request.jobId, request.imagePaths, request.options, attempt)
    return InferResponse(
        # passthrough answers the sample's own path, a model result the path Spring can open (BESIDE_PATH_MAP)
        glbPath=str(result.glb) if result.passthrough else _to_remote(str(result.glb)),
        hairGlbPath=None,   # no hair variant GLB (REVIEW_CHECKLIST #4); the shell fur maps are inside base.glb (extras.beside)
        metrics=result.metrics,
        passthrough=result.passthrough,
        modelVersion=result.model_version,
    )


@app.post("/infer/upload", response_model=InferUploadResponse)
def infer_upload(request: str = Form(..., description="JSON {jobId, options}"),
                 photos: List[UploadFile] = File(..., description="1 to 10 photo files")) -> InferUploadResponse:
    """Upload mode: no shared disk. Photos go to {WORK_DIR}/{jobId}/input/, the GLB is served from /artifacts/."""
    try:
        parsed = InferUploadRequest.model_validate_json(request)
    except ValidationError as e:
        # no job id to name: the request part itself is what is wrong (its text is not logged, only where and why)
        log.warning("POST /infer/upload: 422 invalid request part %s",
                    _printable(json.dumps([{"loc": x.get("loc"), "msg": x.get("msg")} for x in e.errors()], default=str), 300))
        raise HTTPException(status_code=422, detail=json.loads(e.json(include_url=False)))
    if not 1 <= len(photos) <= MAX_PHOTOS:
        log.warning("job %s: 422 1 to %d photos, got %d", parsed.jobId, MAX_PHOTOS, len(photos))
        raise HTTPException(status_code=422, detail=[{"loc": ["body", "photos"], "msg": f"1 to {MAX_PHOTOS} photos, got {len(photos)}"}])

    _span_job(parsed.jobId)
    job_dir = _job_dir(parsed.jobId)
    with _job_attempt(parsed.jobId) as attempt:   # registered before the photos land, so a DELETE from now on cancels
        with otlp_spans.span("beside.inference.save-photos", jobId=parsed.jobId) as saving:
            input_dir = job_dir / "input"
            if input_dir.exists():   # a retry of the same job: only this attempt's photos
                shutil.rmtree(input_dir)
            input_dir.mkdir(parents=True)
            saved: List[str] = []
            size = 0
            for index, photo in enumerate(photos):
                target = input_dir / _safe_photo_name(index, photo.filename)
                with target.open("wb") as out:
                    shutil.copyfileobj(photo.file, out)
                    size += out.tell()
                saved.append(str(target))
            saving.set(photos=len(saved), bytes=size)

        result = _run(parsed.jobId, saved, parsed.options, attempt)
        artifact = job_dir / "base.glb"
        if result.glb != artifact.resolve():   # passthrough: serve a copy of the sample as this job's artifact
            # Spring gave up (inference.timeout-ms) and its cleanup DELETE /artifacts/{jobId} removed the folder while
            # this run still slept in its slot (README '패스스루 부하 설정', F1b): answer the contract's failure (nobody
            # reads it) instead of copying, and never recreate the folder.
            _stop_if_cancelled(attempt, "before copying the sample")
            try:
                shutil.copyfile(result.glb, artifact)
            except FileNotFoundError:
                if job_dir.is_dir():   # the folder is there, so something else is missing: not the case below
                    raise
                raise _deleted_during_run(parsed.jobId, "while copying the sample")   # DELETE right after the check
    log.info("job %s: upload mode, %d photo(s) in, %s out%s", parsed.jobId, len(saved), artifact,
             " (passthrough sample)" if result.passthrough else "")
    return InferUploadResponse(
        glbPath=str(artifact.resolve()),
        glbUrl=f"/artifacts/{parsed.jobId}/base.glb",
        hairGlbPath=None,
        metrics=result.metrics,
        passthrough=result.passthrough,
        modelVersion=result.model_version,
    )


@app.get("/artifacts/{job_id}/{name}", response_class=FileResponse,
         responses={200: {"content": {"model/gltf-binary": {}}}, 404: {"description": "unknown job, file or name"}})
def get_artifact(job_id: str, name: str) -> FileResponse:
    """A result file of an upload mode job. Only names in ARTIFACTS, only inside {WORK_DIR}/{jobId}."""
    _span_job(job_id)
    job_dir = _job_dir(job_id)
    path = job_dir / name
    if name not in ARTIFACTS:
        raise _not_found(job_id, f"no artifact named {_printable(name, 64)!r}")
    if not path.is_file():
        raise _not_found(job_id, f"{name} not in the work folder (no run of this job finished here, or it was deleted)")
    return FileResponse(path, media_type="model/gltf-binary", filename=name)


@app.delete("/artifacts/{job_id}", status_code=204, response_class=Response)
def delete_artifacts(job_id: str) -> Response:
    """Removes {WORK_DIR}/{jobId} (uploaded photos, intermediate files, the GLB). Idempotent: 204 when already gone.
    Also cancels a run of this job still on this machine (Spring gave up on it): it stops at its next step, answers
    INFERENCE_FAILED to nobody and removes what it wrote after this (_job_attempt). A retry of the job is a new attempt."""
    _span_job(job_id)
    job_dir = _job_dir(job_id)
    with _JOBS_GUARD:   # a retry's POST registering now waits, so its new photos are not removed with the old folder
        number = _CURRENT.pop(job_id, None)
        running = number is not None
        if running:
            _CANCELLED[job_id] = number
        removed = _remove_job_dir(job_dir)
    if removed or running:
        # routine after every upload-mode job; a run still in progress means Spring gave up on it (WARNING)
        log.log(logging.WARNING if running else logging.INFO, "job %s: %s%s", job_id,
                "work folder deleted" if removed else "no work folder",
                ", cancelled the run still in progress" if running else "")
    return Response(status_code=204)
