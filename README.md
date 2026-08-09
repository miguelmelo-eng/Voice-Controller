# Voice Controller

Projeto experimental desenvolvido para a FECETEC com o objetivo de criar um sistema de reconhecimento e controle por voz resistente a ambientes com muito ruído.

O projeto utiliza dois "sentidos":

* **Áudio**, responsável por entender o que foi falado.
* **Visão**, responsável por verificar se o usuário realmente estava falando naquele momento.

A ideia principal é utilizar áudio e câmera em conjunto para reduzir erros causados por conversas, gritos, música e outras vozes próximas.

Todo o processamento deve acontecer localmente.

---

# Objetivo geral

O objetivo final do projeto é permitir o controle de um computador através de comandos de voz.

Exemplos futuros:

```text
abrir explorer
abrir chrome
abrir calculadora
fechar janela
aumentar volume
diminuir volume
```

O ambiente de utilização poderá possuir muito ruído.

Exemplos:

```text
pessoas conversando
gritos
música
movimentação
ruído de equipamentos
outras pessoas falando próximas
```

Por isso, não confiar somente no microfone.

---

# Conceito principal

O sistema combina:

```text
ÁUDIO
+
VISÃO
=
MAIOR CONFIANÇA
```

O áudio tenta responder:

```text
"O que foi falado?"
```

A câmera tenta responder:

```text
"A pessoa na frente do computador estava falando?"
```

A câmera NÃO realiza leitura labial completa nesta versão.

---

# Arquitetura geral

```text
                         USUÁRIO
                            │
               ┌────────────┴────────────┐
               │                         │
             ÁUDIO                     CÂMERA
               │                         │
               ↓                         ↓
          Microfone                Captura webcam
               │                         │
               ↓                         ↓
       Medição de amplitude       Face Landmarker
               │                         │
               ↓                         ↓
          Silero VAD             Landmarks da boca
               │                         │
               ↓                         ↓
        Pre/Post Buffer           Movimento temporal
               │                         │
               ↓                         ↓
       Redução de ruído            Visual Score
               │                         │
               ↓                         │
       faster-whisper                    │
               │                         │
               ↓                         │
         Transcrição                     │
               │                         │
               ↓                         │
          Audio Score                    │
               │                         │
               └────────────┬────────────┘
                            ↓
                       Fusão A/V
                            │
                            ↓
                    Matching textual
                            │
                            ↓
                      Final Score
                            │
                            ↓
                        Interface
```

---

# Tecnologias

Tecnologias principais:

```text
Python
faster-whisper
Silero VAD
OpenCV
MediaPipe Face Landmarker
NumPy
Tkinter ou CustomTkinter
```

Opcionalmente:

```text
DeepFilterNet
RNNoise
ou outra redução de ruído local
```

Priorizar sempre:

```text
Windows
processamento local
baixo consumo de CPU
baixo consumo de RAM
baixa latência
português brasileiro
bibliotecas gratuitas
```

---

# Estrutura do projeto

```text
voice-controller/
│
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   │
│   ├── audio_capture.py
│   ├── noise_reduction.py
│   ├── vad.py
│   ├── transcription.py
│   │
│   ├── camera.py
│   ├── lip_detection.py
│   ├── av_fusion.py
│   │
│   ├── commands.py
│   └── interface.py
│
├── recordings/
├── transcricao.txt
├── requirements.txt
├── .gitignore
└── README.md
```

---

# Responsabilidade dos módulos

## main.py

Responsável por integrar todos os componentes.

O `main.py` NÃO deve conter toda a lógica do projeto.

Fluxo principal:

```text
Interface
↓
Iniciar sistema
↓
Microfone + câmera
↓
VAD + detecção labial
↓
Transcrição
↓
Fusão audiovisual
↓
Matching
↓
Interface
```

---

# config.py

Todas as configurações importantes devem ficar centralizadas.

Exemplo:

```python
SAMPLE_RATE = 16000

PRE_BUFFER_MS = 350
POST_BUFFER_MS = 800

VAD_THRESHOLD = 0.5
MIN_SPEECH_MS = 250
MIN_SILENCE_MS = 700

CAMERA_FPS = 12

AUDIO_WEIGHT = 0.60
VISUAL_WEIGHT = 0.20
TEXT_WEIGHT = 0.20

COMMAND_THRESHOLD = 0.80

AUDIO_METER_HISTORY = 80

DEBUG_AUDIO = False
DEBUG_AV = False

NOISE_REDUCTION = True
```

