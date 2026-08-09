# Voice Controller V1

Projeto experimental desenvolvido para a FECETEC com o objetivo de melhorar o reconhecimento de comandos de voz em ambientes com ruído.

## Objetivo da V1

Nesta versão, o sistema deve apenas:

1. Capturar áudio do microfone.
2. Detectar quando o usuário começa e termina de falar.
3. Reduzir ruídos do áudio.
4. Converter a fala para texto.
5. Mostrar o texto no terminal.
6. Salvar cada transcrição em `transcricao.txt`.

Ainda não executar comandos do Windows e não utilizar câmera.

## Fluxo

```text
Microfone
   ↓
VAD
   ↓
Redução de ruído
   ↓
faster-whisper
   ↓
Transcrição
   ↓
transcricao.txt
```

## Tecnologias

* Python
* faster-whisper
* Silero VAD
* RNNoise ou alternativa local de redução de ruído

Priorizar bibliotecas gratuitas, locais e compatíveis com Windows.

## Estrutura

```text
voice-controller-v1/
├── src/
│   ├── __init__.py
│   ├── audio_capture.py
│   ├── noise_reduction.py
│   ├── vad.py
│   ├── transcription.py
│   └── main.py
├── recordings/
├── transcricao.txt
├── requirements.txt
├── .gitignore
└── README.md
```

## Responsabilidades

`audio_capture.py`

* Captura do microfone.

`vad.py`

* Detectar início e fim da fala.
* Preferência por Silero VAD.

`noise_reduction.py`

* Reduzir ruídos antes da transcrição.
* Usar RNNoise ou alternativa compatível caso seja mais estável.

`transcription.py`

* Carregar e utilizar faster-whisper.
* Priorizar português brasileiro.

`main.py`

* Integrar todos os módulos.
* Controlar o fluxo principal.

## Funcionamento esperado

Ao iniciar:

```text
[STATUS] Sistema iniciado
[STATUS] Aguardando voz...
```

Quando alguém falar:

```text
[OUVINDO] ...
[PROCESSANDO] ...
[TRANSCRIÇÃO] abrir o explorer
```

Depois voltar para:

```text
[STATUS] Aguardando voz...
```

## Arquivo de transcrição

Cada fala deve ser adicionada em uma nova linha de `transcricao.txt`.

Nunca apagar as transcrições anteriores.

Exemplo:

```text
[19:30:12] abrir o explorer
[19:30:20] abrir o google chrome
[19:30:28] aumentar o volume
```

## Requisitos

* Rodar no Windows.
* Funcionamento local.
* Não utilizar APIs pagas.
* Baixo consumo de CPU e RAM.
* Detectar períodos de silêncio.
* Não transcrever áudio vazio.
* Tratar erro de microfone.
* Tratar erro ao carregar modelos.
* Tratar falhas de transcrição.
* Remover gravações temporárias depois do processamento.
* Evitar dependências desnecessárias.

## Execução

O programa deve ser executado com:

```bash
python -m src.main
```

## Ambiente virtual

Criar:

```bash
python -m venv venv
```

Ativar no CMD:

```bash
venv\Scripts\activate
```

Instalar dependências:

```bash
pip install -r requirements.txt
```

## .gitignore

Ignorar:

```text
venv/
__pycache__/
*.pyc
recordings/*
```

## Prioridades

A prioridade é criar uma solução simples, funcional e estável.

Não adicionar:

* Interface gráfica.
* Câmera.
* Reconhecimento facial.
* Leitura labial.
* Execução de comandos do Windows.
* Funções que não pertencem à V1.

## Futuro

Depois que a V1 estiver funcionando serão estudados:

* separação de vozes;
* identificação do usuário pela voz;
* câmera;
* detecção de movimento labial;
* fusão entre áudio e vídeo;
* execução de comandos no computador.

Esses recursos NÃO fazem parte da V1.
