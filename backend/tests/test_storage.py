from app.storage import DiskStorage


def test_saved_file_reads_back_from_its_tenant_and_hash_key(tmp_path):
    storage = DiskStorage(tmp_path)

    key = storage.save(7, "abc123", b"%PDF-1.7 bytes")

    assert key == "7/abc123"
    assert storage.read(key) == b"%PDF-1.7 bytes"
    assert (tmp_path / "7" / "abc123").read_bytes() == b"%PDF-1.7 bytes"
