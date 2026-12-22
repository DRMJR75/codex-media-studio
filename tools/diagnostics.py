"""Read-only system report. Encode generated frames in memory, never client media."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

import setup_studio as setup

GIB = 1024 ** 3
ERRORS = (ValueError, OSError, KeyError, subprocess.SubprocessError, RuntimeError)

def sysctl(key):
    try:
        return setup.query(['/usr/sbin/sysctl', '-n', key]).decode().strip() or None
    except ERRORS:
        return None

def machine():
    system = platform.system()
    arch = platform.machine()
    cpu = physical = memory = None
    logical = os.cpu_count()
    if system == 'Darwin':
        cpu = sysctl('machdep.cpu.brand_string')
        cores = sysctl('hw.physicalcpu')
        ram = sysctl('hw.memsize')
        physical = int(cores) if cores and cores.isdecimal() else None
        memory = int(ram) if ram and ram.isdecimal() else None
    elif system == 'Linux':
        try:
            memory = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
            for line in Path('/proc/cpuinfo').read_text(errors='replace').splitlines():
                key,_,value = line.partition(':')
                if key.strip() == 'model name':
                    cpu = value.strip()
                    break
        except ERRORS:
            pass
    return dict(system=system, architecture=arch, cpu=cpu, physical_cores=physical,
                logical_cpus=logical, ram_bytes=memory)

def storage(target, minimum):
    try:
        if target.resolve()!=target:
            return {'status':'redirected path', 'free_bytes':None}
        parent=target
        while not parent.exists() and parent.parent!=parent:
            parent=parent.parent
        free=shutil.disk_usage(parent).free
        if not parent.is_dir() or not os.access(parent,os.W_OK | os.X_OK):
            status='no directory access'
        elif free < minimum or free == 0:
            status='insufficient space'
        else:
            status='available'
        return dict(status=status, free_bytes=free, estimated_on_parent=parent!=target,
                    required_bytes=minimum)
    except ERRORS:
        return dict(status='unknown',free_bytes=None)

def probe_encoder(ff, probe, name):
    options = ['-allow_sw','0'] if name=='h264_videotoolbox' else []
    try:
        data=setup.query([ff,'-nostdin','-v','error','-f','lavfi','-i',
            'testsrc2=size=1080x1920:rate=30:duration=0.4','-frames:v','12',
            '-pix_fmt','yuv420p','-c:v',name,*options,'-f','h264','pipe:1'])
        decoded=json.loads(setup.query([probe,'-v','error','-f','h264','-count_frames',
            '-show_entries','stream=codec_name,width,height,nb_read_frames',
            '-of','json','pipe:0'],data))
        streams=decoded.get('streams',[])
        if len(streams)==1:
            v=streams[0]
            if (v.get('codec_name'),v.get('width'),v.get('height'),v.get('nb_read_frames'))==('h264',1080,1920,'12'):
                return 'passed'
        return 'invalid output'
    except subprocess.TimeoutExpired:
        return 'timed out'
    except ERRORS:
        return 'probe failed'

def encoders(system):
    ff,probe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    if not ff or not probe:
        return {'libx264':'missing ffmpeg or ffprobe'}
    try:
        names=setup.listed(setup.query([ff,'-hide_banner','-encoders']))
    except ERRORS:
        return {'libx264':'encoder list unavailable'}
    candidates=['libx264']
    if system=='Darwin':
        candidates.append('h264_videotoolbox')
    elif system in ('Linux','Windows'):
        candidates.extend(['h264_nvenc','h264_qsv','h264_amf'])
    return {n:probe_encoder(ff,probe,n) if n in names else 'not listed' for n in candidates}

def whisper(hw):
    if hw['system']!='Darwin' or hw['architecture']!='arm64':
        return 'requires native Apple silicon for this backend'
    try:
        exe=Path(shutil.which('mlx_whisper') or Path.home()/'.local/bin/mlx_whisper')
        if not exe.is_file() or not os.access(exe,os.X_OK):
            return 'command unavailable'
        explicit=os.environ.get('STUDIO_WHISPER_MODEL')
        cache=Path.home()/'.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots'
        models=[Path(explicit)] if explicit else list(cache.glob('*'))
        if len(models)>1:
            return 'multiple models, no selection'
        if not models or not models[0].is_dir():
            return 'model directory unavailable'
        if not (models[0]/'config.json').is_file() or not any(
                p.is_file() and p.stat().st_size for p in models[0].iterdir()
                if p.suffix in ('.npz','.safetensors')):
            return 'model files incomplete'
        return 'command and model files found, transcription untested'
    except ERRORS:
        return 'unknown'

def report(minimum=0):
    hw=machine()
    disk=storage(Path.home()/'Movies/reels',minimum)
    codecs=encoders(hw['system'])
    issues=[]
    if disk['status']!='available':
        issues.append('Storage '+disk['status'])
    if codecs['libx264']!='passed':
        issues.append('Software H.264 test did not pass')
    try:
        issues.extend(setup.media())
    except ERRORS:
        issues.append('Media tool check failed')
    try:
        managed=setup.owned(setup.ENV)
        py=setup.python_path(setup.ENV) if managed else Path(sys.executable)
        libraries=setup.libraries(py, isolated=managed)
    except ERRORS:
        libraries='unavailable or incompatible'
        issues.append('Python library check failed')
    return dict(schema_version=1,hardware=hw,storage=disk,encoders=codecs,
                python_libraries=libraries,optional_transcription=whisper(hw),
                renderer='libx264',issues=issues,passed=not issues)

def size(value):
    return 'unknown' if value is None else f'{value/GIB:.1f} GiB'

def display(result):
    h=result['hardware']
    print(h['system'],h['architecture'],h['cpu'] or 'CPU model unknown')
    print(h['physical_cores'] or 'unknown','physical cores,',h['logical_cpus'] or 'unknown',
          'logical CPUs,',size(h['ram_bytes']),'RAM')
    d=result['storage']
    print('Job storage',d['status'],size(d['free_bytes']),'free',
          '(nearest existing parent)' if d.get('estimated_on_parent') else '')
    for name,status in result['encoders'].items():
        print(name,status)
    print('Renderer remains',result['renderer'])
    print(result['python_libraries'])
    print('Optional transcription',result['optional_transcription'])
    for item in result['issues']:
        print('Check needed —',item)
    print('Production checks passed' if result['passed'] else 'Production checks incomplete')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--json',action='store_true',help='Print structured report')
    p.add_argument('--min-free-gib',type=int,default=0,help='Optional free space requirement in GiB')
    args=p.parse_args()
    if args.min_free_gib<0:
        p.error('Free space requirement cannot be negative')
    result=report(args.min_free_gib*GIB)
    if args.json:
        print(json.dumps(result,indent=2))
    else:
        display(result)
    return int(not result['passed'])

if __name__=='__main__':
    sys.exit(main())
