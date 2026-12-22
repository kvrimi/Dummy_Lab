"""Evaluate a complete J–L–J group before it is allowed into the live view."""
from dataclasses import dataclass
from controller_pose import controller_fk
from economic import CACHE_NOTICE, warning
from viewport import np, tip


def diff(q, pose):
    x, y, z = np.radians(pose[3:])
    c, s = np.cos, np.sin
    rotation = (np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])
                @ np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])
                @ np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]]))
    model = tip(q)
    cosine = (np.trace(model[:3,:3].T @ rotation)-1)/2
    return float(np.linalg.norm(model[:3,3]-pose[:3])), float(np.degrees(np.arccos(np.clip(cosine,-1,1))))


@dataclass(frozen=True)
class PoseCheck:
    times: tuple
    before: list
    reply: list
    after: list
    packets: tuple
    source: str

    @property
    def moving(self):
        return max(abs(a-b) for a,b in zip(self.before,self.after)) > .02000001

    @property
    def mismatch(self):
        # A valid joint reply can also be a syntactically valid pose reply.
        if self.reply == self.before or self.reply == self.after:
            return True
        if self.moving:
            return False
        d, a = diff(self.after,self.reply)
        return d > .5 or a > 1

    @property
    def result(self):
        if self.moving:
            detail = '关节变化，跳过比较'
        else:
            d, a = diff(self.after,self.reply)
            detail = f'位置差 {d:.4f} mm · 空间转角差 {a:.3f}°'
        if self.mismatch:
            detail = '疑似错帧，已隔离 · ' + detail
        return f'{self.source} / {detail} · {CACHE_NOTICE}'

    def detail(self):
        local = controller_fk(self.after)
        timing = '  →  '.join(f'{k} {t:.3f} s' for k,t in zip(('J','L','J'),self.times))
        lines = [self.result, timing if self.times else '历史样本，无三帧时间',
                 '时间相对本次首次采样。USB 回复时间无法说明各轴反馈年龄。',
                 '', '分量       主控回包      本地估算（末帧 J）']
        if not self.moving:
            tokens = self.packets[1][2].decode('ascii').split()[1:] if self.packets else [f'{v:.2f}' for v in self.reply]
            for name, raw, calc in zip(('X mm','Y mm','Z mm','RX °','RY °','RZ °'),tokens,local):
                lines.append(f'{name:<7} {raw:>10} {calc:>14.2f}')
            lines.append(warning(self.after,local))
            if max(abs(local[4]),abs(self.reply[4])) >= 89.18:
                lines.append('欧拉角接近奇异点，RX 和 RZ 耦合。请看空间转角差。')
        else:
            lines.append('两次关节采样不一致，不将位姿关联到任一关节帧。')
        return '\n'.join(lines)

    def row(self):
        t0, tm, t1 = self.times
        return [t0,*self.before,tm,*self.reply,t1,*self.after,
                *(repr(b) for _,_,b in self.packets),self.result]
