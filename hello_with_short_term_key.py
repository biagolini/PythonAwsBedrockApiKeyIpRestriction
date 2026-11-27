"""
Generates a short-term Amazon Bedrock API key from an IAM role and calls the
Converse API authenticated only with that key.

The role must already exist (created in the IAM console). The script only needs
its name: it looks up your account ID with AWS STS and builds the role ARN.

Usage:
    python hello_with_short_term_key.py [language] [--save] [--reuse]

    --save   also write the generated key to .short-term-key (git-ignored)
    --reuse  skip the generation and use the key saved in .short-term-key

The default AWS credentials (for example AWS_PROFILE) are used only to look up the
account ID and to assume the role. The Bedrock call itself uses only the key.
"""

import argparse
import datetime
import os
import sys

import boto3
from aws_bedrock_token_generator import provide_token
from botocore.credentials import Credentials, CredentialProvider
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser(description="Say hello using a short-term Bedrock API key.")
parser.add_argument("language", nargs="?", default="Japanese")
parser.add_argument("--save", action="store_true", help="write the generated key to .short-term-key")
parser.add_argument("--reuse", action="store_true", help="use the key saved in .short-term-key")
args = parser.parse_args()

region = os.getenv("AWS_REGION", "us-east-1")
model_id = os.getenv("MODEL_ID", "us.amazon.nova-micro-v1:0")
role_name = os.getenv("SHORT_TERM_ROLE_NAME", "BedrockShortKeyDemoRole")
KEY_FILE = ".short-term-key"

if args.reuse:
    with open(KEY_FILE) as f:
        key = f.read().strip()
else:
    # 1. Build the role ARN from the role name and the account ID
    sts = boto3.client("sts", region_name=region)
    account_id = sts.get_caller_identity()["Account"]
    role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"

    # 2. Assume the role. The short-term key carries the permissions of this session.
    credentials = sts.assume_role(
        RoleArn=role_arn,
        RoleSessionName="bedrock-short-term-key",
        DurationSeconds=3600,
    )["Credentials"]

    class AssumedRoleProvider(CredentialProvider):
        METHOD = "assumed-role"

        def load(self):
            return Credentials(
                credentials["AccessKeyId"],
                credentials["SecretAccessKey"],
                credentials["SessionToken"],
            )

    # 3. Generate the key locally (a pre-signed request, nothing is created in IAM)
    key = provide_token(
        region=region,
        aws_credentials_provider=AssumedRoleProvider(),
        expiry=datetime.timedelta(hours=1),
    )
    if args.save:
        with open(KEY_FILE, "w") as f:
            f.write(key)

# From here on, only the key is used: remove every other credential source.
for var in ("AWS_PROFILE", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
    os.environ.pop(var, None)

os.environ["AWS_BEARER_TOKEN_BEDROCK"] = key
client = boto3.session.Session().client("bedrock-runtime", region_name=region)

try:
    response = client.converse(
        modelId=model_id,
        messages=[
            {
                "role": "user",
                "content": [
                    {"text": f"How do you say hello in {args.language}? Answer in one short line."}
                ],
            }
        ],
        inferenceConfig={"maxTokens": 50, "temperature": 0},
    )
    print("OK (short-term key):", response["output"]["message"]["content"][0]["text"].strip())
except ClientError as e:
    error = e.response["Error"]
    print(f"FAILED (short-term key): {error['Code']}: {error['Message']}")
    sys.exit(1)