Evitar valores importantes espalhados pelo código.

---

# Histórico das versões

## V1

Implementado:

```text
captura do microfone
Silero VAD
faster-whisper
português
transcrição
transcricao.txt
```

---

# V2

Adicionado:

```text
webcam
interface básica
detecção de rosto
movimento básico da boca
```

---

# V2.1

Adicionado:

```text
pre-buffer
post-buffer
melhor configuração do VAD
redução de ruído configurável
matching textual
melhor captura da fala
```

---

# V2.2

Adicionado:

```text
detecção labial refinada
visual_score
abertura da boca
largura da boca
movimento temporal
velocidade labial
suavização
fusão audiovisual
```

---

# V2.3

Versão atual.

A V2.3 deve transformar o projeto em uma aplicação mais completa para demonstração.

Objetivos principais:

```text
melhor interface
visualização do áudio
controle iniciar/parar
transcrição na interface
scores visíveis
menor dependência do terminal
últimos ajustes de precisão
redução da sensação de atraso
```

---

# Interface V2.3

A interface deve se tornar a principal forma de interação com o sistema.

O terminal pode continuar existindo para DEBUG.

Exemplo visual:

```text
┌──────────────────────────────────────────────┐
│              VOICE CONTROLLER                │
│                                              │
│   MICROFONE ●              CÂMERA ●          │
│                                              │
│   STATUS: Ouvindo                            │
│                                              │
│   NÍVEL DO ÁUDIO                             │
│                                              │
│   ▁▂▃▄▆██▇▅▃▂▁▂▄▆▇█▆▄▂                     │
│                                              │
│   Pico: ███████████████░░░  82%              │
│                                              │
│     ┌────────────┐     ┌────────────┐        │
│     │   INICIAR  │     │    PARAR   │        │
│     └────────────┘     └────────────┘        │
│                                              │
│   TRANSCRIÇÃO                                │
│   ┌──────────────────────────────────────┐   │
│   │ abrir o explorador                   │   │
│   └──────────────────────────────────────┘   │
│                                              │
│   Áudio:       87%                           │
│   Visual:      81%                           │
│   Texto:       91%                           │
│   Final:       87%                           │
│                                              │
│   Melhor comando: abrir explorer             │
│                                              │
└──────────────────────────────────────────────┘
```

Não precisa copiar exatamente esse design.

Priorizar uma interface:

```text
simples
limpa
leve
fácil de entender
```

---

# Botão INICIAR

Ao clicar:

```text
INICIAR
```

o sistema deve:

```text
iniciar microfone
iniciar câmera
iniciar Silero VAD
iniciar medidor de áudio
iniciar detecção labial
habilitar Whisper
habilitar fusão audiovisual
```

Mostrar:

```text
STATUS: Aguardando voz
```

---

# Botão PARAR

Ao clicar:

```text
PARAR
```

deve:

```text
parar captura do microfone
parar análise de câmera
parar VAD
parar processamento
liberar webcam
liberar recursos possíveis
```

A interface NÃO deve fechar.

O usuário deve conseguir clicar novamente em:

```text
INICIAR
```

e reiniciar todo o sistema.

---

# Estados da interface

Possíveis estados:

```text
Sistema parado
Iniciando
Aguardando voz
Ouvindo
Processando
Transcrição concluída
Câmera indisponível
Microfone indisponível
Erro
```

---

# Indicador do microfone

Mostrar um indicador simples:

```text
MIC ●
```

Estados:

```text
desligado
ativo
capturando fala
erro
```

---

# Indicador da câmera

Mostrar:

```text
CAM ●
```

Estados:

```text
desligada
ativa
movimento labial detectado
indisponível
```

A interface NÃO deve mostrar a imagem da câmera.

---

# Visualização do áudio

Adicionar medidor de amplitude em tempo real.

Utilizar dados do próprio áudio capturado.

Pode utilizar:

```text
RMS
peak amplitude
```

Não precisa criar espectrograma.

---

# RMS

O RMS pode representar aproximadamente a intensidade média do áudio.

Utilizar somente para:

```text
visualização
audio_score auxiliar
detecção de áudio extremamente baixo
```

Não deve substituir o Silero VAD.

---

# Pico de áudio

Calcular o pico atual.

Exemplo:

