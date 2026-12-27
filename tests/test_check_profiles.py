"""Selection must preserve new tests and reject missing scientific coverage."""
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check
from check_profiles import RESEARCH_OWNERS, GROUPS, RESEARCH_MODULES, REQUIRED_RESEARCH, OPTIONAL_CASES, affected_groups

class NamedCase:
    def __init__(self, name): self.name = name
    def id(self): return self.name

class CheckProfilesTests(unittest.TestCase):
    def test_reference_restore_preserves_existing_files_and_rejects_missing_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                return subprocess.run(['git', '-C', str(root), *args], check=True,
                                      capture_output=True, text=True).stdout.strip()
            git('init', '-q')
            git('config', 'core.autocrlf', 'false')
            git('config', 'user.name', 'Config fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            original = {name: f'{{"fixture": {index}}}\n'.encode()
                        for index, name in enumerate(check.REFERENCE_CONFIG_PATHS)}
            for name, data in original.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
            git('add', '--', *original)
            git('commit', '-qm', 'Store frozen fixture inputs')
            revision = git('rev-parse', 'HEAD')
            git('rm', '--', *original)
            (root / '.gitignore').write_text('\n'.join(original) + '\n', encoding='utf-8')
            git('add', '.gitignore')
            git('commit', '-qm', 'Keep inputs outside the source tree')
            with patch.object(check, 'REFERENCE_CONFIG_REVISION', revision):
                self.assertEqual(check.restore_reference_configs(root), list(original))
                for name, data in original.items():
                    self.assertEqual((root / name).read_bytes(), data)
                self.assertEqual(git('status', '--porcelain'), '')
                first, second = [root / name for name in original]
                first.write_bytes(b'locally modified; must not be overwritten\n')
                second.unlink()
                self.assertEqual(check.restore_reference_configs(root), [check.REFERENCE_CONFIG_PATHS[1]])
                self.assertEqual(first.read_bytes(), b'locally modified; must not be overwritten\n')
                self.assertEqual(check.restore_reference_configs(root), [])
                second.unlink()
                with patch.object(check, 'REFERENCE_CONFIG_REVISION', '0' * 40):
                    with self.assertRaisesRegex(ValueError, 'complete clone'):
                        check.restore_reference_configs(root)
                self.assertFalse(second.exists())
                self.assertEqual(first.read_bytes(), b'locally modified; must not be overwritten\n')
                self.assertEqual(git('status', '--porcelain'), '')

    def test_module_growth_and_unknown_fallback(self):
        dashboard = {f'test_dashboard_view_{i}' for i in range(100)}
        modules = dashboard | {'test_unclassified', 'test_review_local', 'test_online_matching_research'}
        daily, _ = check.choose_modules(modules, {'core'})
        self.assertIn('test_unclassified', daily)
        self.assertFalse(daily & (modules - {'test_unclassified'}))
        self.assertEqual(check.choose_modules(modules, {'dashboard'})[0], dashboard)
        with patch.dict(RESEARCH_MODULES, {'new_study': ('test_new_study',)}):
            self.assertNotIn('test_new_study', check.choose_modules({'test_new_study'}, {'core'})[0])
            self.assertNotIn('test_new_study', check.choose_modules({'test_new_study'}, {'r5'})[0])

    def test_unrelated_import_failure_is_local_but_selected_failure_surfaces(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sys, 'path', sys.path.copy()):
            directory = Path(tmp) / 'tests'
            directory.mkdir()
            (directory/'test_dashboard_broken.py').write_text('raise ImportError("broken plugin")')
            (directory/'test_tiny.py').write_text(
                'import unittest\nclass T(unittest.TestCase):\n    def test_good(self): pass\n')
            try:
                self.assertEqual(len(check.load_cases(Path(tmp), {'test_tiny'})), 1)
                with self.assertRaisesRegex(ValueError, 'broken plugin'):
                    check.load_cases(Path(tmp), {'test_dashboard_broken'})
            finally:
                sys.modules.pop('test_tiny', None)

    def test_shared_fallback_and_mixed_changes(self):
        for path in ('src/maxcover/model.py', 'src/maxcover/algorithms.py', 'scripts/check.py',
                     'src/maxcover/_contract_csv.py', 'unknown.py'):
            self.assertEqual(affected_groups([path]), GROUPS)
        mixed = affected_groups(['analysis/r5_structure.py', 'scripts/review_local.py'])
        self.assertEqual(mixed, {'shared', 'r5', 'review'})
        self.assertTrue({'coverage', 'r5', 'accel'} <= affected_groups(['analysis/r2_design.py']))
        self.assertTrue({'coverage', 'r5'} <= affected_groups(['analysis/r3_counterexamples.py']))
        self.assertNotIn('rust', affected_groups(['src/maxcover/dashboard_ui/app.js']))

    def test_scoped_verification_rejects_missing_or_misplaced_tests(self):
        cases = [NamedCase(name) for name in REQUIRED_RESEARCH['r5']]
        check.validate_research_registration(ROOT, cases, {'r5'})
        with self.assertRaises(ValueError):
            check.validate_research_registration(ROOT, cases[1:], {'r5'})
        with patch.dict(RESEARCH_MODULES, {'r5': ('test_online_matching_research',)}):
            with self.assertRaises(ValueError):
                check.validate_research_registration(ROOT, cases, {'r5'})
        with patch.dict(RESEARCH_MODULES, {'online_matching': RESEARCH_MODULES['r5']}):
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                check.validate_research_registration(ROOT, cases)

    def test_missing_research_registration_and_missing_tests_fail(self):
        cases = [NamedCase(name) for names in REQUIRED_RESEARCH.values() for name in names]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'analysis').mkdir()
            for source, owners in RESEARCH_OWNERS.items():
                for filename in owners:
                    file = root / source / filename
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.touch()
            check.validate_research_registration(root, cases)
            study = root / 'independent_research/online_matching_recourse'
            archived = study / 'output/old-run/unregistered_snapshot.py'
            archived.parent.mkdir(parents=True)
            archived.touch()
            check.validate_research_registration(root, cases)
            unregistered = study / 'extension_20260925/new_solver.py'
            unregistered.touch()
            with self.assertRaisesRegex(ValueError, 'ownership'):
                check.validate_research_registration(root, cases)
            unregistered.unlink()
            with self.assertRaises(ValueError):
                check.validate_research_registration(root, [])
            with self.assertRaisesRegex(ValueError, 'required verification'):
                check.validate_research_registration(root, cases[1:])
            (root / 'analysis/r4.py').touch()
            with self.assertRaisesRegex(ValueError, 'ownership'):
                check.validate_research_registration(root, cases)

    def test_missing_ci_event_falls_back_to_every_extension(self):
        with patch.dict('os.environ', {'GITHUB_EVENT_NAME': 'pull_request', 'GITHUB_EVENT_PATH': 'missing-event'}):
            self.assertEqual(check.ci_groups(), GROUPS)

    def test_optional_targets_cannot_disappear(self):
        cases = [NamedCase(name) for name in sorted(OPTIONAL_CASES)]
        check.validate_optional(cases)
        for missing in range(len(cases)):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                check.validate_optional(cases[:missing] + cases[missing+1:])

    def test_class_skip_method_skip_and_expected_failure_are_not_success(self):
        class ClassSkip(unittest.TestCase):
            @classmethod
            def setUpClass(cls): raise unittest.SkipTest('missing prerequisite')
            def test_required(self): pass
        class MethodSkip(unittest.TestCase):
            def test_required(self): self.skipTest('missing prerequisite')
        class ExpectedFailure(unittest.TestCase):
            @unittest.expectedFailure
            def test_required(self): self.fail('verification did not pass')
        for cls in (ClassSkip, MethodSkip, ExpectedFailure):
            case = cls('test_required')
            result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=check.ExecutionResult).run(unittest.TestSuite([case]))
            with self.subTest(case=cls.__name__):
                self.assertFalse(check.execution_succeeded(result, {case.id()}))
