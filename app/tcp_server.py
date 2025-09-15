# app/tcp_server.py
import asyncio, logging
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    # Solo para análisis estático; no ejecuta en runtime
    from app.stt_oci import SttSession


async def serve_pcm_tcp(
    port: int,
    make_session: Callable[[], "SttSession"],  # comillas para referencia adelantada
    frame_bytes: int,
):
    server = await asyncio.start_server(
        lambda r, w: _handle_conn(r, w, make_session, frame_bytes),
        host="0.0.0.0",
        port=port,
    )
    addr = ", ".join(str(s.getsockname()) for s in server.sockets)
    logging.info(f"[STT] Listening on {addr}")
    async with server:
        await server.serve_forever()


async def _handle_conn(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    make_session: Callable[[], "SttSession"],
    frame_bytes: int,
):
    peer = writer.get_extra_info("peername")
    logging.info(f"[TCP] client connected: {peer}")
    session = make_session()
    try:
        await session.connect()
        while True:
            chunk = await reader.read(frame_bytes)
            if not chunk:
                break
            await session.send(chunk)
    except Exception as e:
        logging.error(f"[TCP] error with {peer}: {e}")
    finally:
        await session.close()
        try:
            writer.close()
            await writer.wait_closed()
        except:
            pass
        logging.info(f"[TCP] client disconnected: {peer}")
