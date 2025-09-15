import asyncio, logging, os, time, random
from typing import Optional, Callable
from oci.config import from_file as oci_config_from_file
from oci_ai_speech_realtime import RealtimeSpeechClient, RealtimeSpeechClientListener
from oci.ai_speech.models import RealtimeParameters

# Listener con logs y resultados
class _Listener(RealtimeSpeechClientListener):
    def __init__(self, session_id: str):
        self.session_id = session_id

    def on_connect(self, *a, **k): logging.info(f"[{self.session_id}] on_connect")
    def on_connect_message(self, *a, **k): logging.debug(f"[{self.session_id}] on_connect_message {a or k}")
    def on_ack_message(self, *a, **k): pass
    def on_network_event(self, *a, **k): logging.debug(f"[{self.session_id}] on_network_event {a or k}")
    def on_error(self, msg): logging.error(f"[{self.session_id}] ERROR {msg}")
    def on_result(self, result):
        try:
            tr = result["transcriptions"][0]
            txt = tr.get("transcription", "")
            is_final = tr.get("isFinal")
            logging.info(f"[{self.session_id}] {'FINAL' if is_final else 'PART'}: {txt}")
        except Exception as e:
            logging.warning(f"[{self.session_id}] parse error: {e} | {result}")
    def on_close(self, code, msg): logging.info(f"[{self.session_id}] WS closed ({code}): {msg}")

def _realtime_params(lang: str, sample_rate: int) -> RealtimeParameters:
    p = RealtimeParameters()
    p.language_code = lang
    p.model_domain = RealtimeParameters.MODEL_DOMAIN_GENERIC
    p.partial_silence_threshold_in_ms = 0
    p.final_silence_threshold_in_ms = 1200
    # MIME: muchos servicios aceptan audio/raw o audio/l16; mantenemos tu cadena
    p.encoding = f"audio/raw;rate={sample_rate}"
    return p

class SttSession:
    """
    Crea una SESIÓN de RealtimeSpeech por cada conexión TCP entrante.
    Maneja conexión, reintentos, envío de audio y cierre limpio.
    """
    def __init__(self, region: str, compartment_id: str, oci_config_file: str,
                 language: str, sample_rate: int):
        self.region = region
        self.compartment_id = compartment_id
        self.oci_config_file = oci_config_file
        self.language = language
        self.sample_rate = sample_rate

        self.session_id = f"s{int(time.time()*1000)}-{random.randint(1000,9999)}"
        self.client: Optional[RealtimeSpeechClient] = None
        self.close_flag = False

    def _endpoint(self) -> str:
        return f"wss://realtime.aiservice.{self.region}.oci.oraclecloud.com"

    async def connect(self, max_retries: int = 5):
        cfg = oci_config_from_file(self.oci_config_file)  # respeta ENV/por defecto
        params = _realtime_params(self.language, self.sample_rate)
        backoff = 0.5
        for attempt in range(1, max_retries + 1):
            try:
                self.client = RealtimeSpeechClient(
                    config=cfg,
                    realtime_speech_parameters=params,
                    listener=_Listener(self.session_id),
                    service_endpoint=self._endpoint(),
                    compartment_id=self.compartment_id,
                )
                await self.client.connect()
                logging.info(f"[{self.session_id}] Connected to {self._endpoint()}")
                return
            except Exception as e:
                logging.warning(f"[{self.session_id}] connect attempt {attempt} failed: {e}")
                if attempt == max_retries:
                    raise
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 8.0)

    async def send(self, chunk: bytes):
        if self.client and not self.client.close_flag:
            await self.client.send_data(chunk)

    async def close(self):
        self.close_flag = True
        try:
            if self.client and not self.client.close_flag:
                # Si la lib tuviera un método específico de EOS, llámalo aquí antes del close.
                self.client.close()
        except Exception as e:
            logging.debug(f"[{self.session_id}] close error: {e}")
