"""Acesso ao bucket sem operações de exclusão ou overwrite."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv

GROUP_ID = 23473
GROUP = f"group_id={GROUP_ID}"


class Lake:
    def __init__(self, endpoint, key, secret, region, bucket):
        self.endpoint = endpoint
        self.key = key
        self.secret = secret
        self.region = region
        self.bucket = bucket
        self.s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=key,
            aws_secret_access_key=secret,
            region_name=region,
            config=Config(
                s3={"addressing_style": "path"},
                retries={"mode": "standard", "max_attempts": 4},
                connect_timeout=10,
                read_timeout=30,
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    @classmethod
    def from_env(cls):
        load_dotenv()
        credentials = [os.getenv(name) for name in ("S3_ACCESS_KEY", "S3_SECRET_KEY")]
        if not all(credentials):
            raise ValueError("Configure S3_ACCESS_KEY e S3_SECRET_KEY no ambiente.")
        return cls(
            os.getenv("S3_ENDPOINT", "https://lake-aulas-mackenzie.afonsolelis.tech"),
            *credentials,
            os.getenv("S3_REGION", "us-east-1"),
            os.getenv("S3_BUCKET", "tcg"),
        )

    def keys(self, prefix):
        for page in self.s3.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix
        ):
            yield from (obj["Key"] for obj in page.get("Contents", []))

    def exists(self, key):
        try:
            self.s3.head_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise
        return True

    def read(self, key):
        with self.s3.get_object(Bucket=self.bucket, Key=key)["Body"] as body:
            return body.read()

    def put_new(self, key, body, content_type="application/octet-stream"):
        if GROUP not in key.split("/"):
            raise ValueError(f"Escrita fora da partição {GROUP}: {key}")
        if self.exists(key):
            return False
        try:
            self.s3.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=body,
                ContentType=content_type,
                IfNoneMatch="*",
            )
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 412:
                return False
            raise
        return True

    def put_derived(self, key, body, content_type="application/octet-stream"):
        parts = key.split("/")
        if GROUP not in parts:
            raise ValueError(f"Escrita fora da partição {GROUP}: {key}")
        if parts[0] not in {"silver", "gold", "gold_turma"}:
            raise ValueError(f"Sobrescrita proibida fora das camadas derivadas: {key}")
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=body, ContentType=content_type)
        return True

    def uri(self, key):
        return f"s3://{self.bucket}/{key}"

    def configure_duckdb(self, connection):
        endpoint = urlsplit(self.endpoint)
        connection.execute("INSTALL httpfs")
        connection.execute("LOAD httpfs")
        connection.execute(
            """CREATE OR REPLACE TEMPORARY SECRET turma (
                TYPE s3, PROVIDER config, KEY_ID ?, SECRET ?, REGION ?, ENDPOINT ?,
                URL_STYLE 'path', USE_SSL ?, SCOPE ?
            )""",
            [self.key, self.secret, self.region, endpoint.netloc,
             endpoint.scheme == "https", self.uri("")],
        )
