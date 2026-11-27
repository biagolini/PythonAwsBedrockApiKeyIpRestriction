"""
Calls the Amazon Bedrock Converse API authenticated only with a long-term
Amazon Bedrock API key (no IAM access key, profile, or SSO session is used).

Usage:
    python hello_with_long_term_key.py [language]

The key is read from AWS_BEDROCK_LONG_TERM_KEY, loaded from .env.
"""

import os
import sys

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Make sure no other credential source can be used by mistake.
for var in ("AWS_PROFILE", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
    os.environ.pop(var, None)

load_dotenv()

language = sys.argv[1] if len(sys.argv) > 1 else "Japanese"
region = os.getenv("AWS_REGION", "us-east-1")
model_id = os.getenv("MODEL_ID", "us.amazon.nova-micro-v1:0")

key = os.getenv("AWS_BEDROCK_LONG_TERM_KEY", "")
if not key.startswith("ABSK"):
    sys.exit("AWS_BEDROCK_LONG_TERM_KEY is missing or is not a long-term key (it starts with ABSK). Set it in .env.")

# The AWS SDKs send AWS_BEARER_TOKEN_BEDROCK as a bearer token for Bedrock requests.
os.environ["AWS_BEARER_TOKEN_BEDROCK"] = key
client = boto3.client("bedrock-runtime", region_name=region)

try:
    response = client.converse(
        modelId=model_id,
        messages=[
            {
                "role": "user",
                "content": [
                    {"text": f"How do you say hello in {language}? Answer in one short line."}
                ],
            }
        ],
        inferenceConfig={"maxTokens": 50, "temperature": 0},
    )
    print("OK (long-term key):", response["output"]["message"]["content"][0]["text"].strip())
except ClientError as e:
    error = e.response["Error"]
    print(f"FAILED (long-term key): {error['Code']}: {error['Message']}")
    sys.exit(1)
