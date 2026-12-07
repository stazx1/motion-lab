"""مكتبة الحركات: تسلسلات جاهزة تُركّب في أي مشهد بسطر واحد.

كل حركة = إطارات (وضع، مدة، إيزينغ، إزاحة x). الحركات الثنائية تحدد
مسافة الاقتراب بالحساب (`clearance`) بدل التجريب، وتحترم حدّ اختراق الجسم.

    { "do": "motion", "who": "a", "name": "hug", "with": "b" }
"""
from . import rig

# حدّ الاختراق: أقرب مسافة بين وركي شخصيتين دون أن تتلامس أجسامهما (نسبة H)
BODY_W = 0.19          # عرض الجذع
CLEAR = BODY_W * 1.15  # أدنى تقارب مسموح (هامش أمان فوق عرض الجسم)


def _f(pose, dur=0.2, ease="sine.inOut", dx=0.0):
    return dict(pose=pose, dur=dur, ease=ease, dx=dx)


MOVES = {
    # ------------------------------------------------------------ ثنائية
    "hug": dict(two=True, gap=0.26, wrap=True, hold=0.9, frames=[
        _f("hugOpen", .22, "sine.out"),
        _f("hugClose", .34, "sine.inOut"),
        _f("hugTight", .30, "sine.inOut"),
    ], partner=[_f("hugOpen", .22, "sine.out"), _f("hugClose", .34, "sine.inOut"),
                _f("hugTight", .30, "sine.inOut")]),

    "push": dict(two=True, gap=0.46, frames=[
        _f("pushPrep", .16, "power2.out"),
        _f("pushOut", .12, "power3.out", .02),
        _f("guard", .26, "sine.inOut"),
    ], partner=[_f("guard", .16), _f("stumbleF", .22, "power2.out"),
                _f("guard", .26, "sine.inOut")], partner_dx=0.10),

    "highfive": dict(two=True, gap=0.62, frames=[
        _f("waveUp", .18), _f("celebrate", .16, "power3.out"), _f("guard", .24),
    ], partner=[_f("waveUp", .18), _f("celebrate", .16, "power3.out"), _f("guard", .24)]),

    # ------------------------------------------------------------ مفردة
    "fall": dict(frames=[
        _f("recoilHit", .16, "power2.out"),
        _f("fallBack", .26, "power2.in"),
        _f("lieBack", .30, "power2.in"),
        _f("lieBack", .5, "linear"),
    ]),
    "getup": dict(frames=[
        _f("crouchLow", .34, "power2.out"),
        _f("stand", .40, "power2.out"),
    ]),
    "wave": dict(frames=[
        _f("waveUp", .22), _f("waveOut", .20), _f("waveUp", .20),
        _f("waveOut", .20), _f("guard", .24),
    ]),
    "nod": dict(frames=[_f("nodDown", .18), _f("guard", .18),
                        _f("nodDown", .18), _f("guard", .20)]),
    "shrug": dict(frames=[_f("shrugUp", .28, "back.out"), _f("guard", .26)]),
    "point": dict(frames=[_f("pointAt", .20, "power2.out"), _f("pointAt", .6, "linear"),
                          _f("guard", .22)]),
    "celebrate": dict(frames=[
        _f("crouchLow", .16, "power2.in"),
        _f("celebrate", .22, "back.out", 0),
        _f("celebrate", .45, "linear"),
        _f("guard", .26),
    ]),
    "duck": dict(frames=[_f("duckBack", .16, "power2.out"), _f("duckBack", .18, "linear"),
                         _f("guard", .20)]),
    "block": dict(frames=[_f("blockHi", .14, "power2.out"), _f("blockHi", .24, "linear"),
                          _f("guard", .18)]),
    "uppercut": dict(two=True, gap=0.44, frames=[
        _f("cock", .13), _f("uppercut", .10, "power3.out"), _f("guard", .26),
    ], partner=[_f("guard", .13), _f("recoilHit", .20, "power2.out"),
                _f("guard", .26)], partner_dx=0.08, hit_at="chin"),
    "sweep": dict(two=True, gap=0.5, frames=[
        _f("crouchLow", .14), _f("sweepLeg", .12, "power3.out"), _f("guard", .30),
    ], partner=[_f("guard", .14), _f("fallBack", .24, "power2.in"),
                _f("lieBack", .34, "power2.in")], partner_dx=0.10, hit_at="knee"),
}


def frames_for(name, who="right"):
    m = MOVES.get(name)
    if not m:
        raise KeyError(f"حركة غير موجودة: {name}")
    return m.get("partner" if who == "left" else "frames", [])


def total(move):
    m = MOVES[move]
    fr = m.get("frames", [])
    t = sum(f["dur"] for f in fr)
    return t + (m.get("hold", 0) if m.get("two") else 0)


def extent(move, H):
    """أقصى امتداد لأي طرف للأمام من الورك، على كل إطارات الحركة."""
    ext = 0.0
    for fr in MOVES[move].get("frames", []):
        j = rig.joint(H, rig.pose_of(fr["pose"]))
        for nm in ("handL", "handR", "footL", "footR"):
            ext = max(ext, j[nm][0])
    return ext / H


def required_gap(move, H):
    """أقرب مسافة بين الوركين بحيث يلمس الطرف سطح الجسم ولا يخترقه."""
    return extent(move, H) + BODY_W * .55 + .012


def gap_for(move, H, facing):
    """المسافة بين الوركين بحيث لا يتداخل الجسمان."""
    m = MOVES[move]
    if m.get("wrap"):
        return m["gap"] * H          # التفاف متعمّد: المسافة تُختار لا تُشتق
    return max(m.get("gap", 0.0), required_gap(move, H)) * H
