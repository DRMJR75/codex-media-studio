"""Check local dependencies or install the studio's isolated Python environment."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / '.venv'
FILTERS = set('scale crop setsar fps format trim setpts concat overlay tile lut3d sidedata setparams freezedetect '
              'volume aformat aresample atrim asetpts adelay amix afade silencedetect '
              'ebur128 highpass equalizer apad anull'.split())
ENCODERS = {'libx264', 'aac', 'mjpeg', 'png', 'pcm_f32le'}
MARKER = 'codex-media-studio-v1'
PACKAGES = ('Pillow>=10.4', 'numpy>=1.23.5')

def python_path(env):
    return env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')

def owned(env):
    tag = env / '.studio-environment'
    return (not env.is_symlink() and tag.is_file() and not tag.is_symlink()
            and tag.read_text().strip() == MARKER)

def query(args, data=None):
    result = subprocess.run(args, input=data, capture_output=True, timeout=45, check=True)
    return result.stdout

def listed(raw):
    return {line.split()[1] for line in raw.decode(errors='replace').splitlines()
            if len(line.split()) >= 2}

def media():
    issues = []
    paths = {name:shutil.which(name) for name in ('ffmpeg','ffprobe')}
    for name,path in paths.items():
        if not path:
            issues.append(name+' missing from PATH')
    if issues:
        return issues
    ff,probe=paths['ffmpeg'],paths['ffprobe']
    for flag,required in [('-filters',FILTERS),('-encoders',ENCODERS)]:
        missing=required-listed(query([ff,'-hide_banner',flag]))
        if missing:
            issues.append('Missing '+flag[1:]+' '+', '.join(sorted(missing)))
    if issues:
        return issues
    clip=query([ff,'-nostdin','-v','error','-f','lavfi','-i','color=s=64x96:r=30:d=0.4',
                '-f','lavfi','-i','sine=sample_rate=48000:duration=0.4','-ac','2',
                '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags',
                'frag_keyframe+empty_moov','-f','mp4','pipe:1'])
    streams=json.loads(query([probe,'-v','error','-show_entries','stream=codec_name',
                              '-of','json','pipe:0'],clip))['streams']
    if {s.get('codec_name') for s in streams} != {'h264','aac'}:
        issues.append('MP4 codec verification failed')
    return issues

def validate_target(env):
    if env.is_symlink() or (env.exists() and not owned(env)):
        raise ValueError('Reserved .venv path already in use. Existing environment left untouched.')

def install(env, interpreter=None):
    validate_target(env)
    if not env.exists():
        env.mkdir(mode=0o700)
        (env/'.studio-environment').write_text(MARKER)
    py=python_path(env)
    if not py.is_file():
        subprocess.run([interpreter or sys.executable,'-I','-m','venv',env],check=True)
    prefix=query([py,'-I','-c','import sys; print(sys.prefix)']).decode().strip()
    if Path(prefix).resolve()!=env.resolve():
        raise ValueError('Unexpected environment path. Installation stopped.')
    subprocess.run([py,'-I','-m','pip','--isolated','--disable-pip-version-check',
                    'install','--only-binary=:all:',*PACKAGES],check=True)

def libraries(py, isolated=False):
    script = """import sys
from PIL import Image, ImageFont, features, __version__ as pil
import numpy as np
if sys.version_info < (3,9) or tuple(map(int,pil.split('.')[:2])) < (10,4):
    raise SystemExit('Requires Python 3.9+ and Pillow 10.4+')
if np.lib.NumpyVersion(np.__version__) < '1.23.5':
    raise SystemExit('Requires NumPy 1.23.5+')
if not all(features.check(k) for k in ['jpg','zlib','freetype2']):
    raise SystemExit('Pillow needs JPEG, PNG and FreeType support')
