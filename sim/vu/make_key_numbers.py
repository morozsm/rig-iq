import json
L=lambda n: json.load(open(f"data/{n}.json"))
t1=L("t1_final"); t1f=L("t1_fixes"); t2=L("t2_diplexer"); t3=L("t3_variants"); t4=L("t4_failsafe"); t5=L("t5_hfstrip"); hf=L("t3_hf_divider"); hf2=L("t3_hf_divider_2k2")
key=dict(
 stack=dict(h_mm=0.2104, er=4.4, tand=0.0168, cu_um=40.6, mask_er=3.8, source="er/Df: JLC-materials table (jitx); mask/copper: JLCPCB impedance-calculator guide; h=0.2104 mm from memory/brief"),
 coupler_recommended=dict(type="coupled microstrip L1 over L2 + 2x0.2 pF bridging C0G", gap_mm=t1["gap_mm"], w_mm=t1["w_mm"], L_mm=round(t1["L_mm"],1),
   Ze=t1["Ze"], Zo=t1["Zo"], k=t1["k"], C144_dB=t1["C144_dB"], C148_dB=t1["C148_dB"], C430_dB=t1["C430_dB"], C450_dB=t1["C450_dB"],
   IL144_dB=t1["IL144_dB"], IL450_dB=t1["IL450_dB"], IL450_range=[t1["IL450_rough0"],t1["IL450_rough4um"]], RL_min_dB=t1["RL_min_100_460"],
   D_nominal_min_dB=t1["D_band_min"], D_Cc_pm25=[t1["D_min_Cc-25%"],t1["D_min_Cc+25%"]], D_plain_same_gap=t1["plain"]["D_min"], L_plain_mm=t1["plain"]["L_mm"],
   power=dict(pwr144=t1["pwr144"], pwr450=t1["pwr450"])),
 stripline_option=t1f["stripline"], wiggly=t1["wiggly"],
 diplexer=dict(values_nH_pF=t2["values_nH_pF"], nominal=t2["nominal_parasitics"], heavy=t2["heavy_parasitics"], ideal=t2["ideal_parts"]),
 detector=dict(variants=t3, hf_divider_1k=hf, recommended_R2k2_hf_divider=hf2),
 failsafe=t4, hf_strip=t5,
 pe42540=dict(IL_450MHz_dB_graph=0.65, isolation_450MHz_dB_graph=80, Pmax_termination_dBm=20, Pmax_thru_dBm_above_3MHz=30,
   source="datasheet 70-0299-09: tabulated 10 Hz-9 kHz and >=3 GHz only; 450 MHz values read from Figs 7,9-13"))
json.dump(key, open("data/key_numbers.json","w"), indent=1, default=float)
