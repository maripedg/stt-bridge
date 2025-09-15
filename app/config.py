import os
from dataclasses import dataclass

@dataclass
class Settings:
    oci_region: str = os.getenv("OCI_REGION", "us-chicago-1")
    compartment_id: str = os.getenv("OCI_COMPARTMENT_ID", "")
    oci_config_file: str = os.getenv("OCI_CONFIG_FILE", "/root/.oci/config")

    language: str = os.getenv("STT_LANGUAGE", "es-ES")
    sample_rate: int = int(os.getenv("STT_SAMPLE_RATE", "16000"))
    channels: int = int(os.getenv("STT_CHANNELS", "1"))
    bytes_per_sample: int = int(os.getenv("STT_BYTES", "2"))  # 16-bit PCM
    frame_ms: int = int(os.getenv("STT_FRAME_MS", "20"))
    tcp_port: int = int(os.getenv("STT_PORT", "5002"))

    @property
    def frame_bytes(self) -> int:
        return int(self.sample_rate * (self.frame_ms / 1000) * self.channels * self.bytes_per_sample)

settings = Settings()
