from rre.memory import AuditMemory


def test_memory_can_save_load(tmp_path):
    memory = AuditMemory(case_id="x", original_question="q", report_text="r")
    memory.add_log("hello")
    path = tmp_path / "memory.json"
    memory.save_json(path)
    loaded = AuditMemory.load_json(path)
    assert loaded.case_id == "x"
    assert loaded.logs == ["hello"]
