import asyncio
import importlib.util
import pathlib
import unittest
from unittest.mock import patch

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "session.py"
spec = importlib.util.spec_from_file_location("shared", SOURCE)
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)


class Handoff(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.size = (1280, 800)
        self.events = []
        self.running = False
        async def start(size):
            assert not self.running
            self.running = True
            self.events.append(("start", size))
        async def stop():
            await asyncio.sleep(0)
            if self.running:
                self.events.append(("stop",))
                self.running = False
        async def size():
            return self.size
        self.owner = shared.Owner(start, stop, size)

    async def test_browser_cannot_run_during_mode_change(self):
        await self.owner.reconcile(lambda: self.running)
        self.assertEqual(self.events, [("start", None)])
        self.assertTrue(await self.owner.request(b"R"))
        self.assertFalse(self.running)
        await self.owner.reconcile(lambda: self.running)
        self.assertEqual(self.events[-1], ("start", (1280, 800)))
        self.assertTrue(await self.owner.request(b"D"))
        self.size = (812, 980)
        for _ in range(4):
            await self.owner.reconcile(lambda: self.running)
        self.assertFalse(self.running)
        self.assertTrue(await self.owner.request(b"C"))
        await self.owner.reconcile(lambda: self.running)
        self.assertEqual(self.events[-1], ("start", (812, 980)))
        self.assertTrue(await self.owner.request(b"W"))
        self.assertFalse(self.running)
        await self.owner.reconcile(lambda: self.running)
        self.assertEqual(self.events[-1], ("start", None))

    async def test_stray_transition_cannot_take_over_web(self):
        for token in (b"D", b"C", b"X"):
            self.assertFalse(await self.owner.request(token))
        self.assertFalse(self.owner.rdp)
        self.assertFalse(self.owner.transition)

    def test_fixed_and_dynamic_flags(self):
        with patch.dict(shared.os.environ, WAYLAND_DISPLAY="wayland-1"):
            self.assertIn("--enable-resize=true", shared.web_args(None))
            args = shared.web_args((812, 980))
        self.assertIn("--enable-resize=false", args)
        self.assertIn("--manual-width=812", args)
        self.assertIn("--manual-height=980", args)
        self.assertIn("--encoder=h264enc", args)
