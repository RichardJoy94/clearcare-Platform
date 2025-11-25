#!/usr/bin/env python3
"""
Initialize MinIO bucket for development.
Creates the clearcare-uploads bucket if it doesn't exist.
"""
import boto3
import os
from botocore.exceptions import ClientError

# MinIO configuration
ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL", "http://localhost:9000")
ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID", "minioadmin")
SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
BUCKET_NAME = os.getenv("S3_BUCKET", "clearcare-uploads")
REGION = os.getenv("AWS_REGION", "us-east-1")

def create_bucket():
    """Create bucket if it doesn't exist."""
    s3_client = boto3.client(
        "s3",
        endpoint_url=ENDPOINT_URL,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY,
        region_name=REGION,
    )
    
    try:
        # Check if bucket exists
        s3_client.head_bucket(Bucket=BUCKET_NAME)
        print(f"[OK] Bucket '{BUCKET_NAME}' already exists")
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            try:
                # Create bucket
                s3_client.create_bucket(Bucket=BUCKET_NAME)
                print(f"[OK] Created bucket '{BUCKET_NAME}'")
                return True
            except ClientError as create_error:
                print(f"[ERROR] Failed to create bucket: {create_error}")
                return False
        else:
            print(f"[ERROR] Error checking bucket: {e}")
            return False

if __name__ == "__main__":
    print(f"Initializing MinIO bucket at {ENDPOINT_URL}")
    print(f"Bucket: {BUCKET_NAME}")
    success = create_bucket()
    exit(0 if success else 1)

