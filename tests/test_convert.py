"""Round-trip test: build a box -> write STEP -> convert to STL -> sanity-check.

Requires the OpenCASCADE bindings (cadquery-ocp). Skipped automatically if they
are not installed, so the suite still runs in minimal environments.
"""

import struct
from pathlib import Path

import pytest

ocp = pytest.importorskip("OCP", reason="cadquery-ocp not installed")

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox  # noqa: E402
from OCP.IFSelect import IFSelect_RetDone  # noqa: E402
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs  # noqa: E402

from step2stl import MeshSettings, convert_file  # noqa: E402


def _write_box_step(path: Path, dx=10.0, dy=20.0, dz=30.0) -> None:
    box = BRepPrimAPI_MakeBox(dx, dy, dz).Shape()
    writer = STEPControl_Writer()
    writer.Transfer(box, STEPControl_AsIs)
    assert writer.Write(str(path)) == IFSelect_RetDone


def _binary_stl_triangle_count(path: Path) -> int:
    data = path.read_bytes()
    # Binary STL: 80-byte header, then uint32 triangle count.
    assert len(data) >= 84
    return struct.unpack("<I", data[80:84])[0]


def test_box_roundtrip_binary(tmp_path):
    step_path = tmp_path / "box.step"
    stl_path = tmp_path / "box.stl"
    _write_box_step(step_path)

    linear, angular = convert_file(step_path, stl_path, MeshSettings(quality="medium"))

    assert stl_path.exists()
    assert linear > 0 and angular > 0
    # A box has 6 quad faces => 12 triangles minimum.
    assert _binary_stl_triangle_count(stl_path) >= 12


def test_box_roundtrip_ascii(tmp_path):
    step_path = tmp_path / "box.step"
    stl_path = tmp_path / "box.stl"
    _write_box_step(step_path)

    convert_file(step_path, stl_path, MeshSettings(quality="low"), ascii_mode=True)

    text = stl_path.read_text()
    assert text.lstrip().startswith("solid")
    assert text.count("facet normal") >= 12
