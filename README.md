# Amazon Bedrock API Keys: Restricting and Revoking Long-Term and Short-Term Keys

**Author:** Carlos Biagolini-Jr.

**LinkedIn:** https://www.linkedin.com/in/biagolini/

**Medium:** https://medium.com/@biagolini

**Companion article:** https://medium.com/@biagolini/0fae268f434f

> **Didactic notice:** This project was developed as a practical example to accompany a blog post. The architecture decisions made here were chosen to meet an educational objective. They illustrate concepts clearly, not necessarily in the most production-ready way. Feel free to draw inspiration from these ideas, but remember to evaluate the limitations and constraints of your own business before adopting any of them. This project is released under the [MIT License](./LICENSE): you are free to copy, modify, and use it as you wish, but it comes with no warranties and the author takes no responsibility for its use in any environment.

## Overview

This project demonstrates how to restrict and revoke both types of [Amazon Bedrock API keys](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-permissions.html). A long-term key is authorized as the IAM user behind it. A short-term key is authorized as the IAM role session that signed it. Standard IAM conditions (`aws:SourceIp`, `aws:TokenIssueTime`, `bedrock:bearerTokenType`) control where and how each key can be used. All changes on the AWS side are made in the AWS console; the Python script only tests the keys.

The project includes:

- A script that calls the Converse API authenticated only with a long-term API key
- A script that assumes an IAM role, generates a short-term API key from that session, and calls the Converse API with it
- IAM policy examples to paste as inline policies in the IAM console

## Prerequisites

- AWS account with access to the AWS console (to generate the long-term key and manage IAM)
- AWS credentials configured in your terminal (for example `AWS_PROFILE`), used only to look up the account ID and assume the role for short-term keys
- Python 3.9+ installed
- Access to the model used by the scripts in the Amazon Bedrock console (default: `us.amazon.nova-micro-v1:0`)
- A long-term API key generated in the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/home#/api-keys)
- An IAM role created in the IAM console for short-term keys (default name `BedrockShortKeyDemoRole`), with the permissions in `policies/role-permissions.json`

## Setup

1. Clone this repository:

```bash
git clone https://github.com/biagolini/PythonAwsBedrockApiKeyIpRestriction.git
cd PythonAwsBedrockApiKeyIpRestriction
```

2. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy the example environment file and edit with your values:

```bash
cp .env.example .env
```

Edit `.env`:

```
AWS_REGION=us-east-1
MODEL_ID=us.amazon.nova-micro-v1:0
AWS_BEDROCK_LONG_TERM_KEY=<your-long-term-bedrock-api-key>
SHORT_TERM_ROLE_NAME=BedrockShortKeyDemoRole
```

## Usage

Call Bedrock with the long-term key:

```bash
python hello_with_long_term_key.py Japanese
```

Generate a short-term key from the role and call Bedrock with it. The script looks up your account ID, builds the role ARN from the role name, assumes the role, and generates the key:

```bash
python hello_with_short_term_key.py Japanese
```

Use `--save` to also write the generated key to `.short-term-key`, and `--reuse` to call Bedrock with that saved key instead of generating a new one. This is useful to test a key that was issued before an IAM change:

```bash
python hello_with_short_term_key.py Japanese --save
python hello_with_short_term_key.py Japanese --reuse
```

The scripts remove any other AWS credential source from their own process before calling Bedrock, so a successful call is authenticated only by the API key. On failure they print the AWS error code and message.

The files in `policies/` are meant to be pasted as inline policies in the IAM console, on the long-term key user or on the role used to generate short-term keys. Replace `<your-public-ip>`, `<your-account-id>` and `<utc-timestamp>` before using them. IAM changes are eventually consistent, so wait a few seconds before testing again.

## Project Structure

```
.
├── .env.example                       # Template for environment variables
├── .gitignore
├── requirements.txt                   # Python dependencies
├── hello_with_long_term_key.py        # Calls Converse using a long-term API key
├── hello_with_short_term_key.py       # Assumes a role, generates a short-term key, and calls Converse
├── policies/
│   ├── deny-outside-allowed-ip.json   # Denies requests from IPs outside the allowed list
│   ├── allow-only-from-ip.json        # Alternative: allows the actions only from the listed IPs
│   ├── deny-key-type.json             # Denies an API key type (LONG_TERM or SHORT_TERM)
│   ├── revoke-older-sessions.json     # Revokes role sessions issued before a timestamp
│   └── role-permissions.json          # Permissions of the role used for short-term keys
├── LICENSE
└── README.md
```

## Cleanup

Delete the resources created for the tests in the AWS console to avoid leaving active credentials in the account:

- The long-term key and its IAM user `BedrockAPIKey-<id>` (one user per generated key)
- The role created for the short-term key tests
- The local `.env` and `.short-term-key` files

## Contributing

Feel free to submit issues and pull requests.

## License

This project is open source and available under the [MIT License](LICENSE).
