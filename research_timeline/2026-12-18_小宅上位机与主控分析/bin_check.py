from pathlib import Path
from capstone import *
from struct import pack
md=Cs(CS_ARCH_ARM, CS_MODE_THUMB|CS_MODE_MCLASS)
md.skipdata=True
for f in Path('../../Dummy资料/木子').rglob('Core*.bin'):
 b=f.read_bytes()
 p=b.find(pack('<ff',.0625,.052))
 print(f.name,hex(p))
 asm=list(md.disasm(b[p-1350:p],p-1350))
 Path(f.stem+'.asm.txt').write_text('\n'.join(f'{i.address:06X}  {i.mnemonic} {i.op_str}' for i in asm))
from pathlib import Path
for f in Path('../../Dummy资料/木子').rglob('Core*.bin'):
 b=f.read_bytes()
 with Path(f.stem+'.asm.txt').open('a') as out:
  for start,end in [(0xf95c,0xf992),(0xfc80,0xfd78)]:
   for i in md.disasm(b[start:end],start):
    print(f'{i.address:06X}  {i.mnemonic} {i.op_str}',file=out)
