import difflib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("tools.file_manager")


class SecurityError(Exception):
    """Raised when an operation attempts to breach workspace boundaries."""
    pass


class FileManager:
    """
    Handles all filesystem operations strictly within a designated workspace directory.
    Guarantees path containment to prevent directory traversal and unauthorized writes.
    """

    def __init__(self, workspace_root: Path, max_file_size_bytes: int = 1_000_000):
        self.workspace_root = workspace_root.resolve()
        self.max_file_size_bytes = max_file_size_bytes
        self.workspace_root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, rel_path: str) -> Path:
        """
        Resolves a path relative to workspace_root and verifies it stays within the boundary.
        """
        # Strip leading slashes to prevent absolute root escapes
        clean_rel = rel_path.lstrip("/\\")
        target = (self.workspace_root / clean_rel).resolve()
        
        try:
            target.relative_to(self.workspace_root)
        except ValueError:
            logger.error("Security violation: Path %s escapes workspace %s", rel_path, self.workspace_root)
            raise SecurityError(f"Access denied: Path '{rel_path}' resolves outside workspace.")

        return target

    def write_file(self, rel_path: str, content: str) -> Path:
        """Writes content to a file inside the workspace, creating parent directories as needed."""
        target = self._resolve_safe(rel_path)
        if len(content.encode("utf-8")) > self.max_file_size_bytes:
            raise ValueError(f"Content exceeds maximum allowable size of {self.max_file_size_bytes} bytes")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        logger.info("Wrote file: %s (%d chars)", target.relative_to(self.workspace_root), len(content))
        return target

    def read_file(self, rel_path: str) -> str:
        """Reads and returns text from a file inside the workspace."""
        target = self._resolve_safe(rel_path)
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")
        return target.read_text(encoding="utf-8")

    def file_exists(self, rel_path: str) -> bool:
        """Checks if a file exists inside the workspace."""
        try:
            target = self._resolve_safe(rel_path)
            return target.is_file()
        except SecurityError:
            return False

    def delete_file(self, rel_path: str) -> bool:
        """Deletes a file inside the workspace."""
        target = self._resolve_safe(rel_path)
        if target.is_file():
            target.unlink()
            logger.info("Deleted file: %s", target.relative_to(self.workspace_root))
            return True
        return False

    def list_files(self, sub_dir: str = "", exclude_dirs: Optional[List[str]] = None) -> List[str]:
        """Lists all files relative to workspace root."""
        excludes = set(exclude_dirs or [".git", ".venv", "__pycache__", ".pytest_cache"])
        base = self._resolve_safe(sub_dir) if sub_dir else self.workspace_root
        
        results: List[str] = []
        for path in base.rglob("*"):
            if path.is_file():
                # Check if any parent part matches exclude
                if any(part in excludes for part in path.parts):
                    continue
                results.append(str(path.relative_to(self.workspace_root)))
        results.sort()
        return results

    def get_tree(self) -> Dict[str, str]:
        """Returns a mapping of all project files and their contents (for context injection)."""
        files = self.list_files()
        tree: Dict[str, str] = {}
        for f in files:
            try:
                tree[f] = self.read_file(f)
            except Exception:
                pass
        return tree

    def apply_patch(self, rel_path: str, search_block: str, replace_block: str) -> Tuple[bool, str]:
        """
        Applies a precise search-and-replace patch to a file.
        Returns (success, message).
        """
        target = self._resolve_safe(rel_path)
        if not target.is_file():
            return False, f"File not found: {rel_path}"

        original = target.read_text(encoding="utf-8")
        if search_block not in original:
            return False, f"Target search block not found in {rel_path}"

        updated = original.replace(search_block, replace_block, 1)
        target.write_text(updated, encoding="utf-8")
        return True, f"Patch applied successfully to {rel_path}"
