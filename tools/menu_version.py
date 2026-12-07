"""Add the release version to the Dark Souls Remastered title menu."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from sfbridge import load_soulsformats

LABEL_NAME = "er_inspired_release_version"
LABEL_PREFIX = "ER-Inspired DSR Remake v"
VERSION_PATTERN = r"[0-9]{1,10}(?:\.[0-9]{1,10}){1,3}"


def version_controls(drb, sf):
    dialogs = [dialog for dialog in drb.Dlgs if dialog.Name == "T00-00"]
    if len(dialogs) != 1:
        raise ValueError("Expected one T00-00 title dialog.")
    controls = dialogs[0].Dlgos
    labels = [control for control in controls if control.Name == LABEL_NAME]
    if len(labels) > 1:
        raise ValueError(f"Duplicate control name: {LABEL_NAME}")
    if labels:
        shape = labels[0].Shape
        if not (
            isinstance(shape, sf.DRB.Shape.Text)
            and shape.TextType == sf.DRB.Shape.TxtType.Literal
            and re.fullmatch(re.escape(LABEL_PREFIX) + VERSION_PATTERN, shape.TextLiteral or "")
        ):
            raise ValueError(f"Existing control does not match the release label: {LABEL_NAME}")
    return controls, labels


def write_version(source: Path, output: Path, version: str, sf_dir: Path | None) -> None:
    if not re.fullmatch(VERSION_PATTERN, version):
        raise ValueError(f"Expected a release version like 0.5.8, got {version!r}.")
    source = source.resolve()
    output = output.resolve()
    if source == output:
        raise ValueError("--out must be different from --in.")

    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    game = sf.DRB.DRBVersion.DarkSoulsRemastered
    drb = sf.DRB.Read(str(source), game)
    controls, labels = version_controls(drb, sf)
    if labels:
        controls.Remove(labels[0])

    # Use the same font and alignment as the application's version label.
    # The first row at Y55 is also where Seamless Co-op displays its version.
    anchors = {control.Name: control.Shape for control in controls}
    app = anchors.get("info_versionApp")
    status = anchors.get("info_online")
    if not (
        isinstance(app, sf.DRB.Shape.Text)
        and isinstance(status, sf.DRB.Shape.Text)
        and app.TopEdge - status.TopEdge == 50
        and app.LeftEdge == status.LeftEdge
    ):
        raise ValueError("Unexpected layout for the title status and app version rows.")

    baseline = bytes(drb.Write())
    shape = sf.DRB.Shape.Text()
    shape.LeftEdge = app.LeftEdge
    shape.RightEdge = app.RightEdge
    shape.TopEdge = app.TopEdge - 25
    shape.BottomEdge = app.TopEdge
    shape.ScalingOriginX = app.ScalingOriginX
    shape.ScalingOriginY = app.ScalingOriginY
    shape.ScalingMode = app.ScalingMode
    shape.PaletteColor = app.PaletteColor
    shape.CustomColor = app.CustomColor
    shape.FontSize = app.FontSize
    shape.Alignment = app.Alignment
    shape.TextType = sf.DRB.Shape.TxtType.Literal
    shape.TextLiteral = LABEL_PREFIX + version
    controls.Add(sf.DRB.Dlgo(LABEL_NAME, shape))

    data = drb.Write()
    readback = sf.DRB.Read(data, game)
    controls, labels = version_controls(readback, sf)
    if len(labels) != 1 or labels[0].Shape.TextLiteral != shape.TextLiteral:
        raise ValueError("Release label failed readback.")
    controls.Remove(labels[0])
    if bytes(readback.Write()) != baseline:
        raise ValueError("Menu readback changed data outside the release label.")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(bytes(data))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", type=Path, required=True, help="DSR menu.drb.dcx")
    parser.add_argument("--out", type=Path, required=True, help="Mod menu.drb.dcx")
    parser.add_argument("--version", required=True, help="Release version without the leading v")
    parser.add_argument("--sf-dir", type=Path, help="Directory containing SoulsFormats.dll")
    args = parser.parse_args()
    write_version(args.source, args.out, args.version, args.sf_dir)
    print(f"Title menu: {LABEL_PREFIX}{args.version} ({args.out})")


if __name__ == "__main__":
    main()
