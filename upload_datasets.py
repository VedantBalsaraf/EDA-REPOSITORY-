import http.client
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

REPO = "VedantBalsaraf/EDA-REPOSITORY-"
SOURCE_DIR = Path(r"C:\Users\Admin\Documents\ChatGPT\SATELite Eda\tmp\esa_mission2\both_release")
CHUNK_SIZE = 2 * 1024 * 1024  # 2 MiB
MAX_RETRIES = 4

RELEASES = [
    {
        "tag": "esa-mission2-raw-v1",
        "name": "ESA Mission 2 — Raw Dataset (Split Archive)",
        "body": (
            "Original raw **ESA Mission 2** dataset from [Zenodo Record 15237121](https://zenodo.org/records/15237121) "
            "(CC BY 3.0 IGO, `doi:10.5281/zenodo.15237121`).\n\n"
            "Because GitHub Releases enforces a **2 GiB per-asset limit**, the original `ESA-Mission2.zip` "
            "(4,098,539,932 bytes, MD5 `bfc72012691427d9327eb41f726ce45e`) is split into 3 exact binary parts:\n"
            "- `ESA-Mission2-raw.zip.part01` (1,572,864,000 bytes)\n"
            "- `ESA-Mission2-raw.zip.part02` (1,572,864,000 bytes)\n"
            "- `ESA-Mission2-raw.zip.part03` (952,811,932 bytes)\n\n"
            "### Reassemble\n"
            "- **Windows (cmd):** `copy /b ESA-Mission2-raw.zip.part01+ESA-Mission2-raw.zip.part02+ESA-Mission2-raw.zip.part03 ESA-Mission2.zip`\n"
            "- **Linux / macOS:** `cat ESA-Mission2-raw.zip.part0* > ESA-Mission2.zip`\n\n"
            "Extract with `7z x ESA-Mission2.zip` (archive contains Deflate64-compressed entries)."
        ),
        "files": [
            "ESA-Mission2-raw.zip.part01",
            "ESA-Mission2-raw.zip.part02",
            "ESA-Mission2-raw.zip.part03",
        ],
    },
    {
        "tag": "esa-mission2-cleaned-v1",
        "name": "ESA Mission 2 — Cleaned Dataset (Parquet)",
        "body": (
            "Cleaned **ESA Mission 2** telemetry dataset: 100 channel Parquet files, telecommand/context Parquet files, "
            "annotation intervals, events, and quality metadata.\n\n"
            "Split into 4 ZIP archives (each < 1.5 GiB to fit GitHub Releases' 2 GiB per-asset limit). "
            "Extract all 4 parts into the **same directory** to reconstruct `ESA_Mission2_Cleaned/`.\n\n"
            "Source: ESA Anomaly Dataset v2, CC BY 3.0 IGO, https://zenodo.org/records/15237121."
        ),
        "files": [
            "ESA_Mission2_Cleaned_part01.zip",
            "ESA_Mission2_Cleaned_part02.zip",
            "ESA_Mission2_Cleaned_part03.zip",
            "ESA_Mission2_Cleaned_part04.zip",
        ],
    },
]


def get_github_token() -> str:
    env_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if env_token:
        return env_token.strip()
    cred = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        text=True,
        capture_output=True,
        check=True,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0"),
    ).stdout
    kv = dict(line.split("=", 1) for line in cred.splitlines() if "=" in line)
    if "password" not in kv:
        raise RuntimeError("No GitHub credential found in git credential manager.")
    return kv["password"].strip()


def api_request(token: str, method: str, path: str, body=None):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "EDA-REPOSITORY-uploader",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read()
        return json.loads(raw.decode("utf-8")) if raw else {}


def ensure_release(token: str, spec: dict) -> dict:
    tag = spec["tag"]
    try:
        rel = api_request(token, "GET", f"/releases/tags/{tag}")
        print(f"[Release exists] {tag} -> {rel['html_url']}", flush=True)
        return rel
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    rel = api_request(
        token,
        "POST",
        "/releases",
        {
            "tag_name": tag,
            "target_commitish": "main",
            "name": spec["name"],
            "body": spec["body"],
            "draft": False,
            "prerelease": False,
        },
    )
    print(f"[Release created] {tag} -> {rel['html_url']}", flush=True)
    return rel


