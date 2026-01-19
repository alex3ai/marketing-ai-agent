# 🤖 Marketing AI Agent (SDR Autônomo)

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Airflow](https://img.shields.io/badge/Airflow-2.8.0-017CEE.svg)](https://airflow.apache.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.28-green.svg)](https://github.com/langchain-ai/langgraph)
[![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash-orange.svg)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Sistema autônomo de prospecção B2B que combina IA generativa (Google Gemini), busca na web e orquestração inteligente para qualificar leads e gerar cold emails personalizados automaticamente.

## 📋 Índice

- [Visão Geral](#-visão-geral)
- [Features](#-features)
- [Arquitetura](#-arquitetura)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação](#-instalação)
- [Configuração](#-configuração)
- [Uso](#-uso)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Roadmap](#-roadmap)
- [Troubleshooting](#-troubleshooting)
- [Contribuindo](#-contribuindo)
- [Licença](#-licença)

## 🎯 Visão Geral

O **Marketing AI Agent** é um SDR (Sales Development Representative) virtual que automatiza todo o processo de prospecção B2B:

1. **Monitora** uma planilha Google Sheets em busca de novos leads
2. **Pesquisa** informações sobre a empresa na web (modelo de negócio, desafios, tendências)
3. **Analisa** os dados com IA para gerar um Lead Score (0-100) e identificar pain points
4. **Redige** cold emails personalizados usando o framework AIDA
5. **Atualiza** a planilha automaticamente com os resultados

### Por que esse projeto existe?

- ⏱️ **Economia de tempo**: Elimina horas de pesquisa manual e redação de emails
- 🎯 **Qualificação inteligente**: Prioriza leads com maior potencial de conversão
- 📈 **Escalabilidade**: Processa leads continuamente sem intervenção humana
- 💰 **Custo-efetivo**: Opera no plano gratuito do Gemini com estratégias de rate limiting

## ✨ Features

- 🔄 **Orquestração com Apache Airflow**: Pipeline robusto com retry automático e logging
- 🧠 **IA Generativa (Gemini 2.5 Flash)**: Análise contextual e geração de texto de alta qualidade
- 🌐 **Web Search Integration**: Pesquisa automática via Serper.dev
- 📊 **Google Sheets como Interface**: Zero código para adicionar novos leads
- 🛡️ **Resiliência a Falhas**: Smart retry com backoff exponencial para rate limits
- 🔒 **Seguro por Design**: Credenciais isoladas, sem hardcoding de secrets
- 🐳 **Totalmente Dockerizado**: Deploy com um único comando

## 🏗️ Arquitetura

### Fluxo de Dados

```
┌─────────────────┐
│  Google Sheets  │ ◄── Input (Novos Leads)
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         Apache Airflow (DAG)            │
│  ┌───────────────────────────────────┐  │
│  │  1. Research Node                 │  │
│  │     └─► Serper API (Web Search)   │  │
│  ├───────────────────────────────────┤  │
│  │  2. Analysis Node                 │  │
│  │     └─► Gemini 2.5 Flash          │  │
│  │         (Lead Scoring + Analysis) │  │
│  ├───────────────────────────────────┤  │
│  │  3. Drafting Node                 │  │
│  │     └─► Gemini 2.5 Flash          │  │
│  │         (Email Generation - AIDA) │  │
│  └───────────────────────────────────┘  │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│  Google Sheets  │ ◄── Output (Resultados)
└─────────────────┘
```

### Stack Tecnológica

| Componente | Tecnologia | Função |
|------------|-----------|--------|
| **Orquestração** | Apache Airflow 2.8 | Agendamento e monitoramento do pipeline |
| **LLM** | Google Gemini 2.5 Flash | Análise de dados e geração de texto |
| **Framework IA** | LangGraph + LangChain | Construção de agentes multi-step |
| **Web Search** | Serper.dev | Pesquisa de informações em tempo real |
| **Database** | PostgreSQL 13 | Metadados do Airflow |
| **Interface** | Google Sheets API | I/O de leads |
| **Container** | Docker + Docker Compose | Infraestrutura isolada |

## 📦 Pré-requisitos

- **Docker** (versão 20.10+) e **Docker Compose** (versão 2.0+)
- **Conta Google Cloud** (para credenciais do Sheets API)
- **API Keys**:
  - [Google AI Studio](https://makersuite.google.com/app/apikey) (Gemini - gratuito)
  - [Serper.dev](https://serper.dev/) (100 buscas grátis/mês)

## 🚀 Instalação

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/marketing-ai-agent.git
cd marketing-ai-agent
```

### 2. Configure as credenciais do Google Sheets

```bash
# Crie a pasta de configuração
mkdir -p config

# Coloque seu arquivo de credenciais JSON aqui
# (baixado do Google Cloud Console)
mv ~/Downloads/seu-arquivo-credentials.json config/google_credentials.json
```

**Como obter as credenciais:**
1. Acesse [Google Cloud Console](https://console.cloud.google.com/)
2. Crie um novo projeto
3. Habilite a **Google Sheets API** e **Google Drive API**
4. Crie uma **Service Account**
5. Baixe o JSON de credenciais

### 3. Configure as variáveis de ambiente

```bash
# Copie o template
cp .env.example .env

# Edite com suas credenciais
nano .env
```

**Conteúdo do arquivo `.env`:**

```bash
# API Keys
GOOGLE_API_KEY=AIzaSy...  # Gemini API Key
SERPER_API_KEY=abc123...  # Serper API Key

# Google Sheets
GOOGLE_SHEETS_NAME=Marketing_AI_CRM
GOOGLE_CREDENTIALS_PATH=/opt/airflow/config/google_credentials.json

# Configurações do Agente
MIN_LEAD_SCORE=40
MAX_CONCURRENT_LEADS=1  # Recomendado: 1 para plano gratuito

# Airflow (opcional)
_AIRFLOW_WWW_USER_USERNAME=admin
_AIRFLOW_WWW_USER_PASSWORD=admin123
```

### 4. Prepare a planilha do Google Sheets

Crie uma planilha chamada `Marketing_AI_CRM` com as seguintes colunas (na ordem):

| A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|
| Nome do Lead | Empresa | Website | Status | Score | Analysis | Email |

**Compartilhe a planilha** com o email da Service Account (encontrado no JSON de credenciais).

### 5. Inicie os containers

```bash
# Build e inicialização
docker-compose up -d --build

# Verifique os logs
docker-compose logs -f airflow-scheduler
```

## ⚙️ Configuração

### Estrutura da Planilha

Para adicionar um novo lead, basta preencher:

| Coluna | Valor | Obrigatório |
|--------|-------|-------------|
| **Nome do Lead** | João Silva | ✅ |
| **Empresa** | TechCorp Ltda | ✅ |
| **Website** | https://techcorp.com.br | ✅ |
| **Status** | Novo Lead | ✅ |

As colunas **Score**, **Analysis** e **Email** são preenchidas automaticamente pelo agente.

### Ajustes de Performance

**Para plano gratuito do Gemini:**
```bash
MAX_CONCURRENT_LEADS=1  # 1 lead a cada 15 min
```

**Para contas pagas:**
```bash
MAX_CONCURRENT_LEADS=5  # Até 5 leads simultâneos
```

## 📖 Uso

### Acessar o Airflow UI

```bash
# Abra o navegador em:
http://localhost:8080

# Login:
# Usuário: admin
# Senha: admin123
```

### Executar Manualmente

No Airflow UI:
1. Localize a DAG `marketing_ai_agent_v1`
2. Clique em **▶️ Trigger DAG**
3. Acompanhe a execução em **Graph View**

### 🕵️‍♂️ Observabilidade e Logs (Execução Robusta)

Uma das maiores forças deste projeto é o tratamento de erros e limites de API.

Os logs do Airflow abaixo demonstram a lógica de **"Smart Retry"** e **"Rate Limiting"** em ação. O agente detecta a necessidade de pausa estratégica para respeitar a cota gratuita do Gemini, espera o tempo necessário e retoma a execução automaticamente, sem falhar a pipeline.

![Logs de Execução no Airflow mostrando resiliência](docs/logs.png)
*Evidência técnica: O log mostra a pausa estratégica de 60s e a retomada bem-sucedida após o processamento.*

### Monitorar Resultados

Os resultados aparecem em tempo real na planilha do Google Sheets:

![Results Example](docs/planilha_preenchida.png)

**Exemplo de email gerado:**

```
Assunto: TechCorp: Como resolver [Pain Point Identificado]?

Olá João,

Notei que a TechCorp atua em [setor] e pode estar enfrentando desafios como [pain point 1] e [pain point 2].

Na Alex Data Solutions, ajudamos empresas similares a [benefício específico] através de [solução].

Teria 15 minutos essa semana para uma conversa rápida?

Abraços,
Alex Mendes
Alex Data Solutions
```

## 📁 Estrutura do Projeto

```
marketing-ai-agent/
│
├── dags/
│   └── marketing_agent_dag.py      # Definição da DAG do Airflow
│
├── modules/
│   ├── __init__.py
│   ├── config.py                   # Configurações centralizadas
│   ├── marketing_agent.py          # Lógica do agente (LangGraph)
│   └── gsheets_handler.py          # Integração com Google Sheets
│
├── config/
│   └── google_credentials.json     # Credenciais (NÃO versionar!)
│
├── docs/
│   ├── architecture.png
│   └── results.png
│
├── docker-compose.yaml             # Orquestração dos serviços
├── Dockerfile                      # Imagem customizada do Airflow
├── requirements.txt                # Dependências Python
├── .env.example                    # Template de variáveis
├── .gitignore
└── README.md
```

## 🗺️ Roadmap

- [ ] **Integração com CRM** (HubSpot, Salesforce)
- [ ] **Envio automático de emails** via SendGrid/SMTP
- [ ] **Dashboard de métricas** (Taxa de resposta, conversão)
- [ ] **A/B Testing** de templates de email
- [ ] **Análise de sentimento** das respostas
- [ ] **Multi-idioma** (EN, ES)
- [ ] **Fine-tuning** do modelo para o setor específico

## 🐛 Troubleshooting

### Erro: `ResourceExhausted: 429 Quota exceeded`

**Causa:** Limite de requisições do Gemini atingido.

**Solução:**
1. Reduza `MAX_CONCURRENT_LEADS` para 1
2. Aumente o intervalo da DAG para `*/30 * * * *` (30 min)
3. Verifique se não há múltiplas instâncias rodando

### Erro: `Permission denied` no Google Sheets

**Causa:** Service Account sem acesso à planilha.

**Solução:**
1. Abra a planilha no Google Sheets
2. Clique em **Compartilhar**
3. Adicione o email da Service Account (ex: `agent@projeto.iam.gserviceaccount.com`)
4. Dê permissão de **Editor**

### Containers não iniciam

```bash
# Limpe volumes antigos
docker-compose down -v

# Recrie do zero
docker-compose up -d --build --force-recreate

# Verifique logs
docker-compose logs -f
```

### Variáveis de ambiente não propagam

**Windows:**
```bash
# Use --env-file explicitamente
docker-compose --env-file .env up -d --build
```

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor:

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/NovaFuncionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/NovaFuncionalidade`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 📞 Contato

**Alex Mendes** - [@seu-linkedin](https://linkedin.com/in/alex-mendes-80244b292)

---

⭐ Se este projeto foi útil para você, considere dar uma estrela no GitHub!
