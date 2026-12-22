"""Radiated pressure of a quarter mesh from one warm BEAT worker."""

from __future__ import annotations

import base64
import os
import threading
import time

import numpy as np

from beat_engine import EngineWorker, engine_paths

DISTANCE_M = 3.0
ANGLES_DEG = np.arange(0.0, 180.0 + 1e-9, 2.5)
# Azimuths in degrees. The score reads the first three; the others are stored for later criteria.
PLANES = {"horizontal": 0.0, "vertical": 90.0, "diagonal": 45.0, "15": 15.0, "30": 30.0, "60": 60.0, "75": 75.0}
SCORED_PLANES = 3


def scored(pressure: np.ndarray) -> np.ndarray:
    """The planes the score is made of. Runs stored before 22 December 2026, 16:00 UTC, hold only these."""
    return pressure[:, :SCORED_PLANES]


def observation_points() -> np.ndarray:
    """(planes * angles, 3) points in metres on a circle around the front centre."""
    theta = np.radians(ANGLES_DEG)
    return np.vstack(
        [
            DISTANCE_M * np.column_stack([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])
            for phi in np.radians(list(PLANES.values()))
        ]
    )


def _packed(array: np.ndarray, dtype: str) -> dict:
    data = np.ascontiguousarray(array, dtype=dtype)
    return {"dtype": dtype, "shape": list(data.shape), "data": base64.b64encode(data.tobytes()).decode()}


def build_request(mesh, frequencies_hz, backend: str) -> dict:
    """Exterior solve with the numerical options Boundary Lab uses for this kind of model."""
    cells = [
        {
            "type": "triangle",
            "connectivity": _packed(mesh.triangles, "<i8"),
            "physical_tags": _packed(mesh.tags, "<i8"),
        }
    ]

    def boundary(name, kind, tag):
        return {
            "id": f"boundary:{name}",
            "name": name,
            "kind": kind,
            "region_id": "region:exterior",
            "group": {"mesh_id": "mesh:waveguide", "dimension": 2, "tag": tag, "name": name},
            "parameters": {},
        }

    system = {
        "id": "system:waveguide",
        "name": "Waveguide candidate",
        "contract_version": 1,
        "meshes": [
            {
                "id": "mesh:waveguide",
                "name": "Waveguide",
                "file": "",
                "mesh_data": {
                    "schema_version": 1,
                    "points": _packed(mesh.points, "<f8"),
                    "cells": cells,
                    "physical_names": {"enclosure": [1, 2], "source": [2, 2]},
                },
                "purpose": "bem_surface",
                "scale_to_m": 0.001,
                "translation_m": [0, 0, 0],
            }
        ],
        "regions": [
            {
                "id": "region:exterior",
                "name": "Exterior",
                "kind": "unbounded_air",
                "mesh_ids": ["mesh:waveguide"],
                "volume_groups": [],
                "sound_speed_m_per_s": 343.0,
                "density_kg_per_m3": 1.21,
                "loss_model": {},
            }
        ],
        "boundaries": [boundary("enclosure", "rigid", 1), boundary("source", "moving", 2)],
        "interfaces": [],
        "components": [
            {
                "id": "component:source",
                "name": "Flat piston",
                "kind": "ideal_velocity_source",
                "boundary_ids": ["boundary:source"],
                "parameters": {},
            }
        ],
        "excitation_ports": [
            {
                "id": "excitation:source",
                "name": "Source",
                "component_id": "component:source",
                "kind": "normal_velocity",
            }
        ],
    }
    return {
        "schema_version": 1,
        "compiled_system": system,
        "frequencies_hz": [float(f) for f in frequencies_hz],
        "excitation_port_ids": ["excitation:source"],
        "outputs": [
            {
                "id": "pressure",
                "quantity": "exterior_pressure",
                "target_ids": [],
                "options": {"points_m": observation_points().tolist()},
            },
            # Not scored yet: gives the radiated power, so level and directivity can be judged later.
            {"id": "impedance", "quantity": "radiation_impedance", "target_ids": [], "options": {}},
        ],
        "solver_options": {
            "bem_backend": backend,
            "precision": "float32",
            "symmetry": "xy",
            "quadrature_order": 4,
            "singular_order": 4,
            "static_condensation": False,
            "validation_diagnostics": False,
            "cache_frequency_invariant": True,
            "burton_miller_assembly": "direct_system" if backend == "metal" else "operator_matrices",
            "phasor_convention": "exp(+i omega t)",
        },
    }


