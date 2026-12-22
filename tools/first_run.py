"""Guide Codex through local setup and a private business interview."""
import argparse
import json
import os
import subprocess
import sys

import architect
import diagnostics
import setup_studio as setup


def interview(slug):
    if not slug:
        root = architect.folder('example').parent
        existing = root.exists() and any(p.is_dir() and not p.is_symlink() for p in root.iterdir())
        return dict(action='select_business' if existing else 'start_business')
    root = architect.folder(slug)
    view = architect.preview(slug)
    approved = None
    if architect.files(root, 'version'):
        approved = architect.approved(slug)['brief']
    if approved and approved['review_id'] == view['review_id']:
        action = 'confirmed'
    elif not architect.files(root, 'draft'):
        action = 'start_business'
    elif view['missing']:
        action = 'resume'
    else:
        action = 'review'
    return dict(action=action, slug=slug, missing=view['missing'],
                approved_version=approved['version'] if approved else None)


def plan(report):
    issues = report['issues']
    steps = []
    if report['storage']['status'] != 'available':
        steps.append('check_jobs_storage')
    missing = any(i in ('ffmpeg missing from PATH', 'ffprobe missing from PATH') for i in issues)
    if missing:
        steps.append('locate_media_tools')
    elif any(i != 'Python library check failed' and not i.startswith('Storage ') for i in issues):
        steps.append('check_ffmpeg_build')
    if 'Python library check failed' in issues:
        if not os.path.lexists(setup.ENV):
            steps.append('install')
        elif setup.owned(setup.ENV):
            steps.append('repair')
        else:
            steps.append('unmanaged_environment')
    return steps


def run(slug=None, prepare=False, with_ffmpeg=False):
    profile = interview(slug)
    report = diagnostics.report()
    steps = plan(report)
    attempted = None
    if prepare and steps:
        blockers = {'check_jobs_storage', 'check_ffmpeg_build', 'unmanaged_environment'}
        if 'locate_media_tools' in steps and not with_ffmpeg:
            blockers.add('locate_media_tools')
        if not blockers.intersection(steps):
            action = 'install' if 'install' in steps else 'repair'
            cmd = [sys.executable, '-B', str(setup.ROOT / 'tools/setup_studio.py'), action]
            if with_ffmpeg and 'locate_media_tools' in steps:
                cmd.append('--with-ffmpeg')
            result = subprocess.run(cmd, stdout=sys.stderr)
            attempted = dict(action=action, exit_code=result.returncode)
            report = diagnostics.report()
            steps = plan(report)
    ready = report['passed'] and (not attempted or attempted['exit_code'] == 0)
    return dict(schema_version=1, interview=profile, setup_steps=steps,
                attempted=attempted, issues=report['issues'], system_ready=ready,
                production_ready=ready and profile['action'] == 'confirmed',
                interpreter='managed' if setup.owned(setup.ENV) else 'current')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', help='Explicit business slug to inspect')
    parser.add_argument('--prepare', action='store_true', help='Allow local Python setup or repair')
    parser.add_argument('--with-ffmpeg', action='store_true', help='Also allow Homebrew installation')
    args = parser.parse_args()
    if args.with_ffmpeg and not args.prepare:
        parser.error('--with-ffmpeg requires --prepare')
    state = run(args.profile, args.prepare, args.with_ffmpeg)
    print(json.dumps(state, indent=2))
    return 0 if state['system_ready'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        raise SystemExit('First-run check incomplete. ' + str(exc))
