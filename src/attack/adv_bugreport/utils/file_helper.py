import shutil
import os

def create_directory(path, force_remove=False):
    """
    Creates a directory at the specified path if it does not exist.
    If the directory already exists:
      - Raises a FileExistsError if force_remove is False.
      - Removes and recreates the directory if force_remove is True.
    
    :param path: Path of the directory to create.
    :param force_remove: Whether to forcefully remove the directory if it exists.
    :raises FileExistsError: If the directory already exists and force_remove is False.
    """
    if os.path.exists(path):
        if force_remove:
            shutil.rmtree(path)
        else:
            raise FileExistsError(f"The directory '{path}' already exists.")
    os.makedirs(path)
