"""Paint the style frame: the layout's first frame repainted as the finished shot, same composition.

    python styleframe.py --layout layout/first_frame.png --prompt look.txt --out styleframe.png [--ref style_ref.png]

Uses Nano Banana on the Gemini API (generateContent, image in, image out).
Key: environment variable GEMINI_API_KEY (https://aistudio.google.com/apikey). Model: --model, default gemini-nano-banana-3;
check the current id in Google AI Studio if the call returns 404. Any image model that edits an image works:
what matters is that the result keeps every edge of the layout.
Only the Python standard library is used.
"""
import argparse, base64, json, mimetypes, os, sys, urllib.request, urllib.error

ap = argparse.ArgumentParser()
ap.add_argument("--layout", required=True); ap.add_argument("--prompt", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--ref", default=None, help="optional style reference image (look only, not its content)")
ap.add_argument("--model", default=os.environ.get("STYLEFRAME_MODEL", "gemini-nano-banana-3"))
ap.add_argument("--aspect", default="16:9"); ap.add_argument("--size", default="2K")
a = ap.parse_args()
key = os.environ.get("GEMINI_API_KEY", "").strip()
if not key: sys.exit("Set GEMINI_API_KEY first.")

def part(path):
    return {"inline_data": {"mime_type": mimetypes.guess_type(path)[0] or "image/png", "data": base64.b64encode(open(path, "rb").read()).decode()}}

parts = [{"text": open(a.prompt, encoding="utf8").read().strip()}, part(a.layout)] + ([part(a.ref)] if a.ref else [])
body = {"contents": [{"parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": a.aspect, "imageSize": a.size}}}
url = f"https://generativelanguage.googleapis.com/v1beta/models/{a.model}:generateContent"
r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
try:
    res = json.loads(urllib.request.urlopen(r, timeout=600).read())
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code}: {e.read()[:800].decode('utf8', 'replace')}")
for c in res.get("candidates", []):
    for p in c.get("content", {}).get("parts", []):
        d = p.get("inline_data") or p.get("inlineData")
        if d:
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            open(a.out, "wb").write(base64.b64decode(d["data"])); print("saved", a.out); sys.exit(0)
sys.exit("No image in the answer: " + json.dumps(res)[:800])
