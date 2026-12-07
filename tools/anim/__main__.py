"""واجهة سطر الأوامر.

    python3 -m anim director stories/fight.json
    python3 -m anim render stories/fight.json --preview
    python3 -m anim render stories/fight.json --final --audio audio/stick_mix.wav
    python3 -m anim poses                      # قائمة الأوضاع المتاحة
"""
import json
import os
import sys

from . import director, render, rig, voice


def usage():
    print(__doc__)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        usage()
        return 2
    cmd, args = argv[0], argv[1:]

    if cmd == "poses":
        poses = rig.load_poses()
        print(f"  {len(poses)} وضعًا:")
        line = "  "
        for i, name in enumerate(sorted(poses)):
            line += f"{name:12}"
            if (i + 1) % 6 == 0:
                print(line)
                line = "  "
        print(line)
        return 0

    if cmd == "director":
        path = args[0]
        show = director.load(path)
        show.story["_path"] = path
        print(director.summary(show))
        return 0

    if cmd == "voice":
        path, out = args[0], args[1]
        show = director.load(path, with_voice=True)
        print(director.summary(show))
        cmdline = voice.mix_plan(show, out)
        if cmdline is None:
            print("  (لا حوار)")
        else:
            print(cmdline)
        return 0

    if cmd == "meta":
        path = args[0]
        preset = "final" if "--final" in args else ("fast" if "--fast" in args else "preview")
        p = render.PRESETS[preset]
        show = director.load(path, with_voice="--voice" in args)
        out = os.path.join("renders", os.path.splitext(os.path.basename(path))[0] + ".mp4")
        print(f"{p['size'][0]} {p['size'][1]} {p['fps']} {show.duration:.3f} {out}")
        return 0

    if cmd == "frames":
        # يكتب إطارات rawvideo إلى stdout (ffmpeg يعمل من الشل، لا من بايثون)
        path = args[0]
        preset = "final" if "--final" in args else ("fast" if "--fast" in args else "preview")
        show = director.load(path, with_voice="--voice" in args)
        render.pipe(show, preset, float(args[args.index("--limit") + 1])
                    if "--limit" in args else None)
        return 0

    if cmd == "render":
        path = args[0]
        flags = args[1:]
        preset = "preview"
        if "--final" in flags:
            preset = "final"
        if "--fast" in flags:
            preset = "fast"
        audio = flags[flags.index("--audio") + 1] if "--audio" in flags else None
        out = flags[flags.index("--out") + 1] if "--out" in flags else None
        limit = float(flags[flags.index("--limit") + 1]) if "--limit" in flags else None
        show = director.load(path)
        show.story["_path"] = path
        print(director.summary(show))
        render.render(show, preset, out=out, audio=audio, limit=limit)
        return 0

    usage()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
