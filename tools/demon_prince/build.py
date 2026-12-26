"""Rebuild the Demon Prince integration package and run all checks. Stops at the first failure; logs in work/*.log."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(r"G:/Projekty/workspace/ds1-elden-port")
CHR = "chr/c5020.anibnd.dcx"
FILES, MOTION, SOUND = (HERE / "poc_mod" / d for d in ("files", "motion", "sound"))
STEPS = [
    ("step3b", ["step3b_c5020_state_skin.py"]),
    ("step4b", ["step4b_c5020_state_tae.py"]),
    ("step4d", ["step4d_noc_tae.py"]),
    ("step5", ["step5_apply_c5020_gameparam.py"]),
    ("step6", ["step6_apply_c5020_luabnd.py"]),
    ("step7", ["step7_apply_c5020_msb.py"]),
    ("step7b", ["step7b_apply_c5020_collisions.py"]),
    ("step7c", ["step7c_c5020_cold_floor.py"]),
    ("step8", ["step8_apply_c5020_emevd.py"]),
    ("step8b", ["step8b_apply_c5020_fmg.py"]),
    ("step8c", ["step8c_apply_c5020_vfx.py"]),
    ("step8d", ["step8d_fog_curtain.py"]),
    ("step4c", [REPO / "gemini/demon_prince_dzwiek/scripts/step4c_c5020_sound_tae.py", "--in", FILES / CHR, "--out", SOUND / CHR]),
    ("step9", ["step9_verify_c5020_package.py"]),
    ("step9a", ["step9a_vfx_checks.py"]),
    ("step9b", ["step9b_encounter_checks.py"]),
]
only = sys.argv[1:]
for name, cmd in STEPS:
    if only and name not in only:
        continue
    cmd[0] = cmd[0] if isinstance(cmd[0], Path) else HERE / "scripts" / cmd[0]
    log = HERE / "work" / f"{name}.log"
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run([sys.executable, "-B", *map(str, cmd)], stdout=f, stderr=subprocess.STDOUT).returncode
    print(f"{name:14} {'ok' if code == 0 else 'FAILED, see ' + str(log)}", flush=True)
    if code:
        sys.exit(code)
