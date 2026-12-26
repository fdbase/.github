#!/usr/bin/env python3
"""FDBase Organization Live Health, External Asset & CI Drift Sentinel.

Audits:
1. Live external URLs, profile hero images, Atom feeds & org Discussions links
   referenced by fdbase/.github (plus all https:// links extracted from org docs).
2. Public repositories under github.com/fdbase via GitHub REST API:
   - Community health score & Apache-2.0 root license boundary (zero leaked COMMERCIAL_LICENSE.md).
   - Workflow SHA pinning, zero self-hosted runners, CI Gate presence, Dependabot config,
     latest `main` workflow run status, and deprecated Node 20 Action drift advisories.
3. Emits a concise Markdown Org Health Dashboard to $GITHUB_STEP_SUMMARY (or stdout),
   or structured JSON when `--json` is passed.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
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
CI_GATE_NAME_RE = re.compile(r"^\s*name:\s*['\"]?CI Gate['\"]?\s*$", re.MULTILINE)
URL_RE = re.compile(r"https://[^\s<>'\"`)\]]+")
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")

DOC_URL_SOURCES = (
    "profile/README.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "SUPPORT.md",
    "TRADEMARK.md",
    "FUNDING.yml",
    "docs/COMMERCIAL_LICENSE.md",
    ".github/ISSUE_TEMPLATE/config.yml",
)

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

BOT_WALL_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}


def _clean_extracted_url(raw: str) -> str:
    url = raw.strip().rstrip(".,;:!?)>\"'")
    while url.endswith(")") and url.count("(") < url.count(")"):
        url = url[:-1]
    return url


def _is_ignored_doc_url(url: str) -> bool:
    if any(tok in url for tok in ("{", "}", "<", ">", "YOUR_", "...")):
        return True
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "example.com", "example.org"):
        return True
    if host.endswith(".example.com") or host.endswith(".local"):
        return True
    return False


def extract_doc_urls(root: Path = ROOT) -> list[str]:
    """Scan org community docs and extract deduplicated live https:// URLs."""
    seen: set[str] = set()
    urls: list[str] = []
    for rel in DOC_URL_SOURCES:
        path = root / rel
        if not path.is_file():
            continue
        in_fence = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for m in URL_RE.finditer(line):
                candidate = _clean_extracted_url(m.group(0))
                if not candidate or _is_ignored_doc_url(candidate):
                    continue
                if candidate not in seen:
                    seen.add(candidate)
                    urls.append(candidate)
    return urls


def _is_bot_or_login_gated(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/").lower()
    if host in BOT_WALL_HOSTS:
        return True
    if host == "github.com" and path.endswith("/security/advisories/new"):
        return True
    return False


def _is_first_party_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()
    if host == "fdbase.com" or host.endswith(".fdbase.com"):
        return True
    if host == "github.com" and (path.startswith("/fdbase") or path.startswith("/orgs/fdbase")):
        return True
    return False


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


def check_live_assets(root: Path = ROOT) -> tuple[list[dict[str, object]], list[str]]:
    rows: list[dict[str, object]] = []
    failures: list[str] = []
    checked_norm: set[str] = set()

    for url, expected_ct in CRITICAL_ASSETS:
        checked_norm.add(url.rstrip("/"))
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

    for url in extract_doc_urls(root):
        if url.rstrip("/") in checked_norm:
            continue
        checked_norm.add(url.rstrip("/"))
        gated = _is_bot_or_login_gated(url)
        first_party = _is_first_party_url(url)
        try:
            status, _ct, _data, final_url = http_get(url)
            if status == 404 or status >= 500:
                ok = False
                note = f"doc link broken (HTTP {status})"
            elif gated and status in (401, 403, 429):
                ok = True
                note = f"OK (bot/login-gated HTTP {status})"
            elif 200 <= status < 400:
                ok = True
                note = "OK (doc link)"
                if final_url != url and "/login" in final_url:
                    note = f"OK (doc link redirects to login)"
            elif not first_party and status in (403, 429):
                ok = True
                note = f"OK (external bot-wall HTTP {status})"
            else:
                ok = False
                note = f"doc link HTTP {status}"
            if not ok:
                failures.append(f"doc-url {url}: {note}")
            rows.append({"url": url, "status": status, "ok": ok, "note": note})
        except Exception as exc:
            failures.append(f"doc-url {url}: {exc}")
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

        # Latest main CI workflow run status (prefer primary ci.yml; fall back to all workflows)
        runs_status, runs_data = gh_api(
            f"repos/{ORG}/{name}/actions/workflows/ci.yml/runs?branch=main&per_page=1",
            token,
        )
        wf_runs = (
            runs_data.get("workflow_runs")
            if runs_status == 200 and isinstance(runs_data, dict)
            else None
        )
        if not (isinstance(wf_runs, list) and wf_runs):
            runs_status, runs_data = gh_api(
                f"repos/{ORG}/{name}/actions/runs?branch=main&per_page=1",
                token,
            )
            wf_runs = (
                runs_data.get("workflow_runs")
                if runs_status == 200 and isinstance(runs_data, dict)
                else None
            )
        latest_ci = "none"
        if isinstance(wf_runs, list) and wf_runs and isinstance(wf_runs[0], dict):
            latest_ci = str(wf_runs[0].get("conclusion") or wf_runs[0].get("status") or "unknown")

        # Dependabot configuration check
        dep_status, _ = gh_api(f"repos/{ORG}/{name}/contents/.github/dependabot.yml", token)
        dependabot = "yes" if dep_status == 200 else "no"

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
        has_ci_gate = False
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
                if CI_GATE_NAME_RE.search(content):
                    has_ci_gate = True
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
            "latest_ci": latest_ci,
            "ci_gate": "yes" if has_ci_gate else "no",
            "dependabot": dependabot,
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
        "| Repository | License | Health | Workflows | Latest CI | CI Gate | Dependabot | Unpinned | Self-Hosted | Node 20 Drift |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for r in repo_rows:
        latest_ci = r.get("latest_ci", "n/a")
        ci_gate = r.get("ci_gate", "n/a")
        dependabot = r.get("dependabot", "n/a")
        lines.append(
            f"| `{r['repo']}` | `{r['license']}` | {r['health']} | {r['workflows']} | {latest_ci} | {ci_gate} | {dependabot} | {r['unpinned']} | {r['self_hosted']} | {r['node20']} |"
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FDBase Organization Live Health, External Asset & CI Drift Sentinel.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report instead of Markdown")
    parser.add_argument("--skip-network", action="store_true", help="Skip live HTTP & GitHub API checks (offline dry-run)")
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    if args.skip_network:
        doc_urls = extract_doc_urls(ROOT)
        asset_rows: list[dict[str, object]] = [
            {"url": u, "status": 0, "ok": True, "note": "SKIPPED (--skip-network)"}
            for u in doc_urls
        ]
        asset_failures: list[str] = []
        repo_rows: list[dict[str, object]] = []
        repo_failures: list[str] = []
        advisories: list[str] = []
    else:
        asset_rows, asset_failures = check_live_assets(ROOT)
        repo_rows, repo_failures, advisories = audit_org_repos(token)

    failures = asset_failures + repo_failures

    if args.json:
        payload = {
            "passed": len(failures) == 0,
            "skip_network": args.skip_network,
            "assets": asset_rows,
            "repos": repo_rows,
            "advisories": advisories,
            "failures": failures,
        }
        print(json.dumps(payload, indent=2))
        return 0 if not failures else 1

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