```text
Pico: 73%
```

Normalizar:

```text
0.0 → 1.0
```

ou:

```text
0 → 100%
```

---

# Forma de onda simplificada

Manter histórico recente.

Exemplo:

```text
AUDIO_METER_HISTORY = 80
```

A interface pode mostrar algo semelhante a:

```text
▁▂▃▄▆▇██▆▄▂▁▂▄▆▇
```

Ou desenhar uma linha utilizando Canvas.

Não precisa representar perfeitamente a onda sonora.

O objetivo é fornecer feedback visual ao usuário.

---

# Importante sobre o medidor

O gráfico NÃO deve alterar o áudio.

Separar:

```text
dados para visualização
```

de:

```text
dados enviados ao reconhecimento
```

---

# Atualização do gráfico

Atualizar de maneira fluida.

Evitar:

```text
atualização exagerada
CPU alta
travamento da interface
```

Algo próximo de:

```text
20-30 atualizações visuais por segundo
```

já é suficiente.

---

# Transcrição na interface

A transcrição do Whisper deve aparecer diretamente na aplicação.

Exemplo:

```text
TRANSCRIÇÃO:

abrir o explorador
```

Não depender do terminal.

---

# Histórico de transcrições

Opcionalmente mostrar as últimas:

```text
3 a 5
```

transcrições.

Exemplo:

```text
abrir o explorador
aumentar volume
abrir chrome
```

Não carregar o arquivo inteiro na interface.

---

# transcricao.txt

Continuar salvando as falas.

Exemplo:

```text
[20:12:03] abrir o explorador
[20:12:14] aumentar volume
[20:12:30] abrir chrome
```

Nunca sobrescrever automaticamente as anteriores.

---

# Pipeline de áudio

Formato:

```text
mono
16 kHz
float32
```

Fluxo:

```text
microfone
↓
pre-buffer
↓
VAD
↓
post-buffer
↓
normalização leve
↓
redução de ruído opcional
↓
Whisper
```

---

# Pre-buffer

Manter aproximadamente:

```text
300-400 ms
```

antes da detecção do VAD.

Objetivo:

evitar cortar começo de palavras.

Exemplo:

```text
"abrir"

não virar:

"brir"
```

---

# Post-buffer

Manter aproximadamente:

```text
700-1000 ms
```

de tolerância após a fala.

Objetivo:

não cortar o final.

---

# Silêncio adaptativo

A V2.3 deve tentar reduzir a sensação de atraso sem voltar a cortar palavras.

O sistema pode considerar:

```text
energia atual
VAD
tempo desde a última fala
```

para decidir quando finalizar uma captura.

Não esperar desnecessariamente se a pessoa claramente terminou.

---

# VAD

Continuar utilizando Silero VAD.

Configurações centralizadas:

```text
threshold
min_speech_duration
min_silence_duration
speech padding
```

Não duplicar VAD interno do Whisper se isso estiver causando cortes desnecessários.

---

# Normalização de volume

Antes do Whisper, verificar amplitude.

Se o áudio estiver baixo demais, permitir normalização leve.

Evitar:

```text
ganho exagerado
distorção
clipping
```

---

# Clipping

Detectar quando muitos samples estiverem próximos do limite.

Exemplo:

```text
[AUDIO] possível clipping
```

Clipping pode destruir reconhecimento.

O sistema não deve aumentar ganho nesse caso.

---

# Redução de ruído

Continuar configurável:

```python
NOISE_REDUCTION = True
```

ou:

```python
NOISE_REDUCTION = False
```

A redução deve ser conservadora.

O objetivo é:

```text
reduzir ruído
```

sem:

```text
destruir fonemas
```

---

# Debug RAW vs FILTERED

Quando:

```python
DEBUG_AUDIO = True
```

permitir salvar temporariamente:

```text
debug_raw.wav
debug_filtered.wav
```

Isso facilita comparar a qualidade.

Não fazer duas transcrições do mesmo comando durante uso normal.

---

# faster-whisper

Continuar priorizando:

```text
language="pt"
task="transcribe"
```

Manter modelo atual se estiver oferecendo boa relação:

```text
precisão / latência
```

Não trocar para modelo gigante sem necessidade.

---

# Melhoria final de precisão

A V2.3 deve tentar obter ganhos adicionais sem reconstruir o sistema.

Utilizar principalmente:

