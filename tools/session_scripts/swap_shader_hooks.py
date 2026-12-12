import re
SRC = 'app/src/renut_engine/gpu/d3d/hooks/shader.cpp'
MAP = 'tools/renut_hook_map_ncaa14.txt'
NOTE = ('  // ncaa14-nx (2026-12-08): the map had the creates swapped: 82499C70 copies the container to +0x368 '
        '(the vertex object), 82499A50 to +0x28 (the pixel one); the XGRegister calls follow')
swap = {('sub_82499A50', 'D3DDevice_CreateVertexShader_hook'): 'sub_82499C70',
        ('sub_82499C70', 'D3DDevice_CreatePixelShader_hook'): 'sub_82499A50',
        ('sub_82499A18', 'XGRegisterVertexShader_hook'): 'sub_82499B78',
        ('sub_82499B78', 'XGRegisterPixelShader_hook'): 'sub_82499A18'}
text = open(SRC, encoding='utf-8', newline='').read()
n = 0
for (old, handler), new in swap.items():
    pat = re.compile(r'^BANJO_RENUT_HOOK\(' + old + r', ' + handler + r'\);([^\r\n]*)', re.M)
    text, k = pat.subn(lambda m: f'BANJO_RENUT_HOOK({new}, {handler});{m.group(1)}{NOTE}', text)
    n += k
open(SRC, 'w', encoding='utf-8', newline='').write(text)
print('hooks swapped:', n)
m = open(MAP, encoding='utf-8', newline='').read()
pairs = [('sub_824D6120  82499A50', 'sub_824D6120  82499C70'), ('sub_824D6010  82499C70', 'sub_824D6010  82499A50'),
         ('sub_824D4838  82499A18', 'sub_824D4838  82499B78'), ('sub_826375A0  82499B78', 'sub_826375A0  82499A18')]
k = 0
for a, b in pairs:
    if a in m:
        m = m.replace(a, b + ' [swapped 2026-12-08: see shader.cpp]', 1)
        k += 1
open(MAP, 'w', encoding='utf-8', newline='').write(m)
print('map entries fixed:', k)
