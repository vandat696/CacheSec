import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from scripts.local_configuration import (
    LocalComparisonStateError,
    LocalRuntimeStateError,
    prepare,
    probe_comparisons,
    quotation_environment,
    runtime_state,
)


class LocalConfigurationTests(unittest.TestCase):
    def test_comparison_probe_rejects_old_control_or_unavailable_history(self):
        url = "http://127.0.0.1:8000/api/v1/agent/comparisons"
        for status, code in [
            (404, "COMPARISON_API_MISSING"),
            (500, "COMPARISON_HISTORY_UNAVAILABLE"),
        ]:
            with self.subTest(status=status), patch("urllib.request.OpenerDirector.open") as send:
                send.side_effect = HTTPError(url, status, "private upstream detail", {}, None)
                with self.assertRaisesRegex(LocalComparisonStateError, "^" + code + "$"):
                    from urllib.request import build_opener

                    probe_comparisons(build_opener(), "test-only")
                request = send.call_args.args[0]
                self.assertEqual(request.get_method(), "GET")
                self.assertEqual(request.full_url, url)

    def setUp(self):
        self.app = {
            "QUOTATION_DATABASE_URL": "postgresql://dev:p%40ss@127.0.0.1:5544/demo?application_name=quotation",
            "QUOTATION_FIXTURE_READER_TOKEN": "reader-test-only-" + "r" * 32,
            "QUOTATION_FIXTURE_OPERATOR_TOKEN": "operator-test-only-" + "o" * 32,
            "CONTROL_TEST_WORKER_TOKEN": "must-never-be-copied",
        }
        self.database = {
            "POSTGRES_USER": "dev",
            "POSTGRES_PASSWORD": "p@ss",
            "POSTGRES_DB": "demo",
            "POSTGRES_PORT": "5544",
        }

    def test_only_local_host_changes_and_only_app_credentials_are_copied(self):
        values = quotation_environment(self.app, self.database)
        self.assertEqual(
            values["QUOTATION_DATABASE_URL"],
            "postgresql://dev:p%40ss@db:5432/demo?application_name=quotation",
        )
        self.assertEqual(
            set(values),
            {
                "QUOTATION_DATABASE_URL",
                "QUOTATION_FIXTURE_READER_TOKEN",
                "QUOTATION_FIXTURE_OPERATOR_TOKEN",
            },
        )

        self.assertEqual(
            values["QUOTATION_FIXTURE_READER_TOKEN"], self.app["QUOTATION_FIXTURE_READER_TOKEN"]
        )
        self.assertIn("127.0.0.1", self.app["QUOTATION_DATABASE_URL"])

    def test_prepare_keeps_realm_credentials_separate_in_the_grouped_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "backend/.local"
            agents = local / "config/agents"
            agents.mkdir(parents=True)
            key = agents / "gemini.env"
            key.write_text("GEMINI_API_KEY=test-key-unchanged", encoding="utf-8")
            with (
                patch("scripts.local_configuration.ROOT", root),
                patch(
                    "scripts.local_configuration.dotenv_values",
                    side_effect=[self.app, self.database],
                ),
                patch("app.change_workflow.test_profiles.load_test_profile") as profile,
            ):
                prepare()
            profile.assert_called_once_with(local / "config/worker/test-profile.json")
            quotation = local / "config/quotation"
            access = json.loads((quotation / "access.json").read_text(encoding="utf-8"))
            self.assertEqual(
                access, {"operator_token": self.app["QUOTATION_FIXTURE_OPERATOR_TOKEN"]}
            )
            environment = (quotation / "runtime.env").read_text(encoding="utf-8")
            self.assertNotIn(self.app["CONTROL_TEST_WORKER_TOKEN"], environment)
            self.assertNotIn("CONTROL_", environment)
            self.assertEqual(key.read_text(encoding="utf-8"), "GEMINI_API_KEY=test-key-unchanged")
            self.assertEqual({p.name for p in local.iterdir()}, {"config"})

    def test_unrelated_hosts_credentials_databases_and_ports_fail_without_echoing_secrets(self):
        for url in (
            "postgresql://dev:p%40ss@external.invalid:5544/demo",
            "postgresql://dev:wrong@127.0.0.1:5544/demo",
            "postgresql://dev:p%40ss@127.0.0.1:5544/other",
            "postgresql://dev:p%40ss@127.0.0.1:5432/demo",
        ):
            with (
                self.subTest(url=url),
                self.assertRaisesRegex(ValueError, "Configure the local quotation DSN") as failure,
            ):
                quotation_environment(self.app | {"QUOTATION_DATABASE_URL": url}, self.database)
            self.assertNotIn("p@ss", str(failure.exception))
            self.assertNotIn(url, str(failure.exception))

    def test_missing_duplicate_or_multiline_tokens_fail_closed(self):
        for replacement in (
            None,
            "short",
            self.app["QUOTATION_FIXTURE_READER_TOKEN"],
            "x" * 32 + "\nINJECT=value",
        ):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                quotation_environment(
                    self.app | {"QUOTATION_FIXTURE_OPERATOR_TOKEN": replacement}, self.database
                )

    def test_pending_or_unknown_target_never_falls_back_to_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "backend/.local"
            (local / "config/worker").mkdir(parents=True)
            (local / "config/control").mkdir(parents=True)
            (local / "config/worker/worker.json").write_text(
                json.dumps({"runtime": {"port": 8001}})
            )
            (local / "config/control/access.env").write_text(
                "CONTROL_REPOSITORY_READ_TOKEN=" + "t" * 40
            )
            for configured, pending in [(False, None), (True, "pending-operation")]:
                with (
                    patch("scripts.local_configuration.ROOT", root),
                    patch("scripts.local_configuration.urllib.request.build_opener") as opener,
                    patch("scripts.local_configuration.subprocess.run") as docker_call,
                ):
                    opener.return_value.open.return_value = io.BytesIO(
                        json.dumps(
                            {
                                "data": {
                                    "configured": configured,
                                    "pending_id": pending,
                                    "target_version": 0,
                                }
                            }
                        ).encode()
                    )
                    with self.assertRaises(ValueError), redirect_stdout(io.StringIO()) as output:
                        runtime_state()
                    self.assertNotIn("baseline", output.getvalue())
                    docker_call.assert_not_called()

    def test_registered_runtime_must_match_observed_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "backend/.local"
            (local / "config/worker").mkdir(parents=True)
            (local / "config/control").mkdir(parents=True)
            (local / "config/worker/worker.json").write_text(
                json.dumps({"runtime": {"port": 8001}})
            )
            (local / "config/control/access.env").write_text(
                "CONTROL_REPOSITORY_READ_TOKEN=" + "t" * 40
            )
            artifact = "sha256:" + "a" * 64
            for observed in (artifact, "sha256:" + "b" * 64):
                with (
                    patch("scripts.local_configuration.ROOT", root),
                    patch("scripts.local_configuration.urllib.request.build_opener") as opener,
                    patch("scripts.local_configuration.subprocess.run") as docker_call,
                ):
                    opener.return_value.open.return_value = io.BytesIO(
                        json.dumps(
                            {
                                "data": {
                                    "configured": True,
                                    "pending_id": None,
                                    "target_version": 1,
                                    "active_artifact": artifact,
                                }
                            }
                        ).encode()
                    )
                    docker_call.side_effect = [
                        SimpleNamespace(stdout=b"cachesec-local-test\n"),
                        SimpleNamespace(
                            stdout=json.dumps(
                                [{"Config": {"Labels": {"cachesec.local-artifact": observed}}}]
                            ).encode()
                        ),
                    ]
                    with redirect_stdout(io.StringIO()) as output:
                        if observed == artifact:
                            runtime_state()
                            self.assertEqual(output.getvalue().strip(), "active")
                        else:
                            with self.assertRaises(ValueError):
                                runtime_state()
                            self.assertNotIn("baseline", output.getvalue())

    def test_other_demo_artifacts_do_not_make_registered_runtime_ambiguous(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "backend/.local"
            (local / "config/worker").mkdir(parents=True)
            (local / "config/control").mkdir(parents=True)
            (local / "config/worker/worker.json").write_text(
                json.dumps({"runtime": {"port": 8001}})
            )
            (local / "config/control/access.env").write_text(
                "CONTROL_REPOSITORY_READ_TOKEN=" + "t" * 40
            )
            artifact = "sha256:" + "a" * 64

            def observed(command, **kwargs):
                if command[1] == "ps":
                    self.assertIn("label=cachesec.local-artifact=" + artifact, command)
                    return SimpleNamespace(stdout=b"registered-dev-app\n")
                return SimpleNamespace(
                    stdout=json.dumps(
                        [{"Config": {"Labels": {"cachesec.local-artifact": artifact}}}]
                    ).encode()
                )

            with (
                patch("scripts.local_configuration.ROOT", root),
                patch("scripts.local_configuration.urllib.request.build_opener") as opener,
                patch("scripts.local_configuration.subprocess.run", side_effect=observed),
                redirect_stdout(io.StringIO()) as output,
            ):
                opener.return_value.open.return_value = io.BytesIO(
                    json.dumps(
                        {
                            "data": {
                                "configured": True,
                                "pending_id": None,
                                "target_version": 1,
                                "active_artifact": artifact,
                            }
                        }
                    ).encode()
                )
                runtime_state()
                self.assertEqual(output.getvalue().strip(), "active")

    def test_stopped_or_ambiguous_registered_runtime_never_starts_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "backend/.local"
            (local / "config/worker").mkdir(parents=True)
            (local / "config/control").mkdir(parents=True)
            (local / "config/worker/worker.json").write_text(
                json.dumps({"runtime": {"port": 8001}})
            )
            (local / "config/control/access.env").write_text(
                "CONTROL_REPOSITORY_READ_TOKEN=" + "t" * 40
            )
            for names, reason in (
                (b"", "REGISTERED_RUNTIME_NOT_RUNNING"),
                (b"dev-app\nother-app\n", "REGISTERED_RUNTIME_AMBIGUOUS"),
            ):
                with (
                    self.subTest(reason=reason),
                    patch("scripts.local_configuration.ROOT", root),
                    patch("scripts.local_configuration.urllib.request.build_opener") as opener,
                    patch("scripts.local_configuration.subprocess.run") as docker_call,
                    redirect_stdout(io.StringIO()) as output,
                ):
                    opener.return_value.open.return_value = io.BytesIO(
                        json.dumps(
                            {
                                "data": {
                                    "configured": True,
                                    "pending_id": None,
                                    "target_version": 1,
                                    "active_artifact": "sha256:" + "a" * 64,
                                }
                            }
                        ).encode()
                    )
                    docker_call.return_value = SimpleNamespace(stdout=names)
                    with self.assertRaisesRegex(LocalRuntimeStateError, reason):
                        runtime_state()
                    self.assertEqual(output.getvalue(), "")
                    self.assertEqual(docker_call.call_count, 1)


if __name__ == "__main__":
    unittest.main()
