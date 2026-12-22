"""Local 48 kHz mono dialogue cleanup. Never process a finished music mix."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np

RATE = 48000
N, H = 4096, 1024


def db(power):
    return round(float(10*np.log10(max(power, 1e-14))), 2)


def spectrum(x):
    frames = np.lib.stride_tricks.sliding_window_view(x, N)[::H]
    return np.fft.rfft(frames * np.hanning(N).astype('f'), axis=1)


def suppress(x, room, reduction):
    # Estimate stationary fan power across room frames. Overlap-add at the
    # original sample positions, with gentle smoothing to limit musical noise.
    window = np.hanning(N).astype('f')
    noise = np.percentile(abs(spectrum(room))**2, 70, axis=0)
    padded = np.pad(x, (N, N), mode='reflect')
    z = spectrum(padded)
    power = abs(z)**2
    floor = 10**(-reduction/20)
    strength = 2.6 * 10**((reduction-16)/20)
    gain = floor + (1-floor)*(power/(power+strength*noise+1e-18))**2
    for axis in (1, 1, 0, 0):
        a = np.swapaxes(gain, axis, 0)
        a[1:-1] = .25*a[:-2]+.5*a[1:-1]+.25*a[2:]
    out = np.zeros_like(padded)
    weight = np.zeros_like(padded)
    for i, frame in enumerate(np.fft.irfft(z*gain, axis=1)):
        sl = slice(i*H, i*H+N)
        out[sl] += frame*window
        weight[sl] += window**2
    return (out/np.maximum(weight, 1e-8))[N:N+len(x)]


def decode(src, filters='anull'):
    return np.frombuffer(subprocess.check_output([
        'ffmpeg','-nostdin','-v','error','-i',str(src),'-map','0:a:0',
        '-af','aresample=48000,aformat=channel_layouts=mono,'+filters,
        '-ar','48000','-ac','1','-f','f32le','-']), '<f4')


def measure(x):
    frames = x[:len(x)//4800*4800].reshape(-1,4800)
    levels = np.mean(frames**2, axis=1)
    low, high = np.percentile(levels,[10,90])
    return dict(quiet_dbfs=db(low), loud_dbfs=db(high), spread_db=round(db(high)-db(low),2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('out', type=Path, help='fresh directory in the local job')
    p.add_argument('--room', nargs=2, type=float, metavar=('START','END'))
    p.add_argument('--hum', type=float, help='confirmed steady hum frequency in Hz')
    p.add_argument('--reduction', type=float, default=8)
    args = p.parse_args()
    root = Path.home()/'Movies/reels'
    dest = args.out.resolve()
    if root.resolve()!=root or root not in dest.parents or root not in args.source.resolve().parents:
        p.error('Use local sources and a new output directory under ~/Movies/reels')
    if dest.exists():
        p.error('Choose a fresh revision')
    if not 4<=args.reduction<=24 or (args.hum is not None and not 40<=args.hum<=400):
        p.error('Use 4–24 dB reduction and 40–400 Hz hum')
    x = decode(args.source)
    if len(x)<RATE//2 or not np.isfinite(x).all():
        p.error('Need at least half a second of valid dialogue audio')
    report = dict(source=args.source.name, pcm_sha256=hashlib.sha256(x).hexdigest(),
                  samples=len(x), rate=RATE, before=measure(x), status='scan only')
    frames = x[:len(x)//24000*24000].reshape(-1,24000)
    power = np.mean(frames**2, axis=1)
    idx = np.argsort(power)[:max(1,len(power)//5)]
    energy = np.median(abs(np.fft.rfft(frames[idx]*np.hanning(24000)))**2,axis=0)
    k = int(np.argmax(energy[20:201]))+20
    band = np.median(energy[k-12:k+13])
    report.update(quiet_candidate_seconds=float(idx[0])*.5,
                  low_peak_hz=k*2, peak_over_local_median_db=db(energy[k]/max(band,1e-12)),
                  review_needed=True)
    if args.room or args.hum:
        lo,hi = [round(t*RATE) for t in args.room] if args.room else (0,0)
        if args.room and (not 0<=lo<hi<=len(x) or hi-lo<.35*RATE or np.mean(x[lo:hi]**2)<1e-12):
            p.error('Choose at least 350 ms of audible room tone inside the source')
        filters = 'highpass=f=75'
        if args.hum:
            filters += f',equalizer=f={args.hum}:width_type=q:width=22:g=-15'
        y = decode(args.source, filters)
        if len(y)!=len(x):
            raise ValueError('Filter changed duration')
        # Process long takes in overlapping blocks with context at each seam.
        clean = y
        if args.room:
            clean = np.empty_like(y)
            for i in range(0,len(y),H*940):
                end=min(i+H*940,len(y))
                start=max(i-8*H,0)
                block=suppress(y[start:end+8*H], y[lo:hi], args.reduction)
                clean[i:end]=block[i-start:end-start]
            report.update(reduction_setting_db=args.reduction,
                          room_before_dbfs=db(np.mean(x[lo:hi]**2)),
                          room_after_dbfs=db(np.mean(clean[lo:hi]**2)))
        if not np.isfinite(clean).all():
            raise ValueError('Invalid output')
        report.update(status='processed, audition required', room=args.room, filters=filters,
                      after=measure(clean))
    dest.mkdir(parents=True,exist_ok=False)
    if args.room or args.hum:
        subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-f','f32le','-ar','48000',
                        '-ac','1','-i','-','-c:a','pcm_f32le',str(dest/'dialogue.wav')],
                       input=clean.astype('<f4').tobytes(),check=True)
    with (dest/'noise.json').open('x') as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report))


if __name__=='__main__':
    main()
