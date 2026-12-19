"""Append-only float64 records and bounded, lazy export windows."""
from array import array
from collections.abc import Sequence
import numpy as np


class Frames(Sequence):
    """Seven doubles per sample. Keep Python objects only for requested rows."""
    def __init__(self):
        self._values = array('d')

    def __len__(self):
        return len(self._values) // 7

    def append(self, item):
        t, q = item
        if len(q) != 6:
            raise ValueError('需要六轴关节角')
        self._values.extend((t, *q))

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        i = range(len(self))[index] * 7
        return self._values[i], self._values[i+1:i+7].tolist()

    def __eq__(self, other):
        if isinstance(other, Frames):
            return self._values == other._values
        if isinstance(other, Sequence):
            return len(self)==len(other) and all(a==b for a,b in zip(self,other))
        return NotImplemented

    def matrix(self):
        # Never retain this view across Qt events. A live array can grow.
        return np.frombuffer(memoryview(self._values).toreadonly(),
                             dtype=np.float64).reshape(-1,7)


def matrix(data):
    if isinstance(data, Frames):
        return data.matrix()
    # Manually edited keyframes and point sequences are short Python lists.
    rows = np.empty((len(data),7),dtype=np.float64)
    for i,(t,q) in enumerate(data):
        rows[i,0] = t
        rows[i,1:] = q
    return rows


class Window(Sequence):
    """Capture bounds at click time, even if samples arrive in a file dialog."""
    def __init__(self, data, start=0):
        self._data = data
        self._indices = range(start,len(data))

    def __len__(self):
        return len(self._indices)

    def __getitem__(self, index):
        if isinstance(index,slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        i = self._indices[index]
        t,q = self._data[i]
        if i==self._indices.start:
            return (t,*q,*(['']*6))
        prev,angles = self._data[i-1]
        return (t,*q,*((b-a)/(t-prev) for a,b in zip(angles,q)))


def raw_rows(data):
    # Compute the end now, before a save dialog starts a nested Qt event loop.
    end = len(data)
    def rows():
        for i in range(end):
            t,q = data[i]
            yield (t,*q)
    return rows()
