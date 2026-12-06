
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from app.database import DATA_DIRECTORY
from app.models.app_settings import AppSettings


DEFAULT_MODEL_NAME = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
DEFAULT_MODEL_VERSION = "0.6b-v2-int8"

DEFAULT_MODEL_PATH = (
    DATA_DIRECTORY
    / "models"
    / DEFAULT_MODEL_NAME
)

DEFAULT_ASR_SETTINGS = {
    "asr_engine": "sherpa-onnx",
    "asr_model_name": DEFAULT_MODEL_NAME,
    "asr_model_version": DEFAULT_MODEL_VERSION,
    "asr_model_path": str(DEFAULT_MODEL_PATH),
    "asr_language": "en",
    "asr_num_threads": "2",
    "asr_sample_rate": "16000",
    "asr_feature_dim": "80",
    "asr_decoding_method": "greedy_search",
    "asr_model_type": "nemo_transducer",
}


def get_asr_config(session: Session) -> dict[str, Any]:
    """
    Load ASR configuration from database.

    Missing settings use application defaults.
    The database is not modified automatically.
    """

    statement = select(AppSettings).where(
        AppSettings.setting_key.in_(
            list(DEFAULT_ASR_SETTINGS.keys())
        )
    )

    stored_settings = session.exec(statement).all()

    config = DEFAULT_ASR_SETTINGS.copy()

    for setting in stored_settings:
        if setting.setting_value is not None:
            config[setting.setting_key] = setting.setting_value

    config["asr_model_path"] = Path(
        config["asr_model_path"]
    )

    config["asr_num_threads"] = int(
        config["asr_num_threads"]
    )

    config["asr_sample_rate"] = int(
        config["asr_sample_rate"]
    )

    config["asr_feature_dim"] = int(
        config["asr_feature_dim"]
    )

    return config


def validate_asr_model(config: dict[str, Any]) -> Path:
    """
    Validate the configured Parakeet model directory and files.
    """

    model_path = Path(config["asr_model_path"])

    required_files = (
        "encoder.int8.onnx",
        "decoder.int8.onnx",
        "joiner.int8.onnx",
        "tokens.txt",
    )

    if not model_path.is_dir():
        raise FileNotFoundError(
            f"ASR model directory not found: {model_path}"
        )

    missing_files = [
        filename
        for filename in required_files
        if not (model_path / filename).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            "ASR model files missing: "
            + ", ".join(missing_files)
        )

    if config["asr_num_threads"] < 1:
        raise ValueError(
            "ASR thread count must be at least 1."
        )

    if config["asr_sample_rate"] != 16000:
        raise ValueError(
            "Parakeet ASR requires 16000 Hz audio."
        )

    return model_path


def save_asr_config(
    session: Session,
    settings: dict[str, Any],
) -> None:
    """
    Save supported ASR settings using the existing AppSettings table.
    """

    allowed_keys = set(DEFAULT_ASR_SETTINGS.keys())

    unknown_keys = set(settings.keys()) - allowed_keys

    if unknown_keys:
        raise ValueError(
            f"Unsupported ASR settings: {sorted(unknown_keys)}"
        )

    try:
        for key, value in settings.items():
            statement = select(AppSettings).where(
                AppSettings.setting_key == key
            )

            existing = session.exec(statement).first()

            setting_value = str(value)

            if existing:
                existing.setting_value = setting_value
            else:
                session.add(
                    AppSettings(
                        setting_key=key,
                        setting_value=setting_value,
                    )
                )

        session.commit()

    except Exception:
        session.rollback()
        raise
