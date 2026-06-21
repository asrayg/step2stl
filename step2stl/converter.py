"""Core STEP -> STL conversion built on the OpenCASCADE kernel (via cadquery-ocp).

STEP files store exact boundary-representation (B-rep) geometry, so converting to
the triangle-mesh STL format requires *tessellation*: the curved faces are
approximated by flat triangles. The quality knobs below control how finely that
approximation is done.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from OCP.BRepBndLib import BRepBndLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Bnd import Bnd_Box
from OCP.IFSelect import IFSelect_RetDone
from OCP.StlAPI import StlAPI_Writer
from OCP.STEPControl import STEPControl_Reader
from OCP.TopoDS import TopoDS_Shape

STEP_SUFFIXES = {".step", ".stp", ".STEP", ".STP"}

# Linear deflection presets, expressed as a fraction of the model's bounding-box
# diagonal. Smaller deflection => more triangles => smoother surface => bigger file.
QUALITY_PRESETS = {
    "low": 0.005,
    "medium": 0.001,
    "high": 0.0002,
}

# Angular deflection in radians (controls tessellation of curved edges by angle).
QUALITY_ANGULAR = {
    "low": 0.5,
    "medium": 0.3,
    "high": 0.1,
}


class StepReadError(RuntimeError):
    """Raised when a STEP file cannot be read or contains no usable geometry."""


class StlWriteError(RuntimeError):
    """Raised when the STL file cannot be written."""


@dataclass
class MeshSettings:
    """Tessellation parameters.

    linear_deflection: max distance between the mesh and the true surface.
        If ``relative`` is True this is treated as a fraction of each edge length;
        otherwise it is an absolute distance in model units (usually millimetres).
        If None, it is derived from ``quality`` and the model bounding box.
    angular_deflection: max angle (radians) between adjacent mesh segments.
    relative: interpret ``linear_deflection`` relative to local edge size.
    quality: named preset used when explicit deflections are not given.
    """

    linear_deflection: float | None = None
    angular_deflection: float | None = None
    relative: bool = False
    quality: str = "medium"

    @classmethod
    def from_quality(cls, quality: str) -> "MeshSettings":
        if quality not in QUALITY_PRESETS:
            raise ValueError(
                f"unknown quality '{quality}', choose from {sorted(QUALITY_PRESETS)}"
            )
        return cls(quality=quality)


def read_step(path: Path) -> TopoDS_Shape:
    """Read a STEP file and return the combined OpenCASCADE shape."""
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(path))
    if status != IFSelect_RetDone:
        raise StepReadError(f"could not parse STEP file: {path}")

    n_roots = reader.TransferRoots()
    if n_roots == 0:
        raise StepReadError(f"STEP file contains no transferable roots: {path}")

    shape = reader.OneShape()
    if shape.IsNull():
        raise StepReadError(f"STEP file produced an empty shape: {path}")
    return shape


def _bbox_diagonal(shape: TopoDS_Shape) -> float:
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    if box.IsVoid():
        return 0.0
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
    dx, dy, dz = xmax - xmin, ymax - ymin, zmax - zmin
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def _resolve_deflections(shape: TopoDS_Shape, settings: MeshSettings) -> tuple[float, float]:
    angular = settings.angular_deflection
    if angular is None:
        angular = QUALITY_ANGULAR[settings.quality]

    linear = settings.linear_deflection
    if linear is None:
        diag = _bbox_diagonal(shape)
        # Fall back to a sane absolute value for degenerate / empty bounding boxes.
        base = diag if diag > 0 else 1.0
        linear = base * QUALITY_PRESETS[settings.quality]
    return linear, angular


def mesh_shape(shape: TopoDS_Shape, settings: MeshSettings) -> tuple[float, float]:
    """Tessellate ``shape`` in place. Returns the (linear, angular) deflection used."""
    linear, angular = _resolve_deflections(shape, settings)
    # in_parallel=True uses multiple cores for large models.
    BRepMesh_IncrementalMesh(shape, linear, settings.relative, angular, True)
    return linear, angular


def write_stl(shape: TopoDS_Shape, path: Path, ascii_mode: bool = False) -> None:
    """Write an already-meshed shape to STL (binary by default)."""
    writer = StlAPI_Writer()
    writer.ASCIIMode = ascii_mode
    ok = writer.Write(shape, str(path))
    if not ok or not path.exists():
        raise StlWriteError(f"failed to write STL: {path}")


def convert_file(
    input_path: Path,
    output_path: Path,
    settings: MeshSettings | None = None,
    ascii_mode: bool = False,
) -> tuple[float, float]:
    """Convert a single STEP file to STL. Returns the deflections actually used."""
    settings = settings or MeshSettings()
    shape = read_step(input_path)
    used = mesh_shape(shape, settings)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_stl(shape, output_path, ascii_mode=ascii_mode)
    return used


def iter_step_files(directory: Path, recursive: bool = False):
    """Yield STEP files inside ``directory``."""
    globber = directory.rglob if recursive else directory.glob
    seen = set()
    for path in sorted(globber("*")):
        if path.is_file() and path.suffix in STEP_SUFFIXES and path not in seen:
            seen.add(path)
            yield path
