"""Benchmark manifest: 16 frames of Ducks at 360p and 720p, QP 32, all five configurations."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V
CFGS = [("AI", "encoder_intra_vtm.cfg", 1, "--TemporalSubsampleRatio=1"), ("LDP", "encoder_lowdelay_P_vtm.cfg", 8, ""),
        ("LDB", "encoder_lowdelay_vtm.cfg", 8, ""), ("RA_GOP16", "encoder_randomaccess_vtm_gop16.cfg", 16, ""),
        ("RA_GOP32", "encoder_randomaccess_vtm.cfg", 32, "")]
rows = []
for w, h in ((640, 360), (1280, 720)):
    for c, cfg, gop, extra in CFGS:
        rows.append(dict(run_id=f"BENCH_ducks_{h}p50_{c}_qp32_f17", groups="benchmark", sequence="ducks_take_off",
                         content_category="high-texture/motion", yuv_path=f"{V.ROOT}/02_Dataset/yuv/ducks_{w}x{h}_50fps_8bit_420.yuv",
                         width=w, height=h, fps=50, frame_count=17, start_frame=0, bit_depth=8, chroma_format="420",
                         configuration=c, cfg_file=cfg, gop_size=gop, qp=32, rate_control_mode="fixed_QP",
                         target_bitrate="", extra_args=extra))
V.write_csv(os.path.join(V.ROOT, "benchmark", "bench_manifest.csv"), rows)
