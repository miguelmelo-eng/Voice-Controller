# Voice Controller V2

Projeto experimental desenvolvido para a FECETEC com o objetivo de melhorar o reconhecimento de voz em ambientes com ruído.

## Objetivo

O sistema captura áudio, detecta fala, transcreve em português e utiliza a webcam para verificar movimento da boca do usuário.

Nesta versão também será adicionada uma interface mínima para ligar e desligar o sistema.

## Fluxo

```text
            USUÁRIO
              │
       ┌──────┴──────┐
       ↓             ↓
   MICROFONE       CÂMERA
       │             │
      VAD        detectar rosto
       │             │
       │         detectar boca
       │             │
       │       movimento labial?
       │             │
       └──────┬──────┘
              ↓
       validar fala
              ↓
      faster-whisper
              ↓
        transcrição
              ↓
      transcricao.txt
```

## V1 concluída

A V1 implementa:

* captura do microfone;
* Silero VAD;
* detecção de início e fim da fala;
* transcrição com faster-whisper;
* português;
* salvamento em `transcricao.txt`;
* áudio mono 16 kHz;
* tratamento básico de erros.

## Objetivo da V2

Adicionar:

* webcam;
* detecção facial;
* localização da região da boca;
* detecção de movimento labial;
* integração entre áudio e câmera;
* pequena interface para ativar/desativar o microfone.

A câmera NÃO precisa interpretar palavras pela boca.

Ela deve apenas ajudar a responder:

```text
Existe voz no microfone?
+
A boca da pessoa está se movimentando?
```

Se ambos forem verdadeiros, a fala ganha maior confiança para ser processada.

## Interface

Criar uma interface pequena e discreta.

Visual aproximado:

```text
┌──────────────────────┐
│   Voice Controller   │
│                      │
│          ●           │
│                      │
│     Microfone ON     │
└──────────────────────┘
```

A bolinha funciona como botão.

Estados:

```text
● Microfone desligado
● Microfone ligado
```

Ao clicar:

```text
DESLIGADO → LIGADO
LIGADO → DESLIGADO
```

Quando desligado:

* não capturar áudio;
* não utilizar câmera;
* não executar processamento.

Quando ligado:

* iniciar microfone;
* iniciar câmera;
* iniciar detecção.

A interface NÃO deve mostrar a imagem da câmera.

## Tecnologias

* Python
* faster-whisper
* Silero VAD
* OpenCV
* MediaPipe ou alternativa adequada para landmarks faciais
* Tkinter ou CustomTkinter para interface

Priorizar funcionamento local, gratuito e compatível com Windows.

## Estrutura

```text
voice-controller/
│
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── audio_capture.py
│   ├── noise_reduction.py
│   ├── vad.py
│   ├── transcription.py
│   ├── camera.py
│   ├── lip_detection.py
│   └── interface.py
│
├── recordings/
├── transcricao.txt
├── requirements.txt
├── .gitignore
└── README.md
```

## camera.py

Responsável por:

* abrir webcam;
* capturar frames;
* liberar a câmera corretamente;
* fornecer frames para análise.

A câmera deve funcionar em segundo plano.

Não mostrar janela do OpenCV.

## lip_detection.py

Responsável por:

* detectar rosto;
* localizar boca/lábios;
* acompanhar landmarks;
* calcular movimento dos lábios;
* retornar algo simples:

```python
True
```

quando houver movimento compatível com fala.

Ou:

```python
False
```

quando a boca estiver parada.

Não realizar leitura labial nesta versão.

## Validação audiovisual

O sistema deve combinar:

```text
VAD = voz detectada
LIPS = boca movimentando
```

Exemplo:

```text
VAD=True
LIPS=True

→ processar fala
```

```text
VAD=True
LIPS=False

→ provável voz externa
```

Inicialmente não bloquear completamente a transcrição quando `LIPS=False`.

Mostrar apenas:

```text
[AV] Fala confirmada visualmente
```

ou:

```text
[AV] Voz detectada sem confirmação visual
```

Isso permitirá testar a confiabilidade antes de tornar a câmera obrigatória.

## Terminal

Exemplo:

```text
[STATUS] Sistema ligado
[CAMERA] Webcam iniciada
[STATUS] Aguardando voz...

[OUVINDO]
[CAMERA] Movimento labial detectado
[AV] Fala confirmada visualmente
[PROCESSANDO]
[TRANSCRIÇÃO] abrir o explorer
```

## Transcrição

Continuar adicionando as falas ao:

```text
transcricao.txt
```

Exemplo:

```text
[19:30:12] abrir o explorer
[19:30:20] abrir o google chrome
```

Não sobrescrever conteúdo anterior.

## Requisitos

* Windows.
* Funcionamento local.
* Sem APIs pagas.
* Webcam oculta.
* Interface pequena.
* Baixo consumo de CPU.
* Não processar câmera em resolução desnecessariamente alta.
* Não analisar todos os frames se não for necessário.
* Liberar microfone e webcam ao desligar.
* Encerrar corretamente ao fechar o programa.
* Tratar ausência de webcam.
* O áudio deve continuar funcionando mesmo se a webcam falhar.

## Performance

Priorizar desempenho.

A câmera pode trabalhar, por exemplo, em resolução reduzida e FPS limitado.

A análise facial não precisa ocorrer em todos os frames.

Evitar deixar Whisper, câmera e detecção facial consumindo CPU sem necessidade.

## Privacidade

A câmera é utilizada somente localmente para detectar movimento facial.

Não:

* salvar imagens;
* salvar vídeos;
* transmitir webcam;
* enviar imagens para serviços externos.

## Execução

```bash
python -m src.main
```

## Futuro

Versões futuras poderão implementar:

* identificação do usuário pela voz;
* identificação facial;
* separação de falantes;
* leitura labial real;
* fusão audiovisual mais avançada;
* execução de comandos do Windows.

Esses recursos NÃO fazem parte da V2.
