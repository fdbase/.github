#!/usr/bin/env python3
"""FDBase Organization Live Health, External Asset & CI Drift Sentinel.

Audits:
1. Live external URLs, profile hero images, Atom feeds & org Discussions links
   referenced by fdbase/.github (fails closed on HTTP 4xx/5xx or empty assets).
2. Public repositories under github.com/fdbase via GitHub REST API:
   - Community health score & Apache-2.0 root license boundary (zero leaked COMMERCIAL_LICENSE.md).
   - Workflow SHA pinning, zero self-hosted runners, and deprecated Node 20 Action drift advisories.
3. Emits a concise Markdown Org Health Dashboard to $GITHUB_STEP_SUMMARY (or stdout).
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parent.parent
ORG = "fdbase"
PURE_APACHE_REPOS = {"plugins", ".github"}
DEPRECATED_NODE20_SHAS = {
    "b906affcce14559ad1aafd4ab0e942779e9f58b1": "pnpm/action-setup@v4 (node20)",
    "ea165f8d65b6e75b540449e92b4886f43607fa02": "actions/upload-artifact@v4 (node20)",
    "3bb12739c298aeb8a4eeaf626c5b8d85266b0e65": "softprops/action-gh-release@v2 (node20)",
}
SHA_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$")
ORG_REUSABLE_RE = re.compile(r"^fdbase/\.github/\.github/workflows/[A-Za-z0-9._-]+\.ya?ml@(?:main|[0-9a-f]{40})$")

CRITICAL_ASSETS = [
    ("https://fdbase.com", "text/html"),
    ("https://box.fdbase.com", "text/html"),
    ("https://learn.fdbase.com", "text/html"),
    ("https://fdbase.com/screenshots/hub-ai-light.webp", "image/"),
    ("https://fdbase.com/screenshots/hub-ai-dark.webp", "image/"),
    ("https://fdbase.com/releases/atom.xml", "xml"),
    ("https://fdbase.com/releases/security-atom.xml", "xml"),
    ("https://github.com/fdbase", "text/html"),
    ("https://github.com/orgs/fdbase/discussions", "text/html"),
    ("https://github.com/fdbase/.github/raw/main/profile/assets/fdbase-wordmark-en-light.svg", "svg"),
    ("https://github.com/fdbase/.github/raw/main/profile/assets/fdbase-wordmark-en-dark.svg", "svg"),
]


def http_get(url: str, *, headers: dict[str, str] | None = None, timeout: int = 15, retries: int = 2) -> tuple[int, str, bytes, str]:
    req_headers = {"User-Agent": "fdbase-health-sentinel/1.0"}
    if headers:
        req_headers.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read(65536)
                return resp.status, resp.headers.get("Content-Type", ""), data, resp.url
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                last_err = exc
                continue
            return exc.code, exc.headers.get("Content-Type", "") if exc.headers else "", b"", url
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
    raise RuntimeError(f"GET {url} failed: {last_err}")


def gh_api(path: str, token: str | None) -> tuple[int, object]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    status, _, raw, _ = http_get(f"https://api.github.com/{path.lstrip('/')}", headers=headers)
    if status != 200 or not raw:
        return status, None
    return status, json.loads(raw.decode("utf-8"))


def check_live_assets() -> tuple[list[dict[str, object]], list[str]]:
    rows: list[dict[str, object]] = []
    failures: list[str] = []
    for url, expected_ct in CRITICAL_ASSETS:
        try:
            status, ct, data, final_url = http_get(url)
            ok = status == 200 and len(data) > 0 and (expected_ct.lower() in ct.lower())
            note = "OK" if ok else f"status={status} ct={ct!r} bytes={len(data)}"
            if not ok:
                failures.append(f"asset {url}: {note}")
            elif final_url != url and "/login" in final_url:
                note = f"OK (redirects to {final_url})"
            rows.append({"url": url, "status": status, "ok": ok, "note": note})
        except Exception as exc:
            failures.append(f"asset {url}: {exc}")
            rows.append({"url": url, "status": 0, "ok": False, "note": str(exc)})
    return rows, failures


def audit_org_repos(token: str | None) -> tuple[list[dict[str, object]], list[str], list[str]]:
    status, repos_data = gh_api(f"orgs/{ORG}/repos?type=public&per_page=50", token)
    if status != 200 or not isinstance(repos_data, list):
        return [], [f"Failed to list public repos for org '{ORG}' (HTTP {status})"], []

    rows: list[dict[str, object]] = []
    failures: list[str] = []
    advisories: list[str] = []

    for repo in sorted(repos_data, key=lambda r: r.get("name", "")):
        name = repo["name"]
        if repo.get("archived"):
            continue
        lic = (repo.get("license") or {}).get("spdx_id") or "CUSTOM/PROPRIETARY"

        # Community health score
        cp_status, cp_data = gh_api(f"repos/{ORG}/{name}/community/profile", token)
        health_pct = cp_data.get("health_percentage", "?") if cp_status == 200 and isinstance(cp_data, dict) else "?"

        # Ensure pure Apache-2.0 repos never carry root COMMERCIAL_LICENSE.md
        if name in PURE_APACHE_REPOS:
            cl_status, _ = gh_api(f"repos/{ORG}/{name}/contents/COMMERCIAL_LICENSE.md", token)
            if cl_status == 200:
                failures.append(f"{ORG}/{name}: forbidden root COMMERCIAL_LICENSE.md detected on pure Apache-2.0 repo")

        # Audit workflows via Contents API
        wf_status, wf_list = gh_api(f"repos/{ORG}/{name}/contents/.github/workflows", token)
        wf_count = 0
        unpinned = 0
        self_hosted = 0
        node20_hits: set[str] = set()
        if wf_status == 200 and isinstance(wf_list, list):
            for entry in wf_list:
                if not isinstance(entry, dict) or not str(entry.get("name", "")).endswith((".yml", ".yaml")):
                    continue
                wf_count += 1
                f_status, f_data = gh_api(f"repos/{ORG}/{name}/contents/.github/workflows/{entry['name']}", token)
                if f_status != 200 or not isinstance(f_data, dict) or not f_data.get("content"):
                    continue
                content = base64.b64decode(f_data["content"]).decode("utf-8", errors="ignore")
                if re.search(r"runs-on:\s*.*(?:self-hosted|mac-mini)", content, re.IGNORECASE):
                    self_hosted += 1
                    failures.append(f"{ORG}/{name}/.github/workflows/{entry['name']}: forbidden self-hosted runner")
                for m in re.finditer(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"#\s]+)['\"]?", content, re.MULTILINE):
                    ref = m.group(1).strip()
                    if ref.startswith("./") or ORG_REUSABLE_RE.match(ref):
                        continue
                    if not SHA_PIN_RE.match(ref):
                        unpinned += 1
                        failures.append(f"{ORG}/{name}/.github/workflows/{entry['name']}: unpinned action '{ref}'")
                for sha, desc in DEPRECATED_NODE20_SHAS.items():
                    if sha in content:
                        node20_hits.add(desc)

        if node20_hits:
            advisories.append(f"{ORG}/{name}: deprecated Node 20 action(s) in workflows -> {', '.join(sorted(node20_hits))}")

        rows.append({
            "repo": f"{ORG}/{name}",
            "license": lic,
            "health": f"{health_pct}%",
            "workflows": wf_count,
            "unpinned": unpinned,
            "self_hosted": self_hosted,
            "node20": ", ".join(sorted(node20_hits)) if node20_hits else "clean",
        })

    return rows, failures, advisories


def render_summary(
    asset_rows: list[dict[str, object]],
    repo_rows: list[dict[str, object]],
    failures: list[str],
    advisories: list[str],
) -> str:
    lines = [
        "## FDBase Organization Health & Drift Sentinel",
        "",
        "### 1. Live External URLs, Hero Assets & Feeds",
        "",
        "| Target | HTTP | Status |",
        "| :--- | :---: | :--- |",
    ]
    for r in asset_rows:
        badge = "PASS" if r["ok"] else "FAIL"
        lines.append(f"| `{r['url']}` | `{r['status']}` | **{badge}** — {r['note']} |")

    lines.extend([
        "",
        "### 2. Public Organization Repositories Posture",
        "",
        "| Repository | License | Health | Workflows | Unpinned | Self-Hosted | Node 20 Drift |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ])
    for r in repo_rows:
        lines.append(
            f"| `{r['repo']}` | `{r['license']}` | {r['health']} | {r['workflows']} | {r['unpinned']} | {r['self_hosted']} | {r['node20']} |"
        )

    if advisories:
        lines.extend(["", "### Advisories (Non-Blocking Upgrade Opportunities)", ""])
        for adv in advisories:
            lines.append(f"- {adv}")

    if failures:
        lines.extend(["", "### Blocking Failures", ""])
        for f in failures:
            lines.append(f"- {f}")

    return "\n".join(lines) + "\n"


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    asset_rows, asset_failures = check_live_assets()
    repo_rows, repo_failures, advisories = audit_org_repos(token)
    failures = asset_failures + repo_failures
    summary = render_summary(asset_rows, repo_rows, failures, advisories)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with Path(summary_path).open("a", encoding="utf-8") as fh:
            fh.write(summary)
    print(summary)

    if failures:
        print(f"FAIL: {len(failures)} blocking health violation(s) detected.", file=sys.stderr)
        return 1
    print(f"PASS: Org health sentinel verified {len(asset_rows)} live assets and {len(repo_rows)} public repositories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
