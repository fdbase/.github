from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import yaml


ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT / ".github" / "workflows"


def extract_heredoc_python(run_script: str) -> str:
    """Extract the first python3 <<'PY' ... PY block from a workflow step run script."""
    m = re.search(r"python3\b[^\n]*<<'PY'\n(.*?)\nPY(?:\n|$)", run_script, re.DOTALL)
    if not m:
        raise AssertionError("Expected embedded python3 <<'PY' block in workflow step")
    return m.group(1)


def init_temp_git_repo(tmp: Path, files: dict[str, str | bytes]) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.email", "test@fdbase.com"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.name", "FDBase Test"], cwd=tmp, check=True)
    for rel, content in files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)


class TestReusableWorkflowContracts(unittest.TestCase):
    def test_reusable_workflows_structure_and_hardening(self) -> None:
        reusables = sorted(WORKFLOWS_DIR.glob("reusable-*.yml"))
        self.assertGreaterEqual(len(reusables), 5)

        sha_pin_re = re.compile(
            r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$"
        )
        errors: list[str] = []

        for wf in sorted(WORKFLOWS_DIR.glob("*.yml")):
            doc = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
            triggers = doc.get("on") if "on" in doc else doc.get(True)

            if wf.name.startswith("reusable-"):
                if not isinstance(triggers, dict) or "workflow_call" not in triggers:
                    errors.append(f"{wf.name}: missing on.workflow_call trigger")
                if "permissions" not in doc:
                    errors.append(f"{wf.name}: missing top-level permissions")

            jobs = doc.get("jobs") or {}
            if not jobs:
                errors.append(f"{wf.name}: missing jobs")
                continue

            for job_id, job in jobs.items():
                if not isinstance(job, dict):
                    continue
                if "uses" not in job and "timeout-minutes" not in job:
                    errors.append(f"{wf.name}: job '{job_id}' missing timeout-minutes")

                runs_on = job.get("runs-on")
                labels = runs_on if isinstance(runs_on, list) else ([runs_on] if runs_on else [])
                for label in labels:
                    if isinstance(label, str) and re.search(r"self-hosted|mac-mini", label, re.IGNORECASE):
                        errors.append(f"{wf.name}: job '{job_id}' uses forbidden runner '{label}'")

                for idx, step in enumerate(job.get("steps") or [], start=1):
                    if not isinstance(step, dict):
                        continue
                    uses = step.get("uses")
                    if isinstance(uses, str):
                        ref = uses.strip()
                        if not ref.startswith("./") and not sha_pin_re.match(ref):
                            errors.append(f"{wf.name}: job '{job_id}' step {idx} unpinned action '{ref}'")
                        if ref.startswith("actions/checkout@"):
                            with_cfg = step.get("with") or {}
                            if with_cfg.get("persist-credentials") is not False:
                                errors.append(
                                    f"{wf.name}: job '{job_id}' step {idx} actions/checkout must set persist-credentials: false"
                                )

        self.assertEqual(errors, [], "\n".join(errors))

    def test_workflows_pr_only_cancel_and_ci_gate_not_cancelled(self) -> None:
        errors: list[str] = []
        for wf in sorted(WORKFLOWS_DIR.glob("*.yml")):
            doc = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
            concurrency = doc.get("concurrency")
            if isinstance(concurrency, dict):
                cip = concurrency.get("cancel-in-progress")
                if cip != "${{ github.event_name == 'pull_request' }}":
                    errors.append(
                        f"{wf.name}: concurrency.cancel-in-progress must be PR-only "
                        f"(\"${{{{ github.event_name == 'pull_request' }}}}\"), got {cip!r}"
                    )
            jobs = doc.get("jobs") or {}
            ci_gate = jobs.get("ci-gate") if isinstance(jobs, dict) else None
            if isinstance(ci_gate, dict):
                gate_if = ci_gate.get("if")
                if gate_if != "${{ !cancelled() }}":
                    errors.append(
                        f"{wf.name}: ci-gate must use \"if: ${{{{ !cancelled() }}}}\", got {gate_if!r}"
                    )
        self.assertEqual(errors, [], "\n".join(errors))

    def test_fast_check_script_and_makefile_contract(self) -> None:
        fast_script = ROOT / "scripts" / "fast-check.sh"
        makefile = ROOT / "Makefile"
        self.assertTrue(fast_script.is_file(), "Missing scripts/fast-check.sh")
        self.assertTrue(os.access(fast_script, os.X_OK), "scripts/fast-check.sh must be executable")
        self.assertTrue(makefile.is_file(), "Missing Makefile")
        self.assertIn("fast:", makefile.read_text(encoding="utf-8"))

        res = subprocess.run(["bash", "-n", str(fast_script)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)

        if shutil.which("shellcheck"):
            sc = subprocess.run(["shellcheck", "-S", "warning", str(fast_script)], capture_output=True, text=True)
            self.assertEqual(sc.returncode, 0, msg=sc.stdout + sc.stderr)

    def test_action_shas_match_ci_cd_standard(self) -> None:
        standard_text = (ROOT / "CI_CD_STANDARD.md").read_text(encoding="utf-8")
        approved = set(
            re.findall(
                r"`([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40})`",
                standard_text,
            )
        )
        self.assertGreaterEqual(len(approved), 10)

        missing: list[str] = []
        for wf in sorted(WORKFLOWS_DIR.glob("*.yml")):
            doc = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
            for job_id, job in (doc.get("jobs") or {}).items():
                for step in (job or {}).get("steps") or []:
                    uses = (step or {}).get("uses")
                    if isinstance(uses, str) and "@" in uses and not uses.startswith("./"):
                        if uses.strip() not in approved:
                            missing.append(f"{wf.name} ({job_id}): {uses.strip()} not in CI_CD_STANDARD.md SHA table")

        self.assertEqual(missing, [], "\n".join(missing))

    def test_shellcheck_all_workflow_scripts(self) -> None:
        if not shutil.which("shellcheck"):
            self.skipTest("shellcheck is not installed")

        failures: list[str] = []
        for wf in sorted(WORKFLOWS_DIR.glob("*.yml")):
            doc = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
            for job_id, job in (doc.get("jobs") or {}).items():
                for idx, step in enumerate((job or {}).get("steps") or [], start=1):
                    run = (step or {}).get("run")
                    if not isinstance(run, str) or not run.strip():
                        continue
                    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False, encoding="utf-8") as tmp:
                        tmp.write("#!/usr/bin/env bash\n")
                        tmp.write(run)
                        tmp_path = Path(tmp.name)
                    try:
                        res = subprocess.run(
                            ["shellcheck", "-S", "warning", str(tmp_path)],
                            capture_output=True,
                            text=True,
                        )
                        if res.returncode != 0:
                            failures.append(
                                f"{wf.name} job={job_id} step={idx} ({step.get('name', '')}):\n{res.stdout.strip()}"
                            )
                    finally:
                        tmp_path.unlink(missing_ok=True)

        self.assertEqual(failures, [], "\n\n".join(failures))


class TestHygieneExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        hygiene_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-hygiene.yml").read_text(encoding="utf-8"))
        cls.hygiene_script = extract_heredoc_python(hygiene_wf["jobs"]["hygiene"]["steps"][1]["run"])

        fitout_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-fitout-ci.yml").read_text(encoding="utf-8"))
        fitout_steps = fitout_wf["jobs"]["hygiene-and-conformance"]["steps"]
        cls.fitout_hygiene_script = extract_heredoc_python(fitout_steps[1]["run"])
        cls.fitout_meta_script = extract_heredoc_python(fitout_steps[2]["run"])

    def _run_hygiene(self, script: str, files: dict[str, str | bytes]) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            init_temp_git_repo(tmp, files)
            env = {
                **os.environ,
                "CHECK_YAML": "true",
                "CHECK_JSON": "true",
                "CHECK_SHA_PINS": "true",
                "CHECK_SECRETS": "true",
                "CHECK_LOCAL_PATHS": "true",
                "FORBID_SELF_HOSTED": "true",
                "YAML_IGNORE_REGEX": "",
                "PATH_IGNORE_REGEX": "",
            }
            return subprocess.run(
                ["python3", "-c", script],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
            )

    def test_hygiene_passes_clean_repo_with_benign_fixtures(self) -> None:
        benign_files = {
            "README.md": (
                "Placeholder token " + "sk-" + "ant-xxx" + "123456789012345678901234567890\n"
                "Official AWS doc example " + "AKIA" + "IOSFODNN7EXAMPLE\n"
            ),
            ".env.example": "API_KEY=replace_me\n",
            "tsconfig.json": "{\n  // JSONC comment allowed\n  \"compilerOptions\": {}\n}\n",
            "deploy/helm/app/Chart.yaml": "apiVersion: v2\nname: app\nversion: 0.1.0\n",
            "deploy/helm/app/templates/cm.yaml": "apiVersion: v1\ndata:\n  {{- if .Values.x }}\n  a: b\n  {{- end }}\n",
            "templates/starter/ontology.yaml": "version: 1\nlabel: \"{{trigger.name}}\"\n",
            ".github/workflows/ci.yml": (
                "name: CI\non: push\npermissions:\n  contents: read\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n"
                "    steps:\n      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n"
            ),
            ".github/actions/helper/action.yml": (
                "name: Helper\nruns:\n  using: composite\n  steps:\n"
                "    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n"
            ),
        }
        for label, script in (("reusable-hygiene", self.hygiene_script), ("reusable-fitout-ci", self.fitout_hygiene_script)):
            with self.subTest(workflow=label):
                res = self._run_hygiene(script, benign_files)
                self.assertEqual(res.returncode, 0, msg=f"stdout={res.stdout}\nstderr={res.stderr}")

    def test_hygiene_rejects_modern_secrets_paths_env_and_unpinned_composite_actions(self) -> None:
        # Dynamically construct synthetic secrets via join so neither source nor bytecode embeds literals.
        anthropic_tok = "".join(["sk", "-", "ant-api03-", "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"])
        openai_proj_tok = "".join(["sk", "-", "proj-", "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"])
        stripe_live_tok = "".join(["sk", "_", "live_", "51AbCdEfGhIjKlMnOpQrStUvWx"])
        gh_server_tok = "".join(["ghs", "_", "A1B2C3D4E5F6G7H8I9J0K1L2M3"])
        google_api_tok = "".join(["AIza", "SyA1B2C3D4E5F6G7H8I9J0K1L2M3N4O5P6Q"])
        enc_priv_key = "".join(["-----BEGIN ", "ENCRYPTED PRIVATE KEY-----"])
        mac_path = "".join(["/Users", "/alice/dev/repo"])

        bad_files = {
            ".env.local": "SECRET=1\n",
            "leaks.txt": "\n".join([
                anthropic_tok,
                openai_proj_tok,
                stripe_live_tok,
                gh_server_tok,
                google_api_tok,
                enc_priv_key,
                mac_path,
            ]) + "\n",
            "templates/broken/ontology.yaml": "bad: [unclosed\n",
            ".github/workflows/bad.yml": (
                "name: Bad\non: push\npermissions: write-all\njobs:\n  b:\n    runs-on: self-hosted\n"
                "    steps:\n      - uses: actions/checkout@v4\n"
                "      - run: echo " + "".join(["$", "{{", " github.event.pull_request.title ", "}}"]) + "\n"
            ),
            ".github/actions/bad/action.yml": (
                "name: BadAction\nruns:\n  using: composite\n  steps:\n"
                "    - uses: actions/setup-node@v6\n"
            ),
        }
        for label, script in (("reusable-hygiene", self.hygiene_script), ("reusable-fitout-ci", self.fitout_hygiene_script)):
            with self.subTest(workflow=label):
                res = self._run_hygiene(script, bad_files)
                self.assertNotEqual(res.returncode, 0)
                stderr = res.stderr
                self.assertIn("secret-file: tracked env file is forbidden: .env.local", stderr)
                self.assertIn("leaks.txt:1 matches a high-confidence token pattern", stderr)
                self.assertIn("leaks.txt:2 matches a high-confidence token pattern", stderr)
                self.assertIn("leaks.txt:3 matches a high-confidence token pattern", stderr)
                self.assertIn("leaks.txt:4 matches a high-confidence token pattern", stderr)
                self.assertIn("leaks.txt:5 matches a high-confidence token pattern", stderr)
                self.assertIn("private-key: leaks.txt:6", stderr)
                self.assertIn("local-path: leaks.txt:7", stderr)
                self.assertIn("yaml-syntax: templates/broken/ontology.yaml", stderr)
                self.assertIn("forbidden-runner: .github/workflows/bad.yml", stderr)
                self.assertIn("unpinned-action: .github/workflows/bad.yml", stderr)
                self.assertIn("unpinned-action: .github/actions/bad/action.yml", stderr)
                self.assertIn("workflow-perms: .github/workflows/bad.yml", stderr)
                self.assertIn("workflow-timeout: .github/workflows/bad.yml", stderr)
                self.assertIn("script-injection: .github/workflows/bad.yml", stderr)

    def test_fitout_metadata_validation_and_path_traversal_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            gh_out = tmp / "github_output.txt"
            pack_dir = tmp / "fitout-demo"
            pack_dir.mkdir()
            (pack_dir / "fitout.json").write_text(
                json.dumps({"slug": "fitout-demo", "version": "1.2.3"}), encoding="utf-8"
            )
            (pack_dir / "fdbase-extension.json").write_text(
                json.dumps({"slug": "fitout-demo", "version": "1.2.3", "license": "PROPRIETARY"}),
                encoding="utf-8",
            )

            # Valid monorepo bundle_dir succeeds
            res_ok = subprocess.run(
                ["python3", "-c", self.fitout_meta_script],
                cwd=tmp,
                env={
                    **os.environ,
                    "INPUT_FITOUT_SLUG": "fitout-demo",
                    "INPUT_BUNDLE_DIR": "fitout-demo",
                    "GITHUB_OUTPUT": str(gh_out),
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ok.returncode, 0, msg=res_ok.stderr)
            self.assertIn("slug=fitout-demo", gh_out.read_text(encoding="utf-8"))
            self.assertIn("version=1.2.3", gh_out.read_text(encoding="utf-8"))

            # Path traversal bundle_dir is rejected
            res_escape = subprocess.run(
                ["python3", "-c", self.fitout_meta_script],
                cwd=tmp,
                env={
                    **os.environ,
                    "INPUT_FITOUT_SLUG": "",
                    "INPUT_BUNDLE_DIR": "../outside",
                    "GITHUB_OUTPUT": str(gh_out),
                },
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_escape.returncode, 0)
            self.assertIn("escapes repository root", res_escape.stderr)

            # Slug mismatch is rejected
            res_mismatch = subprocess.run(
                ["python3", "-c", self.fitout_meta_script],
                cwd=tmp,
                env={
                    **os.environ,
                    "INPUT_FITOUT_SLUG": "fitout-other",
                    "INPUT_BUNDLE_DIR": "fitout-demo",
                    "GITHUB_OUTPUT": str(gh_out),
                },
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_mismatch.returncode, 0)
            self.assertIn("does not match", res_mismatch.stderr)


class TestCommunityHealthAndDocs(unittest.TestCase):
    def test_required_files_and_license_isolation(self) -> None:
        self.assertFalse(
            (ROOT / "COMMERCIAL_LICENSE.md").exists(),
            "COMMERCIAL_LICENSE.md must live under docs/COMMERCIAL_LICENSE.md (never repo root)",
        )
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Apache License", license_text)
        self.assertIn("Version 2.0", license_text)
        self.assertNotIn("FDBase Open Source License", license_text)

        required = [
            "LICENSE",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "CODE_OF_CONDUCT.md",
            "SUPPORT.md",
            "TRADEMARK.md",
            "FUNDING.yml",
            "CI_CD_STANDARD.md",
            "README.md",
            "docs/COMMERCIAL_LICENSE.md",
            "profile/README.md",
            "profile/assets/fdbase-wordmark-en-light.svg",
            "profile/assets/fdbase-wordmark-en-dark.svg",
            ".github/CODEOWNERS",
            ".github/dependabot.yml",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/config.yml",
            ".github/ISSUE_TEMPLATE/01-bug.yml",
            ".github/ISSUE_TEMPLATE/02-feature.yml",
            ".github/workflows/reusable-rust-ci.yml",
            ".github/workflows/reusable-python-ci.yml",
            ".github/workflows/health-sentinel.yml",
            "scripts/sync_workflows.py",
            "scripts/org_hygiene.py",
            "scripts/org_health_audit.py",
        ]
        for rel in required:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing required file: {rel}")
            self.assertGreater(p.stat().st_size, 0, f"Empty required file: {rel}")

    def test_funding_yml_schema(self) -> None:
        valid_keys = {
            "github", "patreon", "open_collective", "ko_fi", "tidelift",
            "community_bridge", "liberapay", "issuehunt", "lfx_crowdfunding",
            "polar", "buy_me_a_coffee", "thanks_dev", "custom",
        }
        doc = yaml.safe_load((ROOT / "FUNDING.yml").read_text(encoding="utf-8"))
        self.assertIsInstance(doc, dict)
        self.assertTrue(doc)
        self.assertEqual(set(doc.keys()) - valid_keys, set())
        custom = doc.get("custom")
        if custom is not None:
            urls = [custom] if isinstance(custom, str) else custom
            self.assertIsInstance(urls, list)
            self.assertTrue(1 <= len(urls) <= 4)
            for u in urls:
                self.assertIsInstance(u, str)
                self.assertTrue(u.startswith("https://"), f"FUNDING.yml custom URL must use https://: {u}")

    def test_issue_templates_schema_and_unique_ids(self) -> None:
        valid_types = {"markdown", "textarea", "input", "dropdown", "checkboxes"}
        templates = sorted((ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.y*ml"))
        self.assertGreaterEqual(len(templates), 2)

        for tpl in templates:
            doc = yaml.safe_load(tpl.read_text(encoding="utf-8"))
            self.assertIsInstance(doc, dict, f"{tpl.name}: YAML root must be mapping")
            if tpl.name == "config.yml":
                links = doc.get("contact_links")
                self.assertIsInstance(links, list)
                self.assertTrue(links)
                for item in links:
                    for key in ("name", "url", "about"):
                        self.assertIsInstance(item.get(key), str)
                        self.assertTrue(item[key].strip())
                    self.assertTrue(item["url"].startswith("https://"))
            else:
                for key in ("name", "description"):
                    self.assertIsInstance(doc.get(key), str)
                    self.assertTrue(doc[key].strip())
                body = doc.get("body")
                self.assertIsInstance(body, list)
                self.assertTrue(body)
                seen_ids: set[str] = set()
                for field in body:
                    self.assertIn(field.get("type"), valid_types)
                    self.assertIsInstance(field.get("attributes"), dict)
                    fid = field.get("id")
                    if fid is not None:
                        self.assertNotIn(fid, seen_ids, f"{tpl.name}: duplicate field id '{fid}'")
                        seen_ids.add(fid)

    def test_markdown_and_profile_html_assets_and_projected_links(self) -> None:
        link_re = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
        fence_re = re.compile(r"^\s*```")
        # Community health files projected onto other org repos must use absolute URLs.
        projected_files = {"SECURITY.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SUPPORT.md"}
        errors: list[str] = []

        for md in sorted(ROOT.rglob("*.md")):
            if ".git" in md.parts or ".dotbox" in md.parts:
                continue
            rel_md = md.relative_to(ROOT).as_posix()
            in_fence = False
            for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), start=1):
                if fence_re.match(line):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                for m in link_re.finditer(line):
                    target = m.group(1)
                    if target.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    if rel_md in projected_files:
                        errors.append(
                            f"{rel_md}:{lineno}: org-projected health file must use absolute URL instead of '{target}'"
                        )
                        continue
                    clean = target.split("#", 1)[0]
                    if clean and not (md.parent / clean).resolve().exists():
                        errors.append(f"{rel_md}:{lineno}: broken relative link '{target}'")

        # Validate profile/README.md HTML <source srcset> and <img src> local assets and ban flaky raw.githubusercontent.com hotlinks.
        profile_md = ROOT / "profile" / "README.md"
        profile_text = profile_md.read_text(encoding="utf-8")
        self.assertNotIn(
            "raw.githubusercontent.com",
            profile_text,
            "profile/README.md must not hotlink flaky raw.githubusercontent.com; vendor assets under profile/assets/",
        )
        for attr_val in re.findall(r'(?:src|srcset)="([^"]+)"', profile_text):
            if attr_val.startswith(("http://", "https://")):
                continue
            asset = (profile_md.parent / attr_val).resolve()
            if not asset.is_file() or asset.stat().st_size == 0:
                errors.append(f"profile/README.md: missing or empty local asset '{attr_val}'")

        # Prevent stale retired repo names in CI_CD_STANDARD.md (DECISIONS #45 unified 8-repo topology).
        std_text = (ROOT / "CI_CD_STANDARD.md").read_text(encoding="utf-8")
        for retired in ("open-office-kit", "workspace-suite", "`templates`、`registry`"):
            if retired in std_text:
                errors.append(f"CI_CD_STANDARD.md contains retired pre-DECISIONS-#45 repository reference: {retired}")

        self.assertEqual(errors, [], "\n".join(errors))


class TestGoAndFitOutWorkflowEdgeCases(unittest.TestCase):
    def test_go_ci_cgo_zero_full_mode_does_not_invoke_race(self) -> None:
        go_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-go-ci.yml").read_text(encoding="utf-8"))
        run_step = go_wf["jobs"]["go-ci"]["steps"][3]["run"]

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fake_bin = tmp / "bin"
            fake_bin.mkdir()
            log_file = tmp / "go_calls.log"
            fake_go = fake_bin / "go"
            fake_go.write_text(
                "#!/usr/bin/env bash\n"
                f'echo "CGO_ENABLED=${{CGO_ENABLED:-unset}} args=$*" >> "{log_file}"\n',
                encoding="utf-8",
            )
            fake_go.chmod(0o755)

            base_env = {
                **os.environ,
                "PATH": f"{fake_bin}:{os.environ['PATH']}",
                "EVENT_NAME": "push",
                "INPUT_WORKDIR": str(tmp),
                "INPUT_MODE": "auto",
                "INPUT_TEST_PACKAGES": "./...",
                "INPUT_TEST_PARALLEL": "4",
                "INPUT_RUN_VET": "true",
                "INPUT_CGO_ENABLED": "0",
                "INPUT_EXTRA_CMD": "",
            }

            # 1) cgo-enabled=0 + race=auto on main push: must NOT pass -race under CGO_ENABLED=0
            res_auto = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_step],
                env={**base_env, "INPUT_RACE": "auto"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_auto.returncode, 0, msg=res_auto.stderr)
            calls_auto = log_file.read_text(encoding="utf-8")
            self.assertIn("CGO_ENABLED=0 args=vet ./...", calls_auto)
            self.assertIn("CGO_ENABLED=0 args=test -p 4 -count=1 ./...", calls_auto)
            self.assertNotIn("-race", calls_auto)

            # 2) cgo-enabled=0 + race=true on main push: runs CGO_ENABLED=0 test then CGO_ENABLED=1 -race
            log_file.unlink()
            res_true = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_step],
                env={**base_env, "INPUT_RACE": "true"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_true.returncode, 0, msg=res_true.stderr)
            calls_true = log_file.read_text(encoding="utf-8")
            self.assertIn("CGO_ENABLED=0 args=test -p 4 -count=1 ./...", calls_true)
            self.assertIn("CGO_ENABLED=1 args=test -p 4 -race -count=1 ./...", calls_true)

    def test_fitout_release_supports_scoped_monorepo_tags_and_unique_checksums(self) -> None:
        fitout_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-fitout-ci.yml").read_text(encoding="utf-8"))
        rel_job = fitout_wf["jobs"]["release-bundle"]
        self.assertIn("refs/tags/{0}/v", rel_job["if"])
        self.assertIn("startsWith(github.ref, 'refs/tags/v')", rel_job["if"])

        publish_step = rel_job["steps"][-1]
        self.assertIn("inputs.publish_release", publish_step["if"])
        self.assertIn("refs/tags/{0}/v", publish_step["if"])

        pack_step = rel_job["steps"][2]["run"]
        self.assertIn('sha_file="${FITOUT_SLUG}-${FITOUT_VERSION}.sha256"', pack_step)
        self.assertIn('tag_ver="${REF_NAME##*/v}"', pack_step)


