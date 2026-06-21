"""Command-line interface for the STEP -> STL converter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import (
    MeshSettings,
    QUALITY_PRESETS,
    StepReadError,
    StlWriteError,
    convert_file,
    iter_step_files,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="step2stl",
        description="Convert STEP (.step/.stp) CAD files to STL meshes.",
    )
    parser.add_argument(
        "input",
        type=Path,
        help="STEP file, or a directory containing STEP files.",
    )
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help=(
            "Output STL path (single-file mode) or output directory "
            "(directory mode). Defaults next to the input."
        ),
    )
    parser.add_argument(
        "-q",
        "--quality",
        choices=sorted(QUALITY_PRESETS),
        default="medium",
        help="Mesh quality preset (default: medium). Ignored if --linear-deflection is set.",
    )
    parser.add_argument(
        "--linear-deflection",
        type=float,
        default=None,
        help="Absolute max surface deviation in model units (overrides --quality).",
    )
    parser.add_argument(
        "--angular-deflection",
        type=float,
        default=None,
        help="Max angle between mesh segments, in radians (overrides --quality).",
    )
    parser.add_argument(
        "--relative",
        action="store_true",
        help="Interpret linear deflection relative to local edge size.",
    )
    parser.add_argument(
        "--ascii",
        action="store_true",
        help="Write ASCII STL instead of the default binary STL.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recurse into subdirectories (directory mode).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print errors.",
    )
    return parser


def _settings_from_args(args: argparse.Namespace) -> MeshSettings:
    return MeshSettings(
        linear_deflection=args.linear_deflection,
        angular_deflection=args.angular_deflection,
        relative=args.relative,
        quality=args.quality,
    )


def _convert_one(in_path: Path, out_path: Path, args, log) -> bool:
    try:
        linear, angular = convert_file(
            in_path,
            out_path,
            settings=_settings_from_args(args),
            ascii_mode=args.ascii,
        )
    except (StepReadError, StlWriteError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return False
    log(
        f"converted {in_path.name} -> {out_path} "
        f"(linear={linear:.4g}, angular={angular:.3g} rad)"
    )
    return True


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    log = (lambda *_: None) if args.quiet else (lambda msg: print(msg))

    in_path: Path = args.input
    if not in_path.exists():
        print(f"error: input does not exist: {in_path}", file=sys.stderr)
        return 2

    # Directory mode: batch-convert every STEP file found.
    if in_path.is_dir():
        out_dir: Path = args.output or in_path
        files = list(iter_step_files(in_path, recursive=args.recursive))
        if not files:
            print(f"error: no STEP files found in {in_path}", file=sys.stderr)
            return 1
        ok = 0
        for f in files:
            rel = f.relative_to(in_path) if args.recursive else Path(f.name)
            out_path = (out_dir / rel).with_suffix(".stl")
            ok += _convert_one(f, out_path, args, log)
        log(f"done: {ok}/{len(files)} converted")
        return 0 if ok == len(files) else 1

    # Single-file mode.
    out_path: Path = args.output or in_path.with_suffix(".stl")
    if out_path.is_dir():
        out_path = out_path / in_path.with_suffix(".stl").name
    return 0 if _convert_one(in_path, out_path, args, log) else 1


if __name__ == "__main__":
    raise SystemExit(main())
