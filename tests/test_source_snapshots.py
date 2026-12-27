import ast
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SourceSnapshotTests(unittest.TestCase):
    def test_robloxtoongineer_and_althist_python_sources_parse(self):
        checked = 0
        for relative in ("03_robloxtoongineer_pipeline/source_redacted", "04_alt_hist_analyze/source_redacted"):
            for path in (ROOT / relative).rglob("*.py"):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                checked += 1
        self.assertEqual(checked, 96)

    def test_robloxtoongineer_plan_and_contract_files_are_valid(self):
        plan = json.loads((ROOT / "03_robloxtoongineer_pipeline/source_redacted/episode_v218/plan.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(plan), 80)
        self.assertTrue(all({"k", "what", "cam", "t"}.issubset(shot) for shot in plan))
        aspect = (ROOT / "03_robloxtoongineer_pipeline/source_redacted/episode_v218/ASPECT").read_text(encoding="utf-8").strip()
        self.assertIn("9x16", aspect)

    def test_althist_project_state_can_resume(self):
        source = ROOT / "04_alt_hist_analyze/source_redacted/project.py"
        spec = importlib.util.spec_from_file_location("portfolio_althist_project", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmp)
                project_dir = module.create_project(project_name="Resume Test")
                self.assertEqual(module.detect_stage(project_dir), "created")
                module.save_state(project_dir, {"ideas": [{"title": "Idea one"}]})
                self.assertEqual(module.detect_stage(project_dir), "analysis_done")
                module.save_state(project_dir, {"selected_ideas": [0], "title_variants": ["A long enough title for a test"]})
                self.assertEqual(module.detect_stage(project_dir), "titles_done")
                state = module.rebuild_state_from_files(project_dir)
                self.assertEqual(state["stage"], "titles_done")
                self.assertEqual(state["ideas"][0]["title"], "Idea one")
            finally:
                os.chdir(old_cwd)

    def test_althist_quality_thresholds_and_parser_contract(self):
        stats_path = ROOT / "04_alt_hist_analyze/source_redacted/stats.py"
        spec = importlib.util.spec_from_file_location("portfolio_althist_stats", stats_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ok, report = module.validate_titles(["A sufficiently long title for the pipeline"])
        self.assertTrue(ok)
        self.assertEqual(report["count"], 1)
        research = "# One\n" + ("word " * 2100) + "\n# Two\n# Three\nhttps://example.invalid/source"
        ok, report = module.validate_research(research)
        self.assertTrue(ok)
        self.assertGreaterEqual(report["sources"], 1)

        core_text = (ROOT / "04_alt_hist_analyze/source_redacted/core.py").read_text(encoding="utf-8")
        for marker in ("def parse_ideas", "def _parse_ideas_structured", "def _parse_ideas_legacy", "as_completed", "THUMB_TIMEOUT"):
            self.assertIn(marker, core_text)
