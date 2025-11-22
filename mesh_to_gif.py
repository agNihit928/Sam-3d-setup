#!/usr/bin/env python3
"""
Render a rotating GIF (and optional MP4) from a SAM-3D Body mesh.

Requires trimesh, pyrender, numpy, imageio, imageio-ffmpeg.
For headless servers set PYOPENGL_PLATFORM=osmesa and install libosmesa6-dev.
"""

import argparse
import math
import os
from typing import Iterable, Tuple

import imageio
import numpy as np
import pyrender
import trimesh


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a SAM-3D mesh (.obj/.ply) into a rotating GIF."
    )
    parser.add_argument("--mesh", required=True, help="Path to mesh exported by SAM-3D Body.")
    parser.add_argument("--out", default="rotating_person.gif", help="GIF output path.")
    parser.add_argument("--mp4", default=None, help="Optional MP4 output path.")
    parser.add_argument("--size", type=int, default=512, help="Viewport width/height in pixels.")
    parser.add_argument("--frames", type=int, default=36, help="Number of frames over 360°.")
    parser.add_argument("--fps", type=int, default=12, help="Frames per second for GIF/MP4.")
    parser.add_argument("--radius", type=float, default=None, help="Camera orbit radius (auto if unset).")
    parser.add_argument("--elevation", type=float, default=0.1, help="Vertical offset factor relative to bbox size.")
    parser.add_argument("--bg", default="255,255,255,0", help="RGBA background, comma separated 0-255.")
    parser.add_argument("--light", type=float, default=3.0, help="Directional light intensity.")
    parser.add_argument("--smooth", action="store_true", help="Enable mesh smoothing in pyrender.")
    return parser.parse_args()


def parse_color(color_string: str) -> Tuple[int, int, int, int]:
    parts = [int(x) for x in color_string.split(",")]
    if len(parts) == 3:
        parts.append(255)
    if len(parts) != 4 or any(not (0 <= v <= 255) for v in parts):
        raise ValueError("Background color must be 3 or 4 integers in [0,255].")
    return tuple(parts)


def load_mesh(path: str) -> trimesh.Trimesh:
    mesh = trimesh.load(path, force="mesh")
    if isinstance(mesh, trimesh.Scene):
        mesh = mesh.dump(concatenate=True)
    if mesh.is_empty:
        raise RuntimeError(f"Loaded mesh is empty: {path}")
    return mesh


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray = np.array([0.0, 1.0, 0.0])) -> np.ndarray:
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    mat = np.eye(4)
    mat[:3, 0] = x
    mat[:3, 1] = y
    mat[:3, 2] = z
    mat[:3, 3] = eye
    return mat


def render_frames(
    mesh: trimesh.Trimesh,
    size: int,
    frames: int,
    radius: float,
    elevation_factor: float,
    bg_color: Iterable[int],
    light_intensity: float,
    smooth: bool,
) -> list:
    bg = np.array(bg_color) / 255.0
    scene = pyrender.Scene(bg_color=bg, ambient_light=[0.3, 0.3, 0.3])
    mesh_node = pyrender.Mesh.from_trimesh(mesh, smooth=smooth)
    scene.add(mesh_node)

    light = pyrender.DirectionalLight(color=np.ones(3), intensity=light_intensity)
    scene.add(light, pose=np.eye(4))

    renderer = pyrender.OffscreenRenderer(viewport_width=size, viewport_height=size)
    bounds = mesh.bounds
    center = mesh.centroid
    size_vec = bounds[1] - bounds[0]
    size_norm = np.linalg.norm(size_vec)
    if radius is None:
        radius = max(size_norm, 1e-3) * 2.0
    cam_height = center[1] + size_norm * elevation_factor

    images = []
    for i in range(frames):
        angle = (i / frames) * 2 * math.pi
        cam_x = center[0] + radius * math.cos(angle)
        cam_z = center[2] + radius * math.sin(angle)
        eye = np.array([cam_x, cam_height, cam_z])
        camera = pyrender.PerspectiveCamera(yfov=np.pi / 4.0)
        pose = look_at(eye, center)
        cam_node = scene.add(camera, pose=pose)
        color, _ = renderer.render(scene)
        images.append(color)
        scene.remove_node(cam_node)

    renderer.delete()
    return images


def main() -> None:
    args = parse_args()
    mesh = load_mesh(args.mesh)
    bg_color = parse_color(args.bg)

    frames = render_frames(
        mesh=mesh,
        size=args.size,
        frames=args.frames,
        radius=args.radius,
        elevation_factor=args.elevation,
        bg_color=bg_color,
        light_intensity=args.light,
        smooth=args.smooth,
    )

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    imageio.mimsave(args.out, frames, fps=args.fps)
    print(f"[+] Saved GIF -> {args.out}")

    if args.mp4:
        os.makedirs(os.path.dirname(args.mp4) or ".", exist_ok=True)
        imageio.mimsave(args.mp4, frames, fps=args.fps, codec="libx264")
        print(f"[+] Saved MP4 -> {args.mp4}")


if __name__ == "__main__":
    main()