np.lib.stride_tricks.sliding_window_view(np.ones(4),2)
print('Pillow',pil,'and NumPy',np.__version__)
"""
    try:
        return query([py,'-I','-B','-c',script] if isolated else [py,'-B','-c',script]).decode().strip()
    except subprocess.CalledProcessError as exc:
        lines=exc.stderr.decode(errors='replace').strip().splitlines()
        raise ValueError(lines[-1] if lines else 'Python library check failed') from None

def verify_environment(env):
    py = python_path(env)
    prefix = query([py, '-I', '-B', '-c', 'import sys; print(sys.prefix)']).decode().strip()
    if Path(prefix).resolve() != env.resolve():
        raise ValueError('Incorrect virtual environment prefix')
    result = libraries(py, isolated=True)
    query([py, '-I', '-B', '-m', 'pip', '--isolated', '--disable-pip-version-check', 'check'])
    return result

def repair(env):
    validate_target(env)
    backup = None
    if env.exists():
        try:
            result = verify_environment(env)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Managed environment failed verification.', exc)
        else:
            print('Managed environment healthy. No changes needed.')
            return result

    # Build at the final path because activation scripts embed absolute paths.
    base = Path(getattr(sys, '_base_executable', None) or sys.executable).resolve()
    if env.resolve() in base.parents:
        raise ValueError('Deactivate the virtual environment and retry with your system Python.')
    if env.exists():
        backup = Path(tempfile.mkdtemp(prefix='.studio-recovery-', dir=env.parent))
        print('Saving previous environment in', backup / 'previous', flush=True)
        env.rename(backup / 'previous')
    created = False
    try:
        env.mkdir(mode=0o700)
        created = True
        (env / '.studio-environment').write_text(MARKER)
        install(env, base)
        return verify_environment(env)
    except (Exception, KeyboardInterrupt):
        if created and env.exists():
            if backup is None:
                backup = Path(tempfile.mkdtemp(prefix='.studio-recovery-', dir=env.parent))
            env.rename(backup / 'failed')
            print('Incomplete installation preserved in', backup / 'failed', file=sys.stderr)
        if backup is not None and (backup / 'previous').exists() and not os.path.lexists(env):
            (backup / 'previous').rename(env)
            print('Previous environment restored.', file=sys.stderr)
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',choices=['check','install','repair'],default='check')
    parser.add_argument('--with-ffmpeg',action='store_true',
                        help='Allow Homebrew to install missing FFmpeg on macOS')
    args=parser.parse_args()
    if args.with_ffmpeg and args.action=='check':
        parser.error('--with-ffmpeg requires install or repair')
    if sys.version_info < (3,9):
        raise ValueError('Start setup with Python 3.9 or later')
    print('Python',sys.version.split()[0])
    if args.action == 'repair':
        validate_target(ENV)
    if args.with_ffmpeg and not all(shutil.which(n) for n in ('ffmpeg','ffprobe')):
        brew=shutil.which('brew')
        if sys.platform!='darwin' or not brew:
            raise ValueError('--with-ffmpeg requires macOS and existing Homebrew')
        subprocess.run([brew,'install','ffmpeg'],check=True)
    errors=media()
    if errors:
        hint = 'Install a compatible FFmpeg build and put both tools on PATH.'
        if sys.platform == 'darwin' and any('missing from PATH' in e for e in errors):
            hint += ' With Homebrew, run python3 -B tools/setup_studio.py repair --with-ffmpeg.'
        raise ValueError(' / '.join(errors) + '. ' + hint)
    print('FFmpeg and ffprobe passed filter, encoder and in-memory MP4 checks')
    if args.action == 'repair':
        print(repair(ENV))
    else:
        if args.action == 'install':
            install(ENV)
        managed = owned(ENV)
        py = python_path(ENV) if managed else Path(sys.executable)
        print('Checking', py)
        print(libraries(py, isolated=managed))
    print('Ready for local production. Optional speech transcription is separate.')
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,OSError,subprocess.SubprocessError,KeyError) as exc:
        if isinstance(exc,subprocess.CalledProcessError) and exc.stderr:
            print(exc.stderr.decode(errors='replace')[-500:],file=sys.stderr)
        print('Setup incomplete.',exc,file=sys.stderr)
        sys.exit(1)
