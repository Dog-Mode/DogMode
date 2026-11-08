"""Verify private S3 settings and recovery using one disposable synthetic object."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import urllib.error
import urllib.request
import uuid


def main() -> None:
    """Check the selected account/bucket and remove only the smoke object's versions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--expected-account-id", required=True)
    parser.add_argument("--stack-name", required=True)
    args = parser.parse_args()

    def aws(*command: str) -> dict:
        result = subprocess.run(
            [
                "aws", *command, "--profile", args.profile, "--region", args.region,
                "--output", "json", "--no-cli-pager",
            ],
            capture_output=True, text=True, check=True, timeout=90,
        )
        return json.loads(result.stdout) if result.stdout.strip() else {}

    if aws("sts", "get-caller-identity")["Account"] != args.expected_account_id:
        raise RuntimeError("Wrong AWS account; no object writes attempted")
    stack = aws("cloudformation", "describe-stacks", "--stack-name", args.stack_name)["Stacks"][0]
    assert stack["StackStatus"] in {"CREATE_COMPLETE", "UPDATE_COMPLETE"}
    outputs = {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}
    bucket = outputs["BucketName"]
    scope = ("--bucket", bucket, "--expected-bucket-owner", args.expected_account_id)
    # S3 represents its original US East region with a null LocationConstraint.
    location = aws("s3api", "get-bucket-location", *scope)["LocationConstraint"] or "us-east-1"
    assert location == args.region
    public = aws("s3api", "get-public-access-block", *scope)["PublicAccessBlockConfiguration"]
    assert public == dict.fromkeys(
        ["BlockPublicAcls", "BlockPublicPolicy", "IgnorePublicAcls", "RestrictPublicBuckets"], True,
    )
    assert aws("s3api", "get-bucket-policy-status", *scope)["PolicyStatus"]["IsPublic"] is False
    ownership = aws("s3api", "get-bucket-ownership-controls", *scope)["OwnershipControls"]
    assert ownership["Rules"] == [{"ObjectOwnership": "BucketOwnerEnforced"}]
    encryption = aws("s3api", "get-bucket-encryption", *scope)["ServerSideEncryptionConfiguration"]
    assert encryption["Rules"][0]["ApplyServerSideEncryptionByDefault"] == {"SSEAlgorithm": "AES256"}
    assert aws("s3api", "get-bucket-versioning", *scope)["Status"] == "Enabled"
    rules = aws("s3api", "get-bucket-lifecycle-configuration", *scope)["Rules"]
    assert len(rules) == 1 and rules[0]["Status"] == "Enabled"
    assert rules[0]["AbortIncompleteMultipartUpload"] == {"DaysAfterInitiation": 7}
    assert not any("Expiration" in key or "Transition" in key for key in rules[0])
    for operation, expected in [
        ("get-bucket-cors", "NoSuchCORSConfiguration"),
        ("get-bucket-website", "NoSuchWebsiteConfiguration"),
    ]:
        try:
            aws("s3api", operation, *scope)
            raise AssertionError("Unexpected browser/website configuration")
        except subprocess.CalledProcessError as error:
            assert expected in error.stderr
            print(operation, "rejected with expected", expected)
    policy = json.loads(aws("s3api", "get-bucket-policy", *scope)["Policy"])
    assert len(policy["Statement"]) == 1
    deny = policy["Statement"][0]
    assert deny["Effect"] == "Deny" and deny["Principal"] == "*" and deny["Action"] == "s3:*"
    assert set(deny["Resource"]) == {outputs["BucketArn"], outputs["BucketArn"] + "/*"}
    assert deny["Condition"] == {
        "Bool": {"aws:SecureTransport": "false", "aws:PrincipalIsAWSService": "false"},
    }
    print("PASS: private regional bucket, disabled ACLs, encryption, versioning and safe lifecycle.")

    key = "_verification/" + uuid.uuid4().hex + ".txt"
    resource = outputs["BucketArn"] + "/" + key
    # Principal '*' covers everyone; simulate the same deny conditions as an identity policy.
    simulated_deny = {name: value for name, value in deny.items() if name != "Principal"}
    policies = [
        {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": "s3:GetObject", "Resource": resource},
        ]},
        {"Version": "2012-10-17", "Statement": [simulated_deny]},
    ]
    for secure, expected in [("false", "explicitDeny"), ("true", "allowed")]:
        evaluation = aws("iam", "simulate-custom-policy", "--cli-input-json", json.dumps({
            "PolicyInputList": [json.dumps(p) for p in policies],
            "ActionNames": ["s3:GetObject"], "ResourceArns": [resource],
            "ContextEntries": [
                {
                    "ContextKeyName": "aws:SecureTransport", "ContextKeyType": "boolean",
                    "ContextKeyValues": [secure],
                },
                {
                    "ContextKeyName": "aws:PrincipalIsAWSService", "ContextKeyType": "boolean",
                    "ContextKeyValues": ["false"],
                },
            ],
        }))["EvaluationResults"][0]
        assert evaluation["EvalDecision"] == expected
    print("PASS: live policy denies non-service HTTP; no credentials sent over plaintext HTTP.")

    def versions() -> list[dict]:
        listing = aws("s3api", "list-object-versions", *scope, "--prefix", key)
        return [
            item for kind in ["Versions", "DeleteMarkers"] for item in listing.get(kind, [])
            if item["Key"] == key
        ]

    with tempfile.TemporaryDirectory(prefix="dogmode-s3-smoke-") as temporary:
        source = Path(temporary) / "input.txt"
        target = Path(temporary) / "output.txt"
        uploaded = []
        try:
            for body in [
                b"Synthetic S3 verification version one.\n", b"Synthetic S3 verification version two.\n",
            ]:
                source.write_bytes(body)
                response = aws("s3api", "put-object", *scope, "--key", key, "--body", str(source))
                assert response["ServerSideEncryption"] == "AES256"
                version = response["VersionId"]
                assert version != "null" and version not in uploaded
                uploaded.append(version)
                aws("s3api", "get-object", *scope, "--key", key, str(target))
                assert target.read_bytes() == body
            url = "https://" + outputs["BucketRegionalDomainName"] + "/" + key
            try:
                with urllib.request.urlopen(url, timeout=20):
                    raise AssertionError("Anonymous object read unexpectedly succeeded")
            except urllib.error.HTTPError as error:
                print("Anonymous read rejected with HTTP", error.code)
                assert error.code == 403 and error.headers.get("x-amz-request-id")
                error.close()
            marker = aws("s3api", "delete-object", *scope, "--key", key)
            assert marker["DeleteMarker"] and marker["VersionId"] not in uploaded
            latest = next(item for item in versions() if item["IsLatest"])
            assert latest["VersionId"] == marker["VersionId"]
            try:
                aws("s3api", "head-object", *scope, "--key", key)
                raise AssertionError("Latest object remained visible after its delete marker")
            except subprocess.CalledProcessError as error:
                assert "(404)" in error.stderr
                print("Latest object hidden with expected HTTP 404")
            aws("s3api", "get-object", *scope, "--key", key, "--version-id", uploaded[0], str(target))
            assert target.read_bytes() == b"Synthetic S3 verification version one.\n"
            print("PASS: encrypted uploads/downloads, distinct versions and older-version recovery after deletion.")
        finally:
            for item in versions():
                aws("s3api", "delete-object", *scope, "--key", key, "--version-id", item["VersionId"])
            assert not versions()
            print("Removed only the synthetic object's versions and delete marker.")


if __name__ == "__main__":
    main()
