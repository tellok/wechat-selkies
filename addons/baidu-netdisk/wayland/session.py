#!/usr/bin/env python3
"""Keep one Sway session and hand display sizing between browser and RDP."""
import asyncio
import contextlib
import json
import os
import signal
import struct
from pathlib import Path

HEADER = struct.Struct("<6sII")
MAGIC = b"i3-ipc"
GET_OUTPUTS = 3


async def display_size(ipc):
    """Read the primary enabled headless output via Sway IPC (no shell)."""
    async with asyncio.timeout(2):
        reader, writer = await asyncio.open_unix_connection(ipc)
        try:
            writer.write(HEADER.pack(MAGIC, 0, GET_OUTPUTS))
            await writer.drain()
            magic, length, reply = HEADER.unpack(await reader.readexactly(HEADER.size))
            if magic != MAGIC or reply != GET_OUTPUTS or length > 1024 * 1024:
                raise ValueError("invalid Sway IPC response")
            outputs = json.loads(await reader.readexactly(length))
            mode, = [o["current_mode"] for o in outputs if o["active"] and o["current_mode"]]
            return int(mode["width"]), int(mode["height"])
        finally:
            writer.close()
            with contextlib.suppress(OSError):
                await writer.wait_closed()


class Owner:
    """The authenticated RDP connection wins. Browser resize is stopped before ACK."""

    def __init__(self, start_web, stop_web, get_size):
        self.start_web = start_web
        self.stop_web = stop_web
        self.get_size = get_size
        self.lock = asyncio.Lock()
        self.rdp = False
        self.transition = False
        self.web_size = None

    async def request(self, token):
        async with self.lock:
            if token == b"R" and not self.rdp:
                await self.stop_web()
                self.rdp = True
                self.transition = False
                self.web_size = None
                print("display owner: RDP", flush=True)
            elif token == b"W" and self.rdp:
                await self.stop_web()
                self.rdp = self.transition = False
                self.web_size = None
                print("display owner: web", flush=True)
            elif token == b"D" and self.rdp:
                # A fixed-size streamer may still replay its old mode at
                # startup. No browser process can survive across a mode write.
                await self.stop_web()
                self.transition = True
            elif token == b"C" and self.rdp:
                self.transition = False
            elif token not in (b"R", b"W"):
                return False
            return True

    async def reconcile(self, running):
        async with self.lock:
            if self.transition:
                return
            expected = await self.get_size() if self.rdp else None
            if not running() or expected != self.web_size:
                await self.stop_web()
                await self.start_web(expected)
                self.web_size = expected


def web_args(size):
    args = [
        "selkies", "--public", "--wayland=true",
        "--wayland-host-display=" + os.environ["WAYLAND_DISPLAY"],
        "--wm=false", "--desktop=false", "--second-screen=false",
        "--encoder=h264enc", "--use-cpu=false",
        "--use-browser-cursors=" + os.environ.get("SELKIES_USE_BROWSER_CURSORS", "false"),
        "--enable-resize=" + ("true" if size is None else "false"),
        "--manual-resolution=" + ("false" if size is None else "true"),
    ]
    if size:
        args += [f"--manual-width={size[0]}", f"--manual-height={size[1]}"]
    return args


class Children:
    def __init__(self):
        self.processes = {}

    async def start(self, key, *args, **kwargs):
        self.processes[key] = await asyncio.create_subprocess_exec(
            *args, start_new_session=True, **kwargs
        )

    def running(self, key):
        return key in self.processes and self.processes[key].returncode is None

    async def stop(self, key):
        child = self.processes.pop(key, None)
        if not child:
            return
        with contextlib.suppress(ProcessLookupError):
            os.killpg(child.pid, signal.SIGTERM)
        try:
            await asyncio.wait_for(child.wait(), timeout=1.8)
        except asyncio.TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGKILL)
            await child.wait()


