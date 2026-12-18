"""Render a gray Blender layout video into a finished shot with LTX-2.5 Layout to Render on Comfy Cloud.

    python ltx_layout_to_render.py --style styleframe.png --layout layout.mp4 --prompt prompt.txt --out out/shot.mp4

Inputs
  --style   the first frame of the finished shot (made from the layout's first frame, see styleframe.py)
  --layout  the gray layout video from render_layout.py (24 fps, 8n+1 frames: 121, 161, 241 ...)
  --prompt  a text file: what the finished shot shows and how things move
Key: environment variable COMFY_CLOUD_API_KEY (https://cloud.comfy.org). Never put the key in files.
Graph: layout_to_render_api.json next to this script (LTX-2.5 22B distilled + IC-LoRA Layout to Render 1.0, two stages, 2048x1152).
Only the Python standard library is used.
"""
import argparse, json, os, re, sys, time, uuid, urllib.parse, urllib.request, urllib.error

BASE = "https://cloud.comfy.org"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = re.sub(r"[^\x21-\x7E]", "", os.environ.get("COMFY_CLOUD_API_KEY", ""))   # drop stray spaces or line breaks from a pasted key


def req(method, path, data=None, headers=None, timeout=120):
    h = {"X-API-Key": KEY}
    h.update(headers or {})
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, path, e.read()[:800].decode("utf8", "replace"))
        raise


def upload(path):
    b, name = uuid.uuid4().hex, os.path.basename(path)
    ctype = "video/mp4" if name.lower().endswith(".mp4") else "image/png"
    content = open(path, "rb").read()
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode() + content + \
           (f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{b}--\r\n").encode()
    res = req("POST", "/api/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={b}"}, timeout=600)
    print("uploaded", name)
    return res["name"] if not res.get("subfolder") else f"{res['subfolder']}/{res['name']}"


def build(style, layout, prompt, seed, frames, portrait):
    wf = json.load(open(os.path.join(HERE, "layout_to_render_api.json"), encoding="utf8"))
    wf["7"]["inputs"]["text"], wf["10"]["inputs"]["image"], wf["12"]["inputs"]["file"] = prompt, style, layout
    wf["20"]["inputs"]["noise_seed"] = wf["30"]["inputs"]["noise_seed"] = seed
    wf["15"]["inputs"]["length"] = frames
    if portrait:                                   # 9:16: swap every width/height pair
        for n in ("11", "14", "15"):
            i = wf[n]["inputs"]; i["width"], i["height"] = i["height"], i["width"]
    return wf


def outputs(obj, acc):
    if isinstance(obj, dict):
        if obj.get("type") == "output" and str(obj.get("filename", "")).endswith((".mp4", ".webm", ".mov")):
            acc.append(obj)
        for v in obj.values(): outputs(v, acc)
    elif isinstance(obj, list):
        for v in obj: outputs(v, acc)
    return acc


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


def download(o, dst):
    q = f"/api/view?filename={urllib.parse.quote(o['filename'])}&subfolder={urllib.parse.quote(o.get('subfolder', ''))}&type=output"
    r = urllib.request.Request(BASE + q, headers={"X-API-Key": KEY})
    try:
        data = urllib.request.build_opener(NoRedirect()).open(r, timeout=120).read()
    except urllib.error.HTTPError as e:            # the file is served from signed storage: follow without the key
        if e.code not in (301, 302, 303, 307, 308): raise
        data = urllib.request.urlopen(e.headers["Location"], timeout=600).read()
    open(dst, "wb").write(data)
    return len(data)


def frame_count(path):
    try:
        import subprocess
        s = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                            "-of", "csv=p=0", path], capture_output=True, text=True, timeout=120).stdout.strip()
        return int(s)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--style", required=True); ap.add_argument("--layout", required=True); ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True, help="output .mp4")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--frames", type=int, default=0, help="frames to render (8n+1); default: the layout's frame count")
    ap.add_argument("--portrait", action="store_true", help="9:16 instead of 16:9")
    ap.add_argument("--resume", default=None, help="prompt id of a job already submitted: only wait and download")
    a = ap.parse_args()
    if not KEY: sys.exit("Set COMFY_CLOUD_API_KEY first (Comfy Cloud > Settings > API keys).")
    frames = a.frames or frame_count(a.layout) or 121
    if (frames - 1) % 8: sys.exit(f"LTX needs 8n+1 frames; the layout has {frames}. Render 121, 161, 201 or 241 frames.")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.resume:
        pid = a.resume
    else:
        prompt = open(a.prompt, encoding="utf8").read().strip()
        wf = build(upload(a.style), upload(a.layout), prompt, a.seed, frames, a.portrait)
        pid = req("POST", "/api/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})["prompt_id"]
        print("submitted", pid, f"({frames} frames)")
    t0 = time.time()
    while True:
        time.sleep(15)
        try:
            st = req("GET", f"/api/job/{pid}/status")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:   # network drop: the job keeps running, never resubmit
            print("poll retry", type(e).__name__); continue
        status = st.get("status"); print(f"{int(time.time() - t0)}s", status)
        if status in ("success", "completed", "error", "non_retryable_error", "lost", "cancelled", "failed"): break
    if status not in ("success", "completed"):
        sys.exit(f"FAILED {status}: {json.dumps(st)[:1500]}  (resume a dropped wait with --resume {pid})")
    hist = None
    for p in (f"/api/jobs/{pid}", f"/api/history_v2/{pid}"):
        try:
            hist = req("GET", p)
            if hist: break
        except Exception:
            pass
    outs = outputs(hist, [])
    if not outs: sys.exit("finished, but no video in the job history")
    print("saved", a.out, download(outs[0], a.out), "bytes in", int(time.time() - t0), "s")


if __name__ == "__main__":
    main()
