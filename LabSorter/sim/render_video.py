"""Render a demo video of the robot: two requests from PCs, a person in the way, put-backs.

    .venv\\Scripts\\python sim\\render_video.py [--speed 2] [--out results/labsorter_demo.mp4]

Main view follows the robot; the inset is a close-up of the tray. Green lines are the
distance-sensor beams in the direction of travel (red = something too close).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from labsorter.fetch import Fetcher                 # noqa: E402
from labsorter.layout import build_layout           # noqa: E402
from labsorter.scenarios import walking_person      # noqa: E402
from labsorter.sim import SimMachine                # noqa: E402

W, H = 1280, 720
IW, IH = 416, 260


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
    except OSError:
        return ImageFont.load_default()


class Recorder:
    def __init__(self, sim: SimMachine, fetcher: Fetcher, out: Path, fps=30, speed=2.0):
        self.sim, self.f = sim, fetcher
        self.fps, self.speed = fps, speed
        self.frame_dt = speed / fps
        self.next_t = 0.0
        self.main = mujoco.Renderer(sim.model, H, W, max_geom=20000)
        self.inset = mujoco.Renderer(sim.model, IH, IW, max_geom=20000)
        self.writer = imageio.get_writer(str(out), fps=fps, codec="libx264", quality=8,
                                         macro_block_size=1, ffmpeg_log_level="error")
        self.caption = ""
        self.cam = mujoco.MjvCamera()
        lay = sim.layout
        self.cam.lookat[:] = [(sim.robot.x_min + sim.robot.x_max) / 2, 0, lay.mount_z + lay.height / 2]
        self.cam.distance, self.cam.azimuth, self.cam.elevation = 4.6, 100, -10
        self.zoom = None             # (target distance, seconds) or None = overview
        self.icam = mujoco.MjvCamera()
        self.icam.distance, self.icam.azimuth, self.icam.elevation = 0.55, 140, -28
        self.frames = 0
        self.f_big, self.f_mid, self.f_small = font(30, True), font(21), font(17)
        self.snapshots = {}
        sim.on_step.append(self)

    def __call__(self, sim):
        if sim.data.time + 1e-9 < self.next_t:
            return
        self.next_t += self.frame_dt
        self.frame()

    # ---- drawing ------------------------------------------------------------------------
    def _beams(self, scn):
        sim = self.sim
        sim._read_sensors()
        pos = sim.position()
        at_travel = abs(pos["y"] - sim.robot.travel_y) < 0.01
        lim = sim.layout.safety.stop_distance
        for name, sid, d in sim._sensors:
            if name.startswith("tof_tray") and not at_travel:
                continue
            if d[2] != 0:
                continue
            dist = sim.sensor_readings[name]
            length = dist if 0 <= dist < 1.2 else 1.2
            near = 0 <= dist < lim + 0.15
            if scn.ngeom >= scn.maxgeom:
                return
            g = scn.geoms[scn.ngeom]
            p0 = sim.data.site_xpos[sid]
            p1 = p0 + d * length
            rgba = np.array([0.95, 0.15, 0.1, 0.9] if near else [0.1, 0.85, 0.3, 0.45], np.float32)
            mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.eye(3).ravel(), rgba)
            mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, 0.004, p0, p1)
            scn.ngeom += 1

    def _update_camera(self):
        sim, c = self.sim, self.cam
        pos = sim.position()
        dt = self.frame_dt
        if self.zoom is not None:
            target = np.array([pos["x"], -0.12, pos["z"] + 0.05])
            k = 1 - np.exp(-dt / 0.6)
            c.lookat[:] += (target - c.lookat) * k
            c.distance += (self.zoom - c.distance) * (1 - np.exp(-dt / 1.2))
            c.azimuth += (112 - c.azimuth) * (1 - np.exp(-dt / 1.5))
            c.elevation += (-14 - c.elevation) * (1 - np.exp(-dt / 1.5))
        self.icam.lookat[:] = [pos["x"], pos["y"] - 0.06, pos["z"] + 0.01]

    def frame(self):
        sim = self.sim
        self._update_camera()
        self.main.update_scene(sim.data, self.cam)
        self._beams(self.main.scene)
        img = Image.fromarray(self.main.render())
        self.inset.update_scene(sim.data, self.icam)
        ins = Image.fromarray(self.inset.render())
        d = ImageDraw.Draw(img, "RGBA")
        # inset
        x0, y0 = W - IW - 18, H - IH - 18
        d.rectangle([x0 - 3, y0 - 3, x0 + IW + 2, y0 + IH + 2], fill=(20, 20, 24, 255))
        img.paste(ins, (x0, y0))
        d.text((x0 + 8, y0 + 6), "tray close-up", font=self.f_small, fill=(255, 255, 255, 230))
        # top bar
        d.rectangle([0, 0, W, 58], fill=(18, 22, 28, 215))
        d.text((20, 10), "LabSorter", font=self.f_big, fill=(255, 140, 40, 255))
        d.text((175, 17), sim.status or "", font=self.f_mid, fill=(240, 240, 240, 255))
        d.text((W - 230, 17), f"t = {sim.time():5.1f} s   ({self.speed:g}x)", font=self.f_mid,
               fill=(200, 200, 200, 255))
        # safety + port panel
        blocked = sim.safety_state == "blocked"
        txt = "SAFETY STOP - something in the path" if blocked else "Path clear"
        col = (220, 40, 30, 235) if blocked else (30, 140, 70, 215)
        d.rectangle([18, 72, 18 + 380, 106], fill=col)
        d.text((30, 77), txt, font=self.f_mid, fill=(255, 255, 255, 255))
        d.rectangle([18, 114, 18 + 380, 118 + 28 * (len(self.f.port_contents) + 1)], fill=(18, 22, 28, 190))
        d.text((30, 118), "Port at the workbench", font=self.f_small, fill=(255, 200, 120, 255))
        for i, (pid, sid) in enumerate(sorted(self.f.port_contents.items(), reverse=True)):
            d.text((30, 146 + 26 * i), f"{pid}:  {sid or '-'}", font=self.f_small, fill=(235, 235, 235, 255))
        # caption
        if self.caption:
            tw = d.textlength(self.caption, font=self.f_mid)
            d.rectangle([20, H - 70, 40 + tw, H - 30], fill=(18, 22, 28, 215))
            d.text((30, H - 66), self.caption, font=self.f_mid, fill=(255, 255, 255, 255))
        arr = np.asarray(img.convert("RGB"))
        self.writer.append_data(arr)
        self.frames += 1
        if self.frames in self.snapshots:
            Image.fromarray(arr).save(self.snapshots[self.frames])

    def close(self):
        self.writer.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=2.0)
    ap.add_argument("--out", default=str(ROOT / "results" / "labsorter_demo.mp4"))
    ap.add_argument("--snapshots", default=None, help="folder for a few PNG frames")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    lay = build_layout()
    sim = SimMachine(lay)
    f = Fetcher(sim)
    rec = Recorder(sim, f, out, speed=args.speed)
    if args.snapshots:
        Path(args.snapshots).mkdir(parents=True, exist_ok=True)
        rec.snapshots = {n: str(Path(args.snapshots) / f"frame_{n:04d}.png") for n in range(60, 3000, 60)}

    def say(text, seconds=0.0):
        rec.caption = text
        if seconds:
            sim.dwell(seconds)

    say("766 storage locations, 3 m x 1.24 m - robot hangs on wall-mounted rails", 3.0)
    rec.zoom = 2.1
    say("Request from PC 1: 'BC547 transistors'  ->  drawer C04R2-C3")
    f.deliver("C04R2-C3")
    say("Drawer is waiting at the workbench port - robot parks out of the way", 1.5)

    say("Someone walks up to refill a drawer ...")
    sim.person_path = walking_person(x=2.05, t_start=sim.time() + 0.2, stay=6.5)
    sim.dwell(2.0)
    say("Request from PC 2: 'M3 screws'  ->  blue bin C06R1-A2  (robot waits for the person)")
    f.deliver("C06R1-A2")
    sim.person_path = None
    say("Both drawers at the workbench", 1.5)
    say("PC 1 clicks 'Done': C04R2-C3 goes home (lifted over its stop)")
    f.give_back("C04R2-C3")
    say("PC 2 clicks 'Done': C06R1-A2 goes home")
    f.give_back("C06R1-A2")
    rec.zoom = None
    rec.cam.lookat[:] = [(sim.robot.x_min + sim.robot.x_max) / 2, 0, lay.mount_z + lay.height / 2]
    rec.cam.distance, rec.cam.azimuth, rec.cam.elevation = 4.6, 100, -10
    say("Done - all drawers home, no collisions" if not sim.collisions else
        f"{len(sim.collisions)} collision(s)!", 2.5)
    rec.close()
    print(f"wrote {out}: {rec.frames} frames, {sim.time():.1f} s simulated, "
          f"{len(sim.safety_events)} safety stop(s), {len(sim.collisions)} collision(s)")
    for e in sim.safety_events:
        print(f"  safety: {e.sensor} saw something at {e.distance:.2f} m (t={e.time:.1f}s), "
              f"resumed after {(e.resumed or sim.time()) - e.time:.1f} s")


if __name__ == "__main__":
    main()