class TestControlPlaneAndParity(unittest.TestCase):
    def test_hygiene_rule_parity_across_cli_and_reusable_workflows(self) -> None:
        cli_text = (ROOT / "scripts" / "org_hygiene.py").read_text(encoding="utf-8")
        hygiene_wf = (WORKFLOWS_DIR / "reusable-hygiene.yml").read_text(encoding="utf-8")
        fitout_wf = (WORKFLOWS_DIR / "reusable-fitout-ci.yml").read_text(encoding="utf-8")

        required_symbols = (
            "LOCAL_PATH_RE",
            "PRIVATE_KEY_RE",
            "SECRET_TOKEN_RE",
            "UNTRUSTED_EXPR_RE",
            "SHA_PIN_RE",
            "ORG_REUSABLE_RE",
            "def is_helm_template(",
        )
        for sym in required_symbols:
            self.assertIn(sym, cli_text, f"scripts/org_hygiene.py missing {sym}")
            self.assertIn(sym, hygiene_wf, f"reusable-hygiene.yml missing {sym}")
            self.assertIn(sym, fitout_wf, f"reusable-fitout-ci.yml missing {sym}")

    def test_org_hygiene_cli_json_on_self_and_security_violations(self) -> None:
        cli_path = ROOT / "scripts" / "org_hygiene.py"
        res_self = subprocess.run(
            ["python3", str(cli_path), str(ROOT), "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(res_self.stdout)
        self.assertTrue(data["passed"], msg=data)
        self.assertGreater(data["stats"]["action_refs"], 25)

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inj = "".join(["$", "{{", " github.head_ref ", "}}"])
            init_temp_git_repo(tmp, {
                ".github/workflows/insecure.yml": (
                    "name: Insecure\non: pull_request\npermissions: write-all\njobs:\n  j:\n"
                    "    runs-on: ubuntu-latest\n    steps:\n"
                    "      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n"
                    f"      - run: echo {inj}\n"
                ),
            })
            res_bad = subprocess.run(
                ["python3", str(cli_path), str(tmp), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            bad_data = json.loads(res_bad.stdout)
            joined = "\n".join(bad_data["errors"])
            self.assertIn("workflow-perms:", joined)
            self.assertIn("workflow-timeout:", joined)
            self.assertIn("script-injection:", joined)

    def test_reusable_rust_pnpm_and_health_sentinel_contracts(self) -> None:
        rust_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-rust-ci.yml").read_text(encoding="utf-8"))
        rust_triggers = rust_wf.get("on") if "on" in rust_wf else rust_wf.get(True)
        rust_inputs = rust_triggers["workflow_call"]["inputs"]
        for key in (
            "working-directory",
            "mode",
            "run-fmt",
            "run-clippy",
            "test-args",
            "extra-command",
            "conformance-manifests",
            "core-ref",
            "timeout-minutes",
        ):
            self.assertIn(key, rust_inputs)

        pnpm_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-pnpm-ci.yml").read_text(encoding="utf-8"))
        step_names = [s.get("name", "") for s in pnpm_wf["jobs"]["pnpm-ci"]["steps"]]
        self.assertIn("Setup pnpm (explicit version)", step_names)
        self.assertIn("Setup pnpm (from packageManager)", step_names)

        sentinel_wf = yaml.safe_load((WORKFLOWS_DIR / "health-sentinel.yml").read_text(encoding="utf-8"))
        sentinel_triggers = sentinel_wf.get("on") if "on" in sentinel_wf else sentinel_wf.get(True)
        self.assertIn("schedule", sentinel_triggers)
        self.assertIn("workflow_dispatch", sentinel_triggers)
        self.assertEqual(sentinel_wf["permissions"], {"contents": "read"})

    def test_org_health_audit_summary_rendering(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("org_health_audit", ROOT / "scripts" / "org_health_audit.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        md = mod.render_summary(
            [{"url": "https://fdbase.com", "status": 200, "ok": True, "note": "OK"}],
            [{"repo": "fdbase/.github", "license": "Apache-2.0", "health": "100%", "workflows": 8, "unpinned": 0, "self_hosted": 0, "node20": "clean"}],
            [],
            ["fdbase/fdbase: deprecated Node 20 action(s)"],
        )
        self.assertIn("FDBase Organization Health & Drift Sentinel", md)
        self.assertIn("https://fdbase.com", md)
        self.assertIn("fdbase/.github", md)
        self.assertIn("Advisories", md)

    def test_sync_workflows_check_exits_zero(self) -> None:
        res = subprocess.run(
            ["python3", str(ROOT / "scripts" / "sync_workflows.py"), "--check", "--repo", str(ROOT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, msg=f"stdout={res.stdout}\nstderr={res.stderr}")
        self.assertIn("PASS:", res.stdout)

    def test_pwn_request_detection_across_all_three_scanners(self) -> None:
        hygiene_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-hygiene.yml").read_text(encoding="utf-8"))
        hygiene_script = extract_heredoc_python(hygiene_wf["jobs"]["hygiene"]["steps"][1]["run"])
        fitout_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-fitout-ci.yml").read_text(encoding="utf-8"))
        fitout_hygiene_script = extract_heredoc_python(
            fitout_wf["jobs"]["hygiene-and-conformance"]["steps"][1]["run"]
        )

        # Construct untrusted PR-head ref dynamically so this test file never triggers hygiene.
        pr_head_ref = "".join(["$", "{{", " github.event.pull_request", ".head.sha ", "}}"])
        bad_wf = (
            "name: PwnRequestTest\n"
            "on:\n"
            "  pull_request_target:\n"
            "permissions:\n"
            "  contents: read\n"
            "jobs:\n"
            "  build:\n"
            "    runs-on: ubuntu-latest\n"
            "    timeout-minutes: 5\n"
            "    steps:\n"
            "      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n"
            "        with:\n"
            f"          ref: {pr_head_ref}\n"
            "          persist-credentials: false\n"
        )
        files = {".github/workflows/pwn.yml": bad_wf}

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            init_temp_git_repo(tmp, files)

            # 1) scripts/org_hygiene.py CLI
            res_cli = subprocess.run(
                ["python3", str(ROOT / "scripts" / "org_hygiene.py"), str(tmp), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_cli.returncode, 0)
            cli_data = json.loads(res_cli.stdout)
            self.assertIn("pwn-request:", "\n".join(cli_data["errors"]))

            # 2) reusable-hygiene.yml & 3) reusable-fitout-ci.yml
            env = {
                **os.environ,
                "CHECK_YAML": "true",
                "CHECK_JSON": "true",
                "CHECK_SHA_PINS": "true",
                "CHECK_SECRETS": "true",
                "CHECK_LOCAL_PATHS": "true",
                "FORBID_SELF_HOSTED": "true",
                "CHECK_WORKFLOW_SECURITY": "true",
                "YAML_IGNORE_REGEX": "",
                "PATH_IGNORE_REGEX": "",
            }
            for label, script in (
                ("reusable-hygiene.yml", hygiene_script),
                ("reusable-fitout-ci.yml", fitout_hygiene_script),
            ):
                with self.subTest(scanner=label):
                    res = subprocess.run(
                        ["python3", "-c", script],
                        cwd=tmp,
                        env=env,
                        capture_output=True,
                        text=True,
                    )
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn("pwn-request:", res.stderr)

    def test_org_health_audit_doc_urls_and_skip_network_json(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("org_health_audit", ROOT / "scripts" / "org_health_audit.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        urls = mod.extract_doc_urls(ROOT)
        self.assertGreaterEqual(len(urls), 15)
        self.assertEqual(len(urls), len(set(urls)), "extract_doc_urls must return deduplicated URLs")
        for u in urls:
            self.assertTrue(u.startswith("https://"), f"Non-HTTPS URL extracted: {u}")
            self.assertNotIn("localhost", u.lower(), f"Localhost URL leaked: {u}")

        res = subprocess.run(
            ["python3", str(ROOT / "scripts" / "org_health_audit.py"), "--skip-network", "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["passed"])
        self.assertTrue(payload["skip_network"])
        self.assertIsInstance(payload["assets"], list)
        self.assertGreaterEqual(len(payload["assets"]), 15)
        self.assertEqual(payload["failures"], [])

    def test_org_health_audit_prefers_ci_yml_runs_with_fallback(self) -> None:
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("org_health_audit", ROOT / "scripts" / "org_health_audit.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        called_paths: list[str] = []

        def fake_gh_api(path: str, token: str | None) -> tuple[int, object]:
            called_paths.append(path)
            if path == "orgs/fdbase/repos?type=public&per_page=50":
                return 200, [
                    {"name": "app-with-ci", "archived": False, "license": {"spdx_id": "Apache-2.0"}},
                    {"name": "app-no-ci-yml", "archived": False, "license": {"spdx_id": "Apache-2.0"}},
                ]
            if path.endswith("/community/profile"):
                return 200, {"health_percentage": 100}
            if path == "repos/fdbase/app-with-ci/actions/workflows/ci.yml/runs?branch=main&per_page=1":
                return 200, {"workflow_runs": [{"conclusion": "success", "status": "completed"}]}
            if path == "repos/fdbase/app-with-ci/actions/runs?branch=main&per_page=1":
                return 200, {"workflow_runs": [{"conclusion": "failure", "status": "completed"}]}
            if path == "repos/fdbase/app-no-ci-yml/actions/workflows/ci.yml/runs?branch=main&per_page=1":
                return 404, None
            if path == "repos/fdbase/app-no-ci-yml/actions/runs?branch=main&per_page=1":
                return 200, {"workflow_runs": [{"conclusion": "neutral", "status": "completed"}]}
            if path.endswith("/contents/.github/dependabot.yml"):
                return 200, {"name": "dependabot.yml"}
            if path.endswith("/contents/.github/workflows"):
                return 200, []
            return 404, None

        with mock.patch.object(mod, "gh_api", side_effect=fake_gh_api):
            rows, failures, advisories = mod.audit_org_repos(token=None)

        self.assertEqual(failures, [])
        self.assertEqual(advisories, [])
        by_repo = {r["repo"]: r for r in rows}
        self.assertEqual(by_repo["fdbase/app-with-ci"]["latest_ci"], "success")
        self.assertEqual(by_repo["fdbase/app-no-ci-yml"]["latest_ci"], "neutral")
        self.assertIn(
            "repos/fdbase/app-with-ci/actions/workflows/ci.yml/runs?branch=main&per_page=1",
            called_paths,
        )
        self.assertNotIn(
            "repos/fdbase/app-with-ci/actions/runs?branch=main&per_page=1",
            called_paths,
        )
        self.assertIn(
            "repos/fdbase/app-no-ci-yml/actions/runs?branch=main&per_page=1",
            called_paths,
        )


class TestReusableWorkflowBehavior(unittest.TestCase):
    @staticmethod
    def _get_step_run(workflow_name: str, job_id: str, step_name: str) -> str:
        doc = yaml.safe_load((WORKFLOWS_DIR / workflow_name).read_text(encoding="utf-8"))
        for step in doc["jobs"][job_id]["steps"]:
            if step.get("name") == step_name:
                return step["run"]
        raise AssertionError(f"Step {step_name!r} not found in {workflow_name}:{job_id}")

    def test_reusable_pnpm_ci_behavioral_execution(self) -> None:
        run_script = self._get_step_run("reusable-pnpm-ci.yml", "pnpm-ci", "Parallel check & test, then build")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            summary_file = tmp / "summary.md"
            base_env = {
                **os.environ,
                "INPUT_WORKDIR": str(tmp),
                "GITHUB_STEP_SUMMARY": str(summary_file),
            }

            # (i) Passing check, test, build + non-empty GITHUB_STEP_SUMMARY
            res_ok = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={
                    **base_env,
                    "CHECK_CMD": "echo CHECK_OK",
                    "TEST_CMD": "echo TEST_OK",
                    "BUILD_CMD": "echo BUILD_OK",
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ok.returncode, 0, msg=res_ok.stderr)
            self.assertIn("CHECK_OK", res_ok.stdout)
            self.assertIn("TEST_OK", res_ok.stdout)
            self.assertIn("BUILD_OK", res_ok.stdout)
            self.assertTrue(summary_file.is_file() and summary_file.stat().st_size > 0)

            # (ii) Failing check exits non-zero AND stdout still contains both check and test logs
            res_fail = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={
                    **base_env,
                    "CHECK_CMD": "echo CHECK_FAIL_LOG; exit 1",
                    "TEST_CMD": "echo TEST_STILL_RAN_LOG",
                    "BUILD_CMD": "echo SHOULD_NOT_BUILD",
                },
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_fail.returncode, 0)
            self.assertIn("CHECK_FAIL_LOG", res_fail.stdout)
            self.assertIn("TEST_STILL_RAN_LOG", res_fail.stdout)
            self.assertNotIn("SHOULD_NOT_BUILD", res_fail.stdout)

            # (iii) Empty BUILD_CMD skips build cleanly
            res_nobuild = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={
                    **base_env,
                    "CHECK_CMD": "echo CHECK_ONLY",
                    "TEST_CMD": "echo TEST_ONLY",
                    "BUILD_CMD": "",
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_nobuild.returncode, 0, msg=res_nobuild.stderr)
            self.assertIn("CHECK_ONLY", res_nobuild.stdout)
            self.assertIn("TEST_ONLY", res_nobuild.stdout)

    def test_reusable_rust_ci_behavioral_execution(self) -> None:
        run_script = self._get_step_run(
            "reusable-rust-ci.yml", "rust-ci", "Run Rust format, clippy, tests & optional release build"
        )
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fake_bin = tmp / "bin"
            fake_bin.mkdir()
            log_file = tmp / "cargo_calls.log"
            fake_cargo = fake_bin / "cargo"
            fake_cargo.write_text(
                "#!/usr/bin/env bash\n"
                f'echo "$*" >> "{log_file}"\n',
                encoding="utf-8",
            )
            fake_cargo.chmod(0o755)
            summary_file = tmp / "summary.md"

            base_env = {
                **os.environ,
                "PATH": f"{fake_bin}:{os.environ['PATH']}",
                "INPUT_WORKDIR": str(tmp),
                "INPUT_MODE": "auto",
                "INPUT_RUN_FMT": "true",
                "INPUT_RUN_CLIPPY": "true",
                "INPUT_TEST_ARGS": "--workspace",
                "INPUT_EXTRA_CMD": "",
                "GITHUB_STEP_SUMMARY": str(summary_file),
            }

            # PR -> fast mode: fmt, clippy, test WITHOUT --release
            res_pr = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={**base_env, "EVENT_NAME": "pull_request"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_pr.returncode, 0, msg=res_pr.stderr)
            pr_calls = log_file.read_text(encoding="utf-8")
            self.assertIn("fmt --all -- --check", pr_calls)
            self.assertIn("clippy --workspace --all-targets -- -D warnings", pr_calls)
            self.assertIn("test --workspace", pr_calls)
            self.assertNotIn("--release", pr_calls)

            # Push -> full mode: adds build --workspace --release + writes GITHUB_STEP_SUMMARY
            log_file.unlink()
            summary_file.unlink(missing_ok=True)
            res_push = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={**base_env, "EVENT_NAME": "push"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_push.returncode, 0, msg=res_push.stderr)
            push_calls = log_file.read_text(encoding="utf-8")
            self.assertIn("build --workspace --release", push_calls)
            self.assertTrue(summary_file.is_file())
            self.assertIn("full", summary_file.read_text(encoding="utf-8"))

    def test_reusable_python_ci_behavioral_execution(self) -> None:
        py_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-python-ci.yml").read_text(encoding="utf-8"))
        triggers = py_wf.get("on") if "on" in py_wf else py_wf.get(True)
        inputs = triggers["workflow_call"]["inputs"]
        for key in (
            "working-directory",
            "python-version",
            "install-command",
            "lint-command",
            "test-command",
            "cache",
            "timeout-minutes",
        ):
            self.assertIn(key, inputs)

        run_script = self._get_step_run("reusable-python-ci.yml", "python-ci", "Run Python install, lint & tests")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            summary_file = tmp / "summary.md"
            res = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", run_script],
                env={
                    **os.environ,
                    "INPUT_WORKDIR": str(tmp),
                    "INPUT_PYTHON_VERSION": "3.12",
                    "INPUT_INSTALL_CMD": "",
                    "INPUT_LINT_CMD": "echo PY_LINT_OK",
                    "INPUT_TEST_CMD": "echo PY_TEST_OK",
                    "GITHUB_STEP_SUMMARY": str(summary_file),
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("PY_LINT_OK", res.stdout)
            self.assertIn("PY_TEST_OK", res.stdout)
            self.assertTrue(summary_file.is_file())
            self.assertIn("Reusable Python CI", summary_file.read_text(encoding="utf-8"))

    def test_no_legacy_go_conformance_compilation_in_workflows(self) -> None:
        legacy_markers = (
            "./cmd/fdbase-conformance",
            "./cmd/fdbase",
            "HEAD:server",
            "core/server/go.mod",
            "core/server/go.sum",
        )
        violations: list[str] = []
        for wf in sorted(WORKFLOWS_DIR.glob("*.yml")):
            text = wf.read_text(encoding="utf-8")
            for marker in legacy_markers:
                if marker in text:
                    violations.append(f"{wf.name} still references legacy Go conformance marker {marker!r}")
        self.assertEqual(violations, [], "\n".join(violations))

        # Verify profile/README.md reflects pure-Rust microkernel, 15 Core Plugins, 7 pure-Rust plugins, 4 commercial Fit-Outs
        profile_text = (ROOT / "profile" / "README.md").read_text(encoding="utf-8")
        for expected in (
            "15 Obsidian-style Core Plugins",
            "7 curated pure-Rust plugins",
            "4 commercial turnkey Fit-Outs",
            "fdbased",
            "fdbase-conformance",
            "channel-feishu",
            "ext-office-refinery",
            "fitout-foreign-trade",
            "fitout-oem-manufacturing",
        ):
            self.assertIn(expected, profile_text, f"profile/README.md missing expected Rust cutover text: {expected!r}")
        self.assertNotIn("single static Go binary", profile_text)

    def test_reusable_conformance_behavioral_execution(self) -> None:
        step_run = self._get_step_run(
            "reusable-conformance.yml", "conformance", "Build & run authoritative fdbase-conformance"
        )
        conformance_py = extract_heredoc_python(step_run)

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            log_file = tmp / "conf_calls.log"
            fake_conf = tmp / "fdbase-conformance"
            fake_conf.write_text(
                "#!/usr/bin/env bash\n"
                f'echo "$*" >> "{log_file}"\n'
                'if [[ "${FAIL_MANIFEST:-0}" == "1" && "$1" == "manifest" ]]; then\n'
                '  echo "bad manifest" >&2\n'
                '  exit 1\n'
                'fi\n',
                encoding="utf-8",
            )
            fake_conf.chmod(0o755)

            ws = tmp / "repo"
            for rel, body in (
                ("pkg-a/fdbase-extension.json", "{}\n"),
                ("pkg-a/ontology.yaml", "object_types: []\n"),
                ("pkg-a/fitout.json", "{}\n"),
                ("pkg-a/openapi.json", "{}\n"),
                ("node_modules/ignored/fdbase-extension.json", "{}\n"),
                ("node_modules/ignored/ontology.yaml", "object_types: []\n"),
                ("target/debug/fdbase-extension.json", "{}\n"),
                (".git/hooks/fdbase-extension.json", "{}\n"),
            ):
                p = ws / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")

            base_env = {
                **os.environ,
                "MANIFEST_GLOB": "**/fdbase-extension.json",
                "ONTOLOGY_GLOB": "**/ontology.json, **/ontology.yaml",
                "FITOUT_GLOB": "**/fitout.json",
                "OPENAPI_GLOB": "**/openapi.json",
                "CHECK_ONTOLOGY": "true",
                "EXCLUDE_REGEX": r"(^|/)(node_modules|vendor|dist|target|\.git|_core_conformance)/",
                "REQUIRE_MATCH": "true",
            }

            # (i) Discovers real manifest, ontology, fitout & openapi using Rust --path flags while excluding node_modules/, target/, .git/
            res_ok = subprocess.run(
                ["python3", "-c", conformance_py, str(fake_conf)],
                cwd=ws,
                env=base_env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ok.returncode, 0, msg=res_ok.stderr)
            calls = log_file.read_text(encoding="utf-8")
            self.assertIn("manifest --path pkg-a/fdbase-extension.json", calls)
            self.assertIn("ontology --path ", calls)
            self.assertIn("fitout --path pkg-a/fitout.json", calls)
            self.assertIn("openapi --path pkg-a/openapi.json", calls)
            self.assertNotIn("node_modules", calls)
            self.assertNotIn("target/debug", calls)
            self.assertNotIn(".git", calls)

            # (ii) REQUIRE_MATCH=true fails closed when 0 manifests match
            empty_ws = tmp / "empty"
            empty_ws.mkdir()
            res_empty = subprocess.run(
                ["python3", "-c", conformance_py, str(fake_conf)],
                cwd=empty_ws,
                env=base_env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_empty.returncode, 0)
            self.assertIn("zero fdbase-extension.json manifests matched", res_empty.stderr)

            # (iii) CHECK_ONTOLOGY=false skips ontology files
            log_file.unlink()
            res_no_ont = subprocess.run(
                ["python3", "-c", conformance_py, str(fake_conf)],
                cwd=ws,
                env={**base_env, "CHECK_ONTOLOGY": "false"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_no_ont.returncode, 0, msg=res_no_ont.stderr)
            no_ont_calls = log_file.read_text(encoding="utf-8")
            self.assertIn("manifest --path pkg-a/fdbase-extension.json", no_ont_calls)
            self.assertNotIn("ontology ", no_ont_calls)

            # (iv) Non-zero manifest check fails closed
            res_bad = subprocess.run(
                ["python3", "-c", conformance_py, str(fake_conf)],
                cwd=ws,
                env={**base_env, "FAIL_MANIFEST": "1"},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("conformance violation", res_bad.stderr)

    def test_reusable_fitout_ci_outputs_and_release_checksum_isolation(self) -> None:
        fitout_wf = yaml.safe_load((WORKFLOWS_DIR / "reusable-fitout-ci.yml").read_text(encoding="utf-8"))
        triggers = fitout_wf.get("on") if "on" in fitout_wf else fitout_wf.get(True)
        outputs = triggers["workflow_call"]["outputs"]
        self.assertIn("slug", outputs)
        self.assertIn("version", outputs)

        pack_script = self._get_step_run(
            "reusable-fitout-ci.yml", "release-bundle", "Pack official .fdbpkg & generate checksums"
        )
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            runner_temp = tmp / "runner_temp"
            bin_dir = runner_temp / "fdbase-bin"
            bin_dir.mkdir(parents=True)
            bundle_dir = tmp / "bundle" / "fitout-demo"
            bundle_dir.mkdir(parents=True)
            (bundle_dir / "fitout.json").write_text(
                json.dumps({"pack_id": "fitout-demo", "name": "Demo", "version": "1.0.0"}),
                encoding="utf-8",
            )

            fake_updater = bin_dir / "fdbase-updater"
            fake_updater.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                'if [[ "$1" == "sign" ]]; then\n'
                '  echo \'{"sha256": "deadbeef", "signature_b64": "ZmFrZXNpZw==", "size_bytes": 12}\'\n'
                'elif [[ "$1" == "verify" ]]; then\n'
                "  exit 0\n"
                "fi\n",
                encoding="utf-8",
            )
            fake_updater.chmod(0o755)

            fake_conf = bin_dir / "fdbase-conformance"
            fake_conf.write_text(
                "#!/usr/bin/env bash\n"
                'echo \'{"suite": "fitout", "passed": true, "passed_count": 6, "failed_count": 0}\'\n',
                encoding="utf-8",
            )
            fake_conf.chmod(0o755)

            # Portable sha256sum fallback for macOS runners without GNU coreutils.
            if not shutil.which("sha256sum"):
                fake_sha = bin_dir / "sha256sum"
                fake_sha.write_text(
                    "#!/usr/bin/env bash\n"
                    'exec shasum -a 256 "$@"\n',
                    encoding="utf-8",
                )
                fake_sha.chmod(0o755)

            summary_file = tmp / "summary.md"
            base_env = {
                **os.environ,
                "RUNNER_TEMP": str(runner_temp),
                "FITOUT_SLUG": "fitout-demo",
                "FITOUT_VERSION": "1.0.0",
                "FITOUT_SIGNING_KEY": "",
                "INPUT_BUNDLE_DIR": "fitout-demo",
                "GITHUB_STEP_SUMMARY": str(summary_file),
            }

            # (i) Monorepo global v1.0.0: creates fitout-demo-1.0.0.sha256, NOT SHA256SUMS.txt
            res_global = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", pack_script],
                cwd=tmp,
                env={
                    **base_env,
                    "REF_NAME": "v1.0.0",
                    "IS_GLOBAL_TAG": "true",
                    "IS_SCOPED_TAG": "false",
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_global.returncode, 0, msg=res_global.stderr)
            rel_dir = tmp / "release-assets"
            self.assertTrue((rel_dir / "fitout-demo-1.0.0.fdbpkg").is_file())
            self.assertTrue((rel_dir / "fitout-demo-1.0.0.sha256").is_file())
            self.assertFalse((rel_dir / "SHA256SUMS.txt").exists())

            # (ii) Scoped tag fitout-demo/v1.0.0: creates BOTH fitout-demo-1.0.0.sha256 and SHA256SUMS.txt
            res_scoped = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", pack_script],
                cwd=tmp,
                env={
                    **base_env,
                    "REF_NAME": "fitout-demo/v1.0.0",
                    "IS_GLOBAL_TAG": "false",
                    "IS_SCOPED_TAG": "true",
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_scoped.returncode, 0, msg=res_scoped.stderr)
            self.assertTrue((rel_dir / "fitout-demo-1.0.0.fdbpkg").is_file())
            self.assertTrue((rel_dir / "fitout-demo-1.0.0.sha256").is_file())
            self.assertTrue((rel_dir / "SHA256SUMS.txt").is_file())

    def test_reusable_fitout_deterministic_pack_and_tamper_reject_behavior(self) -> None:
        verify_script = self._get_step_run(
            "reusable-fitout-ci.yml",
            "deterministic-pack-verify",
            "Double-pack SHA-256 determinism, offline Ed25519 verify & 1-byte tamper rejection",
        )
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            runner_temp = tmp / "runner_temp"
            bin_dir = runner_temp / "fdbase-bin"
            bin_dir.mkdir(parents=True)
            bundle_dir = tmp / "bundle" / "fitout-demo"
            bundle_dir.mkdir(parents=True)
            (bundle_dir / "fitout.json").write_text(
                json.dumps({"pack_id": "fitout-demo", "name": "Demo", "version": "1.0.0"}),
                encoding="utf-8",
            )
            (bundle_dir / "README.md").write_text("# Demo Fit-Out\n", encoding="utf-8")

            fake_updater = bin_dir / "fdbase-updater"
            fake_updater.write_text(
                "#!/usr/bin/env python3\n"
                "import hashlib, json, pathlib, sys\n"
                "cmd = sys.argv[1]\n"
                "args = sys.argv[2:]\n"
                "def opt(name):\n"
                "    i = args.index(name)\n"
                "    return args[i + 1]\n"
                "if cmd == 'keygen':\n"
                "    d = pathlib.Path(opt('--out-dir'))\n"
                "    d.mkdir(parents=True, exist_ok=True)\n"
                "    (d / 'release.secret').write_text('secret\\n')\n"
                "    (d / 'release.pub').write_text('pub\\n')\n"
                "elif cmd == 'sign':\n"
                "    data = pathlib.Path(opt('--file')).read_bytes()\n"
                "    h = hashlib.sha256(data).hexdigest()\n"
                "    print(json.dumps({'sha256': h, 'signature_b64': 'sig-' + h[:16], 'size_bytes': len(data)}))\n"
                "elif cmd == 'verify':\n"
                "    data = pathlib.Path(opt('--file')).read_bytes()\n"
                "    h = hashlib.sha256(data).hexdigest()\n"
                "    if h != opt('--sha256') or opt('--signature') != 'sig-' + h[:16]:\n"
                "        sys.exit(1)\n",
                encoding="utf-8",
            )
            fake_updater.chmod(0o755)

            fake_conf = bin_dir / "fdbase-conformance"
            fake_conf.write_text(
                "#!/usr/bin/env bash\n"
                'echo \'{"suite": "fitout", "passed": true, "passed_count": 6, "failed_count": 0}\'\n',
                encoding="utf-8",
            )
            fake_conf.chmod(0o755)

            if not shutil.which("sha256sum"):
                fake_sha = bin_dir / "sha256sum"
                fake_sha.write_text("#!/usr/bin/env bash\nexec shasum -a 256 \"$@\"\n", encoding="utf-8")
                fake_sha.chmod(0o755)

            res = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", verify_script],
                cwd=tmp,
                env={
                    **os.environ,
                    "RUNNER_TEMP": str(runner_temp),
                    "INPUT_BUNDLE_DIR": "fitout-demo",
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=f"stdout={res.stdout}\nstderr={res.stderr}")
            self.assertIn("PASS: bit-for-bit deterministic SHA-256 verified.", res.stdout)
            self.assertIn("PASS: 1-byte tampered .fdbpkg hard-rejected by fdbase-updater verify.", res.stdout)


if __name__ == "__main__":
    unittest.main()
