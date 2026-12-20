"""Round-trip every generated message and both halves of each service."""
from pathlib import Path
import hashlib
from rclpy.serialization import serialize_message, deserialize_message
import drdds.msg
import drdds.srv

def verify(cls):
    message = cls()
    data = serialize_message(message)
    readback = deserialize_message(data, cls)
    if message != readback:
        raise RuntimeError(cls.__name__)
    print(cls.__name__, len(data), hashlib.sha256(data).hexdigest())

root=Path('src/drdds')
for path in sorted((root/'msg').glob('*.msg')):
    verify(getattr(drdds.msg, path.stem))
for path in sorted((root/'srv').glob('*.srv')):
    svc=getattr(drdds.srv, path.stem)
    verify(svc.Request)
    verify(svc.Response)
