# Throwaway: material smoke test. Renders one sample of each material.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
C.reset_scene(); C.world_hdri(1.0); C.floor()
mats = [C.mat_anodised_alu(), C.mat_black_anodised(), C.mat_ground_steel(), C.mat_painted("Motor_Black", (0.03,0.03,0.03), 0.5, 0.3, 0.15), C.mat_plastic("Bin_White", (0.85,0.86,0.87)), C.mat_clear()]
for i, m in enumerate(mats):
    C.box(m.name, (120, 120, 120), (i*170 - 425, 0, 60), mat=m, bevel_mm=3)
C.render_views(os.path.join(C.ROOT, "renders", "tmp"), {"smoke": (0.0, -1.6, 0.7)}, target=(0, 0, 0.06), lens=50, samples=64, res=(1200, 500))
