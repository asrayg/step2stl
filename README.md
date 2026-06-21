# step2stl

Convert STEP (`.step` / `.stp`) CAD files into STL triangle meshes from the
command line or from Python.

STEP files store exact boundary-representation (B-rep) geometry. STL is a
triangle mesh. Converting between them requires *tessellation* — approximating
curved faces with flat triangles — which needs a real geometry kernel. This
tool uses [OpenCASCADE](https://dev.opencascade.org/) via the `cadquery-ocp`
bindings, the same kernel behind FreeCAD and CadQuery.

## Install

```bash
git clone https://github.com/asrayg/step2stl.git
cd step2stl
pip install .
```

Or for development:

```bash
pip install -e .
```

The only dependency is `cadquery-ocp` (prebuilt OpenCASCADE wheels for macOS,
Linux, and Windows on Python 3.9–3.12).

## Usage

Convert a single file (writes `part.stl` next to the input):

```bash
step2stl part.step
```

Specify the output path:

```bash
step2stl part.step out/part.stl
```

Pick a mesh quality preset (`low`, `medium`, `high`):

```bash
step2stl part.step -q high
```

Set the tessellation tolerance explicitly (absolute, in model units — usually mm):

```bash
step2stl part.step --linear-deflection 0.05 --angular-deflection 0.2
```

Write ASCII STL instead of binary:

```bash
step2stl part.step --ascii
```

Batch-convert a whole directory (optionally recursing):

```bash
step2stl ./cad_parts ./stl_out --recursive
```

### Options

| Flag | Description |
|------|-------------|
| `-q, --quality {low,medium,high}` | Mesh quality preset (default `medium`). |
| `--linear-deflection FLOAT` | Max surface deviation in model units. Overrides `--quality`. |
| `--angular-deflection FLOAT` | Max angle (radians) between mesh segments. Overrides `--quality`. |
| `--relative` | Treat linear deflection as relative to local edge size. |
| `--ascii` | Emit ASCII STL (default is binary, much smaller). |
| `-r, --recursive` | Recurse into subdirectories in directory mode. |
| `--quiet` | Print only errors. |

**Quality vs. file size:** lower deflection means more triangles, a smoother
surface, and a larger STL. `high` is good for visual/printing detail; `low` is
fine for quick previews.

## Python API

```python
from pathlib import Path
from step2stl import convert_file, MeshSettings

convert_file(
    Path("part.step"),
    Path("part.stl"),
    settings=MeshSettings(quality="high"),
)
```

## How it works

1. `STEPControl_Reader` parses the STEP file and transfers its roots into an
   OpenCASCADE shape.
2. `BRepMesh_IncrementalMesh` tessellates the shape to the requested linear and
   angular deflection (the linear default scales with the model's bounding-box
   diagonal, so detail is consistent across part sizes).
3. `StlAPI_Writer` writes the resulting triangle mesh as binary or ASCII STL.

## License

MIT — see [LICENSE](LICENSE).
