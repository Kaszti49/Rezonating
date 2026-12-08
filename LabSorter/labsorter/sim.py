"""MuJoCo implementation of the Machine interface, with simulated safety sensors."""
from __future__ import annotations

import time as _time
from dataclasses import dataclass

import mujoco
import numpy as np

from .layout import Layout, Slot
from .machine import AXES, Machine, MotionError
from .mjcf import (FRAME, PERSON, PERSON_PARK, ROBOT, STATIC, build_mjcf, proxy_name,
                   proxy_pool_size, static_body_name, tof_sites)
from .motion import plan


class SimulationClosed(RuntimeError):
    pass


class SafetyStop(MotionError):
    """The path stayed blocked for longer than the safety timeout."""


@dataclass
class Collision:
    time: float
    robot_geom: str
    other_geom: str
    depth: float


@dataclass
class SafetyEvent:
    time: float
    sensor: str
    distance: float
    x: float
    z: float
    resumed: float | None = None     # time the robot moved again


class SimMachine(Machine):
    SENSE_EVERY = 5          # steps between sensor reads (5 ms)

    def __init__(self, layout: Layout, viewer: bool = False, speed: float = 1.0,
                 calibration_error: dict | None = None):
        """calibration_error: axis -> metres. The robot really goes this much off from
        where it believes it is (models a badly calibrated / crooked real installation)."""
        super().__init__(layout)
        self.calib = {a: 0.0 for a in AXES}
        self.calib.update(calibration_error or {})
        self.model = mujoco.MjModel.from_xml_string(build_mjcf(layout))
        self.data = mujoco.MjData(self.model)
        m = self.model
        self._qadr = {a: m.jnt_qposadr[m.joint(a).id] for a in AXES}
        self._act = {a: m.actuator(a).id for a in AXES}
        self.track_tol = layout.cfg["sim"]["track_tolerance"] / 1000.0

        # geom classes for collision monitoring
        self._is_robot = np.zeros(m.ngeom, bool)
        self._is_obstacle = np.zeros(m.ngeom, bool)
        for g in range(m.ngeom):
            ct, ca = int(m.geom_contype[g]), int(m.geom_conaffinity[g])
            if (ct, ca) == ROBOT:
                self._is_robot[g] = True
            elif (ct, ca) in (FRAME, STATIC, PERSON):
                self._is_obstacle[g] = True
        self._is_obstacle[m.geom("floor").id] = False
        self.collisions: list[Collision] = []
        self._seen_pairs = set()
        self._rgba = m.geom_rgba.copy()

        # static drawer geoms per slot; proxy pools per shape
        self._static_geoms = {}
        for sid in layout.slots:
            bid = m.body(static_body_name(sid)).id
            self._static_geoms[sid] = [g for g in range(m.ngeom) if m.geom_bodyid[g] == bid]
        self._pools: dict[str, list] = {}
        for s in layout.slots.values():
            if s.shape_key in self._pools:
                continue
            pool = []
            for i in range(proxy_pool_size(layout)):
                body = m.body(proxy_name(s.shape_key, i))
                jnt = m.body_jntadr[body.id]
                pool.append({"body": body.id, "qadr": m.jnt_qposadr[jnt], "dadr": m.jnt_dofadr[jnt],
                             "park": np.concatenate([m.body_pos[body.id], [1, 0, 0, 0]]), "slot": None})
            self._pools[s.shape_key] = pool
        self._held: dict[str, dict] = {}       # slot id -> proxy

        # safety
        self.safety_enabled = True
        self.safety_events: list[SafetyEvent] = []
        self._sensors = [(name, m.site(name).id, np.array(d, float)) for name, _, _, d in tof_sites(layout)]
        self.sensor_readings: dict[str, float] = {n: -1.0 for n, _, _ in self._sensors}
        self._rate = 1.0
        self._clear_for = 0.0
        self._blocked_for = 0.0
        self._ray_groups = np.array([1, 0, 0, 0, 0, 0], np.uint8)
        self._ray_geom = np.zeros(1, np.int32)
        self.safety_state = "clear"

        # scripted person: callable(t) -> (x, y) or None (= out of the room)
        self.person_path = None
        self._person = m.body("person").mocapid[0]
        self.on_step = []          # callables(sim) run every step (video recording)
        self.status = ""           # text shown by the video recorder

        self.viewer = None
        home = self.home_position()
        for a in AXES:
            self.data.qpos[self._qadr[a]] = home[a] + self.calib[a]
            self.data.ctrl[self._act[a]] = home[a] + self.calib[a]
        self._cmd = dict(home)
        mujoco.mj_forward(m, self.data)
        self._settle(0.3)

        self.speed = speed
        self._wall_start = None
        if viewer:
            from mujoco import viewer as mj_viewer
            self.viewer = mj_viewer.launch_passive(m, self.data)
            self.viewer.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            self.viewer.cam.lookat[:] = [(self.robot.x_min + self.robot.x_max) / 2, 0,
                                         layout.mount_z + layout.height / 2]
            self.viewer.cam.distance = max(layout.width, layout.height) * 1.1
            self.viewer.cam.azimuth = 90
            self.viewer.cam.elevation = -12
            self._wall_start = (_time.perf_counter(), self.data.time)

    # ---- Machine interface ----------------------------------------------------------
    def time(self) -> float:
        return float(self.data.time)

    def position(self) -> dict:
        """Where the robot believes it is (the real joint position minus calibration error)."""
        return {a: float(self.data.qpos[self._qadr[a]]) - self.calib[a] for a in AXES}

    def move(self, target: dict, profile: str = "travel") -> None:
        unknown = set(target) - set(AXES)
        if unknown:
            raise ValueError(f"unknown axes {unknown}")
        scale = self.robot.profiles[profile]
        mv = plan(self._cmd, target, self.robot.axes, scale)
        tau = 0.0
        dt = self.model.opt.timestep
        moves_xz = any(abs(mv.end[a] - mv.start[a]) > 1e-9 for a in ("x", "z"))
        self._tick = -1
        self._hit = None
        while tau < mv.duration:
            self._set_ctrl(mv.sample(tau))
            self._step()
            tau += dt * (self._safety_rate(mv, tau) if moves_xz else 1.0)
        self._set_ctrl(mv.end)
        self._cmd = dict(mv.end)
        self._settle(0.12)
        pos = self.position()
        bad = {a: pos[a] - mv.end[a] for a in target if abs(pos[a] - mv.end[a]) > self.track_tol}
        if bad:
            detail = ", ".join(f"{a}: {err * 1000:+.1f} mm" for a, err in bad.items())
            raise MotionError(f"axis did not reach target ({detail})")

    def dwell(self, seconds: float) -> None:
        self._settle(seconds)

    def prepare_slot(self, slot: Slot) -> None:
        if slot.id in self._held:          # already out of the shelf (e.g. in the port)
            return
        prox = next((p for p in self._pools[slot.shape_key] if p["slot"] is None), None)
        if prox is None:
            raise RuntimeError(f"no free simulated drawer of shape {slot.shape_key}")
        m, d = self.model, self.data
        for g in self._static_geoms[slot.id]:
            m.geom_contype[g] = 0
            m.geom_conaffinity[g] = 0
            m.geom_rgba[g, 3] = 0.0
        q = prox["qadr"]
        d.qpos[q:q + 3] = [slot.x, slot.front_y, slot.rest_z + 0.0002]
        d.qpos[q + 3:q + 7] = [1, 0, 0, 0]
        d.qvel[prox["dadr"]:prox["dadr"] + 6] = 0
        prox["slot"] = slot.id
        self._held[slot.id] = prox
        mujoco.mj_forward(m, d)

    def release_slot(self, slot: Slot):
        """Measure how far the drawer is from home, then swap the static copy back in."""
        err = self.drawer_offset(slot)
        prox = self._held.pop(slot.id)
        m, d = self.model, self.data
        q = prox["qadr"]
        d.qpos[q:q + 7] = prox["park"]
        d.qvel[prox["dadr"]:prox["dadr"] + 6] = 0
        for g in self._static_geoms[slot.id]:
            m.geom_contype[g] = STATIC[0]
            m.geom_conaffinity[g] = STATIC[1]
            m.geom_rgba[g] = self._rgba[g]
        prox["slot"] = None
        mujoco.mj_forward(m, d)
        return float(np.linalg.norm(err))

    # ---- sim-only helpers -----------------------------------------------------------
    def drawer_body(self, slot: Slot) -> int:
        if slot.id not in self._held:
            raise RuntimeError(f"{slot.id} is not out of the shelf")
        return self._held[slot.id]["body"]

    def drawer_offset(self, slot: Slot) -> np.ndarray:
        """Current position of a handled drawer minus its home position (m)."""
        return self.data.xpos[self.drawer_body(slot)] - np.array(slot.origin)

    def drawer_tilt_deg(self, slot: Slot) -> float:
        zaxis = self.data.xmat[self.drawer_body(slot)].reshape(3, 3)[:, 2]
        return float(np.degrees(np.arccos(np.clip(zaxis[2], -1, 1))))

    def pull_drawer_by_hand(self, slot: Slot, distance: float) -> None:
        """Someone left a drawer sticking out (for safety tests)."""
        self.prepare_slot(slot)
        q = self._held[slot.id]["qadr"]
        self.data.qpos[q + 1] -= distance
        mujoco.mj_forward(self.model, self.data)

    def close(self):
        if self.viewer is not None:
            self.viewer.close()
            self.viewer = None

    # ---- safety ---------------------------------------------------------------------
    def _read_sensors(self):
        m, d = self.model, self.data
        for name, sid, direction in self._sensors:
            dist = mujoco.mj_ray(m, d, d.site_xpos[sid], direction, self._ray_groups, 1, -1, self._ray_geom)
            self.sensor_readings[name] = float(dist)

    def _sense(self, mv, tau):
        """Read the sensors facing the direction of travel. Returns [(sensor, distance)] too close."""
        self._read_sensors()
        a, b = mv.sample(tau), mv.sample(min(tau + 0.02, mv.duration))
        vx, vz = (b["x"] - a["x"]) / 0.02, (b["z"] - a["z"]) / 0.02
        at_travel = abs(self.position()["y"] - self.robot.travel_y) < 0.01
        # planned (not current) speed, plus hysteresis once stopped: otherwise the robot
        # creeps forward millimetre by millimetre towards the obstacle (found in sim)
        speed = max(abs(vx), abs(vz))
        limit = self.layout.safety.stop_distance + speed * 0.3
        if self.safety_state == "blocked":
            limit += 0.08
        hit = []
        for name, _, direction in self._sensors:
            if name.startswith("tof_tray") and not at_travel:
                continue
            if (direction[0] > 0 and vx > 1e-4) or (direction[0] < 0 and vx < -1e-4) \
                    or (direction[2] > 0 and vz > 1e-4) or (direction[2] < 0 and vz < -1e-4):
                dist = self.sensor_readings[name]
                if 0 <= dist < limit:
                    hit.append((name, dist))
        return hit

    def _safety_rate(self, mv, tau) -> float:
        """Time-scaling factor for the running move: 1 = full speed, 0 = holding."""
        dt = self.model.opt.timestep
        if not self.safety_enabled:
            return 1.0
        self._tick += 1
        if self._tick % self.SENSE_EVERY == 0:
            self._hit = self._sense(mv, tau)
        hit = self._hit
        sd = self.layout.safety
        if hit:
            if self.safety_state == "clear":
                n, dist = min(hit, key=lambda h: h[1])
                pos = self.position()
                self.safety_events.append(SafetyEvent(self.time(), n, dist, pos["x"], pos["z"]))
            self.safety_state = "blocked"
            self._clear_for = 0.0
            self._rate = max(0.0, self._rate - dt / 0.25)
            if self._rate == 0.0:
                self._blocked_for += dt
                if self._blocked_for > sd.timeout:
                    raise SafetyStop(f"path blocked for {sd.timeout:.0f} s "
                                     f"({self.safety_events[-1].sensor}, {self.safety_events[-1].distance:.2f} m)")
        else:
            self._clear_for += dt
            if self.safety_state == "blocked" and self._clear_for >= sd.resume_delay:
                self.safety_state = "clear"
                self._blocked_for = 0.0
                if self.safety_events:
                    self.safety_events[-1].resumed = self.time()
            if self.safety_state == "clear":
                self._rate = min(1.0, self._rate + dt / 0.5)
        return self._rate

    # ---- internals ------------------------------------------------------------------
    def _set_ctrl(self, q: dict):
        for a, v in q.items():
            self.data.ctrl[self._act[a]] = v + self.calib[a]

    def _settle(self, seconds: float):
        t0 = self.data.time
        while self.data.time - t0 < seconds:
            self._step()

    def _step(self):
        if self.person_path is not None:
            p = self.person_path(self.data.time)
            self.data.mocap_pos[self._person] = (p[0], p[1], 0) if p is not None else (*PERSON_PARK, 0)
        mujoco.mj_step(self.model, self.data)
        self._check_contacts()
        for cb in self.on_step:
            cb(self)
        if self.viewer is not None and int(self.data.time * 1000) % 16 == 0:
            if not self.viewer.is_running():
                raise SimulationClosed("viewer closed")
            self.viewer.sync()
            w0, s0 = self._wall_start
            ahead = (self.data.time - s0) / self.speed - (_time.perf_counter() - w0)
            if ahead > 0:
                _time.sleep(ahead)
            elif ahead < -0.5:      # can't keep up: don't try to catch up later
                self._wall_start = (_time.perf_counter(), self.data.time)

    def _check_contacts(self):
        n = self.data.ncon
        if n == 0:
            return
        g1 = self.data.contact.geom1[:n]
        g2 = self.data.contact.geom2[:n]
        hit = (self._is_robot[g1] & self._is_obstacle[g2]) | (self._is_robot[g2] & self._is_obstacle[g1])
        if not hit.any():
            return
        for i in np.nonzero(hit)[0]:
            a, b = int(g1[i]), int(g2[i])
            if not self._is_robot[a]:
                a, b = b, a
            pair = (a, b)
            if pair in self._seen_pairs:
                continue
            self._seen_pairs.add(pair)
            self.collisions.append(Collision(float(self.data.time), self.model.geom(a).name,
                                             self.model.geom(b).name, float(-self.data.contact.dist[i])))
