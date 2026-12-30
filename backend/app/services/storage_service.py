from pathlib import Path, PurePosixPath

from app.config import (
    COURSE_MATERIAL_SIGNED_URL_EXPIRY,
    COURSE_MATERIAL_STORAGE_DIR,
    STORAGE_PROVIDER,
    TIGRIS_ACCESS_KEY_ID,
    TIGRIS_BUCKET,
    TIGRIS_ENDPOINT_URL,
    TIGRIS_REGION,
    TIGRIS_SECRET_ACCESS_KEY,
)


class StorageService:
    """Common storage interface for local filesystem and Tigris."""

    def __init__(
        self,
        local_root: Path | str | None = None,
    ):
        self.provider = STORAGE_PROVIDER
        self.local_root = Path(
            local_root
            if local_root is not None
            else COURSE_MATERIAL_STORAGE_DIR
        ).resolve()

        self._client = None

        if self.provider not in {"local", "tigris"}:
            raise RuntimeError(
                f"Unsupported storage provider: {self.provider}"
            )

        if self.provider == "tigris":
            required = {
                "TIGRIS_BUCKET": TIGRIS_BUCKET,
                "TIGRIS_ACCESS_KEY_ID": TIGRIS_ACCESS_KEY_ID,
                "TIGRIS_SECRET_ACCESS_KEY": TIGRIS_SECRET_ACCESS_KEY,
                "TIGRIS_ENDPOINT_URL": TIGRIS_ENDPOINT_URL,
            }

            missing = [
                name
                for name, value in required.items()
                if not value
            ]

            if missing:
                raise RuntimeError(
                    "Missing Tigris configuration: "
                    + ", ".join(missing)
                )

    def _get_client(self):
        if self._client is None:
            if self.provider != "tigris":
                raise RuntimeError(
                    "Tigris client requested for local storage"
                )

            import boto3
            from botocore.config import Config

            self._client = boto3.client(
                "s3",
                endpoint_url=TIGRIS_ENDPOINT_URL,
                region_name=TIGRIS_REGION,
                aws_access_key_id=TIGRIS_ACCESS_KEY_ID,
                aws_secret_access_key=TIGRIS_SECRET_ACCESS_KEY,
                config=Config(signature_version="s3v4"),
            )

        return self._client

    def _local_path(self, key: str) -> Path:
        relative = PurePosixPath(key)

        if (
            not key
            or relative.is_absolute()
            or ".." in relative.parts
            or "\\" in key
        ):
            raise ValueError("Invalid storage key")

        path = (
            self.local_root / Path(*relative.parts)
        ).resolve()

        if self.local_root not in path.parents:
            raise ValueError("Invalid storage location")

        return path

    def put_bytes(
        self,
        key: str,
        content: bytes,
        content_type: str,
    ) -> None:
        if self.provider == "local":
            path = self._local_path(key)
            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with path.open("xb") as destination:
                destination.write(content)

            return

        self._get_client().put_object(
            Bucket=TIGRIS_BUCKET,
            Key=key,
            Body=content,
            ContentType=content_type,
        )

    def get_bytes(self, key: str) -> bytes:
        if self.provider == "local":
            return self._local_path(key).read_bytes()

        response = self._get_client().get_object(
            Bucket=TIGRIS_BUCKET,
            Key=key,
        )

        return response["Body"].read()

    def delete_object(self, key: str) -> None:
        if self.provider == "local":
            self._local_path(key).unlink(missing_ok=True)
            return

        self._get_client().delete_object(
            Bucket=TIGRIS_BUCKET,
            Key=key,
        )

    def generate_download_url(
        self,
        key: str,
        expires_in: int = COURSE_MATERIAL_SIGNED_URL_EXPIRY,
    ) -> str | None:
        if self.provider == "local":
            return None

        return self._get_client().generate_presigned_url(
            "get_object",
            Params={
                "Bucket": TIGRIS_BUCKET,
                "Key": key,
            },
            ExpiresIn=expires_in,
        )

    def list_objects(
        self,
        prefix: str = "",
    ) -> list[dict]:
        if self.provider == "local":
            root = (
                self._local_path(prefix)
                if prefix
                else self.local_root
            )

            if not root.exists():
                return []

            files = (
                root.rglob("*")
                if root.is_dir()
                else [root]
            )

            return [
                {
                    "key": path.relative_to(
                        self.local_root
                    ).as_posix(),
                    "size": path.stat().st_size,
                }
                for path in files
                if path.is_file()
            ]

        client = self._get_client()
        paginator = client.get_paginator(
            "list_objects_v2"
        )

        objects = []

        for page in paginator.paginate(
            Bucket=TIGRIS_BUCKET,
            Prefix=prefix,
        ):
            for item in page.get("Contents", []):
                objects.append(
                    {
                        "key": item["Key"],
                        "size": item["Size"],
                    }
                )

        return objects

    def get_total_size(self) -> int:
        return sum(
            item["size"]
            for item in self.list_objects()
        )


def get_storage_service(
    local_root: Path | str | None = None,
) -> StorageService:
    return StorageService(local_root=local_root)
