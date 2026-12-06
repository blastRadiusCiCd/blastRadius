#!/usr/bin/env python3
"""
Battery test for pbi-keep-241.

Exercises the real parser behaviour on a minimal but representative PBIR
payload and validates that layout coordinates and bindings index are
correctly extracted into the property graph.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_battery() -> None:
    test_pbir = {
        "definition": {
            "pages": [{
                "name": "ReportSection1",
                "displayName": "Overview",
                "visuals": [{
                    "name": "barChart1",
                    "visualType": "barChart",
                    "position": {
                        "x": 52,
                        "y": 96,
                        "width": 620,
                        "height": 420,
                        "z": 0,
                        "tabOrder": 0
                    },
                    "bindings": {
                        "category": ["Sales[Region]"],
                        "values": ["Sales[Revenue]"],
                        "tooltip": ["Sales[Margin]"]
                    }
                }, {
                    "name": "card1",
                    "visualType": "card",
                    "position": {
                        "x": 820,
                        "y": 120,
                        "width": 180,
                        "height": 90
                    },
                    "bindings": {
                        "values": ["Sales[TotalSales]"]
                    }
                }]
            }]
        }
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        input_file = tmp_path / "test_report.pbir.json"
        output_file = tmp_path / "test_graph.json"

        input_file.write_text(json.dumps(test_pbir, indent=2))

        result = subprocess.run(
            [
                sys.executable, "pbir_to_graph.py",
                "--input", str(input_file),
                "--output", str(output_file)
            ],
            capture_output=True,
            text=True,
            check=True
        )

        assert output_file.exists(), "Output graph was not created"
        graph = json.loads(output_file.read_text())

        # Structural assertions
        assert "nodes" in graph and len(graph["nodes"]) >= 3, "Missing nodes"
        assert "edges" in graph and len(graph["edges"]) >= 2, "Missing edges"
        assert "metadata" in graph, "Missing metadata section"
        assert "layout_coordinates" in graph["metadata"], "Missing layout_coordinates"
        assert "bindings_index" in graph["metadata"], "Missing bindings_index"

        # Content assertions against test data
        layouts = graph["metadata"]["layout_coordinates"]
        bindings = graph["metadata"]["bindings_index"]

        assert "barChart1" in layouts, "barChart1 layout not extracted"
        assert layouts["barChart1"]["x"] == 52, "Incorrect x coordinate"
        assert layouts["barChart1"]["width"] == 620, "Incorrect width"

        assert "barChart1" in bindings, "barChart1 bindings not indexed"
        assert "category" in bindings["barChart1"], "Category binding missing"
        assert "Sales[Region]" in bindings["barChart1"]["category"], "Binding value incorrect"

        assert "card1" in layouts, "card1 layout not extracted"
        assert "card1" in bindings, "card1 bindings not indexed"

        print("pbi-keep-241 battery test PASSED")
        print(f"  Nodes: {len(graph['nodes'])}")
        print(f"  Edges: {len(graph['edges'])}")
        print(f"  Layouts extracted: {len(layouts)}")
        print(f"  Bindings indexed: {len(bindings)}")

CASES = [("pbir-to-graph", run_battery)]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if _failed else 0)
