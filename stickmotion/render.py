"""Frame sequence and interactive browser preview export."""

from __future__ import annotations

import html
from pathlib import Path
import shutil
import subprocess
import tempfile

from .model import Scene
from .svg import render_frame


def render_sequence(scene: Scene, output_dir: str | Path) -> Path:
    """Render SVG frames one at a time, keeping memory usage predictable."""
    output = Path(output_dir)
    frames_dir = output / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    frame_count = max(1, int(round(scene.duration * scene.fps)))

    # Remove stale frames from a previous, longer render.
    for stale in frames_dir.glob('frame_*.svg'):
        try:
            if int(stale.stem.split('_')[-1]) >= frame_count:
                stale.unlink()
        except (ValueError, OSError):
            continue

    for index in range(frame_count):
        timestamp = index / scene.fps
        svg = render_frame(scene, timestamp)
        (frames_dir / f"frame_{index:05d}.svg").write_text(svg, encoding="utf-8")
    _write_preview(scene, output, frame_count)
    return output / "preview.html"


def _write_preview(scene: Scene, output: Path, frame_count: int) -> None:
    title = html.escape(scene.title)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — AnimeForge Preview</title>
<style>
:root{{color-scheme:dark;--bg:#0b0f15;--panel:#121821;--panel2:#18202c;--line:#263244;--accent:#52e2be;--text:#eef3fa;--muted:#8b99ad}}
*{{box-sizing:border-box}}body{{margin:0;padding:24px;background:radial-gradient(circle at 50% 25%,#1b2432 0,var(--bg) 65%);color:var(--text);font:14px Inter,system-ui,sans-serif}}
main{{max-width:1060px;margin:auto;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px;box-shadow:0 22px 54px rgba(0,0,0,.55)}}
.head{{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:14px}}h1{{font-size:16px;margin:0;letter-spacing:-.2px}}.badge{{font-size:11px;color:var(--accent);background:rgba(82,226,190,.12);border:1px solid rgba(82,226,190,.35);padding:4px 10px;border-radius:99px;font-weight:600}}
.stage{{background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 12px 32px rgba(0,0,0,.45),0 0 0 1px rgba(255,255,255,.08)}}
img{{display:block;width:100%;height:auto}}.controls{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:14px}}
button{{border:1px solid var(--line);background:var(--panel2);color:var(--text);border-radius:8px;padding:7px 12px;font-weight:600;font-size:12px;cursor:pointer;transition:background .14s,border-color .14s}}
button:hover{{background:#212c3c;border-color:#3d4f68}}.primary{{background:linear-gradient(135deg,#5fe6c4,#38c4a2);border-color:transparent;color:#06211b;font-weight:700}}
.primary:hover{{background:linear-gradient(135deg,#7ef0d3,#4fd4b3)}}label{{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:var(--muted);margin-left:auto}}input[type=range]{{accent-color:var(--accent)}}
.scrub{{width:100%;margin-top:10px}}.scrub input{{width:100%}}.meta{{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:var(--muted);font-size:12px;margin-top:8px;font-variant-numeric:tabular-nums}}
</style></head><body><main><div class="head"><h1>{title}</h1><span class="badge">{scene.fps} FPS · {scene.duration:.2f}s</span></div><div class="stage"><img id="frame" src="frames/frame_00000.svg" alt="AnimeForge animation frame"></div>
<div class="controls"><button id="toggle" class="primary">Pause</button><button id="restart">Restart</button><button id="back">◀ Prev</button><button id="forward">Next ▶</button>
<label>Speed <input id="speed" type="range" min="0.25" max="2" step="0.25" value="1"></label></div>
<div class="scrub"><input id="scrubber" type="range" min="0" max="{frame_count-1}" step="1" value="0" aria-label="Animation timeline"></div>
<div class="meta"><span id="counter">Frame 1 / {frame_count}</span><span>Space: Play/Pause · ←/→: Step frames</span></div>
</main><script>
const total={frame_count}, fps={scene.fps};let index=0,playing=true,timer=null,speed=1;
const img=document.getElementById('frame'),counter=document.getElementById('counter'),toggle=document.getElementById('toggle'),scrubber=document.getElementById('scrubber');
function show(){{img.src='frames/frame_'+String(index).padStart(5,'0')+'.svg';counter.textContent='Frame '+(index+1)+' / '+total+' · '+(index/fps).toFixed(2)+'s';scrubber.value=String(index);}}
function stop(){{if(timer)clearInterval(timer);timer=null;}}
function start(){{stop();timer=setInterval(()=>{{index=(index+1)%total;show();}},1000/(fps*speed));playing=true;toggle.textContent='Pause';}}
function pause(){{stop();playing=false;toggle.textContent='Play';}}
toggle.addEventListener('click',()=>playing?pause():start());
document.getElementById('restart').addEventListener('click',()=>{{index=0;show();start();}});
document.getElementById('back').addEventListener('click',()=>{{pause();index=Math.max(0,index-1);show();}});
document.getElementById('forward').addEventListener('click',()=>{{pause();index=Math.min(total-1,index+1);show();}});
scrubber.addEventListener('input',e=>{{index=Number(e.target.value);show();}});
document.getElementById('speed').addEventListener('input',e=>{{speed=Number(e.target.value);if(playing)start();}});
document.addEventListener('keydown',e=>{{if(e.code==='Space'){{e.preventDefault();playing?pause():start();}}else if(e.code==='ArrowLeft'){{pause();index=Math.max(0,index-1);show();}}else if(e.code==='ArrowRight'){{pause();index=Math.min(total-1,index+1);show();}}}});
show();start();
</script></body></html>'''
    (output / "preview.html").write_text(page, encoding="utf-8")


def export_mp4(scene: Scene, output_dir: str | Path, destination: str | Path) -> Path:
    """Optional MP4 export; requires CairoSVG and an ffmpeg executable."""
    try:
        import cairosvg  # type: ignore
    except ImportError as exc:
        raise RuntimeError("MP4 export needs the optional video dependencies. Run: pip install -e .[video]") from exc
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found. Install ffmpeg and make sure it is on PATH.")

    output = Path(output_dir)
    frames_dir = output / "frames"
    frame_count = max(1, int(round(scene.duration * scene.fps)))

    destination_path = Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)

    # Use a fresh, private sequence directory for every export. Reusing
    # output/png lets frames from an earlier, longer export leak into FFmpeg's
    # numbered image sequence when the next export is shorter.
    with tempfile.TemporaryDirectory(prefix="animeforge-mp4-") as temporary_png_dir:
        png_dir = Path(temporary_png_dir)
        for index in range(frame_count):
            svg_path = frames_dir / f"frame_{index:05d}.svg"
            png_path = png_dir / f"frame_{index:05d}.png"
            cairosvg.svg2png(
                url=str(svg_path),
                write_to=str(png_path),
                output_width=scene.width,
                output_height=scene.height,
            )

        command = [
            ffmpeg, "-y", "-loglevel", "error", "-framerate", str(scene.fps),
            "-i", str(png_dir / "frame_%05d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(destination_path),
        ]
        subprocess.run(command, check=True)

    return destination_path
