import hashlib
import subprocess as sp

from base import ROOT, RT, Path, get, guard, survey, sys
from draw import Design, encode, preview
from film import capture
from score import mix, voice


def main():
    mode = sys.argv[1]
    out = Path(sys.argv[-1]).resolve()
    if mode == "survey":
        if len(sys.argv) != 4:
            raise ValueError("survey URL-or-site fresh-folder")
        return survey(sys.argv[2], out)
    if mode not in ["build", "preview", "reuse", "verify"]:
        raise ValueError("Use survey, preview, build, reuse or verify")
    guard(get(out / "survey.json")["source"], out)
    if mode == "verify":
        from verify import verify

        return verify(out)
    plan = get(out / "plan.json")
    if not plan["shots"] or not all(
        s["say"] and s["title"] and s["tag"] for s in plan["shots"]
    ):
        raise ValueError("Incomplete script")
    data = voice(out, plan)
    sp.run(
        [str(RT / "node/node.exe"), str(ROOT / "scripts/motion.cjs"), str(out)],
        check=True,
        cwd=RT,
    )
    if mode == "reuse":
        take = get(out / "take.json")
        if (
            take["planHash"]
            != hashlib.sha256((out / "plan.json").read_bytes()).hexdigest()
        ):
            raise ValueError("The script changed. Use build for a fresh take.")
    else:
        take = capture(out, data, mode == "preview")
    design = Design(out, data, take)
    preview(out, design)
    if mode == "preview":
        from verify import storyboard

        storyboard(out, data, take)
        return
    mix(out, data)
    encode(out, design)
    from verify import verify

    verify(out)


if __name__ == "__main__":
    main()
