"""Loopback WebSocket load with ten senders and two viewers per meeting."""

import asyncio
import threading
import time
from contextlib import AsyncExitStack
from concurrent.futures import ThreadPoolExecutor

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve


FRAME = bytes(3200)  # 100 ms, 16 kHz, mono PCM16


class Traffic:
    def __init__(self):
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.frames = self.received = self.delivered = 0
        self.connections = 0
        self.started = None

    async def run(self):
        viewers = [[] for _ in range(10)]

        async def handler(socket):
            room, role = socket.request.path.split('/')[1:]
            audience = viewers[int(room)]
            if role == 'viewer':
                audience.append(socket)
                await socket.send('ready')
                await socket.wait_closed()
                return
            async for data in socket:
                if data != FRAME or len(audience) != 2:
                    raise ValueError('Invalid traffic frame or viewer count.')
                self.received += 1
                await asyncio.gather(*(viewer.send('caption') for viewer in audience))
                await socket.send('ok')

        async with serve(handler, '127.0.0.1', 0, compression=None) as server, AsyncExitStack() as stack:
            port = server.sockets[0].getsockname()[1]
            rooms = []
            for room in range(10):
                url = f'ws://127.0.0.1:{port}/{room}/'
                sender = await stack.enter_async_context(connect(url + 'sender', compression=None))
                audience = []
                for _ in range(2):
                    viewer = await stack.enter_async_context(connect(url + 'viewer', compression=None))
                    await viewer.recv()
                    audience.append(viewer)
                rooms.append((sender, *audience))
            self.connections = 30

            async def send(sender, first, second):
                await sender.send(FRAME)
                self.frames += 1
                await asyncio.gather(sender.recv(), first.recv(), second.recv())
                self.delivered += 2

            self.started = time.monotonic()
            deadline = self.started
            while not self.stop.is_set():
                await asyncio.wait_for(asyncio.gather(*(send(*room) for room in rooms)), 5)
                self.ready.set()
                deadline += 0.1
                await asyncio.sleep(max(0, deadline - time.monotonic()))

    def __enter__(self):
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.task = self.pool.submit(asyncio.run, self.run())
        if not self.ready.wait(15):
            self.stop.set()
            self.pool.shutdown()
            self.task.result()
            raise RuntimeError('WebSocket traffic did not start.')
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.pool.shutdown()
        self.task.result()
        if self.received != self.frames or self.delivered != 2 * self.frames:
            raise ValueError('Lost frames or viewer messages.')
