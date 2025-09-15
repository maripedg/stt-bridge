import asyncio, logging, signal, os
from app.config import settings
from app.stt_oci import SttSession
from app.tcp_server import serve_pcm_tcp

def _make_session():
    return SttSession(
        region=settings.oci_region,
        compartment_id=settings.compartment_id,
        oci_config_file=settings.oci_config_file,
        language=settings.language,
        sample_rate=settings.sample_rate,
    )

async def _run():
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL","INFO"),
        format="%(asctime)s %(levelname)s %(message)s"
    )
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()
    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(s, stop.set)
        except NotImplementedError:
            # Windows
            pass

    server_task = asyncio.create_task(
        serve_pcm_tcp(settings.tcp_port, _make_session, settings.frame_bytes)
    )
    await stop.wait()
    server_task.cancel()
    try:
        await server_task
    except:
        pass

def main():
    asyncio.run(_run())

if __name__ == "__main__":
    main()