def _values(result: dict, quantity: str) -> np.ndarray:
    values = next(q["values"] for q in result["quantities"] if q["quantity"] == quantity)
    raw = np.frombuffer(base64.b64decode(values["content_base64"]), dtype=np.dtype(values["dtype"]))
    return raw.astype(np.complex128)


def solver_summary(diagnostics: list[dict]) -> dict:
    """What tells whether the solves can be trusted: one list entry per frequency."""

    def column(name):
        return [d.get(name) for d in diagnostics]

    return {
        "solver": sorted({str(d.get("linear_solver")) for d in diagnostics}),
        "iterations": column("dense_solve_iterations"),
        "residuals": column("dense_solve_relative_residuals"),
        "ended": sorted(
            {str(reason) for d in diagnostics for reason in d.get("dense_solve_termination_reasons") or []}
        ),
        "fell_back_to_lu": sum(bool(value) for value in column("dense_solve_fell_back")),
        "fallback_reasons": sorted({str(v) for v in column("dense_solve_fallback_reason") if v}),
        "kernel": sorted({str(d.get("metal_regular_kernel") or d.get("cpu_regular_kernel")) for d in diagnostics}),
    }


class Engine:
    """Keeps one Julia process alive for the whole search.

    Two at a time on Metal need `blas_threads`: `threads` does not bound the CPU solve, and two unbounded ones
    fight for the cores until the whole machine does a third of the work.
    """

    def __init__(
        self,
        backend: str = "cpu",
        julia: str = "julia",
        threads: str | int = "auto",
        blas_threads: int | None = None,
    ):
        self.backend = backend
        self.time_limit_s = 900.0 if backend == "metal" else None  # a hung GPU must not block a night
        paths = engine_paths(backend)
        self._worker = EngineWorker(
            julia_executable=julia,
            solver_script=paths.system_solver,
            julia_threads=threads,
            julia_project=paths.project,
            environment=None if blas_threads is None else {**os.environ, "OPENBLAS_NUM_THREADS": str(blas_threads)},
        )

    def solve(self, mesh, frequencies_hz) -> tuple[np.ndarray, dict]:
        """Complex pressure (frequency, plane, angle), and timings in seconds, impedance and solver record."""
        if self.time_limit_s is None:
            return self._solve(mesh, frequencies_hz)
        watchdog = threading.Timer(self.time_limit_s, self._stop_hung_worker)
        watchdog.daemon = True
        watchdog.start()
        try:
            return self._solve(mesh, frequencies_hz)
        finally:
            watchdog.cancel()

    def _stop_hung_worker(self) -> None:
        """Kill first: a submit stuck writing to a frozen process holds the lock `terminate` waits for."""
        process = self._worker._process
        if process is not None:
            process.kill()
        self._worker.terminate()

    def _solve(self, mesh, frequencies_hz) -> tuple[np.ndarray, dict]:
        started = time.perf_counter()
        rows, impedance, diagnostics, first, sections = [], [], [], None, {}
        for event in self._worker.submit(build_request(mesh, frequencies_hz, self.backend)):
            if event["type"] == "failed":
                raise RuntimeError(f"BEAT solve failed: {event.get('error')}")
            if event["type"] == "result":
                first = first if first is not None else time.perf_counter() - started
                result = event["result"]
                rows.append(_values(result, "exterior_pressure").reshape(len(PLANES), len(ANGLES_DEG)))
                impedance.append(_values(result, "radiation_impedance").ravel()[0])
                diagnostics.append(result.get("diagnostics") or {})
                timings = result.get("timings") or (result.get("diagnostics") or {}).get("timings") or {}
                for key, value in timings.items():
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        sections[key] = sections.get(key, 0.0) + value
        if len(rows) != len(frequencies_hz):
            raise RuntimeError(f"BEAT returned {len(rows)} of {len(frequencies_hz)} frequencies")
        pressure = np.array(rows)
        if not (np.all(np.isfinite(pressure)) and np.all(np.isfinite(impedance))):
            raise RuntimeError("BEAT returned non-finite pressure or impedance")
        info = {"solve_s": time.perf_counter() - started, "first_frequency_s": first, "engine": sections}
        return pressure, info | {"impedance": np.array(impedance), "solver": solver_summary(diagnostics)}

    def close(self) -> None:
        self._worker.terminate()

    def __enter__(self) -> Engine:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()
