"""python3 render.py scene_columnar [--preview]"""
import sys, importlib, os
import mcna_chrome as C

name = sys.argv[1] if len(sys.argv) > 1 else "scene_columnar"
sc = importlib.import_module(name)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
slug = name.replace("scene_", "")

if "--preview" in sys.argv:
    C.preview(sc, [1.6, 5.0, 8.6, 11.4, 16.0, 19.0, 22.6], OUT)
    print("preview ->", OUT)
else:
    wav = f"{OUT}/{slug}.wav"
    try:
        C.build_sfx(sc, wav)
    except Exception as e:
        print("sfx skipped:", e); wav = None
    mp4 = f"{OUT}/MCNA_{slug.capitalize()}_1080x1920.mp4"
    C.render(sc, mp4, wav)
    print("done ->", mp4)
