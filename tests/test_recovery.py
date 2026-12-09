import unittest
from pathlib import Path


class LocalRecoveryReliabilityTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.source = (root / "stickmotion" / "studio_ui" / "index.html").read_text(encoding="utf-8")

    def test_new_projects_receive_stable_identity(self):
        new_project = self.source.split("function newProject(", 1)[1].split("project=newProject()", 1)[0]
        self.assertIn('project_id:makeId("project")', new_project)
        self.assertIn('if(data.project_id===undefined)data.project_id=makeId("project")', self.source)

    def test_project_identity_is_validated_without_changing_schema_version(self):
        self.assertIn('SCHEMA = "animeforge.drawing-project", VERSION = 1', self.source)
        self.assertIn('typeof data.project_id!=="string"||!data.project_id||data.project_id.length>128', self.source)

    def test_recovery_uses_versioned_envelope_and_save_time(self):
        self.assertIn('const RECOVERY_FORMAT = "animeforge.local-recovery"', self.source)
        self.assertIn('format:RECOVERY_FORMAT,version:1,saved_at:new Date().toISOString(),project', self.source)
        self.assertIn('parsed.format===RECOVERY_FORMAT&&parsed.version===1&&parsed.project', self.source)

    def test_oversized_draft_keeps_previous_backup_and_records_failure(self):
        persist = self.source.split("function persistLocalDraft()", 1)[1].split("function scheduleAutosave()", 1)[0]
        self.assertIn('raw.length>RECOVERY_LIMIT_CHARS', persist)
        self.assertIn('localStorage.setItem(RECOVERY_STATUS_KEY,JSON.stringify(failure))', persist)
        self.assertIn('hasPrevious?"Too large · older backup retained"', persist)
        too_large_branch = persist.split('if(raw.length>RECOVERY_LIMIT_CHARS)', 1)[1].split('\n      }', 1)[0]
        self.assertNotIn('localStorage.removeItem(RECOVERY_KEY)', too_large_branch)
        self.assertNotIn('localStorage.setItem(RECOVERY_KEY,raw)', too_large_branch)

    def test_recovery_reads_old_raw_project_entries(self):
        self.assertIn('saved_at:parsed?.updated_at||null,legacy:true', self.source)
        self.assertIn('if(record.legacy)', self.source)

    def test_recovery_prompt_exposes_project_name_and_save_time(self):
        self.assertIn('recoveryDate(savedAt)', self.source)
        self.assertIn('different, older project', self.source)
        self.assertIn('earlier local backup', self.source)
        self.assertIn('Its project identity is unknown', self.source)

    def test_successful_recovery_clears_previous_failure_marker(self):
        persist = self.source.split("function persistLocalDraft()", 1)[1].split("function scheduleAutosave()", 1)[0]
        self.assertIn('localStorage.removeItem(RECOVERY_STATUS_KEY)', persist)

    def test_save_project_does_not_claim_backup_success_when_recovery_fails(self):
        save = self.source.split('function saveProject()', 1)[1].split('$!("projectName")', 1)[0]
        self.assertIn('const recovered=persistLocalDraft()', save)
        self.assertIn('if(recovered)', save)
        self.assertNotIn('Project downloaded · local backup kept', save)


if __name__ == "__main__":
    unittest.main()
