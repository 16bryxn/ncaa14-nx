import sys
p = sys.argv[1]
lines = open(p, encoding='utf-8').read().split('\n')
i = next(n for n, l in enumerate(lines) if l.startswith('1. **The console, Switch build 27**'))
j = next(n for n in range(i, i + 5) if 'from commit 4d818872' in lines[n])
lines[i:j + 1] = ['1. **The console, Switch build 27** (`D:\\ncaa14\\ncaa14-nx\\app\\out\\switch\\renut.nro`, from commit '
                  '4d818872): an']
open(p, 'w', encoding='utf-8').write('\n'.join(lines))
