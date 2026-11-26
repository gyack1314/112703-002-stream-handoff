"""现场原始输入和 Linux 接口探测。"""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import socket


def device(args):
    address, name = args
    scene = load_scene()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3)
        client.connect(address)
        for event in scene['clients'][name]:
            if 'write_hex' in event:
                client.sendall(bytes.fromhex(event['write_hex']))
            else:
                print(client.recv(event['read_bytes']).hex(), flush=True)


def probe(scene, directory):
    address = str(directory / scene['address'])
    commands = scene['clients']['slow']
    part = bytes.fromhex(commands[0]['write_hex'])
    rest = bytes.fromhex(commands[1]['write_hex'])
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.settimeout(2)
        listener.bind(address)
        listener.listen()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(2)
            client.connect(address)
            server, _ = listener.accept()
            with server:
                server.settimeout(2)
                client.sendall(part)
                assert server.recv(16) == part
                client.sendall(rest)
                assert server.recv(16) == rest
                server.sendall(b'ok')
                assert client.recv(2) == b'ok'
    return {'观测': 'Unix 套接字真实分段收发', '分两次写入': [len(part), len(rest)]}


def load_scene():
    return json.loads(Path(__file__).with_name('field-session.json').read_text(encoding='utf-8'))


def main():
    if sys.argv[1:2] == ['device']:
        device(sys.argv[2:])
        return
    if sys.argv[1:] != ['--probe']:
        raise SystemExit('使用方式：python field_peer.py --probe 或 device [参数]')
    with TemporaryDirectory(prefix='obs-') as scratch:
        print(json.dumps(probe(load_scene(), Path(scratch)), ensure_ascii=False))


if __name__ == '__main__':
    main()
