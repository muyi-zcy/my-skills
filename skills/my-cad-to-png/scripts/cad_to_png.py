#!/usr/bin/env python3
"""Render a DWG or DXF CAD layout to PNG using LibreDWG and ezdxf."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def render_png(dxf, args):
    import ezdxf
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    doc = ezdxf.readfile(dxf)
    if args.layout not in doc.layout_names():
        available = ", ".join(doc.layout_names())
        raise SystemExit(f"Unknown CAD layout: {args.layout}. Available: {available}")
    layout = doc.layouts.get(args.layout)
    if not len(layout):
        raise SystemExit(f"CAD layout is empty: {layout.name}")

    if args.fallback_font:
        for style in doc.styles:
            if not style.dxf.font:
                style.dxf.font = args.fallback_font

    dpi = 100
    fig = Figure(dpi=dpi, facecolor="black")
    FigureCanvasAgg(fig)
    axes = fig.add_axes((0, 0, 1, 1))
    config = Configuration(background_policy=BackgroundPolicy.BLACK)
    backend = MatplotlibBackend(axes, adjust_figure=False)
    Frontend(RenderContext(doc), backend, config).draw_layout(layout, finalize=True)

    x0, x1 = axes.get_xlim()
    y0, y1 = axes.get_ylim()
    height = max(1, round(args.width * (y1 - y0) / (x1 - x0)))
    fig.set_size_inches(args.width / dpi, height / dpi)
    axes.set_aspect("equal", adjustable="box")
    with args.output.open("xb") as output:
        fig.savefig(output, format="png", dpi=dpi)
    print(f"{args.output} ({args.width} × {height}, {layout.name})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Source DWG or DXF")
    parser.add_argument("output", type=Path, help="Output PNG path")
    parser.add_argument("--width", type=int, default=10000, help="Output width in pixels")
    parser.add_argument("--layout", default="Model", help="CAD layout name")
    parser.add_argument("--dwg2dxf", default="dwg2dxf", help="LibreDWG executable")
    parser.add_argument("--fallback-font", help="Installed font filename for unnamed CAD fonts")
    args = parser.parse_args()
    if args.width < 1 or args.output.suffix.lower() != ".png":
        parser.error("Specify a positive width and an output path ending in .png.")
    if not args.source.is_file() or args.source.suffix.lower() not in {".dwg", ".dxf"}:
        parser.error("Specify an existing .dwg or .dxf file.")

    if args.output.exists() or args.output.is_symlink():
        parser.error(f"Output already exists: {args.output}")

    with TemporaryDirectory(prefix="cad_to_png_") as temp:
        os.environ.setdefault("MPLCONFIGDIR", temp)
        os.environ.setdefault("XDG_CACHE_HOME", temp)
        dxf = args.source
        if args.source.suffix.lower() == ".dwg":
            dxf = Path(temp) / "source.dxf"
            command = [args.dwg2dxf, "-o", str(dxf), str(args.source.resolve())]
            try:
                result = subprocess.run(command, capture_output=True, text=True, errors="replace")
            except FileNotFoundError:
                parser.error("LibreDWG dwg2dxf is required for DWG input.")
            if result.returncode or not dxf.is_file():
                raise SystemExit(result.stderr or result.stdout or "DWG conversion failed.")
            if result.stderr.strip():
                print(result.stderr.strip(), file=sys.stderr)
        render_png(dxf, args)


if __name__ == "__main__":
    main()
