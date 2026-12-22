"""Offline checks for pairs of full raw BIN reads. No programmer or serial access."""
import argparse, hashlib, json, os, struct, tempfile
from pathlib import Path

BASE=0x08000000
PROFILES={"F405RG":(1024*1024,0x20020000),"F103CB":(128*1024,0x20005000)}
def digest(b):
    return hashlib.sha256(b).hexdigest()

def inspect(kind,first,second):
    size,top=PROFILES[kind]
    a,b=Path(first),Path(second)
    if a.samefile(b):
        raise ValueError("Use two independent reads")
    for f in (a,b):
        if not f.is_file() or f.stat().st_size!=size:
            raise ValueError(f"Expected exactly {size} bytes in {f}")
    data=a.read_bytes()
    if data!=b.read_bytes():
        raise ValueError("Full images differ")
    sp,pc=struct.unpack_from("<II",data)
    ram_ok=0x20000000<sp<=top or (kind=="F405RG" and 0x10000000<sp<=0x10010000)
    if not ram_ok or sp%4 or not pc&1 or not BASE<=pc-1<BASE+size-1:
        raise ValueError("Unexpected vector table; review layout or protection")
    if data[pc-1-BASE:pc+1-BASE]==b"\xff\xff":
        raise ValueError("Erased reset handler")
    r=dict(profile=kind,base=hex(BASE),bytes=size,sha256=digest(data),
           initial_sp=hex(sp),reset=hex(pc),files=[str(a),str(b)],review=[])
    if kind=="F103CB":
        for label,x,y in (("calibration",0x17c00,0x1fc00),("parameters",0x1fc00,0x20000)):
            region=data[x:y]
            r[label]=dict(sha256=digest(region),bytes=len(region))
            if len(set(region))==1:r["review"].append("Uniform "+label+" region")
    r["result"]="REVIEW" if r["review"] else "MATCH_ONLY_NOT_RESTORE_APPROVAL"
    return r

def test():
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
        a,b=Path(folder)/"read1.bin",Path(folder)/"read2.bin"
        for kind,(size,top) in PROFILES.items():
            x=bytearray(range(256))*(size//256)
            struct.pack_into("<II",x,0,top,BASE+0x401)
            a.write_bytes(x);b.write_bytes(x)
            assert not inspect(kind,a,b)["review"]
            for bad in (x[:-1],x[:-1]+b"Z",bytes(size)):
                b.write_bytes(bad)
                if bad==bytes(size):a.write_bytes(bad)
                try:inspect(kind,a,b)
                except ValueError:pass
                else:raise AssertionError("invalid data accepted")
            if kind=="F103CB":
                x[0x17c00:]=b"\xff"*(size-0x17c00)
                a.write_bytes(x);b.write_bytes(x)
                assert len(inspect(kind,a,b)["review"])==2
    print("PASS synthetic files only: sizes, mismatch, invalid vectors, uniform driver tail")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",choices=[*PROFILES,"test"])
    p.add_argument("files",nargs="*")
    args=p.parse_args()
    if args.profile=="test":test()
    else:
        if len(args.files)!=2:p.error("specify two raw files")
        try: result=inspect(args.profile,*args.files)
        except (ValueError,OSError) as e:p.error(str(e))
        print(json.dumps(result,indent=2,ensure_ascii=False))
        if result["review"]:raise SystemExit(2)
