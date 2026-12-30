"""Offline regressions for the co-op campaign built by src/rebuild.py.

Run from the project root. Supply --game-root with the directory containing
left4dead2.exe for the optional tests against locally installed prop bounds.
This program does not install, launch, or modify the game.
"""
import argparse
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build', type=Path, default=ROOT / 'build')
    ap.add_argument('--game-root', type=Path)
    ap.add_argument('--output', type=Path)
    opts = ap.parse_args()
    build = opts.build.resolve()
    # Child checks switch to ROOT. Resolve the caller's relative paths here.
    output = opts.output.resolve() if opts.output else build / 'release120'
    vpk = output / 'xd_signal.vpk'
    maps = build / 'trial94'
    scripts = build / 'addon' / 'scripts' / 'vscripts'
    log = build / 'reports'
    log.mkdir(parents=True, exist_ok=True)
    todo = [
        ('release', 'src/rebuild.py', '--verify', '--output', output),
        ('script', 'src/xdu/story_check.py', scripts),
        ('action', 'src/xdu/action_check.py', '--trials', maps, '--scripts', scripts),
        ('field', 'tools/check_field.py', '--build', build),
        ('pools', 'tools/check_pools.py', '--build', build),
        ('arena', 'tools/check_arena.py', maps),
        ('sanctuary', 'tools/check_sanctuary.py', '--build', maps),
        ('room_hosts', 'tools/check_room_hosts.py', maps),
        ('room_items', 'tools/check_room_items.py', maps,
         *(('--game-root', opts.game_root.resolve()) if opts.game_root else ())),
        ('orientation', 'tools/check_orientation.py', '--build', build),
        ('signs', 'tools/check_signs.py', '--build', build),
        ('bearings', 'tools/check_bearings.py', maps),
        ('clipping', 'tools/check_clipping.py', '--build', build),
        ('finishes', 'tools/check_finishes.py', maps),
        ('face_joints', 'tools/check_face_joints.py', maps),
        ('streets', 'tools/check_streets.py', maps),
        ('optional', 'tools/check_optional.py', maps),
        ('transition', 'src/xdu/transition_check.py', '--trials', maps, '--course'),
        ('gates', 'tools/check_access.py', '--trials', maps),
        ('thresholds', 'tools/check_thresholds.py', maps),
        ('gate_banks', 'tools/check_gate_banks.py', maps),
        ('window_frames', 'tools/check_window_frames.py', maps, output),
        ('trim', 'tools/check_trim_models.py', vpk),
        ('lock_faces', 'tools/check_lock_faces.py', vpk),
        ('fittings', 'tools/check_fittings.py', maps, vpk),
        ('flow', 'tools/check_flow.py', '--build', build),
        ('fixtures', 'tools/check_fixtures.py', '--trials', maps, '--nav'),
    ]
    if opts.game_root:
        game = opts.game_root.resolve()
        if not (game / 'left4dead2.exe').is_file():
            ap.error('Specify the game folder containing left4dead2.exe.')
        todo.extend([
            ('references', 'tools/check_references.py', '--output', output, '--game-root', game),
            ('surfaces', 'tools/check_model_surfaces.py', '--game-root', game, '--build', maps,
             '--addon', vpk),
            ('doors', 'tools/check_door_seams.py', '--base', maps, '--nav', '--game-root', game),
            ('models', 'tools/model_seams_check.py', game, maps, '--details'),
            ('street', 'tools/check_litter.py', game, maps, '--details'),
        ])
    status = {}
    for tag, tool, *params in todo:
        target = log / (tag + '.txt')
        with target.open('wb') as out:
            res = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-u', tool, *params],
                                 cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)
        status[tag] = res.returncode
        print(tag, 'FAIL' if res.returncode else 'OK', target.name, flush=True)
        if res.returncode:
            print(target.read_text('utf8', 'replace')[-1024:], flush=True)
    (log / 'status.json').write_text(json.dumps(status, indent=2), 'utf8')
    return int(any(status.values()))


if __name__ == '__main__':
    raise SystemExit(main())