```text
melhor áudio
contexto conhecido
matching
fusão audiovisual
```

---

# Contexto para o Whisper

Como o sistema é um controlador, existe um vocabulário relativamente pequeno.

Exemplo:

```text
explorer
chrome
calculadora
volume
janela
configurações
```

Quando tecnicamente possível, fornecer contexto inicial ao Whisper com palavras esperadas.

Por exemplo:

```text
Comandos de computador em português:
abrir explorer, abrir chrome, abrir calculadora,
fechar janela, aumentar volume, diminuir volume.
```

Isso deve ser configurável.

Não obrigar o Whisper a retornar exatamente essas frases.

---

# Initial Prompt

Se a implementação do faster-whisper permitir, utilizar `initial_prompt` ou mecanismo equivalente.

Exemplo conceitual:

```python
initial_prompt = """
Comandos de computador em português.
Palavras comuns: explorer, chrome, calculadora,
volume, janela, configurações.
"""
```

Objetivo:

aumentar probabilidade de reconhecer corretamente palavras específicas.

---

# Matching textual

Depois da transcrição:

```text
normalizar texto
↓
comparar comandos
↓
encontrar melhor candidato
```

---

# Normalização textual

Antes de comparar:

```text
lowercase
remover pontuação
remover espaços extras
normalizar acentos para comparação quando necessário
```

Não alterar a transcrição original mostrada ao usuário.

---

# Lista de comandos

Centralizar em:

```text
commands.py
```

Exemplo:

```python
COMMANDS = [
    "abrir explorer",
    "abrir chrome",
    "abrir calculadora",
    "fechar janela",
    "aumentar volume",
    "diminuir volume",
]
```

---

# Sinônimos

Permitir aliases.

Exemplo:

```text
"abrir explorer"
"abrir explorador"
"abre o explorer"
```

podem apontar para:

```text
abrir explorer
```

Outro exemplo:

```text
"aumentar volume"
"subir volume"
"aumenta o som"
```

podem apontar para:

```text
aumentar volume
```

---

# Não usar filtro rígido de palavras

Não substituir palavras agressivamente antes do matching.

Evitar regras como:

```text
se ouvir X sempre trocar por Y
```

Isso pode criar novos erros.

Preferir:

```text
similaridade
+
aliases
+
contexto
```

---

# Ranking de comandos

Calcular pelo menos os melhores candidatos.

Exemplo:

```text
abrir explorer      91%
abrir chrome        38%
abrir calculadora   25%
```

Mostrar somente o melhor na interface principal.

Os demais podem aparecer apenas no DEBUG.

---

# Text Score

Criar:

```text
text_score = 0.0 → 1.0
```

Baseado na similaridade com o melhor comando.

Exemplo:

```text
Whisper:
"abre o explorador"

Melhor comando:
"abrir explorer"

text_score:
0.89
```

---

# Audio Score

Criar:

```text
audio_score = 0.0 → 1.0
```

Pode considerar:

```text
VAD
energia
duração
clipping
qualidade do segmento
```

Não criar uma falsa precisão matemática.

O score é apenas uma estimativa para o sistema.

---

# Visual Score

Continuar utilizando:

```text
visual_score = 0.0 → 1.0
```

Baseado em:

```text
abertura
largura
variação
velocidade
persistência
sincronização temporal
```

---

# Fusão audiovisual V2.3

A decisão pode considerar três evidências:

```text
AUDIO
VISUAL
TEXTO
```

Exemplo conceitual:

```text
final_score =
audio_score * AUDIO_WEIGHT
+
visual_score * VISUAL_WEIGHT
+
text_score * TEXT_WEIGHT
```

Pesos configuráveis.

Exemplo inicial:

```python
AUDIO_WEIGHT = 0.50
VISUAL_WEIGHT = 0.20
TEXT_WEIGHT = 0.30
```

Não assumir que esses valores são perfeitos.

Devem ser fáceis de ajustar após testes.

---

# Sincronização A/V

O visual_score considerado deve ser relacionado ao período real da fala.

Exemplo:

```text
áudio:
10.0s ───────── 11.8s

movimento labial:
9.8s ─────────── 11.9s

→ compatível
```

Movimento muito distante temporalmente da fala não deve aumentar o score.

---

# Pessoa do lado falando

Exemplo esperado:

```text
VAD = voz detectada

audio_score = 0.82
visual_score = 0.08
text_score = 0.76
```

