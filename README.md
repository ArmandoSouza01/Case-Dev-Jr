# 📊 Trading Backtesting System API

Sistema completo de backtesting para estratégias de trading, desenvolvido com **FastAPI**, **PostgreSQL**, **Backtrader** e **Docker**.

## 🎯 Visão Geral

Este projeto implementa uma API REST profissional para backtesting de estratégias de trading, incluindo:

- **6 Estratégias de Trading**: SMA Cross, Breakout, Momentum, Donchian, Trend Following, Mean Reversion
- **Background Processing**: Execução assíncrona de backtests com FastAPI Background Tasks
- **Dados de Mercado**: Integração com Yahoo Finance com fallback para dados demo
- **Visualizações Profissionais**: Jupyter notebooks com equity curve, drawdown, sinais de trade e distribuição de retornos
- **Performance Completa**: Métricas de Sharpe, máximo drawdown, win rate, trades totais e análise ML

## 🚀 Tecnologias

- **Backend**: FastAPI + SQLAlchemy 2.0 (async)
- **Database**: PostgreSQL 15
- **Trading Engine**: Backtrader com estratégias customizadas
- **Data Source**: Yahoo Finance (yfinance 0.2.66)
- **Containerização**: Docker + Docker Compose
- **Visualização**: Jupyter Lab + Matplotlib + Plotly
- **Testes**: Pytest com cobertura completa
- **Risk Management**: ATR + 1% rule

## 📋 Pré-requisitos

- Docker e Docker Compose
- Python 3.11+ (para desenvolvimento local)
- Git

## ⚡ Quick Start

### 1. Clone o repositório
```bash
git clone <repository-url>
cd Projeto-Case-Dev-Jr
```

### 2. Inicie com Docker
```bash
docker-compose up --build
```

### 3. Acesse os serviços
- **API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs
- **Jupyter Notebook**: http://localhost:8888 (usar `make notebook`)
- **PostgreSQL**: localhost:5433

### 4. Teste a API
```bash
# Health check
curl http://localhost:8000/health

# Listar backtests
curl http://localhost:8000/api/v1/backtests/

# Executar backtest com mean reversion
curl -X POST "http://localhost:8000/api/v1/backtests/run" \
     -H "Content-Type: application/json" \
     -d '{
       "ticker": "AAPL",
       "start_date": "2023-01-01",
       "end_date": "2023-06-30",
       "strategy_type": "mean_reversion",
       "strategy_params": {
         "rsi_period": 14,
         "oversold_level": 30,
         "overbought_level": 70
       },
       "initial_cash": 50000.0,
       "commission": 0.001
     }'
```

## 🏗️ Arquitetura

```
app/
├── api/            # Endpoints da API
├── models/         # Modelos SQLAlchemy
├── schemas/        # Schemas Pydantic
├── services/       # Lógica de negócio
├── core/           # Configurações
└── utils/          # Utilitários

notebooks/          # Jupyter notebooks
tests/              # Testes automatizados
migrations/         # Migrações Alembic
```

## 📖 COMO USAR O SISTEMA

### 🚀 Fluxo Completo de Uso

#### 1. **Iniciar o Sistema**
```bash
# Subir todos os serviços
make up
# ou
docker-compose up -d

# Verificar se estão rodando
docker-compose ps

# Executar migrações e popular banco (primeira vez)
docker-compose exec app python scripts/run_migrations.py
docker-compose exec app python scripts/seed_database.py
```

#### 2. **Executar Backtest**
```bash
# Via curl
curl -X POST "http://localhost:8000/api/v1/backtests/run" \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "start_date": "2023-01-01",
    "end_date": "2023-06-30",
    "strategy_type": "trend_following",
    "strategy_params": {"fast": 10, "slow": 20},
    "initial_cash": 50000.0,
    "commission": 0.001
  }'

# Resposta: {"id": "uuid-do-backtest", "status": "pending"}
```

#### 3. **Monitorar Status**
```bash
# Verificar status do backtest
curl "http://localhost:8000/api/v1/backtests/{backtest_id}/results"

# Status pode ser: pending → running → completed/failed
```

#### 4. **Visualizar Resultados no Notebook**
```bash
# Abrir Jupyter Notebook
make notebook

# Acesse: http://localhost:8888
# Abra: notebooks/backtest_visualization.ipynb
# Substitua BACKTEST_ID pelo UUID retornado
# Execute as células para gerar gráficos
```

### 🎯 Estratégias Disponíveis

