import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'validate_workflows.py'
spec = importlib.util.spec_from_file_location('validator', SCRIPT)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class ScaffoldValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = SCRIPT.parents[1]
        for name in ('2d', '3d', 'shared', 'workflows', 'tools', 'docs', 'porting', 'framework'):
            shutil.copytree(source / name, self.root / name, ignore=shutil.ignore_patterns(*validator.GENERATED_DIRS))
        for name in ('README.md', 'AGENTS.md', 'Launch-GameCore.cmd'):
            shutil.copy2(source / name, self.root / name)
        # Root README links to the desktop hub. Keep the link target in the
        # scaffold fixture without copying dependencies, builds or user media.
        (self.root / 'hub').mkdir()
        for document in ('README.md', 'ANIMATION.md'):
            shutil.copy2(source / 'hub' / document, self.root / 'hub' / document)

    def mutate_index(self, change):
        path = self.root / 'workflows/index.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        change(data)
        path.write_text(json.dumps(data), encoding='utf-8')

    def test_valid_scaffold(self):
        self.assertEqual(validator.validate(self.root), [])

    def test_generated_vision_runtime_docs_are_not_scaffold_source(self):
        for name in ('.venv-vision', '.model-cache'):
            generated = self.root / 'tools' / 'drawing-studio' / name
            generated.mkdir(parents=True)
            (generated / 'README.md').write_text('[Third party relative link](not-a-scaffold-file.md)')
        self.assertEqual(validator.validate(self.root), [])

    def test_missing_example(self):
        (self.root / 'workflows/phaser-to-godot/example.md').unlink()
        self.assertTrue(any('missing file' in e for e in validator.validate(self.root)))

    def test_duplicate_id(self):
        self.mutate_index(lambda d: d['workflows'].append(d['workflows'][0]))
        self.assertTrue(any('duplicate' in e for e in validator.validate(self.root)))

    def test_path_escape(self):
        self.mutate_index(lambda d: d['workflows'][0].update(guide='../outside.md'))
        self.assertTrue(any('inside repository' in e for e in validator.validate(self.root)))

    def test_invalid_status(self):
        self.mutate_index(lambda d: d['workflows'][0].update(status='verified'))
        self.assertTrue(any('invalid scaffold status' in e for e in validator.validate(self.root)))

    def test_missing_spec(self):
        self.mutate_index(lambda d: d['workflows'][0].update(specs=['docs/missing-spec.md']))
        self.assertTrue(any('.specs: missing file' in e for e in validator.validate(self.root)))

    def test_specs_must_be_list(self):
        self.mutate_index(lambda d: d['workflows'][0].update(specs='docs/README.md'))
        self.assertTrue(any('specs must be a path list' in e for e in validator.validate(self.root)))

    def test_bad_dimensions(self):
        self.mutate_index(lambda d: d['workflows'][0].update(dimensions=['4d']))
        self.assertTrue(any('dimensions' in e for e in validator.validate(self.root)))

    def test_broken_link(self):
        with (self.root / '2d/README.md').open('a') as f:
            f.write('\n[broken](missing.md)\n')
        self.assertTrue(any('broken local link' in e for e in validator.validate(self.root)))

    def test_invalid_utf8_reports_file_and_keeps_validating(self):
        (self.root / '2d/legacy.md').write_bytes(b'Heading \x97 text')
        (self.root / '3d/links.md').write_text('[broken](missing.md)', encoding='utf-8')
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report['status'], 'failed')
        self.assertIn(f"{Path('2d/legacy.md')}: invalid UTF-8 at byte 8", report['errors'])
        self.assertTrue(any('broken local link: missing.md' in e for e in report['errors']))

    def test_missing_workflow(self):
        # Drop a required workflow by id; the last entry may be an optional one.
        self.mutate_index(lambda d: d.update(workflows=[w for w in d['workflows'] if w['id'] != 'phaser-to-godot']))
        self.assertTrue(any('missing required' in e for e in validator.validate(self.root)))

    def test_cli_failure_returns_json_and_nonzero(self):
        (self.root / 'workflows/index.json').write_text('{')
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['status'], 'failed')

    def test_malformed_json(self):
        (self.root / 'workflows/index.json').write_text('{')
        self.assertTrue(validator.validate(self.root))


if __name__ == '__main__':
    unittest.main()
