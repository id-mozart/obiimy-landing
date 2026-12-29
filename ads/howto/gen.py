import json, sys, os, base64, urllib.request, concurrent.futures as cf
KEY = os.environ["VENICE_API_KEY"]
STYLE = ("Minimal fashion line-art icon. Thin uniform black ink outline only, single weight stroke, no fill, no shading, no grey, "
         "no text, pure white background, centered with generous empty margin, elegant editorial illustration style. ")
def gen(model, prompt, out, extra=None):
    body = {"model": model, "prompt": STYLE + prompt, "width": 1024, "height": 1024, "format": "png", "hide_watermark": True, "safe_mode": False}
    body.update(extra or {})
    req = urllib.request.Request("https://api.venice.ai/api/v1/image/generate", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
        open(out, "wb").write(base64.b64decode(r["images"][0])); return out, "ok"
    except urllib.error.HTTPError as e:
        return out, f"HTTP {e.code} {e.read()[:300]}"
    except Exception as e:
        return out, repr(e)[:300]
if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1]))
    with cf.ThreadPoolExecutor(6) as ex:
        for out, st in ex.map(lambda j: gen(j["model"], j["prompt"], j["out"], j.get("extra")), jobs): print(out, st)