def fmt_eta(seconds: float) -> str:
    if seconds <= 0 or seconds == float("inf"):
        return "--:--"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def upload_asset(token: str, release_id: int, path: Path, overall_done: int, overall_total: int) -> int:
    total = path.stat().st_size
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "EDA-REPOSITORY-uploader",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/octet-stream",
        "Content-Length": str(total),
    }

    for attempt in range(1, MAX_RETRIES + 1):
        conn = None
        try:
            conn = http.client.HTTPSConnection("uploads.github.com", timeout=300)
            conn.putrequest("POST", f"/repos/{REPO}/releases/{release_id}/assets?name={quote(path.name)}")
            for k, v in headers.items():
                conn.putheader(k, v)
            conn.endheaders()

            sent = 0
            t0 = time.monotonic()
            last_print = 0.0
            with path.open("rb") as f:
                while True:
                    block = f.read(CHUNK_SIZE)
                    if not block:
                        break
                    conn.send(block)
                    sent += len(block)
                    now = time.monotonic()
                    if now - last_print >= 3.0 or sent == total:
                        elapsed = max(now - t0, 1e-6)
                        speed_mbs = (sent / (1024 ** 2)) / elapsed
                        pct = 100.0 * sent / total
                        eta = (total - sent) / max(sent / elapsed, 1.0)
                        ov_pct = 100.0 * (overall_done + sent) / overall_total
                        bar = "#" * int(pct / 5) + "-" * (20 - int(pct / 5))
                        print(
                            f"[{bar}] {pct:5.1f}% | {path.name} | "
                            f"{sent/(1024**2):6.1f}/{total/(1024**2):.1f} MiB | "
                            f"{speed_mbs:5.2f} MiB/s | ETA {fmt_eta(eta)} | Overall {ov_pct:5.1f}%",
                            flush=True,
                        )
                        last_print = now

            resp = conn.getresponse()
            body = resp.read()
            if resp.status == 201:
                print(f"[DONE] {path.name} accepted by GitHub (HTTP 201)", flush=True)
                return total
            raise RuntimeError(f"HTTP {resp.status}: {body[:300]!r}")
        except Exception as e:
            print(f"[WARN] {path.name} attempt {attempt}/{MAX_RETRIES} failed: {e}", flush=True)
            # Delete any partial/corrupted asset with same name before retrying
            try:
                assets = api_request(token, "GET", f"/releases/{release_id}/assets?per_page=100")
                for a in assets:
                    if a["name"] == path.name and a.get("state") != "uploaded":
                        api_request(token, "DELETE", f"/releases/assets/{a['id']}")
                        print(f"[CLEAN] Removed incomplete asset {path.name} (id={a['id']})", flush=True)
            except Exception as ce:
                print(f"[WARN] Cleanup check failed: {ce}", flush=True)
            if attempt == MAX_RETRIES:
                raise
            wait = min(30, 5 * attempt)
            print(f"[RETRY] Waiting {wait}s before retry...", flush=True)
            time.sleep(wait)
        finally:
            if conn is not None:
                conn.close()
    return total


def main():
    token = get_github_token()
    all_paths = [SOURCE_DIR / fn for spec in RELEASES for fn in spec["files"]]
    missing = [str(p) for p in all_paths if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing files: {missing}")

    overall_total = sum(p.stat().st_size for p in all_paths)
    overall_done = 0
    print(f"Uploading {len(all_paths)} files ({overall_total/(1024**3):.2f} GiB total) to https://github.com/{REPO}", flush=True)
    t_start = time.monotonic()

    for spec in RELEASES:
        print(f"\n=== {spec['name']} ({spec['tag']}) ===", flush=True)
        rel = ensure_release(token, spec)
        existing = {a["name"]: a for a in api_request(token, "GET", f"/releases/{rel['id']}/assets?per_page=100")}

        for fn in spec["files"]:
            p = SOURCE_DIR / fn
            sz = p.stat().st_size
            if fn in existing:
                a = existing[fn]
                if a["size"] == sz and a.get("state") == "uploaded":
                    print(f"[SKIP] {fn} already uploaded ({sz/(1024**2):.1f} MiB)", flush=True)
                    overall_done += sz
                    continue
                else:
                    api_request(token, "DELETE", f"/releases/assets/{a['id']}")
                    print(f"[REPLACE] Deleted incomplete/mismatched asset {fn}", flush=True)

            overall_done += upload_asset(token, rel["id"], p, overall_done, overall_total)

    elapsed = time.monotonic() - t_start
    print(f"\nALL UPLOADS COMPLETE in {fmt_eta(elapsed)}! Releases: https://github.com/{REPO}/releases", flush=True)


if __name__ == "__main__":
    main()
