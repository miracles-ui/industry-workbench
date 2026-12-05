import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

check=load('check_package');schema=load('validate_example')

class PackageChecks(unittest.TestCase):
    def test_current_package(self):self.assertEqual(check.check_root(ROOT),[])
    def test_token_rejected_without_disclosing_value(self):
        token='gh'+'p_'+'A'*30;result=check.inspect_text('notes.md',token)
        self.assertTrue(result);self.assertNotIn(token,json.dumps(result));self.assertEqual(result[0]['kind'],'access-token')
    def test_personal_machine_path_rejected(self):
        path='/'+'Users'+'/'+'synthetic-user'+'/Documents/notes'
        self.assertTrue(check.inspect_text('notes.md',path))
    def test_private_keyword_rejected(self):
        value='private'+'-synthetic'+'-marker';result=check.inspect_text('notes.md',value,[value])
        self.assertEqual(result[0]['kind'],'private-term');self.assertNotIn(value,json.dumps(result))
    def test_sensitive_filename_masked(self):
        marker='private'+'-name';result=check.inspect_text(marker+'.md','',[marker])
        self.assertEqual(result[0]['file'],'<sensitive-path>')
    def test_unlisted_file_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'release-files.json').write_text(json.dumps({'files':['release-files.json']}));(p/'extra.txt').write_text('unlisted')
            self.assertIn('file-outside-whitelist',[x['kind'] for x in check.check_root(p)])
    def test_missing_file_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'release-files.json').write_text(json.dumps({'files':['release-files.json','missing.md']}))
            self.assertIn('missing-whitelisted-file',[x['kind'] for x in check.check_root(p)])
    def test_unreadable_binary_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'release-files.json').write_text(json.dumps({'files':['release-files.json','asset.bin']}));(p/'asset.bin').write_bytes(bytes([255,254,0]))
            self.assertIn('unreadable-or-nontext-file',[x['kind'] for x in check.check_root(p)])
    def test_other_sensitive_patterns_block(self):
        samples={
            'windows-user-path':'C:'+chr(92)+'Users'+chr(92)+'synthetic',
            'private-network-url':'http://' + '.'.join(['192','168','9','8']),
            'bearer-value':'Bearer'+' '+'a'*24,
            'secret-assignment':'api_key'+' = '+repr('x'*24),
            'personal-cloud-link':'https://'+'www.'+'kdocs.cn'+'/l/'+'demo'*4,
            'identity-number-candidate':'1'*17+'X',
            'phone-number-candidate':'1'+'3'+'0'*9,
            'private-key-block':'-----BEGIN '+'PRIVATE KEY-----',
        }
        for kind,value in samples.items():
            with self.subTest(kind=kind):
                results=check.inspect_text('sample.md',value)
                self.assertIn(kind,[x['kind'] for x in results]);self.assertNotIn(value,json.dumps(results))
    def test_symlink_blocks_and_masks_private_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);marker='private'+'-synthetic';name=marker+'.md'
            (p/'release-files.json').write_text(json.dumps({'files':['release-files.json',name]}))
            try:(p/name).symlink_to(p/'absent-target')
            except OSError:self.skipTest('symlinks not supported by test environment')
            results=check.check_root(p,[marker]);self.assertIn('symlink-not-allowed',[x['kind'] for x in results]);self.assertNotIn(marker,json.dumps(results))

class ExampleChecks(unittest.TestCase):
    def setUp(self):self.data=json.loads((ROOT/'examples/fictional-data.json').read_text())
    def test_valid_example_and_dual_dimensions(self):
        counts,total=schema.validate(self.data);self.assertEqual(total,8);self.assertEqual(counts['cases'],2);self.assertEqual(len(self.data['cases'][0]['dimensions']),2)
    def test_legacy_six_tables_and_empty_extension(self):
        self.data.pop('practices')
        self.data['experiences'][0]['relatedIds'].remove('DEMO-PRA1')
        self.assertEqual(schema.validate(self.data)[1], 7)
        self.data['practices'] = []
        self.assertEqual(schema.validate(self.data)[0]['practices'], 0)

    def test_note_requires_an_action(self):
        self.data['practices'][0]['points'] = []
        with self.assertRaises(ValueError):
            schema.validate(self.data)

    def test_duplicate_id_blocks(self):
        self.data['cases'][0]['id']=self.data['cases'][1]['id']
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_unknown_module_blocks(self):
        self.data['cases'][0]['modules']=['absent']
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_broken_reference_blocks(self):
        self.data['terms'][0]['relatedIds']=['missing']
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_fiction_cannot_become_verified(self):
        self.data['policies'][0]['verification']['state']='verified'
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_real_url_not_allowed_in_fixture(self):
        self.data['sources'][0]['sourceUrl']='https://example.com/real-source'
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_missing_sixth_table_blocks(self):
        self.data.pop('sources')
        with self.assertRaises(ValueError):schema.validate(self.data)
    def test_unknown_fields_survive_no_transform_validation(self):
        self.data['experiences'][0]['extraField']={'nested':['kept']};before=copy.deepcopy(self.data)
        schema.validate(self.data);self.assertEqual(self.data,before)

if __name__=='__main__':unittest.main()
