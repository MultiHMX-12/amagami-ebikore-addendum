#!/usr/bin/env python3
"""Build the Amagami Ebikore+ Addendum.

  build.py SCENARIO.CPK AMAGAMI.IMG          rebuild both files and the release zip
  build.py SCENARIO.CPK AMAGAMI.IMG --dump   write Japanese reference dumps to ref/ (for translators)
  build.py SCENARIO.CPK AMAGAMI.IMG --test-scene NAME
      write build/test/AMAGAMI.IMG, where Mahjong > Story Mode > Prologue plays script NAME
      (e.g. n0ski_kd09E, n1ski_ev07A) instead of n0ski_kd00A. Testing only, never release it.

Both inputs are the files produced by Amagami Vita English Patcher v1.2.1.
Tools are found through environment variables:

  AMG_CODEC  amg_codec_tool (gitlab.com/amg-tools/amg-codec-tool-new, branch C_tool-yxml, 32-bit build)
  YACPK      YACpkTool.exe (run through wine on Linux)
  XDELTA     xdelta3 (default: patcher/bin/xdelta3_x64_linux)
"""
import hashlib, html, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_CPK = ROOT / "text" / "scenario"     # scripts inside SCENARIO.CPK
TEXT_IMG = ROOT / "text" / "amagami_img"  # scripts inside AMAGAMI.IMG
BUILD = ROOT / "build"
DIST = ROOT / "dist"
CSV = ROOT / "tools" / "SCENARIO.csv"
VERSION = (ROOT / "VERSION").read_text().strip()
BASE_MD5 = {  # v1.2.1 output files
    "SCENARIO.CPK": "7753f3d9a54551146f136699884f32b3",
    "AMAGAMI.IMG": "0af4848d68b0f39d75b7870de4325f0b",
}

AMG = os.environ.get("AMG_CODEC", "amg_codec_tool")
YACPK = os.environ.get("YACPK", "YACpkTool.exe")
XDELTA = os.environ.get("XDELTA", str(ROOT / "patcher" / "bin" / "xdelta3_x64_linux"))


