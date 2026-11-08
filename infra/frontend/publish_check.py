"""Publish the first static hosting check and verify the actual Amplify HTTPS endpoint."""

import argparse
import http.client
import io
import json
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile


def main() -> None:
    """Deploy only to an empty branch, keeping temporary upload capabilities out of output."""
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
        raise RuntimeError("Wrong AWS account; no deployment attempted")
    stack = aws("cloudformation", "describe-stacks", "--stack-name", args.stack_name)["Stacks"][0]
    assert stack["StackStatus"] in {"CREATE_COMPLETE", "UPDATE_COMPLETE"}
    outputs = {item["OutputKey"]: item["OutputValue"] for item in stack["Outputs"]}
    scope = ("--app-id", outputs["AppId"], "--branch-name", outputs["BranchName"])
    app = aws("amplify", "get-app", "--app-id", outputs["AppId"])["app"]
    branch = aws("amplify", "get-branch", *scope)["branch"]
    assert app["platform"] == "WEB" and not app.get("repository")
    assert not app.get("iamServiceRoleArn") and not app.get("computeRoleArn")
    assert not app.get("environmentVariables") and not branch.get("environmentVariables")
    assert branch["stage"] == "DEVELOPMENT"
    assert not any(branch.get(name) for name in [
        "enableAutoBuild", "enablePerformanceMode", "enablePullRequestPreview",
    ])
    if aws("amplify", "list-jobs", *scope, "--max-results", "1")["jobSummaries"]:
        raise RuntimeError("Branch already has deployment history; refusing to replace frontend content")

    page = (Path(__file__).parent / "hosting-check" / "index.html").read_bytes()
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("index.html", page)
    deployment = aws("amplify", "create-deployment", *scope)
    job_id = deployment["jobId"]
    upload_url = deployment["zipUploadUrl"]
    parsed = urllib.parse.urlparse(upload_url)
    if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(".amazonaws.com"):
        raise RuntimeError("Unexpected deployment upload destination; URL withheld")
    del deployment
    try:
        request = urllib.request.Request(
            upload_url, data=archive.getvalue(), method="PUT",
            headers={"Content-Type": "application/zip"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            assert response.status == 200
    except (urllib.error.URLError, TimeoutError):
        print("Artifact upload failed; temporary signed URL withheld.")
        raise RuntimeError("Artifact upload failed; inspect the deployment job") from None
    del upload_url, request, parsed
    archive.close()
    aws("amplify", "start-deployment", *scope, "--job-id", job_id)
    print("Static setup deployment started; job", job_id, flush=True)
    deadline = time.monotonic() + 900
    last = None
    while time.monotonic() < deadline:
        status = aws("amplify", "get-job", *scope, "--job-id", job_id)["job"]["summary"]["status"]
        if status != last:
            print("Deployment:", status, flush=True)
            last = status
        if status == "SUCCEED":
            break
        if status in {"FAILED", "CANCELLED"}:
            raise RuntimeError("Hosting deployment ended with status " + status)
        time.sleep(5)
    else:
        raise RuntimeError("Hosting job has not completed; inspect its status before retrying")

    url = outputs["FrontendUrl"]
    parsed = urllib.parse.urlparse(url)
    assert parsed.scheme == "https" and parsed.hostname == outputs["BranchName"] + "." + app["defaultDomain"]
    for attempt in range(60):
        try:
            with urllib.request.urlopen(url, timeout=15) as response:
                assert response.status == 200 and response.read() == page
                assert response.headers.get_content_type() == "text/html"
                assert response.headers.get("X-Content-Type-Options") == "nosniff"
                assert response.headers.get("Referrer-Policy") == "no-referrer"
            break
        except (urllib.error.URLError, TimeoutError):
            print("HTTPS endpoint propagation pending; retry", attempt + 1, flush=True)
            time.sleep(5)
    else:
        raise RuntimeError("HTTPS endpoint could not be verified after deployment")
    connection = http.client.HTTPConnection(parsed.hostname, timeout=15)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        assert response.status in {301, 302, 307, 308}
        location = urllib.parse.urlparse(response.getheader("Location"))
        assert location.scheme == "https" and location.hostname == parsed.hostname
        response.read()
    finally:
        connection.close()
    print("PASS: actual job success, HTTPS certificate/content/headers and HTTP-to-HTTPS redirect.")
    print("Hosting URL:", url)


if __name__ == "__main__":
    main()