| Estratégia | Parâmetros | Descrição |
|------------|------------|-----------|
| `sma_cross` | `fast_period`, `slow_period` | Cruzamento de médias móveis |
| `trend_following` | `fast`, `slow` | Seguimento de tendência |
| `mean_reversion` | `rsi_period`, `oversold_level`, `overbought_level` | Reversão à média com RSI |
| `breakout` | `entry_period`, `exit_period` | Quebra de resistência/suporte |
| `momentum` | `lookback_period`, `momentum_threshold` | Estratégia de momentum |
| `donchian` | `period` | Canal de Donchian |

### 📊 Monitoramento via API

#### Listar todos os backtests
```bash
curl "http://localhost:8000/api/v1/backtests/"
```

#### Ver resultado específico
```bash
curl "http://localhost:8000/api/v1/backtests/{id}/results"
```

#### Executar backtest pendente
```bash
curl -X POST "http://localhost:8000/api/v1/backtests/{id}/run"
```

#### Ver métricas de performance
```bash
curl "http://localhost:8000/api/v1/backtests/{id}/metrics"
```

### 🛠️ Comandos Makefile Úteis

```bash
make help        # Ver todos comandos disponíveis
make up          # Subir serviços
make down        # Parar serviços
make restart     # Reiniciar serviços
make logs        # Ver logs da API
make shell       # Abrir shell no container
make notebook    # Iniciar Jupyter notebook
make test        # Executar testes
```

### 🔍 Monitoramento e Manutenção

#### Verificar status dos backtests
```bash
# Ver logs da API
make logs-api

# Executar backtest pendente
curl -X POST "http://localhost:8000/api/v1/backtests/{id}/run"

# Listar todos backtests
curl "http://localhost:8000/api/v1/backtests/"
```

#### Verificar saúde do sistema
```bash
# Health check da API
curl "http://localhost:8000/health"

# Status do banco de dados
docker-compose exec postgres psql -U postgres -d trading_backtest -c "\dt"
```

## 🔧 TESTANDO OS ENTREGÁVEIS

### 1. 📁 **Repositório e Docker**
```powershell
# Verificar se containers estão rodando
docker-compose ps

# Testar API básica
curl http://localhost:8000/health
curl http://localhost:8000/docs  # Documentação interativa
```

### 2. 🗄️ **Migrações e Seed**
```powershell
# Verificar migrações
docker-compose exec app python scripts/run_migrations.py

# Verificar dados carregados
curl http://localhost:8000/api/v1/symbols/
```

### 3. 🔧 **Coleção de Requests**
- **VS Code**: Instale extensão "REST Client" e abra `api_requests.http`
- **Postman**: Importe o arquivo `api_requests.http`
- **Thunder Client**: Importe como coleção

### 4. 📈 **Notebook de Visualização**

#### Workflow Completo de Visualização:

1. **Executar um Backtest via API:**
```bash
curl -X POST "http://localhost:8000/api/v1/backtests/run" \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "strategy_type": "mean_reversion",
    "strategy_params": {"rsi_period": 14}
  }'

# Resposta: {"id": "c545618d-...", "status": "pending"}
```

2. **Aguardar Processamento:**
```bash
# Monitorar até status = "completed"
curl "http://localhost:8000/api/v1/backtests/c545618d-.../results"
```

3. **Iniciar Jupyter Notebook:**
```bash
make notebook
# ou
docker-compose exec app jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root
```

4. **Acessar e Configurar:**
- Acesse: http://localhost:8888
- Abra: `notebooks/backtest_visualization.ipynb`
- Na **Célula 4**, substitua:
```python
BACKTEST_ID = "c545618d-d4d0-4d21-b011-6d0aa3a46bb5"  # SEU UUID AQUI
```

5. **Executar Visualizações:**
- Execute as células sequencialmente
- **Célula 6:** Gráficos de Equity Curve + Drawdown
- **Célula 8:** Análise de Trades (sinais compra/venda)
- **Célula 10:** Dashboard de Métricas de Performance

#### Visualizações Geradas:
✅ **Curva de Equity**: Evolução do portfólio ao longo do tempo
✅ **Drawdown Chart**: Perdas máximas durante o período
✅ **Trade Signals**: Pontos de compra (▲) e venda (▼)
✅ **Distribuição de PnL**: Histograma dos lucros/perdas
✅ **Métricas Dashboard**: Sharpe, Win Rate, Max Drawdown, etc.

