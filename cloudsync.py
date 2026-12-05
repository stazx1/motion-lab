"""cloudsync.py — publica el proyecto en GitHub usando la API (sin git push).

En Android no se puede ejecutar git-remote-https desde el prefix, asi que
subimos cada archivo con la Contents API.
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
ROOT = os.path.dirname(os.path.abspath(__file__))
OWNER = os.environ.get("GH_OWNER", "stazx1")
REPO = os.environ.get("GH_REPO", "motion-lab")


def token():
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok.strip()
    return subprocess.run(["gh", "auth", "token"],
                          capture_output=True, text=True).stdout.strip()


def api(path, method="GET", body=None, tok=None):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {tok}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "motion-lab")
    if data:
        req.add_header("Content-Type", "application/json")
    last = None
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
        except Exception as e:            # red movil: reintentar
            last = e
            import time
            time.sleep(1.5 * (intento + 1))
    raise SystemExit(f"red: {last}")


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    files = [f for f in out.splitlines() if f.strip()]
    return [f for f in files
            if os.path.exists(os.path.join(ROOT, f))
            and not f.startswith("out/")]


def push_file(rel, tok):
    path = os.path.join(ROOT, rel)
    with open(path, "rb") as fh:
        raw = fh.read()
    ep = f"/repos/{OWNER}/{REPO}/contents/{urllib.parse.quote(rel)}"
    code, cur = api(ep, tok=tok)
    sha = cur.get("sha") if code == 200 else None
    body = {
        "message": f"sync {rel}",
        "content": base64.b64encode(raw).decode(),
        "branch": "main",
    }
    if sha:
        body["sha"] = sha
    code, res = api(ep, "PUT", body, tok)
    return code, res


def main():
    import urllib.parse  # noqa: F401  (usado en push_file via urllib.parse)
    global urllib
    tok = token()
    if not tok:
        raise SystemExit("sin token: corre 'gh auth login'")
    files = tracked_files()
    print(f"{len(files)} archivos -> {OWNER}/{REPO}")
    ok = 0
    for rel in files:
        code, res = push_file(rel, tok)
        state = "ok" if code in (200, 201) else f"ERROR {code} {res.get('message')}"
        print(f"  {rel:48s} {state}")
        ok += code in (200, 201)
    print(f"subidos {ok}/{len(files)}")
    return 0 if ok == len(files) else 1


if __name__ == "__main__":
    import urllib.parse
    urllib.parse = urllib.parse
    sys.exit(main())
