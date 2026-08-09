"""Comandos canônicos e aliases usados somente para matching textual."""

COMMANDS: dict[str, tuple[str, ...]] = {
    "abrir explorer": ("abrir explorer", "abrir explorador", "abre o explorer", "abre o explorador"),
    "abrir chrome": ("abrir chrome", "abrir google chrome", "abre o chrome"),
    "abrir calculadora": ("abrir calculadora", "abre a calculadora"),
    "fechar janela": ("fechar janela", "fecha a janela"),
    "aumentar volume": ("aumentar volume", "aumentar o volume", "subir volume", "aumenta o som"),
    "diminuir volume": ("diminuir volume", "diminuir o volume", "abaixar o volume", "diminui o som"),
}