### 5. 🧪 **Testes Automatizados**
```powershell
# Executar todos os testes
docker-compose exec app python scripts/run_tests.py

# Ou usar pytest diretamente
docker-compose exec app pytest tests/ -v --cov=app --cov-report=html

# Ver relatório de cobertura
# Abra: htmlcov/index.html (será criado no container)
```

## 📊 ACESSOS PRINCIPAIS

- **🌐 API**: http://localhost:8000
- **📖 Documentação**: http://localhost:8000/docs
- **❤️ Health Check**: http://localhost:8000/health
- **🗄️ Database**: localhost:5433 (postgres/postgres)
- **📓 Jupyter**: http://localhost:8888 (usar `make notebook`)

## 🎯 Sistema Totalmente Funcional:
- Background processing de backtests ✅
- Todas as 6 estratégias funcionando ✅
- Visualizações no Jupyter ✅
- API REST completa ✅
- Dados demo automáticos ✅

## 📁 ESTRUTURA DO PROJETO

```
├── README.md                          # Este arquivo
├── docker-compose.yml                 # Orquestração Docker
├── Dockerfile                         # Container Python 3.11
├── requirements.txt                   # Dependências Python
├── pytest.ini                       # Configuração testes
├── api_requests.http                 # 🔧 Requests HTTP
│
├── scripts/                          # 🗄️ Scripts utilitários
│   ├── run_migrations.py             # Migrações Alembic
│   ├── seed_data.py                  # Dados iniciais
│   └── run_tests.py                  # Testes com coverage
│
├── notebooks/                        # 📈 Análise
│   └── backtest_analysis.ipynb       # Notebook completo
│
├── tests/                            # 🧪 Testes
│   ├── conftest.py                   # Configuração pytest
│   ├── test_api.py                   # Testes endpoints
│   └── test_services.py              # Testes serviços
│
├── app/                              # Código principal
│   ├── main.py                       # FastAPI app
│   ├── core/                         # Config e database
│   ├── models/                       # SQLAlchemy models
│   ├── schemas/                      # Pydantic schemas
│   ├── services/                     # Lógica de negócio
│   ├── api/endpoints/                # Endpoints API
│   └── strategies/                   # Estratégias trading
│
└── alembic/                          # Migrações banco
    └── versions/
```

## 🎯 FUNCIONALIDADES IMPLEMENTADAS

### 📊 **API Endpoints**
- **Símbolos**: CRUD completo, busca, filtros
- **Dados**: Download Yahoo Finance, preços, indicadores
- **Estratégias**: SMA Crossover, Trend Following, Mean Reversion
- **Backtests**: Execução, resultados, métricas
- **Machine Learning**: Predições, modelos, features
- **Jobs**: Monitoramento, estatísticas

### 🤖 **Estratégias de Trading**
1. **SMA Cross**: Cruzamento de médias móveis simples
2. **Trend Following**: Seguimento de tendência
3. **Mean Reversion**: Reversão à média com RSI
4. **Breakout**: Quebra de resistência/suporte
5. **Momentum**: Estratégia baseada em momentum
6. **Donchian**: Canal de Donchian

### 📈 **Indicadores Técnicos**
- SMA (10, 20, 50, 200), EMA (10, 20, 50)
- RSI (14, 21), ATR (14, 21)
- Bollinger Bands, MACD, Stochastic, ADX

### 🧠 **Machine Learning**
- **Modelos**: Logistic Regression, Random Forest, SVM
- **Features**: Returns, RSI, SMA Ratio, Volatility
- **Predição**: Direção preço com confiança

## 🆘 SOLUÇÃO DE PROBLEMAS

### Problema: Containers não iniciam
```powershell
docker-compose down -v
docker system prune -f
docker-compose build --no-cache
docker-compose up -d
```

### Problema: Porta ocupada
```powershell
# Verificar porta 5434
netstat -an | findstr :5434

# Se ocupada, mude no docker-compose.yml para 5435
```

### Problema: API não responde
```powershell
# Ver logs
docker-compose logs app

# Reiniciar apenas app
docker-compose restart app
```

### Problema: Banco não conecta
```powershell
# Ver logs postgres
docker-compose logs postgres

# Testar conexão
docker-compose exec postgres psql -U postgres -d trading_backtest -c "\dt"
```

## 🌱 POPULAR BANCO COM DADOS DE TESTE

Para facilitar os testes, use o script de seed que popula automaticamente o banco:

