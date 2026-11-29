"""MovieLens 1M streaming benchmark. Python standard library only."""
from array import array
from collections import Counter
from hashlib import blake2b, file_digest
from pathlib import Path
from statistics import median, mean
import csv
import json
import math
import os
import platform
import random
import sys
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
URL = 'https://files.grouplens.org/datasets/movielens/ml-1m.zip'
SEEDS = [17, 29, 43]


def stream(path):
    with path.open('rb') as f:
        for line in f:
            fields = line.rstrip().split(b'::')
            if len(fields) != 4:
                raise ValueError('Malformed rating')
            yield fields[1]


class BloomFilter:
    def __init__(self, m, k, seed=17):
        if m <= 0 or m & (m - 1) or not 1 <= k <= m:
            raise ValueError('m must be a power of two; 1 <= k <= m')
        self.m, self.k, self.seed = m, k, seed
        self.bits = bytearray((m + 7) // 8)

    def positions(self, key):
        digest = blake2b(key, digest_size=16, person=self.seed.to_bytes(8, 'little')).digest()
        a = int.from_bytes(digest[:8], 'little')
        b = int.from_bytes(digest[8:], 'little') | 1
        for i in range(self.k):
            yield (a + i * b) & (self.m - 1)

    def add(self, key):
        for p in self.positions(key):
            self.bits[p >> 3] |= 1 << (p & 7)

    def contains(self, key):
        return all(self.bits[p >> 3] & (1 << (p & 7)) for p in self.positions(key))


class CountMinSketch:
    def __init__(self, width, depth, seed=17):
        if width < 1 or not 1 <= depth <= 8:
            raise ValueError('width >= 1 and 1 <= depth <= 8 required')
        self.width, self.depth, self.seed = width, depth, seed
        self.counts = array('Q', [0]) * (width * depth)
        assert self.counts.itemsize == 8

    def positions(self, key):
        digest = blake2b(key, digest_size=64, person=self.seed.to_bytes(8, 'little')).digest()
        for row in range(self.depth):
            h = int.from_bytes(digest[row * 8:row * 8 + 8], 'little')
            yield row * self.width + h % self.width

    def add(self, key):
        for p in self.positions(key):
            self.counts[p] += 1

    def estimate(self, key):
        return min(self.counts[p] for p in self.positions(key))


def deep_size(obj, seen=None):
    """Reachable Python object bytes, deduplicated by identity; excludes class objects."""
    seen = set() if seen is None else seen
    if id(obj) in seen:
        return 0
    seen.add(id(obj))
    total = sys.getsizeof(obj)
    if isinstance(obj, dict):
        total += sum(deep_size(k, seen) + deep_size(v, seen) for k, v in obj.items())
    elif isinstance(obj, (set, tuple, list)):
        total += sum(deep_size(v, seen) for v in obj)
    elif hasattr(obj, '__dict__'):
        total += deep_size(vars(obj), seen)
    return total


def self_check():
    bf = BloomFilter(64, 3)
    cms = CountMinSketch(4, 3)
    truth = Counter([b'a', b'b', b'a', b'c'])
    for key in [b'a', b'b', b'a', b'c']:
        bf.add(key)
        cms.add(key)
    assert all(bf.contains(k) for k in truth)
    assert all(cms.estimate(k) >= v for k, v in truth.items())
    assert sum(cms.counts[:4]) == 4
    assert not BloomFilter(64, 3).contains(b'a')
    assert CountMinSketch(4, 3).estimate(b'a') == 0
    print('Self-check passed', flush=True)


def prepare():
    data = ROOT / 'data'
    data.mkdir(exist_ok=True)
    archive = data / 'ml-1m.zip'
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    path = data / 'ratings.dat'
    if not path.exists():
        with zipfile.ZipFile(archive) as z, z.open('ml-1m/ratings.dat') as src, path.open('wb') as out:
            import shutil
            shutil.copyfileobj(src, out)
    return archive, path


def run():
    self_check()
    archive, path = prepare()
    n = sum(1 for _ in stream(path))
    assert n >= 100000
    truth = Counter(stream(path))
    present = set(truth)
    negatives = [str(10000000 + i).encode() for i in range(100000)]
    assert present.isdisjoint(negatives)
    out = ROOT / 'results'
    out.mkdir(exist_ok=True)
    rows, top = [], []
    jobs = [('set', 0, 0), ('dict', 0, 0)]
    jobs += [('bloom', m, k) for m, k in [(16384,3),(32768,1),(32768,3),(32768,6),(32768,12),(65536,6),(131072,6)]]
    jobs += [('cms', w, d) for w, d in [(256,3),(1024,1),(1024,3),(1024,5),(1024,8),(4096,3)]]
    # Shuffle run order, controlling systematic warm-cache/order effects.
    tasks = [(kind, a, b, seed) for kind,a,b in jobs for seed in SEEDS]
    random.Random(20261129).shuffle(tasks)
    for kind,a,b,seed in tasks:
        start = time.perf_counter()
        obj = set() if kind == 'set' else {} if kind == 'dict' else BloomFilter(a,b,seed) if kind == 'bloom' else CountMinSketch(a,b,seed)
        for key in stream(path):
            if kind == 'dict':
                obj[key] = obj.get(key, 0) + 1
            else:
                obj.add(key)
        elapsed = time.perf_counter() - start
        row = dict(kind=kind,a=a,b=b,seed=seed,seconds=elapsed,throughput=n/elapsed,bytes=deep_size(obj))
        if kind == 'bloom':
            fn = sum(not obj.contains(k) for k in present)
            start = time.perf_counter()
            fp = sum(obj.contains(k) for k in negatives)
            row.update(fp=fp,fn=fn,fpr=fp/len(negatives),query_seconds=time.perf_counter()-start,
                       payload_bytes=len(obj.bits),theory_fpr=(1-math.exp(-b*len(present)/a))**b,
                       occupancy=sum(v.bit_count() for v in obj.bits)/a)
            assert fn == 0
        elif kind == 'cms':
            start = time.perf_counter()
            estimates = {k:obj.estimate(k) for k in truth}
            qt = time.perf_counter()-start
            errors = [estimates[k]-v for k,v in truth.items()]
            relative = sorted((estimates[k]-v)/v for k,v in truth.items())
            assert min(errors) >= 0
            row.update(mae=mean(errors),mre=mean(relative),p95re=relative[math.ceil(.95*len(relative))-1],
                       max_error=max(errors),exact_fraction=errors.count(0)/len(errors),
                       wmre=sum(errors)/n,query_seconds=qt,payload_bytes=len(obj.counts)*8,
                       epsilon=math.e/a,delta=math.exp(-b))
            if seed == 17:
                for k,v in truth.most_common(10):
                    top.append(dict(width=a,depth=b,movie=k.decode(),truth=v,estimate=estimates[k]))
        elif kind == 'set':
            assert obj == present
        else:
            assert obj == truth
        rows.append(row)
        print(kind,a,b,seed,round(elapsed,3),flush=True)
    summary = []
    for kind,a,b in jobs:
        group = [r for r in rows if (r['kind'],r['a'],r['b']) == (kind,a,b)]
        entry = dict(kind=kind,a=a,b=b)
        for metric in sorted(set().union(*(r.keys() for r in group)) - {'kind','a','b','seed'}):
            values = [r[metric] for r in group]
            entry[metric] = mean(values)
            entry[metric+'_min'] = min(values)
            entry[metric+'_max'] = max(values)
        entry['seconds'] = median(r['seconds'] for r in group)
        entry['throughput'] = n/entry['seconds']
        summary.append(entry)
    cpu = os.environ.get('PROCESSOR_IDENTIFIER', platform.processor())
    with archive.open('rb') as f:
        archive_hash = file_digest(f, 'sha256').hexdigest()
    with path.open('rb') as f:
        ratings_hash = file_digest(f, 'sha256').hexdigest()
    meta = dict(records=n,unique_movies=len(truth),total_bytes=path.stat().st_size,
                archive_sha256=archive_hash,ratings_sha256=ratings_hash,
                python=sys.version,platform=platform.platform(),cpu=cpu,logical_cpus=os.cpu_count(),
                date='2026-11-29',seeds=SEEDS,negative_queries=len(negatives),source=URL)
    # Raw file hashing above occurs outside all timed sections.
    (out/'results.json').write_text(json.dumps(dict(meta=meta,runs=rows,summary=summary,top10=top),indent=2),encoding='utf-8')
    with (out/'runs.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(meta,ensure_ascii=False),flush=True)


if __name__ == '__main__':
    self_check() if '--check' in sys.argv else run()
