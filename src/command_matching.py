"""Matching local de transcrições com comandos conhecidos, sem executá-los."""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
import re
import unicodedata

from .commands import COMMANDS

COMMAND_SIMILARITY_THRESHOLD = 0.80

# O primeiro texto de cada grupo é o candidato mostrado; os demais são aliases
# aceitos apenas para tornar a comparação tolerante a formas naturais de falar.
@dataclass(frozen=True)
class CommandMatch:
    command: str | None
    similarity: float
    is_confident: bool


def normalize_text(text: str) -> str:
    """Normaliza somente para comparação, preservando a transcrição original."""
    without_accents = "".join(
        char for char in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(char) != "Mn"
    )
    return " ".join(re.sub(r"[^\w\s]", " ", without_accents).split())


def match_command(text: str, threshold: float = COMMAND_SIMILARITY_THRESHOLD) -> CommandMatch:
    normalized = normalize_text(text)
    if not normalized:
        return CommandMatch(command=None, similarity=0.0, is_confident=False)

    best_command: str | None = None
    best_score = 0.0
    for command, aliases in COMMANDS.items():
        for alias in aliases:
            score = SequenceMatcher(None, normalized, normalize_text(alias)).ratio()
            if score > best_score:
                best_command, best_score = command, score
    return CommandMatch(best_command, best_score, best_score >= threshold)
