import sys,struct
d=open(sys.argv[1],'rb').read()
base=0x82000000
def find(word):
    b=struct.pack('>I',word); i=d.find(b); r=[]
    while i>=0:
        if i%4==0: r.append(base+i)
        i=d.find(b,i+1)
    return r
for name,w in [('stfd f14,0(r3)',0xD9C30000),('lfd f14,0(r7)',0xC9C70000),('lfd f14,0(r3)',0xC9C30000),('std r13,152(r3)',0xF9A30098)]:
    print(name,[hex(x) for x in find(w)][:20])