async def main():
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    children = Children()
    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    server = None
    try:
        await children.start("pipewire", "pipewire")
        for _ in range(100):
            if (runtime / "pipewire-0").exists():
                break
            if not children.running("pipewire"):
                raise RuntimeError("PipeWire exited before creating its runtime socket")
            await asyncio.sleep(.05)
        else:
            raise RuntimeError("PipeWire runtime socket timeout")
        await children.start("wireplumber", "wireplumber")
        await children.start("pulse", "pipewire-pulse")
        await children.start("sway", "sway", "--unsupported-gpu", "-c",
                             "/etc/selkies-shared/sway.conf")
        deadline = asyncio.get_running_loop().time() + 35
        while asyncio.get_running_loop().time() < deadline:
            wl = list(runtime.glob("wayland-*"))
            ipc = list(runtime.glob("sway-ipc.*.sock"))
            wl = [p for p in wl if p.is_socket()]
            if len(wl) == 1 and len(ipc) == 1:
                try:
                    await display_size(ipc[0])
                except (OSError, ValueError, TimeoutError, asyncio.IncompleteReadError):
                    pass  # the socket can appear before rendering is ready
                else:
                    os.environ.update(WAYLAND_DISPLAY=wl[0].name, SWAYSOCK=str(ipc[0]))
                    break
            if not children.running("sway"):
                raise RuntimeError("Sway exited before exposing its control sockets")
            await asyncio.sleep(.05)
        else:
            raise RuntimeError("Sway readiness timeout")

        async def start_web(size):
            env = os.environ.copy()
            for name in ("SELKIES_MANUAL_WIDTH", "SELKIES_MANUAL_HEIGHT"):
                env.pop(name, None)
            await children.start("web", *web_args(size), env=env)

        owner = Owner(start_web, lambda: children.stop("web"),
                      lambda: display_size(os.environ["SWAYSOCK"]))

        async def handoff(reader, writer):
            try:
                token = await asyncio.wait_for(reader.readexactly(1), 2)
                if await owner.request(token):
                    writer.write(b"+")
                    await writer.drain()
            except (OSError, ValueError, asyncio.TimeoutError, asyncio.IncompleteReadError):
                pass
            finally:
                writer.close()
                with contextlib.suppress(OSError):
                    await writer.wait_closed()

        owner_socket = str(runtime / "resolution.sock")
        server = await asyncio.start_unix_server(handoff, path=owner_socket)
        config = os.environ.get("SELKIES_LAMCO_CONFIG")
        if config:
            cfg_env = os.environ | {"LAMCO_RESOLUTION_OWNER_SOCKET": owner_socket}
            await children.start("rdp", "lamco-rdp-server", "--config", config, env=cfg_env)
        await owner.reconcile(lambda: children.running("web"))
        # Debounce bursts of monitor size changes so an HTTP refresh after resize
        # sees the final dimensions. During the brief gap no old web instance
        # can write geometry, and the underlying apps and RDP session stay up.
        last_size = None
        not_before = 0.0
        loop = asyncio.get_running_loop()
        while not stop.is_set():
            for name in ("sway", "pipewire", *(("rdp",) if config else ())):
                if not children.running(name):
                    raise RuntimeError(f"required {name} process exited")
            try:
                if owner.rdp:
                    size = await display_size(os.environ["SWAYSOCK"])
                    if size != last_size:
                        last_size = size
                        not_before = loop.time() + 0.5
                else:
                    not_before = 0
                    last_size = None
                if loop.time() >= not_before:
                    await owner.reconcile(lambda: children.running("web"))
            except (TimeoutError, asyncio.IncompleteReadError, ValueError):
                # Keep the RDP size lock if Sway is temporarily busy. A
                # stale browser is worse than waiting for another sample.
                print("Waiting for current Sway geometry", flush=True)
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=.2)
    finally:
        if server:
            server.close()
            await server.wait_closed()
        for key in ("web", "rdp", "sway", "pulse", "wireplumber", "pipewire"):
            await children.stop(key)
        # This directory was newly created for this invocation.
        import shutil
        shutil.rmtree(runtime, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
