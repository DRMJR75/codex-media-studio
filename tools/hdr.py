"""Metadata-driven BT.2020 HDR to SDR for picture edits and stills."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
import math
from itertools import product

TRANSFERS = {'arib-std-b67': 'hlg', 'smpte2084': 'pq'}
TAGS = {'color_space': 'bt709', 'color_transfer': 'bt709',
        'color_primaries': 'bt709', 'color_range': 'tv'}
OUTPUT = ['-colorspace', 'bt709', '-color_trc', 'bt709',
          '-color_primaries', 'bt709', '-color_range', 'tv']


def classify(stream):
    """Only process a compatible base layer. Never infer HDR from HEVC or bit depth."""
    transfer = stream.get('color_transfer')
    mode = TRANSFERS.get(transfer)
    primaries = stream.get('color_primaries')
    matrix = stream.get('color_space')
    level = stream.get('color_range')
    if not mode and (primaries == 'bt2020' or matrix in ('bt2020nc', 'bt2020c')):
        raise ValueError('BT.2020 without a supported HDR transfer. Verify the source or supply SDR.')
    for item in stream.get('side_data_list', []):
        kind = item.get('side_data_type', '').lower()
        if 'dovi' in kind or 'dolby vision' in kind:
            compatibility = item.get('dv_bl_signal_compatibility_id')
            if (item.get('dv_profile') != 8 or item.get('bl_present_flag') == 0 or
                    not mode or {4: 'hlg', 1: 'pq'}.get(compatibility) != mode):
                raise ValueError('Unsupported Dolby Vision base layer. Supply a verified SDR export.')
        if not mode and ('mastering display' in kind or 'content light' in kind):
            raise ValueError('HDR metadata conflicts with transfer tags. Verify the source.')
    if not mode:
        return dict(mode='sdr')
    if primaries != 'bt2020' or matrix != 'bt2020nc' or level not in ('tv', 'pc'):
        raise ValueError('HDR needs BT.2020 non-constant luminance and explicit range. Verify color tags.')
    return dict(mode=mode, range=level)


def linear_value(mode, signal):
    if mode == 'hlg':
        a = .17883277
        b = 1 - 4*a
        c = .5 - a*math.log(4*a)
        return signal**2/3 if signal <= .5 else (math.exp((signal-c)/a)+b)/12
    if mode == 'pq':
        # ST 2084 inverse. Match 203 nit diffuse white to HLG signal 0.75.
        p = signal**(32/2523)
        light = (max(p-3424/4096, 0)/(2413/128-2392/128*p))**(16384/2610)
        return light * 10000 * .265 / 203
    raise ValueError('Unknown HDR transfer')


def cube(mode, size=49):
    """Stream a 3D LUT in blue-major order with red varying fastest."""
    levels = [linear_value(mode, i/(size-1)) for i in range(size)]
    for b, g, r in product(levels, repeat=3):
        # Convert linear BT.2020 primaries to BT.709 before highlight compression.
        red = 1.6605*r - .5876*g - .0728*b
        green = -.1246*r + 1.1329*g - .0083*b
        blue = -.0182*r - .1006*g + 1.1187*b
        y = max(0, .2126*red + .7152*green + .0722*blue)
        gain = 3.9/(1+3*y)
        mapped = [min(1, max(0, c*gain))**.438 for c in (red, green, blue)]
        gray = .2126*mapped[0] + .7152*mapped[1] + .0722*mapped[2]
        yield tuple(.83*c + .17*gray for c in mapped)


@contextmanager
def tables(work, plans):
    modes = {p['mode'] for p in plans} - {'sdr'}
    if not modes:
        yield None
        return
    # Use a private cwd and fixed names so FFmpeg never parses a user's path as a filter.
    with tempfile.TemporaryDirectory(dir=work, prefix='tone-') as tmp:
        for mode in sorted(modes):
            with (Path(tmp)/(mode+'.cube')).open('x', encoding='ascii') as f:
                f.write('LUT_3D_SIZE 49\n')
                for rgb in cube(mode):
                    f.write('%.6f %.6f %.6f\n' % rgb)
        yield tmp


def picture(plan):
    scale = 'scale=1080:1920:force_original_aspect_ratio=increase'
    crop = ',crop=1080:1920,setsar=1'
    mode = plan['mode']
    if mode == 'sdr':
        return scale + crop + ',format=yuv420p'
    return (scale + ':in_color_matrix=bt2020:in_range=' + plan['range'] +
            ',format=gbrp16le' + crop + ',lut3d=' + mode + '.cube,' +
            'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,' +
            'sidedata=mode=delete,setparams=range=limited:colorspace=bt709:'
            'color_primaries=bt709:color_trc=bt709')


def verify(stream):
    if any(stream.get(k) != v for k, v in TAGS.items()) or stream.get('pix_fmt') != 'yuv420p':
        raise ValueError('HDR conversion failed SDR BT.709 output verification')
    classify(stream)
