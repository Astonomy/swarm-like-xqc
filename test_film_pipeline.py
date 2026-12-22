"""Exercise the film handoff offline. No Codex, Strata or Blender process is launched."""
from contextlib import nullcontext
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent/"experiment"))
import batch_pipeline as pipeline
import check_modules
import run
import strategy


class FilmTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.work = self.root/"work"
        self.work.mkdir()

    def test_module_repair_and_integration(self):
        (self.work/"interfaces.json").write_text('{"tower.py":{"build":2}}')
        tower = self.work/"tower.py"
        tower.write_text("def build(:")
        self.assertIn("tower.py:1:",check_modules.check(self.work,["tower.py"])[0])
        tower.write_text("def build(scene, *, parent): pass")
        self.assertIn("2 positional",check_modules.check(self.work,["tower.py"])[0])
        tower.write_text("import bpy\ndef build(scene, parent, scale=1): pass")
        self.assertEqual(check_modules.check(self.work,["tower.py"]),[])
        self.assertEqual(check_modules.check(self.work),["engine.py: missing source"])
        (self.work/"engine.py").write_text("raise RuntimeError('must never execute')")
        self.assertEqual(check_modules.check(self.work),[])

    def test_fail_before_blender_then_hand_off_repair(self):
        self.enterContext(patch.object(pipeline,"OUT",self.root))
        self.enterContext(patch.object(pipeline,"verify",return_value=self.work))
        self.enterContext(patch.object(pipeline,"wait_gpu"))
        build = self.enterContext(patch.object(pipeline.media,"build",return_value=True))
        preview = self.enterContext(patch.object(pipeline.media,"preview",return_value=True))
        entry = self.work/"engine.py"
        entry.write_text("return 1")
        folder,ok = pipeline.stage("initial","C")
        self.assertFalse(ok)
        self.assertIn("engine.py:1:",(folder/"error.txt").read_text())
        build.assert_not_called()
        preview.assert_not_called()
        entry.write_text("import bpy")
        folder,ok = pipeline.stage("repair1","C")
        self.assertTrue(ok)
        build.assert_called_once_with(folder)
        preview.assert_called_once_with(folder)

    def test_finish_c_only(self):
        self.enterContext(patch.object(pipeline, "OUT", self.root))
        self.enterContext(patch.object(pipeline, "DELIVERY", self.root/"delivery"))
        self.enterContext(patch.object(pipeline, "wait_gpu"))
        self.enterContext(patch.object(pipeline, "verify"))
        render = self.enterContext(patch.object(pipeline.media, "render", return_value=True))
        compare = self.enterContext(patch.object(pipeline.media, "compare"))
        source = self.root/"checks"/"repair1"/"C"
        source.mkdir(parents=True)
        (source/"outcome.json").write_text('{"ok":true}')
        pipeline.deliver({"C":"repair1"})
        render.assert_called_once_with(self.root/"delivery"/"C")
        compare.assert_not_called()
        self.assertTrue((self.root/"closed.json").is_file())

    def test_equal_references_and_c_specific_worker_instructions(self):
        provider = self.enterContext(patch.object(run.native_swarm,"provider",return_value=nullcontext({})))
        proc = self.enterContext(patch.object(run.subprocess,"Popen"))
        proc.return_value.returncode = 0
        # The private reference image is not distributed with the benchmark.
        (self.root/"brief.md").write_bytes((run.ROOT/"brief.md").read_bytes())
        self.enterContext(patch.object(run,"ROOT",self.root))
        ref = run.ROOT/"style-reference.jpg"
        ref.write_bytes(b"test reference")
        for phase in ("initial","repair1","repair2"):
            preview = self.work/"contact.png"
            if phase=="repair2":
                preview.touch()
            for arm in "ABC":
                log = self.root/phase/arm
                log.mkdir(parents=True)
                run.run(self.work,log,arm,phase,pipeline.REVIEW if preview.exists() else "")
                record = json.loads((log/"record.json").read_bytes())
                args = proc.call_args.args[0]
                self.assertEqual(record["style_sha256"],run.sha(ref.read_bytes()))
                self.assertEqual([args[i+1] for i,x in enumerate(args) if x=="--image"],
                                 [str(ref)] + ([str(preview)] if preview.exists() else []))
                prompt = (log/"prompt.txt").read_text(encoding="utf8")
                self.assertEqual(strategy.LOCAL in prompt,arm=="C")
                self.assertIn("行星发动机+太空电梯",prompt)
                if arm=="C":
                    provider.assert_called_once_with(log/"qwen.jsonl",worker_instructions=strategy.LOCAL_WORKER)
                    provider.reset_mock()
                else:
                    provider.assert_not_called()


if __name__ == "__main__":
    unittest.main()
