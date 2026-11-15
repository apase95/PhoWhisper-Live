"""Dependency-free retained data surface smoke checks."""

import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class DataMigrationSmoke(unittest.TestCase):
    def test_reference_transform_has_no_experiment_dependencies(self):
        path = ROOT / "scripts/data/normalize_benchmark_references.py"
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                self.assertFalse(
                    (node.module or "").startswith(("tools", "benchmarks"))
                )

    def test_retired_entrypoints_are_absent(self):
        for path in (
            "tools/long_audio_benchmark.py",
            "benchmarks/run.py",
            "src/inference.py",
        ):
            self.assertFalse((ROOT / path).exists(), path)
