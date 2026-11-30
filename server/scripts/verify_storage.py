"""Non-destructive production S3 check: private object, short SigV4 URL, expiry, deletion."""
import time
from uuid import uuid4
import httpx
from botocore.exceptions import ClientError
from app.services import s3
from app.config import settings

key=f'reports/release-check/{uuid4().hex}.pdf'
client=s3()
try:
    client.put_object(Bucket=settings.s3_bucket,Key=key,Body=b'%PDF-1.4\nrelease-check\n',
                      ContentType='application/pdf',ServerSideEncryption=settings.s3_sse)
    head=client.head_object(Bucket=settings.s3_bucket,Key=key)
    assert head['ServerSideEncryption']==settings.s3_sse
    direct=f'https://{settings.s3_bucket}.s3.{settings.s3_region}.amazonaws.com/{key}'
    assert httpx.get(direct,timeout=10).status_code==403
    url=client.generate_presigned_url('get_object',Params={'Bucket':settings.s3_bucket,'Key':key},ExpiresIn=1)
    assert httpx.get(url,timeout=10).status_code==200
    time.sleep(3)
    assert httpx.get(url,timeout=10).status_code==403
    print('Private upload, encryption, signed URL expiry: PASS')
finally:
    client.delete_object(Bucket=settings.s3_bucket,Key=key)
try:
    client.head_object(Bucket=settings.s3_bucket,Key=key)
except ClientError as exc:
    assert exc.response['Error']['ResponseMetadata']['HTTPStatusCode']==404
    print('Object deletion: PASS')
else:
    raise AssertionError('Object remained after deletion')
