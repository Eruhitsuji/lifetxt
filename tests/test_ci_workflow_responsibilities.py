import os
import unittest

import yaml


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CI_PATH = os.path.join(ROOT, ".github", "workflows", "ci.yml")
RELEASE_PATH = os.path.join(ROOT, ".github", "workflows", "release.yml")
RETRY_MACOS_PATH = os.path.join(ROOT, ".github", "workflows", "retry-unstarted-macos.yml")


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.load(handle, Loader=yaml.BaseLoader)


class CiWorkflowResponsibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = _load(CI_PATH)
        cls.jobs = cls.workflow["jobs"]
        cls.retry_workflow = _load(RETRY_MACOS_PATH)
        with open(CI_PATH, encoding="utf-8") as handle:
            cls.text = handle.read()

    def test_pr_runs_one_python_version_and_cancels_superseded_runs(self):
        concurrency = self.workflow["concurrency"]
        self.assertIn("pull_request.number", concurrency["group"])
        self.assertIn("github.run_id", concurrency["group"])
        self.assertEqual(
            "${{ github.event_name == 'pull_request' }}",
            concurrency["cancel-in-progress"],
        )
        versions = self.jobs["test"]["strategy"]["matrix"]["python-version"]
        self.assertIn("'[\"3.12\"]'", versions)
        self.assertIn('\'["3.10", "3.11", "3.12"]\'', versions)

    def test_compatibility_jobs_are_main_or_dispatch_only(self):
        expected = {
            "resource-warning-gate",
            "windows-core-smoke",
            "macos-core-smoke",
            "optional-dependency-compatibility",
        }
        for name in expected:
            self.assertEqual(
                "${{ github.event_name != 'pull_request' && needs['classify-changes'].outputs['run-heavy'] == 'true' }}",
                self.jobs[name]["if"],
                name,
            )

    def test_new_product_modules_are_passed_to_pr_coverage_classifier(self):
        classify = self.jobs["classify-changes"]["steps"][-1]["run"]
        self.assertIn(": > added-paths.txt", classify)
        self.assertIn(
            'git diff --diff-filter=A --name-only "$BASE_SHA" "$HEAD_SHA" > added-paths.txt',
            classify,
        )
        self.assertIn(
            "python scripts/classify_ci_paths.py changed-paths.txt "
            "--added-paths-file added-paths.txt --github-output",
            classify,
        )
        self.assertIn("outputs['run-coverage']", self.jobs["coverage-baseline"]["if"])

    def test_pull_request_full_suites_are_sharded_and_main_stays_unsharded(self):
        test_matrix = self.jobs["test"]["strategy"]["matrix"]
        self.assertIn("'[0,1,2,3,4,5,6,7]'", test_matrix["shard-index"])
        web = next(
            step
            for step in self.jobs["test"]["steps"]
            if step["name"] == "Run unit test shard"
        )["run"]
        self.assertIn("scripts/run_unittest_shard.py", web)
        self.assertIn("--shard-index", web)
        self.assertIn("github.event_name == 'pull_request' && '8' || '1'", web)
        self.assertIn("set -o pipefail", web)
        self.assertIn(
            "tee unit-tests-${{ matrix.python-version }}-${{ matrix.shard-index }}.log",
            web,
        )

        no_web_job = self.jobs["no-web-extras"]
        self.assertIn(
            "'[0,1,2,3,4,5,6,7]'",
            no_web_job["strategy"]["matrix"]["shard-index"],
        )
        no_web = next(
            step
            for step in no_web_job["steps"]
            if step["name"] == "Run unit test shard without extras"
        )["run"]
        self.assertIn("scripts/run_unittest_shard.py", no_web)
        self.assertIn("--shard-index", no_web)
        self.assertIn("set -o pipefail", no_web)

        coverage_tests = self.jobs["coverage-tests"]
        self.assertEqual(
            ["0", "1", "2", "3", "4", "5", "6", "7"],
            coverage_tests["strategy"]["matrix"]["shard-index"],
        )
        coverage_run = next(
            step
            for step in coverage_tests["steps"]
            if step["name"] == "Run coverage test shard"
        )["run"]
        self.assertIn("coverage run --branch scripts/run_unittest_shard.py", coverage_run)
        self.assertIn("--shard-count 8", coverage_run)
        self.assertIn("set -o pipefail", coverage_run)
        self.assertIn("COVERAGE_FILE: .coverage.", self.text)
        upload = next(
            step
            for step in coverage_tests["steps"]
            if step["name"] == "Upload coverage shard evidence"
        )
        self.assertEqual("true", upload["with"]["include-hidden-files"])
        self.assertIn(".coverage.${{ matrix.shard-index }}", upload["with"]["path"])

        coverage_job = self.jobs["coverage-baseline"]
        self.assertEqual(["classify-changes", "coverage-tests"], coverage_job["needs"])
        download = next(
            step
            for step in coverage_job["steps"]
            if step["name"] == "Download coverage shard data"
        )
        self.assertEqual("coverage-data-*", download["with"]["pattern"])
        self.assertEqual("true", download["with"]["merge-multiple"])
        coverage = next(
            step
            for step in coverage_job["steps"]
            if step["name"] == "Combine coverage and write baseline evidence"
        )["run"]
        self.assertIn("coverage combine coverage-data", coverage)
        self.assertIn("coverage report -m", coverage)
        self.assertIn("coverage json -o coverage.json", coverage)
        self.assertIn("python scripts/check_coverage_regression.py", coverage)

    def test_no_web_lane_installs_yaml_without_web_extras(self):
        job = self.jobs["no-web-extras"]
        install = next(
            step
            for step in job["steps"]
            if step["name"].startswith("Install dependency-free")
        )
        self.assertIn("python -m pip install -e .", install["run"])
        self.assertIn("python -m pip install PyYAML", install["run"])
        absent_check = next(
            step
            for step in job["steps"]
            if step["name"].startswith("Assert optional Web")
        )
        for package in ("fastapi", "uvicorn", "httpx", "httpx2"):
            self.assertIn(package, absent_check["run"])

    def test_pr_gate_aggregates_fast_merge_responsibilities(self):
        gate = self.jobs["pr-gate"]
        self.assertEqual(
            {
                "classify-changes",
                "test",
                "revision-browser",
                "type-check",
                "release-document-validation",
                "traceability-gate",
                "no-web-extras",
                "coverage-baseline",
                "main-health",
                "python310-focused",
            },
            set(gate["needs"]),
        )
        self.assertIn("always()", gate["if"])
        self.assertIn("PATH_CATEGORY", self.text)
        self.assertEqual(
            "Optional dependency compatibility",
            self.jobs["optional-dependency-compatibility"]["name"],
        )

    def test_python310_datetime_check_is_pr_only_and_core_only(self):
        job = self.jobs["python310-focused"]
        self.assertEqual(
            "${{ github.event_name == 'pull_request' && needs['classify-changes'].outputs['run-python310-focused'] == 'true' }}",
            job["if"],
        )
        self.assertEqual(["classify-changes"], job["needs"])
        self.assertEqual("3.10", job["steps"][1]["with"]["python-version"])
        self.assertEqual("python -m pip install -e .", job["steps"][2]["run"])
        self.assertIn("tests.test_offset_recurrence", job["steps"][3]["run"])
        self.assertIn("set -o pipefail", job["steps"][3]["run"])
        self.assertNotIn("python310-focused", self.jobs["main-gate"]["needs"])
        env = self.jobs["pr-gate"]["steps"][0]["env"]
        self.assertIn("run-python310-focused", env["PYTHON310_SELECTED"])
        self.assertIn("python310-focused", env["PYTHON310_RESULT"])

    def test_main_gate_aggregates_all_compatibility_responsibilities(self):
        gate = self.jobs["main-gate"]
        self.assertEqual(
            {
                "test",
                "revision-browser",
                "classify-changes",
                "resource-warning-gate",
                "no-web-extras",
                "windows-core-smoke",
                "macos-core-smoke",
                "coverage-baseline",
                "type-check",
                "optional-dependency-compatibility",
                "release-document-validation",
            },
            set(gate["needs"]),
        )
        self.assertEqual(
            ["main-gate", "classify-changes"], self.jobs["ci-visibility"]["needs"]
        )
        visibility_env = self.jobs["ci-visibility"]["env"]
        self.assertEqual(
            {"MAIN_GATE_RESULT", "FULL_COMPATIBILITY"}, set(visibility_env)
        )

    def test_unstarted_macos_runner_failures_get_bounded_infra_only_retries(self):
        workflow = self.retry_workflow
        self.assertEqual(
            {"workflow_run"},
            set(workflow["on"]),
        )
        self.assertEqual(
            {"workflows": ["CI"], "types": ["completed"]},
            workflow["on"]["workflow_run"],
        )
        self.assertEqual({"actions": "write"}, workflow["permissions"])

        retry = workflow["jobs"]["retry-unstarted-macos"]
        guard = retry["if"]
        self.assertIn("conclusion == 'failure'", guard)
        self.assertIn("event == 'push'", guard)
        self.assertIn("head_branch == 'main'", guard)
        self.assertIn("run_attempt < 3", guard)

        self.assertEqual("ubuntu-latest", retry["runs-on"])
        self.assertEqual(1, len(retry["steps"]))
        step = retry["steps"][0]
        self.assertNotIn("uses", step)
        self.assertEqual(
            {"GH_TOKEN", "GH_REPO", "RUN_ID"},
            set(step["env"]),
        )
        self.assertIn("macOS core CLI smoke", step["run"])
        self.assertIn('conclusion == "cancelled"', step["run"])
        self.assertIn('(.runner_name // "") == ""', step["run"])
        self.assertIn("((.steps // []) | length) == 0", step["run"])
        self.assertIn('index("macos-latest")', step["run"])
        self.assertIn("Main compatibility gate", step["run"])
        self.assertIn("($failed | length) == 2", step["run"])
        self.assertIn("rerun-failed-jobs", step["run"])
        self.assertNotIn("actions/checkout", step["run"])
        self.assertNotIn("timeout-minutes", retry)

    def test_release_artifact_work_stays_in_release_workflow(self):
        self.assertNotIn("release-gate", self.jobs)
        release = _load(RELEASE_PATH)
        self.assertEqual({"workflow_dispatch"}, set(release["on"]))
        self.assertEqual(
            {"prepare", "publish-pypi", "verify", "finish"}, set(release["jobs"])
        )
        prepare = release["jobs"]["prepare"]
        self.assertTrue(
            any(
                "scripts/check_release_policy.py" in step.get("run", "")
                and "python -m lifetxt safety release-gate" in step["run"]
                for step in prepare["steps"]
            )
        )
        core = _load(
            os.path.join(ROOT, ".github", "workflows", "release-preflight-core.yml")
        )
        self.assertEqual({"workflow_call"}, set(core["on"]))
        self.assertTrue(
            any(
                "release_preflight_core.py build" in step.get("run", "")
                for step in core["jobs"]["core"]["steps"]
            )
        )
        # Publication consumes authenticated prebuilt bytes, never a second build.
        for job in release["jobs"].values():
            for step in job["steps"]:
                self.assertNotIn("python -m build", step.get("run", ""))


if __name__ == "__main__":
    unittest.main()
