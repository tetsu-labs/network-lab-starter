"""Run NETLAB software checks locally and in CI; no device or cloud access."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    commands = [['node', '--check', str(p.relative_to(ROOT))] for p in sorted((ROOT/'dist').glob('*.js'))]
    commands += [['node', name] for name in ('verify-integration.mjs', 'verify-aws.mjs','verify-diagnostics.mjs', 'verify-learning.mjs', 'verify-security.mjs', 'verify-curriculum.mjs', 'verify-timing.mjs','verify-terraform.mjs')]
    commands += [['node', '--experimental-strip-types', 'verify-bridge.mjs']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'labs/ospf-evidence', '-p', 'test_*.py', '-v']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'labs/packet-lab0', '-p', 'test_*.py', '-v']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'labs/packet-lab1', '-p', 'test_*.py', '-v']]
    commands += [['node', '--experimental-strip-types', '--test', 'apps/nw-career-desk/tests/application.mjs', 'apps/nw-career-desk/tests/folio.mjs']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'apps/infra-doctor', '-p', 'test_*.py', '-v']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'scripts', '-p', 'test_verify_evidence.py', '-v']]
    commands += [[sys.executable, '-m', 'unittest', 'discover', '-s', 'scripts', '-p', 'test_external_verification.py', '-v']]
    for command in commands:
        print('Running: ' + ' '.join(command), flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT)
        except OSError as e:
            print(str(e), file=sys.stderr)
            return 1
        if result.returncode:
            return result.returncode
    print('PASS: NETLAB software checks. Packet Tracer / AWS execution is not included.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())


