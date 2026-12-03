import os
import shutil
from swmm_api import read_inp_file
from swmm_api.input_file.sections import Loss, Pump, Curve

ORIG_SRC = "sion_chunabhatti.inp"
MODELS_DIR = "models"


def build_models():
    os.makedirs(MODELS_DIR, exist_ok=True)

    # 1. Verified copy of original model (never modify sion_chunabhatti.inp)
    orig_dst = os.path.join(MODELS_DIR, "sion_chunabhatti_original.inp")
    shutil.copy2(ORIG_SRC, orig_dst)

    # 2. Variant A — Hypothetical Gravity Detention with Backflow Prevention
    grav = read_inp_file(ORIG_SRC)
    # Raise DET_Basin invert from 3.00 m to 3.60 m; adjust MaxDepth to 2.20 m so crown (5.80 m) aligns with J7 rim (5.80 m)
    grav.STORAGE["DET_Basin"].elevation = 3.60
    grav.STORAGE["DET_Basin"].depth_max = 2.20
    # Set C_Det_Out InOffset = 0.00 m (upstream invert 3.60 m -> J7 3.40 m => +0.133% positive gravity slope)
    grav.CONDUITS["C_Det_Out"].offset_upstream = 0.0
    # Add flap gate on C_Det_Out to prevent reverse flow J7 -> DET_Basin
    if "LOSSES" not in grav:
        grav["LOSSES"] = Loss.create_section()
    grav.LOSSES["C_Det_Out"] = Loss(
        link="C_Det_Out", entrance=0.5, exit=1.0, average=0.0, has_flap_gate=True, seepage_rate=0.0
    )
    # Gate ORIF_Divert_2 (J3 -> DET_Basin) to prevent backflow from raised basin into J3 during recession
    grav.ORIFICES["ORIF_Divert_2"].has_flap_gate = True
    grav.TITLE.txt = (
        "Sion-Chunabhatti Micro-Drainage Network — Variant A: Hypothetical Gravity Detention\n"
        "DET_Basin invert=3.60m, C_Det_Out InOffset=0.0m (+0.133% slope), Flap Gate=YES"
    )
    grav_dst = os.path.join(MODELS_DIR, "sion_chunabhatti_gravity.inp")
    grav.write_file(grav_dst)

    # 3. Variant B — Hypothetical Subsurface Pumped Detention
    pump_inp = read_inp_file(ORIG_SRC)
    # Retain DET_Basin at 3.00 m subsurface invert, MaxDepth = 3.00 m
    # Replace gravity C_Det_Out conduit with hypothetical PUMP3 curve + pump P_Det_Out
    del pump_inp.CONDUITS["C_Det_Out"]
    del pump_inp.XSECTIONS["C_Det_Out"]

    # Hypothetical Head-Flow curve (PUMP3): Head (m) vs Flow (m3/s)
    # Nominal 0.15 m3/s (150 L/s) at 0.5 m TDH, shutoff at 3.2 m TDH
    if "CURVES" not in pump_inp:
        pump_inp["CURVES"] = Curve.create_section()
    pump_inp.CURVES["PUMP_DET_CURVE"] = Curve(
        name="PUMP_DET_CURVE",
        kind="PUMP3",
        points=[(0.5, 0.15), (1.5, 0.12), (2.5, 0.06), (3.2, 0.00)],
    )
    if "PUMPS" not in pump_inp:
        pump_inp["PUMPS"] = Pump.create_section()
    pump_inp.PUMPS["P_Det_Out"] = Pump(
        name="P_Det_Out",
        from_node="DET_Basin",
        to_node="J7",
        curve_name="PUMP_DET_CURVE",
        status="ON",
        depth_on=0.35,
        depth_off=0.15,
    )
    pump_inp.TITLE.txt = (
        "Sion-Chunabhatti Micro-Drainage Network — Variant B: Hypothetical Pumped Detention\n"
        "DET_Basin invert=3.00m, P_Det_Out (0.15 m3/s nominal PUMP3 curve) -> J7 (3.40m)"
    )
    pump_dst = os.path.join(MODELS_DIR, "sion_chunabhatti_pumped.inp")
    pump_inp.write_file(pump_dst)

    print(f"Built:\n  {orig_dst}\n  {grav_dst}\n  {pump_dst}")


if __name__ == "__main__":
    build_models()
