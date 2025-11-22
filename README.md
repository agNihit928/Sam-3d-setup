# SAM-3D Body Playbook

This repo captures a reproducible workflow for running the [facebookresearch/sam-3d-body](https://github.com/facebookresearch/sam-3d-body) demo end-to-end and turning its reconstructed mesh into a rotating GIF. Follow the steps below on a Linux workstation with an NVIDIA GPU.

---

## 1. Prerequisites

- **GPU / Drivers**: NVIDIA GPU with matching CUDA + driver stack (CUDA 11.x or 12.x depending on the PyTorch wheel you install).
- **OS**: Ubuntu 20.04/22.04 recommended. macOS works for CPU-only experimentation but lacks official GPU acceleration.
- **System packages**:
  ```bash
  sudo apt update
  sudo apt install -y git git-lfs build-essential python3-venv python3-dev \
      libosmesa6-dev libgl1-mesa-glx libglfw3
  ```
  `libosmesa6-dev` enables headless OpenGL rendering for the GIF step. Skip if you have a display server.
- **Python**: 3.9–3.11.
- **Hugging Face account**: Required to download checkpoints (may need `huggingface-cli login`).

---

## 2. Repository Setup

```bash
git clone https://github.com/facebookresearch/sam-3d-body.git
cd sam-3d-body
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel

# Install repo requirements (ignore failure if file absent)
pip install -r requirements.txt || true

# Core runtime + rendering deps (adjust torch wheel for your CUDA)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
pip install huggingface-hub transformers \
            trimesh pyrender imageio imageio-ffmpeg opencv-python
```

> **Torch wheel**: Replace the `--index-url` with the correct CUDA build (see [pytorch.org/get-started](https://pytorch.org/get-started/locally/)).

---

## 3. Download Checkpoints

```bash
pip install huggingface-hub
huggingface-cli login     # if the repo is gated

mkdir -p checkpoints
hf download facebook/sam-3d-body-dinov3 \
   --local-dir checkpoints/sam-3d-body-dinov3
```

Expect at least `model.ckpt`, `assets/mhr_model.pt`, and supporting config files inside the local directory.

---

## 4. Run Inference

Prepare an `images/` folder containing RGB portraits. Then run the demo:

```bash
mkdir -p output
python demo.py \
  --image_folder ./images \
  --output_folder ./output \
  --checkpoint_path ./checkpoints/sam-3d-body-dinov3/model.ckpt \
  --mhr_path ./checkpoints/sam-3d-body-dinov3/assets/mhr_model.pt
```

The script produces rendered overlays plus mesh artifacts (OBJ/PLY). Inspect `output/` for files such as `mesh_*.obj`. If the CLI you use does not export meshes automatically, use the Python helper `setup_sam_3d_body` from the repo and call `trimesh.Trimesh(vertices, faces).export("output/custom.obj")`.

---

## 5. Mesh → Rotating GIF

This repo includes `mesh_to_gif.py`, a headless renderer using `trimesh`, `pyrender`, and `imageio`. Usage:

```bash
source .venv/bin/activate
python mesh_to_gif.py \
  --mesh output/sample_mesh.obj \
  --out rotating_person.gif \
  --size 512 \
  --frames 36
```

The script:

- Loads the mesh (OBJ/PLY) from SAM-3D Body output.
- Builds an offscreen `pyrender.Scene` with directional lighting.
- Spins a virtual camera 360° around the mesh center.
- Saves the rendered frames to a GIF (optionally MP4).

See inline `--help` for additional knobs (camera radius, background color, MP4 export).

---

## 6. Troubleshooting Checklist

- **CUDA mismatch**: reinstall PyTorch with the proper CUDA wheel.
- **Checkpoint access denied**: ensure your Hugging Face account has accepted the model license.
- **Headless rendering failure**: install `libosmesa6-dev` and set `PYOPENGL_PLATFORM=osmesa`.
- **Missing mesh files**: verify the demo flag `--output_folder` and inspect the script to ensure mesh export is enabled.

---

## Next Steps

Need help tailoring Torch installers, enhancing the GIF quality (multi-light, HDRI, MP4), or writing a mesh exporter? Open an issue describing your GPU / CUDA version or sample asset requirements.