def run(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.stdout.write(r.stdout.decode(errors="replace")[-2000:])
        sys.exit(f"failed: {' '.join(map(str, cmd))}")


def yacpk(*args, cwd=None):
    run(*([] if os.name == "nt" else ["wine"]), YACPK, *args, cwd=cwd)


def winpath(p):
    return str(p) if os.name == "nt" else "Z:" + str(p).replace("/", "\\")


def check(path, name):
    if hashlib.md5(path.read_bytes()).hexdigest() != BASE_MD5[name]:
        sys.exit(f"{path} is not {name} from English Patcher v1.2.1")


def fullwidth(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "{":
            j = s.index("}", i)
            out.append(s[i:j + 1]); i = j + 1; continue
        out.append("　" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c)
        i += 1
    return "".join(out)


def halfwidth(s):
    return "".join(" " if c == "　" else chr(ord(c) - 0xFEE0) if 0xFF01 <= ord(c) <= 0xFF5E else c for c in s)


ENTRY = re.compile(r'<text index="(\d+)">(\s*)<original lang="jp">(.*?)</original>(\s*)<translation mode="off">.*?</translation>', re.S)


def keys(xml):
    """Entry keys in document order: dN, or dN@k for the k-th of several entries numbered N."""
    idx = [m.group(1) for m in ENTRY.finditer(xml)]
    seen = {}
    for i in idx:
        seen[i] = seen.get(i, 0) + 1
        yield f"d{i}@{seen[i]}" if idx.count(i) > 1 else f"d{i}"


def inject(xml, en_file):
    tr = {}
    for ln in en_file.read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            k, v = ln.split("\t", 1)
            tr[k] = html.escape(fullwidth(v), quote=False)
    order = iter(list(keys(xml)))
    used = set()

    def rep(m):
        k = next(order)
        if k not in tr:
            return m.group(0)
        used.add(k)
        return (f'<text index="{m.group(1)}">{m.group(2)}<original lang="jp">{tr[k]}</original>'
                f'{m.group(4)}<translation mode="off">{tr[k]}</translation>')

    out = ENTRY.sub(rep, xml)
    if set(tr) - used:
        sys.exit(f"{en_file.name}: unknown keys {sorted(set(tr) - used)}")
    return out


def unpack_cpk(cpk):
    check(cpk, "SCENARIO.CPK")
    ext = BUILD / "cpk_base"
    if not (ext / "n0ski_kd11A.scf").exists():
        shutil.rmtree(ext, ignore_errors=True); ext.mkdir(parents=True)
        yacpk("-X", "-i", winpath(cpk), "-o", winpath(ext))
    return ext


def unpack_img(img):
    check(img, "AMAGAMI.IMG")
    ext = BUILD / "img_base"
    if not (ext / "MahjongStage.scf").exists():
        shutil.rmtree(ext, ignore_errors=True); ext.mkdir(parents=True)
        run(AMG, "--decode-pac", str(img), str(BUILD / "img_base.raw"))
        run(AMG, "--extract-img", str(BUILD / "img_base.raw"), str(ext), str(BUILD / "imgstruct.txt"))
    return ext


def decode(ext, name):
    xml = BUILD / "xml" / ext.name / f"{name}.xml"
    if not xml.exists():
        xml.parent.mkdir(parents=True, exist_ok=True)
        run(AMG, "--decode-scf", str(ext / f"{name}.scf"), str(xml))
    return xml.read_text(encoding="utf-8")


def translate(ext, text_dir, stage, swap=None):
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(ext, stage)
    for en in sorted(text_dir.glob("*.en")):
        xml = BUILD / "out_xml" / f"{en.stem}.xml"
        xml.parent.mkdir(exist_ok=True)
        out = inject(decode(ext, en.stem), en)
        if swap and en.stem == "MahjongStage":
            out = out.replace("{n0ski_kd00A}", "{%s}" % swap, 2)
        xml.write_text(out, encoding="utf-8")
        run(AMG, "--encode-scf", "--translate", "eng", str(xml), str(stage / f"{en.stem}.scf"))


def dump(cpk, img):
    ref = ROOT / "ref"
    for ext, text_dir in ((unpack_cpk(cpk), TEXT_CPK), (unpack_img(img), TEXT_IMG)):
        out = ref / text_dir.name; out.mkdir(parents=True, exist_ok=True)
        for en in sorted(text_dir.glob("*.en")):
            xml = decode(ext, en.stem)
            lines = [f"{k}\t{halfwidth(m.group(3))}" for k, m in zip(keys(xml), ENTRY.finditer(xml))]
            (out / f"{en.stem}.jp").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"reference dumps in {ref}")


def build(cpk, img):
    translate(unpack_cpk(cpk), TEXT_CPK, BUILD / "SCENARIO")
    (BUILD / "SCENARIO.csv").write_text(CSV.read_text(), encoding="utf-8-sig")  # paths relative to build/
    yacpk("-P", "-i", "SCENARIO", "-o", "SCENARIO.CPK", "--csv", "SCENARIO.csv",
          "--codec", "layla", "--align", "2048", cwd=BUILD)

    translate(unpack_img(img), TEXT_IMG, BUILD / "AMAGAMI")
    run(AMG, "--pack-img", str(BUILD / "AMAGAMI"), str(BUILD / "imgstruct.txt"), str(BUILD / "AMAGAMI.raw"))
    run(AMG, "--encode-pac", str(BUILD / "AMAGAMI.raw"), str(BUILD / "AMAGAMI.IMG"))

    name = f"Amagami Ebikore+ Addendum v{VERSION}"
    rel = DIST / name
    shutil.rmtree(rel, ignore_errors=True)
    shutil.copytree(ROOT / "patcher", rel, ignore=shutil.ignore_patterns(".gitkeep"))
    for base, f in ((cpk, "SCENARIO.CPK"), (img, "AMAGAMI.IMG")):
        run(XDELTA, "-e", "-9", "-A", "-f", "-s", str(base), str(BUILD / f), str(rel / "bin" / f"{f}.xdelta"))
    for d in ("input", "repatch/PCSG00291"):
        (rel / d).mkdir(parents=True, exist_ok=True)
    z = DIST / f"{name}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(rel.rglob("*")):
            info = zipfile.ZipInfo.from_file(p, f"{name}/{p.relative_to(rel)}")
            info.date_time = (2026, 1, 1, 0, 0, 0)  # no local build time in the zip
            if p.is_dir():
                zf.writestr(info, "")
            else:
                if os.access(p, os.X_OK) and p.suffix in ("", ".sh"):
                    info.external_attr = 0o100755 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, p.read_bytes())
    print(f"{BUILD / 'SCENARIO.CPK'}\n{BUILD / 'AMAGAMI.IMG'}\n{z}")


def test_scene(cpk, img, name):
    if not (unpack_cpk(cpk) / f"{name}.scf").exists():
        sys.exit(f"no script {name} in SCENARIO.CPK")
    test = BUILD / "test"; test.mkdir(parents=True, exist_ok=True)
    translate(unpack_img(img), TEXT_IMG, test / "AMAGAMI", swap=name)
    run(AMG, "--pack-img", str(test / "AMAGAMI"), str(BUILD / "imgstruct.txt"), str(test / "AMAGAMI.raw"))
    run(AMG, "--encode-pac", str(test / "AMAGAMI.raw"), str(test / "AMAGAMI.IMG"))
    print(test / "AMAGAMI.IMG")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cpk, img = (Path(a).resolve() for a in sys.argv[1:3])
    if "--dump" in sys.argv[3:]:
        dump(cpk, img)
    elif "--test-scene" in sys.argv[3:]:
        test_scene(cpk, img, sys.argv[sys.argv.index("--test-scene") + 1])
    else:
        build(cpk, img)
