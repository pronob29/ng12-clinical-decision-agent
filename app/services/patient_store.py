import json
from pathlib import Path
from threading import Lock
from typing import Dict, List

from app.models import PatientRecord


class PatientStore:
    def __init__(self, patients_file: Path):
        self._patients_file = patients_file
        self._lock = Lock()
        self._patients_by_id: Dict[str, PatientRecord] = {}
        self._load()

    def _load(self) -> None:
        with self._lock:
            with self._patients_file.open("r", encoding="utf-8") as f:
                data = json.load(f)
            parsed = [PatientRecord.model_validate(item) for item in data]
            self._patients_by_id = {p.patient_id: p for p in parsed}

    def list_patients(self) -> List[PatientRecord]:
        return list(self._patients_by_id.values())

    def get_patient(self, patient_id: str) -> PatientRecord:
        patient = self._patients_by_id.get(patient_id)
        if not patient:
            raise KeyError(f"Patient '{patient_id}' not found")
        return patient

    def count(self) -> int:
        return len(self._patients_by_id)