### Opção 1: Script automático (Recomendado)
```bash
# Linux/Mac
./scripts/run_seed.sh

# Windows
scripts\run_seed.bat
```

### Opção 2: Via Docker diretamente (Recomendado)
```bash
# Popular dados (mantém dados existentes)
docker-compose exec app python scripts/seed_database.py

# Limpar e popular (remove todos os dados existentes)
docker-compose exec app python scripts/seed_database.py --clear
```

### 📋 Dados inseridos automaticamente:
- **24 símbolos** (AAPL, TSLA, PETR4.SA, BTC-USD, etc.)
- **2 anos de dados históricos** para 10 símbolos principais
- **Indicadores técnicos** (SMA, RSI, MACD, Bollinger Bands)
- **4 backtests de exemplo** prontos para testar

Após executar o seed, você pode:
- ✅ Testar todos os endpoints da API
- ✅ Executar backtests imediatamente
- ✅ Usar o notebook de visualização
- ✅ Não precisa inserir dados manualmente

## 🧪 EXECUTAR TESTES (COBERTURA ≥70%)

O sistema possui **suite completa de testes** com **pytest** e **cobertura ≥70%** dos módulos core:

### Opção 1: Script automático (Recomendado)
```bash
# Linux/Mac
./scripts/run_tests_docker.sh --html

# Windows
scripts\run_tests_docker.bat --html
```

### Opção 2: Via Docker diretamente
```bash
# Executar testes com cobertura
docker-compose exec app python -m pytest --cov=app --cov-report=html:htmlcov --cov-fail-under=70

# Apenas testes rápidos
docker-compose exec app python -m pytest -m "not slow" --cov=app

# Testes verbosos com cobertura detalhada
docker-compose exec app python -m pytest -v --cov=app --cov-report=term-missing
```

### 📊 Tipos de teste incluídos:
- **✅ Testes de Database** - Operações CRUD, transações, relacionamentos
- **✅ Testes de Models** - Validação, constraints, enums
- **✅ Testes de Services** - Lógica de negócio, error handling
- **✅ Testes de API** - Endpoints, validação, paginação
- **✅ Testes de Integration** - Fluxos completos E2E

### 🎯 Métricas de cobertura:
- **≥70% cobertura obrigatória** nos módulos core
- **Relatório HTML** detalhado em `htmlcov/index.html`
- **Relatório XML** para CI/CD
- **Falha automática** se cobertura < 70%

### 💡 Executar testes específicos:
```bash
# Apenas testes de database
docker-compose exec app python -m pytest tests/test_core/test_database.py -v

# Apenas testes de API
docker-compose exec app python -m pytest tests/test_api/ -v

# Apenas testes rápidos
docker-compose exec app python -m pytest -m "not slow"
```

## 🎉 STATUS FINAL

**✅ SISTEMA TRADING BACKTEST API - TOTALMENTE FUNCIONAL!**

### 🚀 **Funcionalidades Principais:**
1. ✅ **6 Estratégias de Trading** implementadas e validadas
2. ✅ **Background Processing** com FastAPI Background Tasks
3. ✅ **Jupyter Visualizations** com equity curve, drawdown e métricas
4. ✅ **API REST** completa com documentação Swagger
5. ✅ **Database PostgreSQL** com constraints e validações
6. ✅ **Docker Environment** totalmente configurado

### 🔧 **Arquitetura do Sistema:**
- **Background Processing**: Execução assíncrona com FastAPI Background Tasks
- **Database**: PostgreSQL com constraints e relacionamentos otimizados
- **Estratégias**: 6 estratégias de trading totalmente implementadas
- **API Design**: REST API com documentação automática
- **Visualizações**: Jupyter notebooks integrados

### 🚀 **Para começar rapidamente:**
```bash
# 1. Subir sistema
make up

# 2. Executar migrações e popular banco
docker-compose exec app python scripts/run_migrations.py
docker-compose exec app python scripts/seed_database.py

# 3. Executar backtest
curl -X POST "http://localhost:8000/api/v1/backtests/run" \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "strategy_type": "mean_reversion", "strategy_params": {"rsi_period": 14}}'

# 4. Visualizar no notebook
make notebook
# Acesse http://localhost:8888 e abra backtest_visualization.ipynb
```

### 📊 **Fluxo Completo Testado:**
API → Backtest → Background Processing → Database → Jupyter Visualization ✅

---

**🎯 SISTEMA COMPLETO, CORRIGIDO E TESTADO - PRONTO PARA USO!**
