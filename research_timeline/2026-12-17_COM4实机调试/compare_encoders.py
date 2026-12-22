"""Compare two stationary captures. No serial writes or device access."""
import csv, statistics, sys

def read(path):
    with open(path,encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    if len(rows)<10:
        raise ValueError("Need at least 10 samples")
    cols=[[float(row[f"J{i}_deg"]) for row in rows] for i in range(1,7)]
    if any(max(c)-min(c)>0.05 for c in cols):
        raise ValueError("Unstable readings, cannot identify a single node")
    return [statistics.median(c) for c in cols]

def compare(a,b):
    # Relative to a single motor turn. Wrap across encoder startup boundary.
    shifts=[round(((y-x)*r+180)%360-180,2) for x,y,r in zip(a,b,[30,30,30,24,30,50])]
    print("Estimated motor degrees (mapped sign):",shifts)
    changed=[i for i,v in enumerate(shifts,1) if abs(v)>=10]
    if len(changed)==1 and all(abs(v)<=3 for i,v in enumerate(shifts,1) if i!=changed[0]):
        i=changed[0]
        print(f"Candidate J{i}, inferred CAN node {i}, expected reply ID {hex((i<<7)|0x23)}. Verify independently.")
        return i
    print("Inconclusive. No unique change.")

if __name__=="__main__":
    compare(read(sys.argv[1]), read(sys.argv[2]))
