"""Canonical JSON and Ed25519. Private keys are generated at runtime only."""
import hashlib, json, time, uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, PublicFormat, NoEncryption
from cryptography.exceptions import InvalidSignature

def canonical(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(value): return hashlib.sha256(canonical(value)).hexdigest()
def keypair():
    private=Ed25519PrivateKey.generate(); return private.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()).hex(),private.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def sign(private,body): return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private)).sign(canonical(body)).hex()
def valid(public,body,signature):
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(signature),canonical(body)); return True
    except (ValueError,TypeError,InvalidSignature):return False

def envelope(private,actor,recipient,task,kind,payload,claimed=None):
    body={'actor':actor,'claimed':claimed or actor,'recipient':recipient,'task':task,'kind':kind,'payload':payload,'nonce':uuid.uuid4().hex,'timestamp':time.time()}
    return {'body':body,'signature':sign(private,body)}
