"""Release Kit applicability is not independently verified evidence."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import store_readiness as sr
import store_operations as ops

CATALOG_RAW = (ROOT / 'integration/store-readiness/catalog_snapshot.json').read_bytes()
CATALOG = json.loads(CATALOG_RAW)
COND = {'account_deletion': 'accounts', 'ads_consent': 'ads',
        'billing_verification': 'in_app_purchases', 'fgs_declaration': 'foreground_service'}

class ApplicabilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.controls = sr.validate_catalog(CATALOG)
        self.manifest = {
            'release_kit_version': 1,
            'app': {'repository': 'test/Battery', 'application_id': 'test.battery'},
            'capabilities': {'accounts': True, 'ads': True, 'in_app_purchases': True,
                             'foreground_service': True, 'sensitive_permissions': True, 'cloud_sync': False},
            'gates': {row['manifest_gate']: {'status': 'NOT_VERIFIED', 'evidence': []}
                      for row in self.controls if row.get('manifest_gate')},
        }

    def project(self):
        raw = json.dumps(self.manifest).encode()
        (self.root / 'synthetic.json').write_bytes(raw)
        app = {'name': 'Synthetic', 'repository': 'test/Battery', 'source_sha': 'a' * 40,
               'manifest_blob_sha': sr.git_blob_sha(raw), 'manifest': 'synthetic.json'}
        return sr.project(app, self.root, self.controls)

    def test_mandatory_na(self):
        for gate in ('privacy_public', 'signed_release', 'physical_qa', 'play_console'):
            with self.subTest(gate=gate):
                self.manifest['gates'][gate]['status'] = 'NOT_APPLICABLE'
                self.assertEqual(self.project()['verdict'], 'INVALID_SOURCE')
                self.manifest['gates'][gate]['status'] = 'NOT_VERIFIED'

    def test_enabled_conditional_na(self):
        for gate in COND:
            with self.subTest(gate=gate):
                self.manifest['gates'][gate]['status'] = 'NOT_APPLICABLE'
                self.assertEqual(self.project()['verdict'], 'INVALID_SOURCE')
                self.manifest['gates'][gate]['status'] = 'NOT_VERIFIED'

    def test_missing_and_non_bool_capabilities(self):
        for cap in self.manifest['capabilities'].copy():
            with self.subTest(cap=cap):
                old = self.manifest['capabilities'].pop(cap)
                self.assertEqual(self.project()['verdict'], 'INVALID_SOURCE')
                self.manifest['capabilities'][cap] = 'false'
                self.assertEqual(self.project()['verdict'], 'INVALID_SOURCE')
                self.manifest['capabilities'][cap] = old

    def test_unknown_capability_is_rejected(self):
        self.manifest["capabilities"]["unknown"] = False
        self.assertEqual(self.project()["verdict"], "INVALID_SOURCE")

    def test_disabled_conditional_non_na(self):
        for gate, cap in COND.items():
            with self.subTest(cap=cap):
                self.manifest['capabilities'][cap] = False
                self.assertEqual(self.project()['verdict'], 'INVALID_SOURCE')
                self.manifest['capabilities'][cap] = True

    def test_valid_na_declared_only(self):
        for gate, cap in COND.items():
            self.manifest['capabilities'][cap] = False
            self.manifest['gates'][gate]['status'] = 'NOT_APPLICABLE'
        report = self.project()
        self.assertEqual(report['verdict'], 'NOT_STORE_READY')
        self.assertEqual(report['counts']['NOT_APPLICABLE'], 4)
        for row in report['controls']:
            if row['manifest_gate'] in COND:
                self.assertFalse(row['independently_verified'])
                self.assertEqual(row['declared_applicability_basis'],
                                 f"capabilities.{COND[row['manifest_gate']]}=false")

    def test_declared_pass_effective_blocker(self):
        self.manifest['gates']['privacy_public']['status'] = 'PASS'
        self.manifest['gates']['privacy_public']['evidence'] = ['synthetic']
        report = self.project()
        self.assertEqual(report['counts']['PASS'], 0)
        self.assertTrue(any('privacy_public: NOT_VERIFIED' in item for item in report['blockers']))
        self.assertFalse(report['store_certified'])

    def test_catalog_mapping(self):
        for value in (['malformed'], 'privacy_public'):
            modified = copy.deepcopy(CATALOG)
            mapped = [r for r in modified['controls'] if r.get('manifest_gate')]
            mapped[1]['manifest_gate'] = value if not isinstance(value, str) else mapped[0]['manifest_gate']
            with self.assertRaises(ValueError):
                sr.validate_catalog(modified)

    def test_handoff_rejects_mutually_consistent_false_na(self):
        directory = self.root / 'integration/store-readiness'
        directory.mkdir(parents=True)
        output = self.root / 'frontend/public/store-readiness'
        output.mkdir(parents=True)
        (directory / 'catalog_snapshot.json').write_bytes(CATALOG_RAW)
        catalog_blob = sr.git_blob_sha(CATALOG_RAW)
        for gate in ('privacy_public', 'account_deletion', 'ads_consent'):
            with self.subTest(gate=gate):
                self.manifest['gates'][gate]['status'] = 'NOT_VERIFIED'
                projected = self.project()
                self.assertEqual(projected['verdict'], 'NOT_STORE_READY')
                self.manifest['gates'][gate]['status'] = 'NOT_APPLICABLE'
                raw = json.dumps(self.manifest).encode()
                (directory / 'synthetic.json').write_bytes(raw)
                blob = sr.git_blob_sha(raw)
                app = {'name': 'Synthetic', 'repository': 'test/Battery', 'source_sha': 'a' * 40,
                       'manifest_blob_sha': blob, 'manifest': 'synthetic.json'}
                projected['manifest_git_blob_sha'] = blob
                projected['gates'][gate] = 'NOT_APPLICABLE'
                row = next(r for r in projected['controls'] if r['manifest_gate'] == gate)
                row['status'] = 'NOT_APPLICABLE'
                row['declared_status'] = 'NOT_APPLICABLE'
                projected['counts']['NOT_VERIFIED'] -= 1
                projected['counts']['NOT_APPLICABLE'] += 1
                projected['blockers'] = [b for b in projected['blockers']
                                         if not b.startswith(f'Release Kit gate {gate}:')]
                (directory / 'apps.json').write_text(json.dumps({
                    'schema_version': 1, 'catalog_blob_sha': catalog_blob, 'apps': [app]}))
                (output / 'reports.json').write_text(json.dumps({
                    'authority': 'ADVISORY_ONLY', 'release_authority': 'NONE',
                    'catalog_blob_sha': catalog_blob, 'apps': [projected]}))
                with self.assertRaisesRegex(ops.HandoffError, 'Invalid declared applicability'):
                    ops.build(self.root)
                self.manifest['gates'][gate]['status'] = 'NOT_VERIFIED'

if __name__ == '__main__':
    unittest.main()
