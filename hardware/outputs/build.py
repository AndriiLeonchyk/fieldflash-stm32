"""Build the manufacturing package of the FieldFlash board from the KiCad project.

Usage:  python hardware/outputs/build.py [--fast]     (--fast skips the renders)

Needs only Python 3 and KiCad 10. kicad-cli is taken from the KICAD_CLI variable,
from PATH or from the usual Windows folders. The script works on a temporary copy
of the project and stops if ERC or DRC reports anything.
"""
import csv
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent
KICAD = OUT.parent / "kicad"
NAME, REV = "FieldFlash", "revA"
GERBER_LAYERS = ("F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,"
                 "F.SilkS,B.SilkS,Edge.Cuts")


def find_cli():
    found = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")
    if found:
        return found
    for base in (os.environ.get("LOCALAPPDATA", "") + r"\Programs", os.environ.get("ProgramFiles", "")):
        hits = sorted(glob.glob(base + r"\KiCad\*\bin\kicad-cli.exe"), key=natural)
        if hits:
            return hits[-1]
    sys.exit("kicad-cli not found: set the KICAD_CLI variable")


def natural(ref):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", ref)]


def write_bom(raw, target):
    parts = {}
    with open(OUT / "bom_parts.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for ref in row["References"].split(","):
                if ref in parts:
                    sys.exit(f"bom_parts.csv names {ref} twice")
                parts[ref] = (row["Part to buy"], row["Note"], row["Schematic value"].split(" | "))
    groups = {}
    with open(raw, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ref = row["Reference"]
            if ref.startswith("TP"):  # test points are bare copper
                continue
            package = row["Footprint"].split(":")[-1]
            if ref not in parts:
                sys.exit(f"bom_parts.csv has no entry for {ref} ({row['Value']})")
            part, note, values = parts.pop(ref)
            if row["Value"] not in values:
                sys.exit(f"{ref} is {row['Value']} in the schematic but {' | '.join(values)} in bom_parts.csv")
            size = re.search(r"\b(0603|1206)\b", part)
            if size and f"_{size[1]}_" not in package:
                sys.exit(f"{ref}: bom_parts.csv says {size[1]}, the footprint is {package}")
            groups.setdefault((part, note, package), []).append(ref)
    if parts:
        sys.exit(f"bom_parts.csv names parts that are not in the schematic: {sorted(parts)}")
    with open(target, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Quantity", "References", "Part to buy", "Footprint", "Note"])
        lines = sorted(groups.items(), key=lambda g: natural(sorted(g[1], key=natural)[0]))
        for i, ((part, note, package), refs) in enumerate(lines, 1):
            w.writerow([i, len(refs), ",".join(sorted(refs, key=natural)), part, package, note])


def write_positions(raw, target):
    with open(raw, newline="", encoding="utf-8") as f, open(target, "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        rows = [r for r in csv.DictReader(f) if not r["Ref"].startswith(("TP", "H"))]
        for r in sorted(rows, key=lambda r: natural(r["Ref"])):
            w.writerow([r["Ref"], f"{float(r['PosX']):.3f}mm", f"{float(r['PosY']):.3f}mm",
                        r["Side"].capitalize(), f"{float(r['Rot']):.0f}"])


def main():
    cli, fast = find_cli(), "--fast" in sys.argv
    with tempfile.TemporaryDirectory() as tmp:
        src, new = Path(tmp) / "kicad", Path(tmp) / "out"
        shutil.copytree(KICAD, src, ignore=shutil.ignore_patterns(".history", "*-backups"))
        for d in ("gerber", "assembly", "renders"):
            (new / d).mkdir(parents=True)
        sch, pcb = str(src / f"{NAME}.kicad_sch"), str(src / f"{NAME}.kicad_pcb")

        # The PDFs use their own settings: the interface language leaks into the schematic
        # ("File: ..."), and the default yellow silkscreen is unreadable on white paper.
        english = Path(tmp) / "config"
        (english / "10.0").mkdir(parents=True)
        (english / "10.0" / "kicad_common.json").write_text('{"system": {"language": "English"}}')
        (english / "10.0" / "colors").mkdir()
        (english / "10.0" / "colors" / "paper.json").write_text(
            '{"meta": {"name": "paper", "version": 5}, "board": '
            '{"f_silks": "rgb(30, 30, 30)", "b_silks": "rgb(30, 30, 30)"}}')

        def run(*args):
            env = dict(os.environ)
            if args[1:3] == ("export", "pdf"):
                env["KICAD_CONFIG_HOME"] = str(english)
            r = subprocess.run([cli, *map(str, args)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                sys.exit(f"kicad-cli {' '.join(map(str, args[:3]))} failed:\n{r.stdout}{r.stderr}")

        raw_bom, raw_pos = Path(tmp) / "bom.csv", Path(tmp) / "pos.csv"
        # A failed check stops the script before anything in hardware/outputs is replaced.
        # DRC refills the copper zones and saves them in the temporary copy, so the exports
        # below can never contain stale or missing pours.
        # The checks run one at a time: next to other kicad-cli processes, DRC once
        # reported over a hundred violations that the board does not have.
        run("sch", "erc", "--severity-all", "--exit-code-violations", "-o", Path(tmp) / "erc.rpt", sch)
        run("pcb", "drc", "--severity-all", "--schematic-parity", "--refill-zones", "--save-board",
            "--exit-code-violations", "-o", Path(tmp) / "drc.rpt", pcb)
        jobs = [
            ("pcb", "export", "gerbers", "-l", GERBER_LAYERS, "-o", new / "gerber", pcb),
            ("pcb", "export", "drill", "--excellon-separate-th", "-o", f"{new / 'gerber'}{os.sep}", pcb),
            ("sch", "export", "bom", "--fields", "Reference,Value,Footprint", "--labels",
             "Reference,Value,Footprint", "-o", raw_bom, sch),
            ("pcb", "export", "pos", "--smd-only", "--format", "csv", "--units", "mm", "-o", raw_pos, pcb),
            ("sch", "export", "pdf", "-n", "-o", new / f"{NAME}_Schematic.pdf", sch),
            ("pcb", "export", "pdf", "--mode-multipage", "--theme", "paper", "--scale", "2", "--drill-shape-opt", "2", "--cl", "Edge.Cuts",
             "-l", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS", "-o", new / f"{NAME}_PCB.pdf", pcb),
            ("pcb", "export", "step", "--subst-models", "-o", new / f"{NAME}.step", pcb),
        ]
        if not fast:
            view = ("--quality", "basic", "--background", "opaque")
            jobs += [
                ("pcb", "render", "--side", "top", "-w", "1200", "-h", "1800", *view, "-o", new / "renders/top.png", pcb),
                ("pcb", "render", "--side", "bottom", "-w", "1200", "-h", "1800", *view, "-o", new / "renders/bottom.png", pcb),
                ("pcb", "render", "--perspective", "--rotate", "-40,0,30", "--zoom", "0.8", "-w", "1800", "-h", "1500", *view,
                 "-o", new / "renders/angle.png", pcb),
            ]
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda a: run(*a), jobs))
        write_bom(raw_bom, new / "assembly" / f"{NAME}_BOM.csv")
        write_positions(raw_pos, new / "assembly" / f"{NAME}_positions.csv")
        with zipfile.ZipFile(new / f"{NAME}_{REV}_gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted((new / "gerber").iterdir()):
                z.write(f, f.name)
        for f in (p for p in new.rglob("*") if p.is_file()):  # do not leave a half-updated package
            old = OUT / f.relative_to(new)
            try:
                if old.exists():
                    old.open("r+b").close()
            except OSError:
                sys.exit(f"{old} cannot be written: close the program that has it open and run again")
        shutil.rmtree(OUT / "gerber", ignore_errors=True)
        shutil.copytree(new, OUT, dirs_exist_ok=True)
    for f in sorted(OUT.rglob("*")):
        if f.is_file() and f.parent.name != "__pycache__":
            print(f"{f.stat().st_size / 1024:8.0f} KB  {f.relative_to(OUT)}")
    if fast:
        print("--fast: renders/ was not rebuilt and may show an older board")


if __name__ == "__main__":
    main()
