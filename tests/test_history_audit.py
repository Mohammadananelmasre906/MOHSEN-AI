from scripts.qa_history_audit import inspect_blob


def test_real_env_file_is_rejected_but_example_is_allowed():
    assert "real environment file" in inspect_blob(".env", b"MOHSEN_API_TOKEN=example")
    assert inspect_blob(".env.example", b"MOHSEN_API_TOKEN=replace-with-a-long-random-secret") == []


def test_private_artifact_paths_are_rejected():
    assert "private data/model/credential artifact extension" in inspect_blob("weights/model.pt", b"binary")
    assert "private data or model directory" in inspect_blob("datasets/corpus.txt", b"text")


def test_known_secret_patterns_are_rejected():
    assert "possible credential/private-key material" in inspect_blob("config.txt", b"ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890")


def test_personal_contact_patterns_are_rejected():
    assert "possible personal email address" in inspect_blob("notes.txt", b"contact person@example.org") == False
    assert "possible personal email address" in inspect_blob("notes.txt", b"contact person@private-domain.test")


def test_privacy_policy_must_remain_empty():
    assert inspect_blob("سياسة الخصوصية.txt", b"") == []
    assert "owner-managed privacy policy is non-empty" in inspect_blob("سياسة الخصوصية.txt", b"filled by automation")
