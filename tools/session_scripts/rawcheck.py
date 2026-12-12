import glob, re, sys
sys.path.insert(0, 'tools')
import ssasr_native_gen as g
bad = []
for p in glob.glob('app/generated/hot/n_*.h'):
    L = open(p, encoding='utf-8').read().split('\n')
    for i, l in enumerate(L):
        m = re.search(r'/\*raw\*/ (rraw_(\w+)) = ', l)
        if not m: continue
        raw, v = m.group(1), m.group(2)
        for j in range(i + 1, min(len(L), i + 400)):
            if raw in L[j] and 'REX_RAW_ADDR(ea), ' + raw in L[j]:
                break
            if g.writes_vector(L[j], v):
                bad.append((p.split("n_")[-1][:-2], v, L[j].strip()[:90])); break
print(len(bad), 'raw spans with a vector write before the store')
import collections
c = collections.Counter(re.sub(r"l_vd+", "V", x[2])[:60] for x in bad)
for k, n in c.most_common(25): print(n, k)
