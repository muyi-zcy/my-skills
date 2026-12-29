#!/usr/bin/env python3
"""Render a DWG or DXF CAD layout to PNG using LibreDWG and ezdxf."""

import argparse
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib


def png_chunk(output, kind, data):
    output.write(struct.pack(">I", len(data)))
    output.write(kind)
    output.write(data)
    output.write(struct.pack(">I", zlib.crc32(data, zlib.crc32(kind))))


def write_png(output, width, height, bands):
    """Encode opaque RGB bands as one continuous PNG scanline stream."""
    output.write(b"\x89PNG\r\n\x1a\n")
    png_chunk(output, b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    encoder = zlib.compressobj(level=3)
    for band in bands:
        for row in band:
            data = encoder.compress(b"\x00" + row.tobytes())  # PNG filter None
            if data:
                png_chunk(output, b"IDAT", data)
    png_chunk(output, b"IDAT", encoder.flush())
    png_chunk(output, b"IEND", b"")


def render_bands(fig, axes, width, height, tile_width=16384, pixel_budget=12_000_000):
    import numpy as np

    # Map every tile to the same pixel grid, including the rounded last row.
    x0, x1 = axes.get_xlim()
    y0, y1 = axes.get_ylim()
    scale = max((x1 - x0) / width, (y1 - y0) / height)
    left = x0 + ((x1 - x0) - width * scale) / 2
    top = y1 - ((y1 - y0) - height * scale) / 2
    axes.set_aspect("auto")
    pad = 16  # Discard clipped stroke edges after rasterization.
    rows = min(height, tile_width, max(1, pixel_budget // width))
    cols = min(width, tile_width)
    # Agg truncates fractional canvas sizes. Avoid losing a row to roundoff.
    size = np.array([cols + 2 * pad, rows + 2 * pad]) / fig.dpi
    fig.set_size_inches(np.nextafter(size, np.inf))
    band = np.empty((rows, width, 3), dtype=np.uint8)
    for y in range(0, height, rows):
        axes.set_ylim(top - (y + rows + pad) * scale, top - (y - pad) * scale)
        for x in range(0, width, cols):
            axes.set_xlim(left + (x - pad) * scale, left + (x + cols + pad) * scale)
            fig.canvas.draw()
            pixels = np.asarray(fig.canvas.buffer_rgba())
            count = min(cols, width - x)
            band[:, x:x + count] = pixels[pad:pad + rows, pad:pad + count, :3]
        yield band[:height - y]


def vector_backend(axes):
    """Batch CAD paths in draw order and cull off-screen paths before each tile."""
    import numpy as np
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.npshapes import to_matplotlib_path
    from matplotlib.artist import Artist
    from matplotlib.transforms import Affine2D
    from matplotlib.colors import to_rgba
    from matplotlib.path import Path as MplPath

    class Paths(Artist):
        def __init__(self, items, bounds):
            super().__init__()
            self.items = items
            self.bounds = np.asarray(bounds).T.copy()

        def draw(self, renderer):
            x0, y0, x1, y1 = axes.viewLim.extents
            left, bottom, right, top = self.bounds
            visible = (right >= x0) & (left <= x1) & (top >= y0) & (bottom <= y1)
            gc = renderer.new_gc()
            gc.set_clip_rectangle(axes.bbox)
            previous = None
            for index in np.flatnonzero(visible):
                path, style = self.items[index]
                if previous != style:
                    color, weight, cap = style
                    rgba = to_rgba(color)
                    gc.set_foreground(rgba, isRGBA=True)
                    gc.set_linewidth(weight)
                    gc.set_capstyle(cap)
                    face = rgba if weight == 0 else None
                    previous = style
                if len(path.vertices) == 1:
                    # A CAD point has a fixed display size regardless of zoom.
                    center = axes.transData.transform(path.vertices[0])
                    transform = Affine2D().scale(renderer.points_to_pixels(0.65)).translate(*center)
                    renderer.draw_path(gc, MplPath.unit_circle(), transform, face)
                else:
                    renderer.draw_path(gc, path, axes.transData, face)
            gc.restore()

    class Backend(MatplotlibBackend):
        def __init__(self):
            super().__init__(axes, adjust_figure=False)
            self.items = []
            self.bounds = []

        def append(self, path, properties, fill=False, cap="butt"):
            if not len(path.vertices):
                return
            weight = 0 if fill else self.get_lineweight(properties)
            self.items.append((path, (properties.color, weight, cap)))
            # Include all Bezier controls for a conservative clipping box.
            x, y = path.vertices.T
            self.bounds.append((x.min(), y.min(), x.max(), y.max()))

        def flush(self):
            if self.items:
                batch = Paths(self.items, self.bounds)
                batch.set_zorder(self._get_z())
                axes.add_artist(batch)
                left, bottom, right, top = batch.bounds
                axes.update_datalim([(left.min(), bottom.min()), (right.max(), top.max())])
                self.items = []
                self.bounds = []

        def draw_line(self, start, end, properties):
            if start.isclose(end):
                self.draw_point(start, properties)
            else:
                self.append(MplPath([(start.x, start.y), (end.x, end.y)]), properties, cap="projecting")

        def draw_solid_lines(self, lines, properties):
            vertices = []
            for start, end in lines:
                if start.isclose(end):
                    self.draw_point(start, properties)
                else:
                    vertices.extend(((start.x, start.y), (end.x, end.y)))
            if vertices:
                self.append(MplPath(vertices, [MplPath.MOVETO, MplPath.LINETO] *
                                    (len(vertices) // 2)), properties)

        def draw_path(self, path, properties):
            self.append(to_matplotlib_path([path]), properties)

        def draw_filled_paths(self, paths, properties):
            self.append(to_matplotlib_path(paths, detect_holes=True), properties, fill=True)

        def draw_filled_polygon(self, points, properties):
            self.append(MplPath([(p.x, p.y) for p in points.vertices()]), properties, fill=True)

        def draw_point(self, pos, properties):
            self.append(MplPath([(pos.x, pos.y)]), properties, fill=True)

        def draw_image(self, image_data, properties):
            self.flush()
            super().draw_image(image_data, properties)

        def finalize(self):
            self.flush()
            super().finalize()

    return Backend()


def render_png(dxf, args):
    import ezdxf
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, Configuration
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
    backend = vector_backend(axes)
    Frontend(RenderContext(doc), backend, config).draw_layout(layout, finalize=True)

    x0, x1 = axes.get_xlim()
    y0, y1 = axes.get_ylim()
    height = max(1, round(args.width * (y1 - y0) / (x1 - x0)))
    if max(args.width, height) > 2**31 - 1:
        raise SystemExit("Image exceeds PNG dimension limits. Reduce --width.")
    bands = render_bands(fig, axes, args.width, height)
    with args.output.open("xb") as output:
        try:
            write_png(output, args.width, height, bands)
        except BaseException:
            args.output.unlink(missing_ok=True)
            raise
    print(f"{args.output} ({args.width} × {height}, {layout.name})")


WIDTHS = {"small": 2000, "medium": 5000, "large": 10000, "detail": 20000, "giant": 40000}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Source DWG or DXF")
    parser.add_argument("output", type=Path, help="Output PNG path")
    size = parser.add_mutually_exclusive_group()
    presets = ", ".join(f"{name}={width}" for name, width in WIDTHS.items())
    size.add_argument("--size", choices=WIDTHS, default="large",
                      help=f"Width in pixels: {presets} (default: large)")
    size.add_argument("--width", type=int, help="Custom output width in pixels")
    size.add_argument("--giant", dest="size", action="store_const", const="giant",
                      help="Alias for --size giant")
    parser.add_argument("--layout", default="Model", help="CAD layout name")
    parser.add_argument("--dwg2dxf", default="dwg2dxf", help="LibreDWG executable")
    parser.add_argument("--fallback-font", help="Installed font filename for unnamed CAD fonts")
    args = parser.parse_args()
    if args.width is None:
        args.width = WIDTHS[args.size]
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
