import ast
from pathlib import Path


def test_run_pipeline_parses_as_valid_python():
    source = Path("run_pipeline.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    assert len(tree.body) > 0