import shutil
import tempfile
from pathlib import Path
from typing import Optional

from .errors import FileIOError
from .logger import get_logger

logger = get_logger(__name__)


def read_file(file_path: Path, encoding: str = "utf-8") -> str:
    """
    Read file contents

    Args:
        file_path: Path to file
        encoding: File encoding

    Returns:
        File contents as string

    Raises:
        FileIOError: If file cannot be read
    """
    try:
        return file_path.read_text(encoding=encoding)
    except Exception as e:
        raise FileIOError(f"Failed to read file {file_path}: {str(e)}") from e


def write_file(file_path: Path, content: str, encoding: str = "utf-8") -> None:
    """
    Write content to file

    Args:
        file_path: Path to file
        content: Content to write
        encoding: File encoding

    Raises:
        FileIOError: If file cannot be written
    """
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding=encoding)
        logger.debug(f"Written file: {file_path}")
    except Exception as e:
        raise FileIOError(f"Failed to write file {file_path}: {str(e)}") from e


def ensure_dir(directory: Path) -> Path:
    """
    Ensure directory exists, create if it doesn't

    Args:
        directory: Directory path

    Returns:
        Directory path

    Raises:
        FileIOError: If directory cannot be created
    """
    try:
        directory.mkdir(parents=True, exist_ok=True)
        return directory
    except Exception as e:
        raise FileIOError(f"Failed to create directory {directory}: {str(e)}") from e


def create_temp_dir(prefix: str = "prompthdl_") -> Path:
    """
    Create temporary directory

    Args:
        prefix: Directory name prefix

    Returns:
        Path to temporary directory
    """
    temp_dir = Path(tempfile.mkdtemp(prefix=prefix))
    logger.debug(f"Created temporary directory: {temp_dir}")
    return temp_dir


def cleanup_temp_dir(temp_dir: Path) -> None:
    """
    Remove temporary directory and contents

    Args:
        temp_dir: Path to temporary directory
    """
    try:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
            logger.debug(f"Cleaned up temporary directory: {temp_dir}")
    except Exception as e:
        logger.warning(f"Failed to cleanup temporary directory {temp_dir}: {str(e)}")


def copy_file(src: Path, dst: Path) -> None:
    """
    Copy file from source to destination

    Args:
        src: Source file path
        dst: Destination file path

    Raises:
        FileIOError: If file cannot be copied
    """
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        logger.debug(f"Copied file: {src} -> {dst}")
    except Exception as e:
        raise FileIOError(f"Failed to copy file {src} to {dst}: {str(e)}") from e


def move_file(src: Path, dst: Path) -> None:
    """
    Move file from source to destination

    Args:
        src: Source file path
        dst: Destination file path

    Raises:
        FileIOError: If file cannot be moved
    """
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        logger.debug(f"Moved file: {src} -> {dst}")
    except Exception as e:
        raise FileIOError(f"Failed to move file {src} to {dst}: {str(e)}") from e


def delete_file(file_path: Path) -> None:
    """
    Delete file if it exists

    Args:
        file_path: Path to file
    """
    try:
        if file_path.exists():
            file_path.unlink()
            logger.debug(f"Deleted file: {file_path}")
    except Exception as e:
        logger.warning(f"Failed to delete file {file_path}: {str(e)}")


def list_files(directory: Path, pattern: str = "*") -> list[Path]:
    """
    List files in directory matching pattern

    Args:
        directory: Directory path
        pattern: Glob pattern

    Returns:
        List of matching file paths
    """
    try:
        return sorted(directory.glob(pattern))
    except Exception as e:
        logger.warning(f"Failed to list files in {directory}: {str(e)}")
        return []


def get_unique_filename(base_path: Path, extension: str = "") -> Path:
    """
    Get unique filename by appending counter if file exists

    Args:
        base_path: Base file path
        extension: File extension (including dot)

    Returns:
        Unique file path
    """
    if not base_path.exists():
        return base_path

    stem = base_path.stem
    parent = base_path.parent
    ext = extension or base_path.suffix

    counter = 1
    while True:
        new_path = parent / f"{stem}_{counter}{ext}"
        if not new_path.exists():
            return new_path
        counter += 1


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, "_")

    filename = filename.strip(". ")

    if not filename:
        filename = "unnamed"

    return filename
