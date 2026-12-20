"""Illustrative handoffs with real model routing and no model, shell or file writes."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'platform/control'))
from routing import route


def run(profile, answer, wrong_api):
    cfg = route(profile)
    def stage(name, message):
        print(f"{name} [{cfg['roles'][name]}]  {message}")

    print('SIMULATION | Owner wants a doubling helper in calc.py')
    if not answer:
        print('WAITING | Which public function signature should callers use?')
        return
    stage('Architect', 'calc.py + test_calc.py | ' + answer)
    print('Plan check |', cfg['validator'], '| two allowed paths')
    stage('Environment Manager', 'Python unittest, no dependency request')
    cases = [(0, 0), (-3, -6), (4, 8)]
    print('Acceptance design | freeze', cases)
    name = 'twice(n)' if wrong_api else answer
    stage('Developer', 'Proposed ' + name)
    candidate = {name: lambda n: n * 2}
    passed = answer in candidate and all(candidate[answer](n) == expected for n, expected in cases)
    stage('Tester', 'PASS' if passed else 'FAIL | missing requested interface')
    stage('Reviewer', 'Return evidence to owner' if passed else 'Block completion and request correction')
    print('No Git action.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=['mixed', 'adaptive', 'gemma'], default='mixed')
    parser.add_argument('--answer', choices=['double(n)'])
    parser.add_argument('--wrong-api', action='store_true')
    args = parser.parse_args()
    run(args.profile, args.answer, args.wrong_api)
