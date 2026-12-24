"""Numbers for sounds nobody has listened to yet: length, level, brightness, DC, and the size of the jump where a loop joins."""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
d = sys.argv[sys.argv.index('--') + 1]
LOOPS = ('eng', 'wind', 'skid', 'gravel', 'ribs', 'slide', 'nerve.', 'siren.', 'rain', 'car.', 'truck', 'crowd')
bad = 0
for f in sorted(os.listdir(d)):
    if not f.endswith('.flac'):
        continue
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(d, f), '-f', 's16le', '-ac', '2', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, '<i2').reshape(-1, 2).T / 32768.
    m = x.mean(0)
    X = np.abs(np.fft.rfft(m)) ** 2
    fr = np.fft.rfftfreq(len(m), 1 / SR)
    cen = (X * fr).sum() / X.sum()
    lo = X[fr < 200].sum() / X.sum()
    line = '%-14s %5.2fs peak %.2f rms %5.1f dB  centre %5.0f Hz  below200 %3d%%  dc %+.3f' % (f[:-5], len(m) / SR, np.abs(x).max(), 20 * np.log10(m.std() + 1e-9), cen, lo * 100, m.mean())
    if f.startswith(LOOPS):
        dd = np.abs(np.diff(m))
        j = abs(m[0] - m[-1]) / np.percentile(dd, 99)
        line += '  seam %.2f' % j
        if j > 1.6:
            line += '  <-- JUMP'
            bad += 1
    print(line)
print('loops with a jump:', bad)
