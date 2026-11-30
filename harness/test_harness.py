"""Behavioural tests for the loop harness. Run with `python3 -m harness selftest`."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from harness.backend import BackendError, RemoteEngine, SmokeEngine, resolve_endpoint
from harness.distill import distill, split_trace, teacher_prompt
from harness.config import Loop, RunConfig, Slice
from harness.eval import grade, last_number, load_slice, normalize, summarize
from harness.loop import run_case
from harness.run import run as run_experiment


class ConfigTests(unittest.TestCase):
    def test_defaults_are_pinned(self):
        config = RunConfig(run_id="base", slice=Slice(path="x.jsonl", name="x"))
        self.assertEqual(config.backend, "smoke")
        self.assertEqual(config.seed, 1234)
        self.assertEqual(config.temperature, 0.0)
        self.assertEqual(config.loop.passes, 1)

    def test_rejects_zero_passes(self):
        with self.assertRaises(ValueError):
            RunConfig(run_id="x", slice=Slice(path="x", name="x"), loop=Loop(passes=0))

    def test_rejects_unknown_backend(self):
        with self.assertRaises(ValueError):
            RunConfig(run_id="x", backend="magic", slice=Slice(path="x", name="x"))

    def test_remote_requires_explicit_model(self):
        with self.assertRaises(ValueError):
            RunConfig(run_id="x", backend="remote", model="", slice=Slice(path="x", name="x"))

    def test_json_round_trip_preserves_nested_values(self):
        config = RunConfig(
            run_id="roundtrip",
            notes="hello",
            slice=Slice(path="a.jsonl", name="a", limit=3, decontamination="clean"),
            loop=Loop(passes=2, revise="REVISE", stop_when_unchanged=False),
        )
        restored = RunConfig.from_dict(json.loads(config.to_json()))
        self.assertEqual(restored, config)

    def test_from_dict_rejects_unknown_keys(self):
        payload = json.loads(
            RunConfig(run_id="x", slice=Slice(path="x", name="x")).to_json()
        )
        payload["surprise"] = 1
        with self.assertRaises(ValueError):
            RunConfig.from_dict(payload)

    def test_fingerprint_changes_with_seed(self):
        base = Slice(path="x", name="x")
        first = RunConfig(run_id="x", slice=base)
        second = RunConfig(run_id="x", seed=9, slice=base)
        self.assertNotEqual(first.fingerprint(), second.fingerprint())


class BackendTests(unittest.TestCase):
    def test_smoke_is_deterministic_echo(self):
        engine = SmokeEngine()
        self.assertEqual(engine.run({"prompt": "a b 42"})["text"], "42")
        self.assertEqual(engine.run({"prompt": "a b 42"})["text"], "42")
        self.assertEqual(engine.kind, "smoke")

    def test_resolve_endpoint_reads_profile_environment(self):
        env = {"MTS_BASE_URL": "https://example.test/v1", "OPENAI_API_KEY": "secret"}
        with mock.patch.dict(os.environ, env, clear=True):
            url, key = resolve_endpoint("mts")
        self.assertEqual(url, "https://example.test/v1")
        self.assertEqual(key, "secret")

    def test_resolve_endpoint_reports_missing_url(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(BackendError):
                resolve_endpoint("mts")

    def test_remote_returns_text_and_usage_from_openai_shape(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                size = int(self.headers.get("Content-Length", "0"))
                self.rfile.read(size)
                body = json.dumps(
                    {
                        "choices": [{"message": {"content": "hello world"}}],
                        "usage": {"total_tokens": 7},
                    }
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/v1"
            engine = RemoteEngine(base_url=url, api_key="k", model="m")
            result = engine.run({"prompt": "say hi", "temperature": 0.0, "max_tokens": 5})
            self.assertEqual(result["text"], "hello world")
            self.assertEqual(result["usage"]["total_tokens"], 7)
        finally:
            server.shutdown()
            server.server_close()

    def test_remote_surfaces_http_status(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                size = int(self.headers.get("Content-Length", "0"))
                self.rfile.read(size)
                body = b'{"error":"bad key"}'
                self.send_response(401)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            engine = RemoteEngine(
                base_url=f"http://127.0.0.1:{server.server_port}/v1", api_key="k", model="m"
            )
            with self.assertRaisesRegex(BackendError, "401"):
                engine.run({"prompt": "x"})
        finally:
            server.shutdown()
            server.server_close()


class LoopTests(unittest.TestCase):
    def test_baseline_runs_one_pass(self):
        config = RunConfig(run_id="x", slice=Slice(path="x", name="x"))
        passes = run_case(SmokeEngine(), ("1", "a b 42", "42"), config)
        self.assertEqual(len(passes), 1)
        self.assertEqual(passes[0].text, "42")

    def test_variant_adds_revise_prompt_and_original_task(self):
        config = RunConfig(
            run_id="x",
            slice=Slice(path="x", name="x"),
            loop=Loop(passes=2, revise="REVISE", stop_when_unchanged=False),
        )
        passes = run_case(SmokeEngine(), ("1", "a b 42", "42"), config)
        self.assertEqual(len(passes), 2)
        self.assertIn("REVISE", passes[1].prompt)
        self.assertIn("a b 42", passes[1].prompt)

    def test_stop_when_unchanged_short_circuits(self):
        config = RunConfig(
            run_id="x",
            slice=Slice(path="x", name="x"),
            loop=Loop(passes=5, stop_when_unchanged=True),
        )
        passes = run_case(SmokeEngine(), ("1", "a b 42", "42"), config)
        self.assertEqual(len(passes), 2)

    def test_stop_disabled_runs_every_pass(self):
        config = RunConfig(
            run_id="x",
            slice=Slice(path="x", name="x"),
            loop=Loop(passes=4, stop_when_unchanged=False),
        )
        passes = run_case(SmokeEngine(), ("1", "a b 42", "42"), config)
        self.assertEqual(len(passes), 4)

    def test_pass_records_latency(self):
        config = RunConfig(run_id="x", slice=Slice(path="x", name="x"))
        passes = run_case(SmokeEngine(), ("1", "a b 42", "42"), config)
        self.assertGreaterEqual(passes[0].seconds, 0.0)


class EvalTests(unittest.TestCase):
    def test_load_slice_respects_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "slice.jsonl"
            rows = [{"id": str(i), "prompt": f"p {i}", "answer": str(i)} for i in range(3)]
            path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
            cases = load_slice(path, limit=2)
        self.assertEqual([case.id for case in cases], ["0", "1"])

    def test_load_slice_rejects_malformed_row_with_line_number(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "slice.jsonl"
            path.write_text('{"id":"1","prompt":"p"}\n')
            with self.assertRaisesRegex(ValueError, "line 1"):
                load_slice(path)

    def test_normalize_strips_case_space_and_punctuation(self):
        self.assertEqual(normalize("  The Answer.  "), "the answer")

    def test_grade_exact_and_last_number(self):
        self.assertTrue(grade(" 4. ", "4"))
        self.assertTrue(grade("thinking 41 final 43", "43", "last_number"))
        self.assertFalse(grade("41", "43", "last_number"))

    def test_last_number_handles_negatives_and_decimals(self):
        self.assertEqual(last_number("x -3.5"), "-3.5")

    def test_summarize_accuracy_and_latency(self):
        summary = summarize([(True, 0.1), (False, 0.3)])
        self.assertEqual(summary["n"], 2)
        self.assertEqual(summary["correct"], 1)
        self.assertEqual(summary["accuracy"], 0.5)
        self.assertEqual(summary["mean_seconds"], 0.2)


class DistillTests(unittest.TestCase):
    def test_teacher_prompt_asks_for_reasoning_and_marker(self):
        prompt = teacher_prompt("Compute 2 plus 2")
        self.assertIn("Compute 2 plus 2", prompt)
        self.assertIn("FINAL:", prompt)

    def test_split_trace_separates_reasoning_from_final(self):
        reasoning, final = split_trace("First add, then check.\nFINAL: 4")
        self.assertEqual(reasoning, "First add, then check.")
        self.assertEqual(final, "4")

    def test_split_trace_without_marker_treats_all_text_as_final(self):
        reasoning, final = split_trace("4")
        self.assertEqual(reasoning, "")
        self.assertEqual(final, "4")

    def test_distill_refuses_eval_slice(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slice_path = root / "slice.jsonl"
            slice_path.write_text(
                json.dumps({"id": "1", "prompt": "x alpha", "answer": "alpha"}) + "\n"
            )
            config = RunConfig(
                run_id="teacher",
                slice=Slice(path=str(slice_path), name="held-out", decontamination="clean"),
            )
            with self.assertRaisesRegex(ValueError, "train slice"):
                distill(config, root / "out", engine=SmokeEngine())

    def test_distill_keeps_only_correct_teacher_traces(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slice_path = root / "slice.jsonl"
            rows = [
                {"id": "1", "prompt": "Return token alpha", "answer": "alpha"},
                {"id": "2", "prompt": "Return token beta", "answer": "WRONG"},
            ]
            slice_path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
            config = RunConfig(
                run_id="teacher",
                slice=Slice(
                    path=str(slice_path),
                    name="demo",
                    kind="train",
                    decontamination="clean",
                ),
            )
            report = distill(config, root / "out", engine=SmokeEngine())
            traces = [
                json.loads(line)
                for line in (root / "out" / "traces.jsonl").read_text().splitlines()
            ]
            sft = [
                json.loads(line)
                for line in (root / "out" / "sft.jsonl").read_text().splitlines()
            ]
            self.assertEqual(report["kept"], 1)
            self.assertEqual(report["dropped"], 1)
            self.assertEqual(len(traces), 2)
            self.assertEqual(len(sft), 1)
            self.assertEqual(sft[0]["completion"], "alpha")


class RunTests(unittest.TestCase):
    def _slice(self, directory):
        path = Path(directory) / "slice.jsonl"
        rows = [
            {"id": "1", "prompt": "Return token alpha", "answer": "alpha"},
            {"id": "2", "prompt": "Return token beta", "answer": "beta"},
        ]
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
        return path

    def test_end_to_end_writes_artifacts_and_blocks_smoke_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            slice_path = self._slice(directory)
            config = RunConfig(
                run_id="demo",
                slice=Slice(
                    path=str(slice_path),
                    name="demo",
                    decontamination="synthetic smoke slice, not a benchmark",
                ),
            )
            out = Path(directory) / "out"
            report = run_experiment(config, out)
            self.assertTrue((out / "run.json").exists())
            self.assertTrue((out / "samples.jsonl").exists())
            self.assertTrue((out / "METHOD.md").exists())
            self.assertEqual(report["score"]["accuracy"], 1.0)
            self.assertFalse(report["publishable"])
            self.assertTrue(any("smoke" in b for b in report["blockers"]))

    def test_missing_decontamination_adds_blocker(self):
        with tempfile.TemporaryDirectory() as directory:
            slice_path = self._slice(directory)
            config = RunConfig(run_id="demo", slice=Slice(path=str(slice_path), name="demo"))
            report = run_experiment(config, Path(directory) / "out")
            self.assertTrue(any("decontamination" in b for b in report["blockers"]))

    def test_training_slice_cannot_be_published_as_eval(self):
        with tempfile.TemporaryDirectory() as directory:
            slice_path = self._slice(directory)
            config = RunConfig(
                run_id="demo",
                slice=Slice(
                    path=str(slice_path),
                    name="train",
                    kind="train",
                    decontamination="clean",
                ),
            )
            report = run_experiment(config, Path(directory) / "out")
            self.assertFalse(report["publishable"])
            self.assertTrue(any("training slice" in b for b in report["blockers"]))

    def test_fingerprint_is_recorded_in_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            slice_path = self._slice(directory)
            config = RunConfig(
                run_id="demo",
                slice=Slice(path=str(slice_path), name="demo", decontamination="clean"),
            )
            report = run_experiment(config, Path(directory) / "out")
            self.assertEqual(report["fingerprint"], config.fingerprint())


class CliTests(unittest.TestCase):
    def test_init_writes_starter_config_and_slice(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "starter"
            result = subprocess.run(
                [sys.executable, "-m", "harness", "init", str(target)],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parent.parent,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((target / "config.json").exists())
            self.assertTrue((target / "slice.jsonl").exists())

    def test_run_resolves_slice_path_relative_to_config(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(
                [sys.executable, "-m", "harness", "init", str(root / "starter")],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parent.parent,
                check=True,
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "harness",
                    "run",
                    "--config",
                    str(root / "starter" / "config.json"),
                ],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parent.parent,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("accuracy: 1.000", result.stdout)
            self.assertTrue((root / "starter" / "runs" / "starter" / "run.json").exists())

    def test_recipe_writes_matched_baseline_and_variant(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slice_path = root / "slice.jsonl"
            slice_path.write_text(
                json.dumps({"id": "1", "prompt": "a b 42", "answer": "42"}) + "\n"
            )
            target = root / "recipe"
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "harness",
                    "recipe",
                    str(target),
                    "--model",
                    "candidate-model",
                    "--slice",
                    str(slice_path),
                    "--decontamination",
                    "frozen held-out slice",
                    "--kind",
                    "train",
                ],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parent.parent,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            baseline = RunConfig.load(target / "baseline.json")
            variant = RunConfig.load(target / "variant.json")
            self.assertEqual(baseline.loop.passes, 1)
            self.assertEqual(variant.loop.passes, 4)
            self.assertEqual(baseline.seed, variant.seed)
            self.assertEqual(baseline.model, variant.model)
            self.assertEqual(baseline.slice.decontamination, variant.slice.decontamination)
            self.assertEqual(baseline.slice.kind, "train")

    def test_distill_command_writes_sft_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slice_path = root / "slice.jsonl"
            slice_path.write_text(
                json.dumps({"id": "1", "prompt": "Return token alpha", "answer": "alpha"})
                + "\n"
            )
            config = RunConfig(
                run_id="teacher",
                backend="smoke",
                slice=Slice(path=str(slice_path), name="demo", kind="train"),
            )
            config.save(root / "teacher.json")
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "harness",
                    "distill",
                    "--config",
                    str(root / "teacher.json"),
                ],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parent.parent,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "distill" / "sft.jsonl").exists())
            self.assertIn("kept: 1/1", result.stdout)

    def test_probe_offline_reports_profiles_without_network(self):
        result = subprocess.run(
            [sys.executable, "-m", "harness", "probe", "--offline"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).resolve().parent.parent,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("mts", result.stdout)


if __name__ == "__main__":
    unittest.main()
