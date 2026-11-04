import pytest
from pathlib import Path
from backend.tools.file_manager import FileManager, SecurityError


def test_file_manager_write_and_read(tmp_path: Path):
    fm = FileManager(tmp_path)
    fm.write_file("nested/dir/test.txt", "hello agent")
    assert fm.file_exists("nested/dir/test.txt")
    assert fm.read_file("nested/dir/test.txt") == "hello agent"


def test_file_manager_prevents_directory_traversal(tmp_path: Path):
    fm = FileManager(tmp_path)
    with pytest.raises(SecurityError):
        fm.write_file("../outside.txt", "malicious payload")

    with pytest.raises(SecurityError):
        fm.read_file("../../etc/passwd")


def test_file_manager_list_and_delete(tmp_path: Path):
    fm = FileManager(tmp_path)
    fm.write_file("a.py", "x = 1")
    fm.write_file("b.txt", "y = 2")
    files = fm.list_files()
    assert "a.py" in files
    assert "b.txt" in files

    assert fm.delete_file("a.py") is True
    assert fm.file_exists("a.py") is False


def test_file_manager_apply_patch(tmp_path: Path):
    fm = FileManager(tmp_path)
    fm.write_file("code.py", "def compute():\n    return 41\n")
    success, msg = fm.apply_patch("code.py", "return 41", "return 42")
    assert success is True
    assert "return 42" in fm.read_file("code.py")
