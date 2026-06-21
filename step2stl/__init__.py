"""step2stl: convert STEP CAD files to STL meshes via the OpenCASCADE kernel."""

from .converter import (
    MeshSettings,
    StepReadError,
    StlWriteError,
    convert_file,
    iter_step_files,
    mesh_shape,
    read_step,
    write_stl,
)

__version__ = "0.1.0"

__all__ = [
    "MeshSettings",
    "StepReadError",
    "StlWriteError",
    "convert_file",
    "iter_step_files",
    "mesh_shape",
    "read_step",
    "write_stl",
    "__version__",
]
