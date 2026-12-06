#!/usr/bin/env python3
"""
PBIR JSON to Structured Property Graph Parser (pbi-keep-241).

Converts a Power BI Report (PBIR) JSON definition into a deterministic
property graph containing:
- Nodes for pages, visuals, and data elements
- Edges representing containment and binding relationships
- Explicit layout coordinate metadata for every visual
- Bindings index mapping data fields/measures to visual slots

Uses only Python standard library.
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Any, Dict, List


def extract_layout_coordinates(visual: Dict[str, Any]) -> Dict[str, Any]:
    """Extract layout position information with normalized keys."""
    layout = {}
    if "position" in visual:
        pos = visual["position"]
        layout = {
            "x": pos.get("x", 0),
            "y": pos.get("y", 0),
            "width": pos.get("width", 0),
            "height": pos.get("height", 0),
            "z": pos.get("z", 0),
            "tabOrder": pos.get("tabOrder", 0)
        }
    elif "layout" in visual:
        layout = visual["layout"]
    return layout


def extract_bindings(visual: Dict[str, Any]) -> Dict[str, List[str]]:
    """Build bindings index from visual query and bindings sections."""
    bindings = {}
    # Modern PBIR binding format
    if "bindings" in visual:
        for slot, binding_list in visual["bindings"].items():
            if isinstance(binding_list, list):
                bindings[slot] = [str(item) for item in binding_list]
            else:
                bindings[slot] = [str(binding_list)]
    # Legacy query format
    elif "query" in visual and isinstance(visual["query"], dict):
        for key, value in visual["query"].items():
            if isinstance(value, list):
                bindings[key] = [str(item) for item in value]
            else:
                bindings[key] = [str(value)]
    return bindings


def parse_pbir_to_graph(pbir: Dict[str, Any]) -> Dict[str, Any]:
    """Core parser: PBIR JSON -> property graph with layout and bindings."""
    graph: Dict[str, Any] = {
        "nodes": [],
        "edges": [],
        "metadata": {
            "layout_coordinates": {},
            "bindings_index": {},
            "source_format": "pbir-json",
            "parser_version": "1.0.0",
            "parsed_at": None
        }
    }

    definition = pbir.get("definition", {})
    pages = definition.get("pages", [])

    for page_idx, page in enumerate(pages):
        page_id = f"page:{page.get('name', f'page_{page_idx}')}"
        page_node = {
            "id": page_id,
            "type": "page",
            "properties": {
                "name": page.get("name"),
                "displayName": page.get("displayName", page.get("name")),
                "ordinal": page_idx
            }
        }
        graph["nodes"].append(page_node)

        visuals = page.get("visuals", [])
        for visual_idx, visual in enumerate(visuals):
            visual_name = visual.get("name", f"visual_{visual_idx}")
            visual_id = f"visual:{visual_name}"

            # Layout coordinates
            coords = extract_layout_coordinates(visual)
            if coords:
                graph["metadata"]["layout_coordinates"][visual_name] = coords

            # Bindings index
            bindings = extract_bindings(visual)
            if bindings:
                graph["metadata"]["bindings_index"][visual_name] = bindings

            visual_node = {
                "id": visual_id,
                "type": "visual",
                "properties": {
                    "name": visual_name,
                    "visualType": visual.get("visualType", "unknown"),
                    "ordinal": visual_idx,
                    "page": page.get("name")
                }
            }
            graph["nodes"].append(visual_node)

            # Containment edge
            graph["edges"].append({
                "source": page_id,
                "target": visual_id,
                "type": "contains",
                "properties": {"ordinal": visual_idx}
            })

            # Binding edges to data concepts when detectable
            for slot, bound_fields in bindings.items():
                for field in bound_fields:
                    field_id = f"field:{field}"
                    graph["edges"].append({
                        "source": visual_id,
                        "target": field_id,
                        "type": "binds",
                        "properties": {"slot": slot}
                    })

    return graph


def main() -> None:
    parser = argparse.ArgumentParser(
        description="pbi-keep-241: PBIR JSON → structured property graph parser"
    )
    parser.add_argument("--input", required=True, help="Path to input PBIR JSON file")
    parser.add_argument("--output", required=True, help="Path to output graph JSON file")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print(f"Error: Input file {input_path} does not exist", file=sys.stderr)
        sys.exit(1)

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            pbir = json.load(f)

        graph = parse_pbir_to_graph(pbir)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(graph, f, indent=2, ensure_ascii=False)

        print(f"pbi-keep-241: Successfully wrote property graph to {output_path}")
        print(f"  Nodes: {len(graph['nodes'])}")
        print(f"  Edges: {len(graph['edges'])}")
        print(f"  Visuals with layout: {len(graph['metadata']['layout_coordinates'])}")
        print(f"  Visuals with bindings: {len(graph['metadata']['bindings_index'])}")

    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {input_path}: {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"Error during parsing: {e}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
