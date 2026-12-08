# Throwaway: check renders of stacker.blend (overview + cutaway close-ups), critic loop.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, common as C
C.use_gpu()
views = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['overview', 'column_base', 'head', 'xdrive']
NEAR = ('Panel_Front_-Y', 'Panel_Roof', 'BIN_L_', 'Contents_L_', 'Strip_-Y', 'Angle_-Y', 'Upright_3mm_-Y', 'RearStop_-Y')
out = os.path.join(C.ROOT, "renders", "check")
V = {'overview': ((1.9, -3.3, 2.3), (0.0, 0.0, 0.95), 28, False),
     'cutaway': ((1.6, -2.6, 1.9), (0.0, 0.0, 0.95), 30, True),
     'column_base': ((0.30, -0.60, 0.45), (-0.05, 0.0, 0.2), 35, True),
     'head': ((0.55, -0.62, 1.15), (0.13, 0.0, 0.93), 40, True),
     'xdrive': ((-0.55, -0.65, 0.42), (-0.93, -0.12, 0.2), 35, True),
     'hatch': ((1.55, -0.55, 1.25), (1.0, 0.0, 1.02), 35, False)}
for v in views:
    cam, tgt, lens, cut = V[v]
    for o in bpy.data.objects:
        o.hide_render = o.name.startswith(NEAR) if cut else o.name.startswith(('Panel_Front_-Y', 'Panel_Roof'))
    C.render_views(out, {v: cam}, target=tgt, lens=lens, samples=48, res=(1200, 800))
