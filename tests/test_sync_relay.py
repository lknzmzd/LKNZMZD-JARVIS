import hashlib
import pytest
from device_sync import MAGIC, LIMIT, seal
from sync_relay import create_app
from relay_client import download, publish
import httpx

TOKEN="a"*64
AUTH={"Authorization":"Bearer "+TOKEN}
BODY={**AUTH,"Content-Type":"application/octet-stream","X-Expected-Digest":"empty"}


def bundle(value):
    return seal({"example":value},"test-only-long-transfer-passphrase")


def test_auth_cas_and_persistence(tmp_path):
    path=tmp_path/"relay.sqlite3"
    c=create_app(path,TOKEN).test_client()
    a,b=bundle("a"),bundle("b")
    assert c.get("/v1/status").status_code==401
    assert c.put("/v1/bundle",data=a,headers={}).status_code==401
    assert c.get("/v1/status",headers=AUTH).json=={"digest":None,"size":0}
    result=c.put("/v1/bundle",data=a,headers=BODY)
    da=hashlib.sha256(a).hexdigest()
    assert result.status_code==200 and result.json["digest"]==da
    assert c.put("/v1/bundle",data=b,headers=BODY).status_code==409
    assert c.get("/v1/bundle/"+da,headers=AUTH).data==a
    assert c.get("/v1/bundle/"+da,headers=AUTH).headers["Cache-Control"]=="no-store"
    assert c.put("/v1/bundle",data=b,headers={**BODY,"X-Expected-Digest":da}).status_code==200
    assert c.get("/v1/bundle/"+da,headers=AUTH).status_code==409
    new=create_app(path,TOKEN).test_client()
    db=hashlib.sha256(b).hexdigest()
    assert new.get("/v1/bundle/"+db,headers=AUTH).data==b


def test_bad_input_and_size(tmp_path):
    c=create_app(tmp_path/"relay.sqlite3",TOKEN).test_client()
    assert c.put("/v1/bundle",data=b"bad",headers=BODY).status_code==400
    assert c.put("/v1/bundle",data=MAGIC+b"x"*LIMIT,headers=BODY).status_code==413
    assert c.put("/v1/bundle",data=bundle("a"),headers={**BODY,"X-Expected-Digest":"bad"}).status_code==400
    assert c.get("/v1/status",headers=AUTH).json["digest"] is None
    with pytest.raises(ValueError):
        create_app(tmp_path/"other.sqlite3","weak")


def test_client_integrity():
    a=bundle("a")
    digest=hashlib.sha256(a).hexdigest()
    def handler(request):
        if request.method=="PUT":
            assert request.headers["X-Expected-Digest"]=="empty"
            assert request.content==a
            return httpx.Response(200,json={"digest":digest})
        return httpx.Response(200,content=a)
    with httpx.Client(base_url="http://127.0.0.1",transport=httpx.MockTransport(handler)) as client:
        assert publish(client,a,None)==digest
        assert download(client,digest)==a
        with pytest.raises(ValueError):
            download(client,"0"*64)