Resultado:

```text
provável voz externa
```

---

# Usuário falando com ruído

Exemplo:

```text
audio_score = 0.58
visual_score = 0.93
text_score = 0.84
```

A câmera ajuda a confirmar que a voz pertence ao momento em que o usuário estava falando.

---

# Threshold adaptativo

Não utilizar apenas um threshold fixo para todas as situações.

Exemplo conceitual:

```text
visual_score muito alto
→ permitir text_score um pouco menor

visual_score muito baixo
→ exigir text_score maior
```

Isso deve ser conservador.

A câmera não pode transformar transcrição completamente errada em válida.

---

# Detecção labial

Continuar utilizando a implementação da V2.2.

Analisar:

```text
abertura vertical
largura da boca
delta de abertura
delta de largura
velocidade
movimento temporal
persistência
```

---

# Normalização facial

Evitar medidas em pixels absolutos.

Normalizar usando proporções do próprio rosto/boca.

Assim:

```text
usuário perto da câmera
```

e:

```text
usuário mais distante
```

produzem resultados mais semelhantes.

---

# Histórico labial

Manter aproximadamente:

```text
500-1000 ms
```

de informações recentes.

Isso permite diferenciar:

```text
movimento isolado
```

de:

```text
articulação contínua de fala
```

---

# Suavização dos landmarks

Aplicar média móvel ou EMA.

Objetivo:

evitar falsos movimentos causados por:

```text
ruído do detector
pequenos tremores
movimento da cabeça
webcam
```

---

# Performance da câmera

Não utilizar resolução desnecessária.

Preferir algo próximo de:

```text
640x480
```

ou menor se funcionar bem.

FPS esperado:

```text
10-15 FPS
```

para análise labial.

A interface pode atualizar independentemente.

---

# Câmera invisível

Não utilizar:

```python
cv2.imshow()
```

A webcam funciona em background.

---

# Interface e Threads

A interface deve permanecer fluida enquanto o sistema:

```text
grava
analisa câmera
executa Whisper
faz matching
```

Não executar Whisper diretamente na thread principal da interface.

---

# Comunicação entre threads

Preferir:

```text
queue.Queue
```

ou mecanismo seguro equivalente.

Workers enviam eventos.

A interface lê esses eventos periodicamente.

---

# Tipos de eventos

Exemplo:

```text
audio_level
status
transcription
audio_score
visual_score
text_score
final_score
error
```

---

# Regra importante de Tkinter

Widgets devem ser atualizados pela thread principal.

Threads secundárias NÃO devem manipular diretamente elementos da interface.

---

# Latência

A aplicação deve responder rapidamente após o fim da fala.

O fluxo ideal:

```text
usuário termina frase
↓
VAD detecta silêncio suficiente
↓
captura encerra
↓
Whisper inicia imediatamente
↓
resultado aparece na interface
```

Evitar sleeps fixos desnecessários.

---

# Warm-up

Quando o sistema for iniciado, modelos pesados podem ser carregados antes da primeira fala.

Objetivo:

evitar que:

```text
primeiro comando
```

seja muito mais lento que os demais.

Não carregar o modelo novamente a cada transcrição.

---

# Interface durante processamento

Enquanto Whisper estiver processando:

```text
STATUS: Processando...
```

A interface deve continuar responsiva.

---

# Resultado

Quando terminar:

```text
STATUS: Concluído

TRANSCRIÇÃO:
abrir o explorador

MELHOR COMANDO:
abrir explorer

Áudio: 86%
Visual: 82%
Texto: 91%
Final: 87%
```

Depois voltar para:

```text
STATUS: Aguardando voz
```

---

# Evitar falsos positivos

Antes de aceitar uma fala como relevante, considerar:

```text
VAD
duração
energia
texto não vazio
visual_score
text_score
final_score
```

---

# Segmentos extremamente curtos

Ignorar ruídos mínimos.

Exemplo configurável:

```text
menos de 250 ms
```

Mas não prejudicar comandos curtos válidos.

---

# Repetições

Evitar que a mesma captura seja processada duas vezes.

Utilizar identificador ou estado da fala quando necessário.

---

# Erro de câmera

Se a câmera falhar:

```text
CAM ● indisponível
```

Mostrar:

```text
Sistema operando somente com áudio
```

Não encerrar tudo.

---

# Erro de microfone

Se não existir microfone:

```text
MIC ● erro
```

