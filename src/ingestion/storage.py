import io
from pathlib import Path
from typing import Optional


class LocalStorage:
    def __init__(self, root: str):
        self.root = Path(root)

    def write_text(self, relative_path: str, content: str) -> str:
        full_path = self.root / relative_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        return str(full_path)

    def read_text(self, relative_path: str) -> Optional[str]:
        full_path = self.root / relative_path
        if not full_path.exists():
            return None
        return full_path.read_text(encoding="utf-8")


class VolumeStorage:
    def __init__(self, volume_root: str, host: str, token: str):
        # Import aquí para poder usar LocalStorage sin tener el SDK configurado
        from databricks.sdk import WorkspaceClient

        self.volume_root = volume_root.rstrip("/")
        self.client = WorkspaceClient(host=host, token=token)

    def write_text(self, relative_path: str, content: str) -> str:
        full_path = f"{self.volume_root}/{relative_path}"
        data = io.BytesIO(content.encode("utf-8"))
        self.client.files.upload(full_path, data, overwrite=True)
        return full_path

    def read_text(self, relative_path: str) -> Optional[str]:
        from databricks.sdk.errors import NotFound

        full_path = f"{self.volume_root}/{relative_path}"
        try:
            response = self.client.files.download(full_path)
        except NotFound:
            return None
        return response.contents.read().decode("utf-8")