"""Puts the finished effects in one file with an index, and copies the songs next to it.   python3 pack.py <rendered> <web/audio>"""
import sys, os, json, shutil
src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
fx, blob = {}, bytearray()
for f in sorted(os.listdir(src)):
    if f.endswith('.flac'):
        d = open(os.path.join(src, f), 'rb').read()
        fx.setdefault(f[:-5].split('~')[0], []).append([len(blob), len(d)])
        blob += d
songs = {f[:-4]: int(open(os.path.join(src, f)).read()) for f in os.listdir(src) if f.endswith('.len')}
open(os.path.join(dst, 'fx.bin'), 'wb').write(blob)
json.dump({'fx': fx, 'songs': songs}, open(os.path.join(dst, 'fx.json'), 'w'), separators=(',', ':'))
for f in os.listdir(src):
    if f.endswith('.mp3'):
        shutil.copy(os.path.join(src, f), dst)
print(len(fx), 'effects', '%.1f MB' % (len(blob) / 1e6), len(songs), 'songs')