Mostrar na interface:

```text
Microfone não encontrado
```

---

# Falha do Face Landmarker

Se MediaPipe falhar:

```text
Visão indisponível
```

Continuar com áudio.

---

# Falha do Whisper

Mostrar:

```text
Erro ao carregar modelo de transcrição
```

ou:

```text
Erro durante transcrição
```

Não fechar silenciosamente.

---

# Privacidade

Todo processamento deve permanecer local.

Não:

```text
enviar áudio para internet
enviar frames
salvar vídeo
salvar fotos do rosto
utilizar APIs pagas
```

---

# Debug

Existem dois modos principais:

```python
DEBUG_AUDIO = False
DEBUG_AV = False
```

---

# DEBUG_AUDIO

Quando ativo:

```text
duração
RMS
peak
clipping
VAD
raw.wav
filtered.wav
tempo de transcrição
```

podem ser mostrados.

---

# DEBUG_AV

Quando ativo:

```text
mouth_open
mouth_width
delta_open
delta_width
motion
velocity
visual_score
sincronização A/V
```

podem aparecer no terminal.

---

# Benchmark interno

Para medir pequenas melhorias, utilizar sempre frases iguais.

Exemplo:

```text
abrir o explorer
abrir o chrome
abrir a calculadora
aumentar o volume
diminuir o volume
fechar a janela
```

Testar em:

```text
silêncio
TV ligada
música
conversa ao lado
pessoa falando próximo
ambiente muito ruidoso
```

---

# Métricas simples

Registrar manualmente ou via DEBUG:

```text
comandos testados
comandos transcritos corretamente
comandos identificados corretamente pelo matching
falsos positivos
tempo médio de resposta
```

Isso ajuda a saber se uma alteração realmente trouxe melhora.

---

# Objetivo de melhoria da V2.3

A prioridade não é uma grande reconstrução.

A intenção é melhorar aproximadamente:

```text
5%
```

através de:

```text
melhor segmentação
contexto do Whisper
aliases
matching
normalização leve
fusão A/V
redução de falsos positivos
```

---

# Não otimizar sem medir

Antes de alterar drasticamente:

```text
VAD
Whisper
noise reduction
visual_score
```

comparar resultado anterior e novo.

Não assumir que um filtro mais forte é automaticamente melhor.

---

# Requirements

O `requirements.txt` deve conter somente bibliotecas realmente utilizadas.

Evitar adicionar várias dependências que resolvem o mesmo problema.

---

# .gitignore

Ignorar:

```text
venv/
__pycache__/
*.pyc
recordings/*
```

Além de:

```text
modelos locais grandes
caches
arquivos temporários
debugs desnecessários
```

---

# Execução

Criar ambiente:

```bash
python -m venv venv
```

Ativar no Windows:

```bash
venv\Scripts\activate
```

Instalar dependências:

```bash
pip install -r requirements.txt
```

Executar:

```bash
python -m src.main
```

---

# Princípios de desenvolvimento

Ao alterar o projeto:

```text
não quebrar funcionalidades existentes
não reescrever código funcional sem necessidade
fazer mudanças pequenas
manter módulos separados
centralizar configurações
manter compatibilidade com Windows
evitar APIs externas
priorizar português
evitar dependências desnecessárias
priorizar baixa latência
```

---

# Escopo atual — V2.3

Implementar nesta versão:

```text
nova interface
botão INICIAR
botão PARAR
status visual
indicadores MIC/CAM
medidor RMS
medidor de pico
forma de onda simplificada
transcrição na interface
últimas transcrições opcionais
audio_score
visual_score
text_score
final_score
melhor comando
initial_prompt/contexto do Whisper
aliases de comandos
melhoria do matching
normalização leve do áudio
detecção de clipping
redução da sensação de latência
threading seguro
warm-up dos modelos
```

---

# NÃO implementar na V2.3

Não implementar ainda:

```text
execução definitiva de comandos do Windows
leitura labial que gera palavras
AV-HuBERT
Auto-AVSR
treinamento de rede neural própria
reconhecimento facial de identidade
identificação biométrica de voz
servidor
cloud
API paga
conta de usuário
banco de dados
```

---

# Próxima versão

Depois da V2.3 estar estável, poderá ser criada uma nova versão responsável por:

```text
executar comandos reais
```

A arquitetura audiovisual deve estar funcionando corretamente antes disso.
