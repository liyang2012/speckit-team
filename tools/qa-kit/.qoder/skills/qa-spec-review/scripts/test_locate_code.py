import tempfile
from pathlib import Path
import unittest
from locate_code import change_candidates,discover


class LocateCodeTests(unittest.TestCase):
    def test_exact_typed_requirement_and_related_bug_keep_all_parents(self):
        data={'commits':[
            {'id':'fixture-merge','message':'需求编号【1079765】 合并','parents':['a','b'],'files':[{'path':'web/page.ts','status':'M'}]},
            {'id':'fixture-long-id','message':'需求10797650','files':[]},
            {'id':'fixture-untyped','message':'1079765 or deadbeef1079765','files':[]},
            {'id':'fixture-bug','message':'缺陷编号【77】','files':[]}]}
        selected,unresolved=change_candidates(data,'1079765',['77'])
        self.assertEqual([c['id'] for c in selected],['fixture-merge','fixture-bug'])
        self.assertEqual(selected[0]['parents'],['a','b'])
        self.assertEqual(unresolved,['fixture-long-id','fixture-untyped'])

    def test_new_requirement_without_commit_locates_existing_api(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p=root/'Controller.java';p.write_text('class C {\n // pageLicense\n}\n')
            result=discover(root,['pageLicense'],indexed_files=[p])
            self.assertEqual(result['text_matches'][0]['file'],'Controller.java')
            self.assertEqual(result['text_matches'][0]['line'],2)
            self.assertFalse(result['deployment_verified'])

    def test_unrelated_commit_not_assigned_but_remains_visible(self):
        selected,unresolved=change_candidates({'commits':[{'id':'x','message':'unrelated','files':[]}]},'9',[])
        self.assertFalse(selected);self.assertEqual(unresolved,['x'])

    def test_rename_and_deleted_file_are_kept_without_fake_source_read(self):
        with tempfile.TemporaryDirectory() as directory:
            data={'commits':[{'id':'fixture','message':'req:9','files':[{'path':'new.java','old_path':'old.java','status':'R'},{'path':'gone.java','status':'D'}]}]}
            result=discover(directory,[],requirement='9',inventory=data)
            self.assertEqual({x['file'] for x in result['changed_file_candidates']},{'new.java','old.java','gone.java'})
            self.assertTrue(all(not x['source_read'] for x in result['changed_file_candidates']))

    def test_path_escape_in_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            data={'commits':[{'id':'fixture','message':'req9','files':[{'path':'../private'}]}]}
            with self.assertRaises(ValueError):discover(directory,[],requirement='9',inventory=data)

    def test_scope_limit_is_visible_not_full_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);paths=[]
            for i in range(3):
                p=root/(str(i)+'.java');p.write_text('needle');paths.append(p)
            result=discover(root,['needle'],max_files=1,indexed_files=paths)
            self.assertTrue(result['scope']['truncated']);self.assertEqual(result['scope']['files_scanned'],1)

    def test_symlink_outside_root_not_read(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);root=base/'root';root.mkdir();outside=base/'outside.java';outside.write_text('needle')
            link=root/'inside.java';link.symlink_to(outside)
            result=discover(root,['needle'],indexed_files=[link])
            self.assertFalse(result['text_matches']);self.assertTrue(result['scope']['skipped'])

    def test_duplicate_commit_ids_rejected(self):
        with self.assertRaises(ValueError):change_candidates({'commits':[{'id':'x'},{'id':'x'}]},'1',[])

    def test_developer_document_search_is_labelled_and_not_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p=root/'plan.md';p.write_text('pageLicense maps field')
            result=discover(root,['pageLicense'],kind='developer_document',indexed_files=[p])
            self.assertEqual(result['text_matches'][0]['evidence_kind'],'developer_document')

    def test_commit_payload_does_not_emit_unneeded_raw_patch(self):
        data={'commits':[{'id':'fixture','message':'req9','files':[{'path':'a.java','status':'M','patch':'secret-body'}]}]}
        selected,_=change_candidates(data,'9',[])
        self.assertNotIn('patch',selected[0]['files'][0])

    def test_original_export_commit_key_and_interval_diff_not_auto_attributed(self):
        with tempfile.TemporaryDirectory() as directory:
            data={'commits':[{'commit':'fixture-native-export','message':'req9','parents':['p']}],
                  'scope':{'history_complete':False,'next_skip':200},
                  'endpoint_diffs':{'base_to_head':[{'path':'unrelated.java','status':'M'}]}}
            result=discover(directory,[],requirement='9',inventory=data)
            self.assertEqual(result['commit_candidates'][0]['id'],'fixture-native-export')
            self.assertFalse(result['changed_file_candidates'])
            self.assertEqual(result['unattributed_changed_files'][0]['attribution'],'unverified')


if __name__=='__main__':unittest.main()
