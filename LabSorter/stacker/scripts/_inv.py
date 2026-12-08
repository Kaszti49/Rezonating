import bpy, re, json, collections
O = bpy.data.objects
inv = collections.OrderedDict()
for o in O:
    if o.type != 'MESH' or o.name.startswith(('DRC_', 'RBP_')): continue
    n = o.name
    n = re.sub(r'^(BIN|Contents)_[LR]_C\d+_R\d+$', r'\1', n)
    n = re.sub(r'_[+-]?Y?_?S\d_R\d+$', '_Sx_Rx', n)
    n = re.sub(r'_\d+$', '', n)
    k = (o.users_collection[0].name, n)
    d = inv.setdefault(k, [0, tuple(round(x * 1000, 1) for x in o.dimensions)])
    d[0] += 1
for (c, n), (cnt, dim) in inv.items():
    print("INV|%s|%s|%d|%s" % (c, n, cnt, 'x'.join('%g' % x for x in dim)))
