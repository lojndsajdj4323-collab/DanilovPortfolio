#!/usr/bin/env python3
"""Small LAN render queue for a RobloxToongineer Windows worker."""
import argparse
import datetime
import json
import os
import queue
import secrets
import shutil
import subprocess
import threading
import uuid
import zipfile
import shutil as file_shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[2]
MY = ROOT / "my"
JOBS = MY / "render_jobs"
TOKEN_FILE = MY / "render_server.token"
MAX_UPLOAD = 8 * 1024**3
COMMANDS = {"dry", "mid", "draft", "final"}
jobs_lock = threading.Lock()
jobs = {}
pending = queue.Queue()


def token():
    MY.mkdir(parents=True, exist_ok=True)
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    value = secrets.token_urlsafe(32)
    TOKEN_FILE.write_text(value, encoding="utf-8")
    return value


def safe_extract(archive, destination):
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        for item in zf.infolist():
            rel = PurePosixPath(item.filename)
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError("Unsafe path in uploaded archive")
            target = (destination / Path(*rel.parts)).resolve()
            if root not in target.parents and target != root:
                raise ValueError("Unsafe path in uploaded archive")
        zf.extractall(destination)


def worker():
    while True:
        job_id = pending.get()
        if job_id is None:
            return
        with jobs_lock:
            job = jobs[job_id]
            job["status"] = "running"
            job["started"] = datetime.datetime.now().isoformat(timespec="seconds")
        work = JOBS / job_id
        episode_dir = work / "episode"
        output_log = work / "render.log"
        try:
            env = os.environ.copy()
            env["STUDIO_MY"] = str(MY)
            env["EPISODES_DIR"] = str(work)
            env["MUSIC_DIR"] = str(work / "shared" / "music")
            env["SFX_DIR"] = str(work / "shared" / "sounds")
            bash = env.get("BASH_EXE")
            if not bash:
                env_path = MY / ".env"
                if env_path.exists():
                    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
                        if line.startswith("BASH_EXE="):
                            bash = line.split("=", 1)[1].strip().strip('"\'')
                            break
            if not bash or not Path(bash).is_file():
                raise RuntimeError("Git Bash not found. Set BASH_EXE in my/.env to the full path of bash.exe.")
            script = work / "engine" / "tools" / "ep.sh"
            args = [bash, str(script), job["command"], "episode"]
            if job["command"] == "draft":
                args.append(str(job.get("draft_number", 1)))
            with output_log.open("wb") as log:
                result = subprocess.run(args, cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT)
            video = None
            if job["command"] == "draft":
                video = episode_dir / f"{job['episode_prefix']}_draft{job.get('draft_number', 1)}_720.mp4"
            elif job["command"] == "final":
                video = episode_dir / "final" / f"{job['episode_prefix']}_4k.mp4"
            if result.returncode == 0:
                status = "completed"
                if video and not video.is_file():
                    status = "failed"
                    job["error"] = "Render exited successfully but expected video was not created. Check render.log."
            else:
                status = "failed"
                job["error"] = f"Render command exited with code {result.returncode}."
            with jobs_lock:
                job["status"] = status
                job["return_code"] = result.returncode
                job["video"] = str(video) if video and video.is_file() else None
                job["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
        except Exception as exc:
            with jobs_lock:
                job["status"] = "failed"
                job["error"] = str(exc)
                job["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
        finally:
            pending.task_done()


class Handler(BaseHTTPRequestHandler):
    server_version = "RobloxToongineerRender/1.0"

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

    def respond(self, code, body, content_type="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        if secrets.compare_digest(self.headers.get("X-Blocktoon-Token", ""), token()):
            return True
        self.respond(401, {"error": "unauthorized"})
        return False

    def do_GET(self):
        if not self.authorized():
            return
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) not in (2, 3) or parts[0] != "jobs":
            self.respond(404, {"error": "not found"}); return
        with jobs_lock:
            job = jobs.get(parts[1])
            snapshot = dict(job) if job else None
        if not snapshot:
            self.respond(404, {"error": "job not found"}); return
        if len(parts) == 3 and parts[2] == "video":
            path = snapshot.get("video")
            if not path or not Path(path).is_file():
                self.respond(409, {"error": "video is not ready"}); return
            file_path = Path(path)
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(file_path.stat().st_size))
            self.end_headers()
            with file_path.open("rb") as src:
                file_shutil.copyfileobj(src, self.wfile, length=1024 * 1024)
            return
        if len(parts) == 3 and parts[2] == "log":
            path = JOBS / parts[1] / "render.log"
            self.respond(200, path.read_bytes() if path.exists() else b"", "text/plain; charset=utf-8"); return
        self.respond(200, snapshot)

    def do_POST(self):
        if not self.authorized():
            return
        if urlparse(self.path).path != "/jobs":
            self.respond(404, {"error": "not found"}); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD:
                self.respond(413, {"error": "upload must be between 1 byte and 8 GiB"}); return
            command = self.headers.get("X-Blocktoon-Command", "")
            episode = self.headers.get("X-Blocktoon-Episode", "")
            if command not in COMMANDS or not episode or Path(episode).name != episode:
                self.respond(400, {"error": "invalid command or episode name"}); return
            job_id = uuid.uuid4().hex[:12]
            work = JOBS / job_id
            work.mkdir(parents=True)
            archive = work / "upload.zip"
            remaining = length
            with archive.open("wb") as dest:
                while remaining:
                    chunk = self.rfile.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise ValueError("Upload ended before Content-Length bytes arrived")
                    dest.write(chunk)
                    remaining -= len(chunk)
            unpack = work / "unpack"
            unpack.mkdir()
            safe_extract(archive, unpack)
            archive.unlink()
            source = unpack / episode
            if not source.is_dir():
                roots = [item for item in unpack.iterdir() if item.name != "_blocktoon_shared"]
                if len(roots) == 1 and roots[0].is_dir():
                    source = roots[0]
                else:
                    raise ValueError("Archive must contain the episode folder at its root")
            destination = work / "episode"
            source.rename(destination)
            shared_source = unpack / "_blocktoon_shared"
            shared_dest = work / "shared"
            if shared_source.is_dir():
                shared_source.rename(shared_dest)
            engine_source = unpack / "_blocktoon_engine"
            engine_dest = work / "engine"
            if engine_source.is_dir():
                engine_source.rename(engine_dest)
            else:
                raise ValueError("Archive is missing the RobloxToongineer engine")
            shutil.rmtree(unpack, ignore_errors=True)
            prefix = episode.split("-", 1)[0]
            number = int(self.headers.get("X-Blocktoon-Draft", "1"))
            with jobs_lock:
                jobs[job_id] = {"id": job_id, "episode": episode, "episode_prefix": prefix,
                                "command": command, "draft_number": number, "status": "queued",
                                "created": datetime.datetime.now().isoformat(timespec="seconds")}
            pending.put(job_id)
            self.respond(202, {"id": job_id, "status": "queued"})
        except Exception as exc:
            self.respond(400, {"error": str(exc)})


def main():
    parser = argparse.ArgumentParser(description="RobloxToongineer render queue server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    JOBS.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=worker, daemon=True).start()
    print("RobloxToongineer render server listening on %s:%s" % (args.host, args.port))
    print("Token file: %s" % TOKEN_FILE)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
