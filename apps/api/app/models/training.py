"""Interfaces for offline adapters such as TRL + PEFT. No weight updates in the MVP."""
from typing import Protocol, Iterable
from typing_extensions import TypedDict


class TrainingExample(TypedDict):
    version: str
    sample: dict


class TrainingAdapter(Protocol):
    def train(self, approved: Iterable[TrainingExample], base_model: str, output_dir: str) -> str: ...
