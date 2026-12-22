"""Local-only checks. No Codex login, model, GPU or external network is required."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import requests

import native_swarm as swarm


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(swarm.strata_local, "RUNTIME", self.folder))
        self.enterContext(patch.dict(swarm.os.environ))
        swarm.os.environ.pop("QWEN4_CONTEXT_TOKENS", None)
        args = ["--max-context", "16384", "--kv", "int8", "--prefill", "2048",
                "--vram-reserve-mib", "512"]
        (self.folder/"Q3_K.json").write_text(json.dumps({"args":args}))

    def test_worker_profile(self):
        cfg = swarm.strata_local.launch_config()
        options = dict(zip(cfg["args"][::2], cfg["args"][1::2]))
        self.assertEqual(options["--max-context"], "131072")
        self.assertEqual(options["--kv-resident"], "20480")
        self.assertEqual(options["--kv"], "int8")
        self.assertEqual(options["--prefill"], "2048")
        self.assertEqual(cfg["qwen4_mtp_spec"], 3)
        self.assertNotIn("--rope-scaling", options)

    def test_worker_catalog_reserves_output_space(self):
        planner = {"slug":swarm.ASTRA}
        (self.folder/"models_cache.json").write_text(json.dumps({"models":[planner]}))
        catalog = self.folder/"catalog.json"
        with patch.object(swarm, "CODEX_HOME", self.folder):
            swarm.catalog(catalog, "", swarm.strata_local.DEFAULT_CONTEXT)
        cloud, worker = json.loads(catalog.read_bytes())["models"]
        self.assertEqual(cloud, planner)
        self.assertEqual(worker["context_window"], 131072)
        self.assertEqual(worker["auto_compact_token_limit"], 98304)

    def test_long_context(self):
        for size in (524288, 1048576):
            swarm.os.environ["QWEN4_CONTEXT_TOKENS"] = str(size)
            cfg = swarm.strata_local.launch_config()
            options = dict(zip(cfg["args"][::2], cfg["args"][1::2]))
            self.assertEqual(options["--max-context"], str(size))
            self.assertEqual(options["--kv-resident"], "20480")
            self.assertEqual(options["--rope-scaling"], "yarn")
            self.assertEqual(float(options["--rope-scale"]), size / 262144)
            self.assertEqual(options["--kv"], "q4_0")
            self.assertEqual(options["--vram-reserve-mib"], "1280")
            self.assertEqual(options["--prefill"], "512")
            self.assertEqual(cfg["qwen4_mtp_mode"], "off")

    def test_small_context_and_bounds(self):
        swarm.os.environ["QWEN4_CONTEXT_TOKENS"] = "16384"
        cfg = swarm.strata_local.launch_config()
        self.assertNotIn("--kv-resident", cfg["args"])
        self.assertIn("int8", cfg["args"])
        self.assertEqual(cfg["qwen4_mtp_spec"], 3)
        for invalid in ("0", "1048577"):
            swarm.os.environ["QWEN4_CONTEXT_TOKENS"] = invalid
            with self.assertRaises(ValueError):
                swarm.strata_local.launch_config()


class RoutingTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        config = folder/"config.json"
        config.write_text('{"model_name":"qwen4-local","args":["--max-context","24576"]}')
        self.enterContext(patch.dict(swarm.os.environ, QWEN4_MAX_OUTPUT_TOKENS="0"))
        self.enterContext(patch.object(swarm, "CONFIG", config))
        self.enterContext(patch.object(swarm.strata_local, "running", return_value=True))
        self.enterContext(patch.object(swarm, "catalog"))
        self.enterContext(patch.object(swarm, "monitor", return_value=nullcontext()))
        self.log = folder/"requests.jsonl"
        cfg = self.enterContext(swarm.provider(self.log))
        self.url = cfg["model_providers.hybrid.base_url"]+"/responses"
        self.http = self.enterContext(requests.Session())
        self.http.trust_env = False
        self.http.headers["Authorization"] = "Bearer mock-cloud"
        self.local = self.enterContext(patch.object(swarm, "client"))
        self.cloud = self.enterContext(patch.object(swarm.requests, "post"))

    def post(self, model):
        return self.http.post(self.url, json={"model":model}, timeout=5)

    def test_local_isolation_and_usage(self):
        post = self.local.return_value.__enter__.return_value.post
        res = post.return_value.__enter__.return_value
        res.status_code = 200
        res.headers = {"Content-Type":"text/event-stream"}
        event = {"type":"response.completed","response":{
            "id":"local-1","usage":{"input_tokens":12,"output_tokens":7}}}
        res.iter_lines.return_value = [b"data: "+json.dumps(event).encode(), b""]
        self.assertEqual(self.post("qwen4").status_code, 200)
        self.cloud.assert_not_called()
        self.assertEqual(post.call_args.args[0], swarm.BASE+"/responses")
        self.assertEqual(post.call_args.kwargs["json"]["model"],"qwen4-local")
        self.assertEqual(post.call_args.kwargs["json"]["max_output_tokens"],0)
        self.assertNotIn("mock-cloud",str(post.call_args))
        row = json.loads(self.log.read_bytes())
        self.assertEqual(row["context_window"],24576)
        self.assertEqual((row["response"],row["input"],row["output"]),("local-1",12,7))

    def test_output_limits(self):
        for requested,ceiling,expected in [(None,0,0),(None,8192,8192),(9000,0,9000),
                                            (9000,8192,8192),(2000,8192,2000),(-1,8192,8192)]:
            self.assertEqual(swarm.output_limit(requested,ceiling),expected)

    def test_cloud_only(self):
        res = self.cloud.return_value.__enter__.return_value
        res.status_code = 200
        res.iter_content.return_value = [b"data: ok\n\n"]
        self.assertEqual(self.post(swarm.ASTRA).content,b"data: ok\n\n")
        self.assertEqual(self.cloud.call_args.args[0],swarm.CLOUD+"/responses")
        self.assertFalse(self.cloud.call_args.kwargs["allow_redirects"])
        self.local.assert_not_called()

    def test_unknown_model_and_wrong_route_are_rejected(self):
        self.assertEqual(self.post("qwen4-typo").status_code,400)
        self.url += "/extra"
        self.assertEqual(self.post("qwen4").status_code,404)
        self.local.assert_not_called()
        self.cloud.assert_not_called()


if __name__ == "__main__":
    unittest.main()
