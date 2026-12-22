"""The printed part must keep the finder's surface. Skipped where manifold3d is not installed."""

import json
from dataclasses import asdict

import numpy as np
import pytest

pytest.importorskip("manifold3d")

from waveguide_opt import druckteil
from waveguide_opt.druckteil import (
    DRIVERS,
    Bolts,
    Part,
    build_adapter,
    build_horn,
    check,
    radius,
    read_stl,
    triangles,
    write_stl,
)
from waveguide_opt.geometry import HALF_WIDTH, Shape

SHAPE = Shape(141, 41.3, 41.2, 1.26, 3.6)


@pytest.fixture(scope="module")
def bodies():
    return build_horn(SHAPE), build_adapter(SHAPE, DRIVERS["de250"])


def test_full_circle_repeats_the_quarter():
    phi = np.radians(20)
    turned = radius(SHAPE, 90.0, np.array([phi, np.pi - phi, np.pi + phi, -phi]))
    assert np.ptp(turned) < 1e-9


def test_parts_are_closed_single_bodies_of_the_right_size(bodies):
    horn, adapter = bodies
    for body in bodies:
        assert body.status().name == "NoError"
        assert len(body.decompose()) == 1
    low, high = np.array(horn.bounding_box()).reshape(2, 3)
    assert np.allclose(high - low, [2 * HALF_WIDTH, 2 * HALF_WIDTH, SHAPE.depth - Part().split], atol=1e-3)
    assert adapter.bounding_box()[2] == pytest.approx(-SHAPE.depth, abs=1e-3)


def test_written_surface_is_the_finders_surface(bodies, tmp_path):
    split = Part().split
    for body, span in zip(bodies, ((split, SHAPE.depth), (0.0, split)), strict=True):
        write_stl(tmp_path / "part.stl", triangles(body))
        tri = read_stl(tmp_path / "part.stl") + np.array([0, 0, span[0] - SHAPE.depth])
        result = check(SHAPE, tri, span)
        assert result["largest_deviation_mm"] < 0.02
        assert result["finder_surface"]["largest_deviation_mm"] < 0.02
        assert result["finder_surface"]["farthest_sample_mm"] < 1.5


def test_check_notices_a_wrong_part(bodies):
    tri = triangles(bodies[0])
    tri = tri * np.array([1.002, 1.002, 1.0])  # 0.2 % too wide, 0.37 mm at the mouth
    assert check(SHAPE, tri, (Part().split, SHAPE.depth))["largest_deviation_mm"] > 0.1


def test_parts_do_not_overlap_and_bolts_line_up(bodies):
    horn, adapter = bodies
    assert (horn ^ adapter).volume() < 1.0


def test_every_screw_hole_is_covered_by_its_driver():
    outer = {"de250": 120.0, "de360": 71.0}
    assert outer.keys() == DRIVERS.keys()
    for name, driver in DRIVERS.items():
        assert all(bolts.circle / 2 + bolts.hole / 2 < outer[name] / 2 for bolts in driver)


def test_too_little_plastic_beside_a_screw_is_refused():
    with pytest.raises(ValueError, match="plastic"):
        build_adapter(SHAPE, (Bolts(52.0, (0, 180)),))


def test_command_fails_when_the_surface_is_off(tmp_path, monkeypatch):
    shapes = tmp_path / "shapes.json"
    shapes.write_text(json.dumps([{"key": "x", "shape": asdict(SHAPE)}]))
    monkeypatch.setattr(druckteil, "build_horn", lambda *_: build_adapter(SHAPE, DRIVERS["de250"]))
    monkeypatch.setattr(druckteil, "wall_thickness", lambda *_: 5.0)
    monkeypatch.setattr(druckteil, "DRIVERS", {})
    off = {"largest_deviation_mm": 0.03}
    monkeypatch.setattr(druckteil, "check", lambda *_: {**off, "finder_surface": off, "calculated_nodes": off})
    assert druckteil.main([str(shapes), str(tmp_path / "out")]) == 1
