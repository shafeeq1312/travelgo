import boto3
from botocore.exceptions import ClientError


def get_dynamodb_resource(config):
    """Build a DynamoDB resource using boto3with IAM role credentials."""
    region = config.get('AWS_REGION', 'ap-south-1')
    return boto3.resource("dynamodb", region_name=region)


def _table_exists(dynamodb_client, table_name):
    try:
        dynamodb_client.describe_table(TableName=table_name)
        return True
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code == "ResourceNotFoundException":
            return False
        raise


def ensure_tables(dynamodb_resource, table_names):
    """Create required tables if they do not already exist."""
    client = dynamodb_resource.meta.client

    for table_name in table_names:
        if _table_exists(client, table_name):
            continue

        dynamodb_resource.create_table(
            TableName=table_name,
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )

    waiter = client.get_waiter("table_exists")
    for table_name in table_names:
        waiter.wait(TableName=table_name)