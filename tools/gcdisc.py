"""Minimal GameCube disc reader: plain .iso/.gcm or Dolphin .rvz (zstd)."""
import struct
import sys
from pathlib import Path


class IsoReader:
    def __init__(self, path):
        self.f = open(path, 'rb')

    def read(self, off, size):
        self.f.seek(off)
        return self.f.read(size)


class RvzReader:
    def __init__(self, path):
        try:
            import zstandard
        except ImportError:
            raise ValueError('reading .rvz needs the zstandard module (pip install zstandard), '
                             'or convert the disc to .iso with Dolphin first') from None
        self.z = zstandard.ZstdDecompressor()
        self.f = open(path, 'rb')
        head = self.f.read(0x48)
        if head[:4] != b'RVZ\x01':
            raise ValueError('not an RVZ file')
        disc_size = struct.unpack_from('>I', head, 0x0C)[0]
        self.iso_size = struct.unpack_from('>Q', head, 0x24)[0]
        d = self.f.read(disc_size)
        disc_type, compression, _lvl, self.chunk = struct.unpack_from('>IIiI', d, 0)
        if disc_type != 1:
            raise ValueError('only GameCube RVZ is supported')
        if compression not in (0, 5):
            raise ValueError(f'unsupported RVZ compression {compression} (need zstd)')
        self.compression = compression
        self.dhead = d[0x10:0x90]
        n_raw, raw_off, raw_size = struct.unpack_from('>IQI', d, 0xB4)
        n_groups, group_off, group_size = struct.unpack_from('>IQI', d, 0xC4)
        raw = self._blob(raw_off, raw_size)
        self.raw = []
        for i in range(n_raw):
            off, size, gi, ng = struct.unpack_from('>QQII', raw, i * 0x18)
            skip = off % 0x8000
            self.raw.append((off - skip, size + skip, gi, ng))
        groups = self._blob(group_off, group_size)
        self.groups = [struct.unpack_from('>III', groups, i * 12) for i in range(n_groups)]
        self.cache = {}

    def _blob(self, off, size):
        self.f.seek(off)
        data = self.f.read(size)
        return self._decompress(data) if self.compression else data

    def _decompress(self, data):
        return self.z.decompressobj().decompress(data)

    def _group(self, index, length):
        if index in self.cache:
            return self.cache[index]
        off4, size, packed = self.groups[index]
        compressed = bool(size & 0x80000000)
        size &= 0x7FFFFFFF
        if size == 0:
            data = bytes(length)
        else:
            self.f.seek(off4 * 4)
            data = self.f.read(size)
            if compressed:
                data = self._decompress(data)
            if packed:
                out = bytearray()
                p = 0
                while p < len(data):
                    n = struct.unpack_from('>I', data, p)[0]
                    p += 4
                    if n & 0x80000000:
                        # Padding junk (never inside real files): zeros suffice.
                        out += bytes(n & 0x7FFFFFFF)
                        p += 0x44
                    else:
                        out += data[p:p + n]
                        p += n
                data = bytes(out)
        if len(self.cache) > 64:
            self.cache.clear()
        self.cache[index] = data
        return data

    def read(self, off, size):
        out = bytearray()
        while size > 0:
            if off < 0x80:
                n = min(size, 0x80 - off)
                out += self.dhead[off:off + n]
            else:
                for start, length, gi, ng in self.raw:
                    if start <= off < start + length:
                        rel = off - start
                        g = rel // self.chunk
                        glen = min(self.chunk, length - g * self.chunk)
                        data = self._group(gi + g, glen)
                        inner = rel - g * self.chunk
                        n = min(size, glen - inner)
                        chunk = data[inner:inner + n]
                        out += chunk + bytes(n - len(chunk))
                        break
                else:
                    raise ValueError(f'offset {off:#x} not covered by RVZ')
            off += n
            size -= n
        return bytes(out)


def open_disc(path):
    with open(path, 'rb') as f:
        magic = f.read(4)
    return RvzReader(path) if magic == b'RVZ\x01' else IsoReader(path)


def files(disc):
    """Yield (path, offset, size) for every file in the disc's FST."""
    fst_off, fst_size = struct.unpack('>II', disc.read(0x424, 8))
    fst = disc.read(fst_off, fst_size)
    count = struct.unpack_from('>I', fst, 8)[0]
    names = fst[count * 12:]

    def name(i):
        no = struct.unpack_from('>I', fst, i * 12)[0] & 0xFFFFFF
        return names[no:names.index(b'\0', no)].decode('shift_jis')

    def walk(start, end, prefix):
        i = start
        while i < end:
            word, a, b = struct.unpack_from('>III', fst, i * 12)
            if word >> 24:
                yield from walk(i + 1, b, prefix + name(i) + '/')
                i = b
            else:
                yield prefix + name(i), a, b
                i += 1

    yield from walk(1, count, '/')


if __name__ == '__main__':
    d = open_disc(sys.argv[1])
    print(d.read(0, 0x20))
    for p, o, s in files(d):
        print(f'{o:#010x} {s:#9x} {p}')
