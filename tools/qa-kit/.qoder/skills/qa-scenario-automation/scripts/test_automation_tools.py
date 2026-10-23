"""Offline positive/negative behaviour checks; no business service or credentials."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import api_scenarios as api
import data_catalog


CASE = '''## TC-001 固定对象查询
- 需求：FR-001
- 批次：B1
- 数据：S-01
- 依赖：D-01
- 步骤：
  1. 查询
- 预期（必查断言）：
  - A1（步骤1）：对象必须匹配
  - A2（步骤1）：值必须匹配
- 人工复核：不需要
- C1：已确认（离线测试fixture，2026-10-14）
'''


class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'qa').mkdir()
        (self.root / 'spec.md').write_text('FR-001 fixture only')
        (self.root / 'qa/cases.md').write_text(CASE)
        (self.root / 'qa/c2.md').write_text('Synthetic preflight and authorization fixture only')
        (self.root / 'qa/expected.json').write_text(json.dumps({'id': 'isolated-1', 'value': 'expected'}))
        (self.root / 'qa/instances.json').write_text(json.dumps({'TC-001': ['first', 'second']}))
        self.config = api.draft(self.root, 'qa/cases.md', ['B1'])
        self.config.update(state='ready', base_url='http://127.0.0.1:9',
                           target={'build': 'offline-fixture', 'environment': 'isolated-transport', 'validation_layer': 'mock'},
                           preflight={'ready': True, 'evidence': ['qa/c2.md']},
                           scope_authorization={'operation': 'read_only_query', 'evidence': 'qa/c2.md'},
                           instance_scope={'file': 'qa/instances.json', 'sha256': api.digest(self.root / 'qa/instances.json')})
        checks = [{'id': 'TC-001-' + aid, 'pointer': '/body/' + key,
                   'expected_source': {'file': 'qa/expected.json', 'sha256': api.digest(self.root / 'qa/expected.json'), 'pointer': '/' + key}}
                  for aid, key in [('A1', 'id'), ('A2', 'value')]]
        self.config['cases'][0]['requests'] = [dict(instance_id=i, method='POST', path='/query', body={'id':'isolated-1'}, query_env={}, checks=copy.deepcopy(checks)) for i in ['first', 'second']]
        self.manifest = {'schema_version': '1.0', 'manifest_id': 'offline-fixture-only',
                         'baseline': self.config['baseline'], 'scope': ['TC-001'],
                         'cases': [{'id': 'TC-001', 'expected_assertions': ['TC-001-A1','TC-001-A2'],
                                    'human_review': {'required': False}}]}

    def execute(self, responses):
        it = iter(responses)
        def send(*args):
            value = next(it)
            if isinstance(value, Exception):
                raise value
            return {'http_status':200, 'body':value}
        summary = api.execute(self.config, self.manifest, self.root / 'qa/runs/fixture', send=send)
        return summary, api.read(self.root / 'qa/runs/fixture/run.json')

    def test_all_instances_saved_and_mock_boundary(self):
        summary, run = self.execute([{'id':'isolated-1','value':'expected'}] * 2)
        self.assertTrue(summary['all_records_passed'])
        self.assertEqual(len(run['instances']), 2)
        self.assertEqual(run['validation_layer'], 'mock')
        self.assertFalse(run['cases'][0]['boundary']['real'])
        self.assertEqual(len(run['adapter']['script_sha256']),64)
        evidence=api.read(self.root/'qa/runs/fixture/evidence/TC-001-first.json')
        self.assertEqual(evidence['body'],{'id':'isolated-1'})
        self.assertEqual(evidence['checks'][0]['expected_source']['file'],'qa/expected.json')

    def test_last_success_does_not_hide_first_failure(self):
        summary, run = self.execute([{'id':'isolated-1','value':'wrong'}, {'id':'isolated-1','value':'expected'}])
        self.assertFalse(summary['all_records_passed'])
        self.assertEqual(summary['counts']['failed'], 1)
        self.assertEqual([i['checks'][1]['status'] for i in run['instances']], ['failed','passed'])

    def test_explicit_snapshot_reuse_keeps_all_instances_and_measures_calls(self):
        for request in self.config['cases'][0]['requests']:
            request['observation_group'] = 'same-query'
        summary, run = self.execute([{'id':'isolated-1','value':'expected'}])
        self.assertTrue(summary['all_records_passed'])
        self.assertEqual(len(run['instances']), 2)
        self.assertEqual(run['metrics']['requests_sent'], 1)
        self.assertEqual(run['metrics']['observations_reused'], 1)
        self.assertGreaterEqual(run['metrics']['execution_seconds'], 0)
        second = api.read(self.root/'qa/runs/fixture/evidence/TC-001-second.json')
        self.assertTrue(second['observation_reused'])

    def test_reuse_is_not_implicit_and_does_not_cross_runs(self):
        _, run = self.execute([{'id':'isolated-1','value':'expected'}] * 2)
        self.assertEqual(run['metrics']['requests_sent'], 2)
        for request in self.config['cases'][0]['requests']:
            request['observation_group'] = 'same-query'
        count = []
        def send(*args):
            count.append(args)
            return {'http_status':200,'body':{'id':'isolated-1','value':'expected'}}
        for name in ('second-run', 'third-run'):
            api.execute(self.config,self.manifest,self.root/'qa/runs'/name,send=send)
        self.assertEqual(len(count), 2)

    def test_reuse_with_different_input_rejected_before_execution(self):
        for request in self.config['cases'][0]['requests']:
            request['observation_group'] = 'same-query'
        self.config['cases'][0]['requests'][1]['body'] = {'id':'different'}
        with self.assertRaisesRegex(ValueError, '不同请求'):
            api.validate(self.config, self.manifest)

    def test_reused_failure_is_not_retried_or_hidden(self):
        for request in self.config['cases'][0]['requests']:
            request['observation_group'] = 'same-query'
        summary, run = self.execute([OSError('secret')])
        self.assertEqual(summary['counts']['blocked'], 1)
        self.assertEqual(run['metrics']['requests_sent'], 1)
        self.assertEqual(len(run['instances']), 2)

    def test_wrong_object_fails(self):
        summary, _ = self.execute([{'id':'other','value':'expected'}] * 2)
        self.assertEqual(summary['counts']['failed'], 1)

    def test_missing_response_key_fails(self):
        summary, _ = self.execute([{'id':'isolated-1'}] * 2)
        self.assertEqual(summary['counts']['failed'], 1)

    def test_network_exception_is_blocked_not_fake_pass(self):
        summary, _ = self.execute([OSError('secret=do-not-persist')] * 2)
        self.assertEqual(summary['counts']['blocked'], 1)
        self.assertNotIn('do-not-persist', (self.root/'qa/runs/fixture/evidence/TC-001-first.json').read_text())

    def test_missing_assertion_is_rejected_before_transport(self):
        self.config['cases'][0]['requests'][0]['checks'].pop()
        with self.assertRaisesRegex(ValueError, '必查断言'):
            api.validate(self.config, self.manifest)

    def test_removed_parameter_instance_rejected(self):
        self.config['cases'][0]['requests'].pop()
        with self.assertRaisesRegex(ValueError, '参数实例遗漏'):
            api.validate(self.config, self.manifest)

    def test_changed_source_hash_rejected(self):
        (self.root/'qa/expected.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, '预期数据哈希'):
            api.validate(self.config, self.manifest)

    def test_baseline_change_rejected(self):
        (self.root/'spec.md').write_text('new version')
        with self.assertRaisesRegex(ValueError, '规格/用例发生变化'):
            api.validate(self.config, self.manifest)

    def test_legacy_config_accepts_same_file_team_hash_and_preserves_manifest(self):
        self.config['baseline'] = {k: v.removeprefix('sha256:') for k, v in self.config['baseline'].items()}
        self.manifest['baseline'] = {k: 'sha256:' + v for k, v in self.config['baseline'].items()}
        original = copy.deepcopy(self.manifest)
        summary, run = self.execute([{'id':'isolated-1','value':'expected'}] * 2)
        self.assertTrue(summary['all_records_passed'])
        self.assertEqual(run['baseline'], original['baseline'])
        self.assertEqual(self.manifest, original)

    def test_wrong_manifest_digest_rejected_even_if_config_and_source_match(self):
        self.manifest['baseline'] = {**self.manifest['baseline'], 'spec': 'sha256:' + '0' * 64}
        with self.assertRaisesRegex(ValueError, '独立清单.*哈希'):
            api.validate(self.config, self.manifest)

    def test_malformed_digest_prefix_rejected(self):
        for prefix in ('sha256:sha256:', 'sha1:', 'SHA256:'):
            config = copy.deepcopy(self.config)
            config['baseline']['spec'] = prefix + self.config['baseline']['spec'].removeprefix('sha256:')
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, '规格/用例发生变化'):
                api.validate(config, self.manifest)

    def test_layer_must_be_explicit_not_inferred_from_http(self):
        self.config['target'].pop('validation_layer')
        with self.assertRaisesRegex(ValueError, '实际验证层级'):
            api.validate(self.config, self.manifest)

    def test_injected_transport_cannot_claim_environment_before_creating_output(self):
        self.config['target']['validation_layer'] = 'environment'
        output = self.root / 'qa/runs/fixture'
        with self.assertRaisesRegex(ValueError, '注入transport'):
            api.execute(self.config, self.manifest, output, send=lambda *args: None)
        self.assertFalse(output.exists())

    def test_declared_mock_http_and_role_versions_remain_mock(self):
        self.config['target']['versions'] = {'backend': 'fixture-be-v1'}
        # Patch the HTTP entry, but do not invoke any real network.
        with patch.object(api, 'transport', return_value={'http_status': 200, 'body': {'id':'isolated-1','value':'expected'}}) as send:
            api.execute(self.config, self.manifest, self.root / 'qa/runs/http-mock', send=send)
        run = api.read(self.root / 'qa/runs/http-mock/run.json')
        self.assertEqual(run['target']['versions'], {'backend': 'fixture-be-v1'})
        self.assertEqual(run['target']['validation_layer'], 'mock')
        self.assertEqual(run['validation_layer'], 'mock')
        self.assertEqual(run['adapter']['transport'], 'http')
        self.assertFalse(run['cases'][0]['boundary']['real'])

    def test_invalid_role_versions_rejected(self):
        self.config['target']['versions'] = {'unknown-role': 'fixture'}
        with self.assertRaisesRegex(ValueError, 'target.versions'):
            api.validate(self.config, self.manifest)

    def test_unconfirmed_cases_cannot_execute(self):
        p=self.root/'qa/cases.md';p.write_text(CASE.replace('已确认（离线测试fixture，2026-10-14）', '待确认'))
        self.config['baseline']['cases']=api.digest(p)
        self.manifest['baseline']=copy.deepcopy(self.config['baseline'])
        with self.assertRaisesRegex(ValueError, '实际C1'):
            api.validate(self.config, self.manifest)

    def test_human_review_cannot_be_removed_in_manifest(self):
        p=self.root/'qa/cases.md';p.write_text(CASE.replace('人工复核：不需要','人工复核：需要：独立源对象'))
        self.config['baseline']['cases']=api.digest(p)
        self.manifest['baseline']=copy.deepcopy(self.config['baseline'])
        with self.assertRaisesRegex(ValueError, '人工复核范围'):
            api.validate(self.config,self.manifest)

    def test_success_keeps_required_human_review_pending(self):
        p=self.root/'qa/cases.md';p.write_text(CASE.replace('人工复核：不需要','人工复核：需要：独立源对象'))
        self.config['baseline']['cases']=api.digest(p)
        self.manifest['baseline']=copy.deepcopy(self.config['baseline'])
        self.manifest['cases'][0]['human_review']={'required':True,'required_assertions':['TC-001-A1','TC-001-A2']}
        summary, run=self.execute([{'id':'isolated-1','value':'expected'}]*2)
        self.assertEqual(summary['counts']['pending_human'],1)
        self.assertEqual(run['cases'][0]['human_review']['reviewer'],'')

    def test_missing_preflight_and_unsafe_path_rejected(self):
        self.config['preflight']['ready']=False
        with self.assertRaisesRegex(ValueError,'预检证据'): api.validate(self.config,self.manifest)
        self.config['preflight']['ready']=True
        self.config['cases'][0]['requests'][0]['path']='//other-host/query'
        with self.assertRaisesRegex(ValueError,'查询路径'): api.validate(self.config,self.manifest)

    def test_missing_local_auth_does_not_call_network(self):
        self.config['headers_env']={'Authorization':'QA_TEST_ABSENT_TOKEN'}
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaisesRegex(ValueError,'认证/签名环境变量'): api.validate(self.config,self.manifest)

    def test_human_experience_case_cannot_become_http_test(self):
        p=self.root/'qa/cases.md';p.write_text(CASE.replace('- 批次：B1','- 批次：B1\n- 执行方式：人工'))
        self.config['baseline']['cases']=api.digest(p)
        self.manifest['baseline']=copy.deepcopy(self.config['baseline'])
        with self.assertRaisesRegex(ValueError,'人工主导用例'):api.validate(self.config,self.manifest)

    def test_http_redirect_is_not_followed(self):
        self.assertIsNone(api.NoRedirect().redirect_request(None,None,302,'redirect',{},'http://other'))

    def test_existing_run_not_overwritten(self):
        self.execute([{'id':'isolated-1','value':'expected'}]*2)
        with self.assertRaises(FileExistsError): self.execute([{'id':'isolated-1','value':'expected'}]*2)

    def test_fenced_example_is_not_a_real_case(self):
        self.assertEqual(list(api.definitions('```\n'+CASE+'```\n'+CASE)),['TC-001'])

    def test_boolean_is_not_integer_and_escaped_pointer(self):
        self.assertFalse(api.equal({'x':True},{'x':1}))
        self.assertEqual(api.pointer({'x/y':{'~a':[9]}},'/x~1y/~0a/0'),9)

    def test_secret_values_redacted(self):
        value=api.redact({'token':'secret-value','text':'seen secret-value'},['secret-value'])
        self.assertNotIn('secret-value',json.dumps(value))


class DataTests(unittest.TestCase):
    def test_synthetic_boundary_exact_and_expectation_not_computed(self):
        result=data_catalog.build({'schema_version':'1.0','samples':[{'instance_id':'unicode26','data_ref':'S-01',
            'input':{'name':{'$concat':[{'$repeat':{'text':'甲','count':24}},'😀','乙']}},
            'expected':{'display':'independent literal'},'expected_source':'confirmed-case-reference'}]})
        row=result['samples'][0]
        self.assertEqual(len(row['input']['name']),26)
        self.assertEqual(row['expected']['display'],'independent literal')
        self.assertFalse(row['live_readiness_verified'])

    def test_recipe_rejects_code_and_unbounded_strings(self):
        for value in [{'$eval':'print(1)'},{'$repeat':{'text':'甲','count':10001}},{'$repeat':{'text':'甲','count':True}}]:
            with self.assertRaises(ValueError): data_catalog.materialize(value)

    def test_missing_independent_expected_source_rejected(self):
        with self.assertRaisesRegex(ValueError,'独立预期来源'):
            data_catalog.build({'schema_version':'1.0','samples':[{'instance_id':'x','data_ref':'S-01','input':{},'expected':{}}]})


if __name__=='__main__':
    unittest.main()
