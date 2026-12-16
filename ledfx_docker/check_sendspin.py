"""Run inside a fresh, disposable Sendspin image with LedFx already serving."""

import asyncio

from aiohttp import ClientSession
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import SendspinServer
from PIL import Image


async def check():
    server = SendspinServer(
        asyncio.get_running_loop(),
        Identity.generate(),
        "LedFx smoke test",
        pairing_store=InMemoryServerPairingStore(),
    )
    await server.start_server(host="127.0.0.1", discover_clients=False)
    try:
        async with ClientSession("http://127.0.0.1:8888", raise_for_status=True) as api:
            await api.post(
                "/api/sendspin/servers",
                json={"id": "test", "server_url": "ws://127.0.0.1:8927/sendspin"},
            )
            await api.put("/api/audio/devices", json={"audio_device": 0})
            async with asyncio.timeout(15):
                while not server.connected_clients:
                    await asyncio.sleep(0.1)
                client = server.connected_clients[0]
                await server.trust_unpaired(client.client_id)
                print("Sendspin roles:", client.active_role_ids)
                artwork = client.group.group_role("artwork")
                image = Image.new("RGB", (128, 128), "red")
                image.paste("blue", (0, 0, 64, 128))
                await artwork.set_album_artwork(image)
                while True:
                    state = await (await api.get("/api/now-playing")).json()
                    if state["current_gradient"]:
                        assert state["active_source_id"] == "sendspin"
                        print("Received gradient:", state["current_gradient"])
                        break
                    await asyncio.sleep(0.1)
    finally:
        await server.close()


if __name__ == "__main__":
    asyncio.run(check())
