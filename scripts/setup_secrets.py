"""Create random service secrets once without printing values or replacing user settings."""

import secrets

import boto3


def setup():
    ssm = boto3.client("ssm")
    for key in ("webhook-secret", "replay-key"):
        try:
            ssm.put_parameter(
                Name="/panikaaval/telegram/" + key,
                Type="SecureString",
                Value=secrets.token_urlsafe(32),
                Overwrite=False,
            )
        except ssm.exceptions.ParameterAlreadyExists:
            continue


if __name__ == "__main__":
    setup()
