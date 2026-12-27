"""Run shared tests and small coverage checks. Add a profile for the affected topic."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_profiles import (GROUPS, PLATFORM, PYTHON_ADAPTERS, RESEARCH_GROUPS, RESEARCH_OWNERS,
                            RESEARCH_MODULES, REQUIRED_RESEARCH, OPTIONAL_CASES, CUDA_CASES,
                            module_group, research_group)

REFERENCE_CONFIG_REVISION = 'cef5b92954571423b10a0c3b56947a4b26400d3c'
REFERENCE_INPUTS = {
    'analysis/r2_f2_config.json': {'test_r4_dual'},
    'analysis/r3_confirmation_config.json': {'test_r2_budget_grid', 'test_r3_confirmation'},
}
REFERENCE_CONFIG_PATHS = tuple(REFERENCE_INPUTS)


def restore_reference_configs(root: Path, paths=REFERENCE_CONFIG_PATHS) -> list[str]:
    """Restore missing published test inputs without replacing local configs."""
    missing = [name for name in paths if not (root / name).exists()]
    if missing:
        result = subprocess.run(
            ['git', '--no-replace-objects', '-C', str(root), 'restore',
             f'--source={REFERENCE_CONFIG_REVISION}', '--worktree', '--', *missing],
            capture_output=True, text=True)
        if result.returncode:
            raise ValueError('Cannot restore frozen reference configs; use a complete clone '
                             f'containing {REFERENCE_CONFIG_REVISION}. {result.stderr.strip()}')
    return missing

def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item

def validate_research_registration(root: Path, cases, owners=None) -> None:
    """Full runs also reject unregistered scripts. Scoped runs check their own inputs."""
    global_check = owners is None
    if global_check:
        owners = set(RESEARCH_MODULES)
    registered = set()
    for source, mapping in RESEARCH_OWNERS.items():
        folder = root / source
        registered.update(mapping.values())
        if global_check:
            files = {p.relative_to(folder).as_posix() for p in folder.rglob('*.py')
                     if source == 'analysis' or not {'output', 'evidence'}.intersection(p.relative_to(folder).parts)}
            if files != set(mapping):
                raise ValueError(f'{source} ownership must be reviewed: new={sorted(files-set(mapping))}, missing={sorted(set(mapping)-files)}')
        else:
            for name, owner in mapping.items():
                if owner in owners and not (folder / name).is_file():
                    raise ValueError(f'missing {owner} source: {name}')
    if global_check and (registered - {'tool'} != owners or set(REQUIRED_RESEARCH) != owners):
        raise ValueError('research owners and verification groups disagree')
    names = [name for owner in owners for name in RESEARCH_MODULES[owner]]
    if len(set(names)) != len(names):
        raise ValueError('duplicate research module ownership')
    discovered = {case.id() for case in cases}
    modules = {name.partition('.')[0] for name in discovered}
    for owner in owners:
        expected = set(RESEARCH_MODULES[owner])
        if owner not in registered or not expected or not expected <= modules:
            raise ValueError(f'missing executable research verification: {owner}')
        required = set(REQUIRED_RESEARCH.get(owner, ()))
        if len(required) < 2 or not required <= discovered or any(
                name.partition('.')[0] not in expected for name in required):
            raise ValueError(f'missing or misplaced required verification for {owner}: {sorted(required-discovered)}')


def ci_groups() -> set[str]:
    sys.path.insert(0, str(ROOT / '.github/scripts'))
    from classify_ci_changes import pr_groups
    return pr_groups()


def choose_modules(modules, profiles, changes=None, omit_research=False):
    """Select by module before importing. Only the full suite needs global discovery."""
    groups = profiles & GROUPS
    if 'core' in profiles:
        groups |= {'shared'}
        if changes is not None:
            groups |= changes
    if 'platform' in profiles and changes is not None:
        groups |= changes & {'dashboard', 'review'}
    if 'coverage' in profiles:
        groups.add('r5')
    if 'research' in profiles:
        groups |= RESEARCH_GROUPS if changes is None else changes & RESEARCH_GROUPS
    if 'full' in profiles:
        groups = set(GROUPS)
    owners = {owner for owner in RESEARCH_MODULES if research_group(owner) in groups}
    if 'core' in profiles:
        owners.update({'pilot', 'r1'})  # small, independent checks on the common coverage inputs
    if omit_research:
        owners.clear()
    targets = {name for name in modules if module_group(name) in groups - RESEARCH_GROUPS}
    targets.update(name for owner in owners for name in RESEARCH_MODULES[owner])
    if 'platform' in profiles:
        targets.update(PLATFORM)
    if changes and 'matching' in changes and profiles & {'platform', 'core'}:
        targets.add('test_dashboard_matching')
    if 'optional' in profiles:
        targets.update(case.partition('.')[0] for case in OPTIONAL_CASES)
    if 'core' in profiles and 'rust' not in groups:
        targets.update(PYTHON_ADAPTERS)
    return targets, owners


def load_cases(root, targets, full=False):
    loader = unittest.TestLoader()
    directory = str(root / 'tests')
    if full:
        suite = loader.discover(directory)
    else:
        sys.path.insert(0, directory)
        suite = loader.loadTestsFromNames(sorted(targets))
    if loader.errors:
        raise ValueError('\n'.join(loader.errors))
    return list(flatten(suite))


def select_cases(cases, profiles):
    if profiles == {'optional'}:
        validate_optional(cases)
        return [case for case in cases if case.id() in OPTIONAL_CASES]
    if profiles == {'cuda'}:
        if not CUDA_CASES <= {case.id() for case in cases}:
            raise ValueError('missing required CUDA verification cases')
        return cases
    if profiles == {'platform'}:
        return [case for case in cases if not case.id().startswith('test_cli_e2e.')
                or case.id().endswith('test_config_to_summary_checkpoint_lifecycle')]
    if 'full' not in profiles:
        return [case for case in cases if case.id() not in OPTIONAL_CASES]
    return cases


def is_research(test_id):
    return module_group(test_id.partition('.')[0]) in RESEARCH_GROUPS and test_id not in OPTIONAL_CASES


def validate_optional(cases):
    missing = OPTIONAL_CASES - {case.id() for case in cases}
    if missing:
        raise ValueError(f'missing required optional verification: {sorted(missing)}')

class ExecutionResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.successful = set()

    def addSuccess(self, test):
        self.successful.add(test.id())
        super().addSuccess(test)


def execution_succeeded(result, required):
    missing = required - result.successful
    if missing:
        print(f'Required verification did not succeed: {sorted(missing)}', file=sys.stderr)
    return result.wasSuccessful() and not missing


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', nargs='+', default=['core'],
                        choices=sorted((GROUPS - {'diagnostics', 'shared'}) |
                                       {'core', 'platform', 'full', 'research', 'optional'}))
    parser.add_argument('--tests-only', action='store_true')
    parser.add_argument('--omit-research', action='store_true', help='CI only: research has a separate required job')
    parser.add_argument('--ci', action='store_true', help='Use the complete pull request diff')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args(argv)
    profiles = set(args.profile)
    if len(profiles) > 1 and profiles & {'platform', 'optional', 'cuda', 'full'}:
        parser.error('platform, optional, cuda and full are standalone profiles')
    if args.omit_research and profiles not in ({'core'}, {'full'}):
        parser.error('--omit-research only applies to core or full')
    if 'cuda' in profiles:
        os.environ['MAXCOVER_TEST_CUDA'] = '1'
    os.chdir(ROOT)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    try:
        changes = ci_groups() if args.ci else None
        # A failed or conservative PR classification must match full discovery,
        # including optional cases and their normal dependency checks.
        if 'core' in profiles and changes == GROUPS:
            profiles = {'full'}
        modules = {p.stem for p in (ROOT / 'tests').glob('test*.py')}
        targets, owners = choose_modules(modules, profiles, changes, args.omit_research)
        if changes and profiles == {'research'} and not changes & RESEARCH_GROUPS:
            print(f'No research changes in this PR: {sorted(changes)}')
            return 0
        cases = load_cases(ROOT, targets, 'full' in profiles)
        if args.omit_research:
            cases = [case for case in cases if not is_research(case.id())]
        chosen = select_cases(cases, profiles)
        if not chosen:
            raise ValueError('no tests selected')
        if owners:
            validate_research_registration(ROOT, chosen, None if owners == set(RESEARCH_MODULES) else owners)
        if not args.list:
            needed = [path for path, users in REFERENCE_INPUTS.items() if users & targets]
            restored = restore_reference_configs(ROOT, needed)
            if restored:
                print(f'Restored missing local reference configs: {", ".join(restored)}')
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f'Profile {"+".join(sorted(profiles))}: {len(chosen)} tests; research={sorted(owners)}', flush=True)
    if args.list:
        print('\n'.join(case.id() for case in chosen))
        return 0
    required = {case.id() for case in chosen if is_research(case.id())
                or profiles & {'optional', 'cuda', 'rust'}}
    result = unittest.TextTestRunner(verbosity=2, resultclass=ExecutionResult).run(unittest.TestSuite(chosen))
    if not execution_succeeded(result, required):
        return 1
    if not args.tests_only:
        return subprocess.call([sys.executable, '-m', 'mypy'], cwd=ROOT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
