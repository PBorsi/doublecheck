# DoubleCheck

Plataforma de validação de deploys: organiza testes de regressão e testes específicos de cada deploy, registra a execução manual com evidências e mantém o histórico das validações.

Status: Etapa 0 (esqueleto, banco e login) concluída. Veja o andamento em `.kiro/specs/doublecheck-mvp/tasks.md`.

## Como rodar (desenvolvimento)

Requisitos: Python 3.12 ou superior e Node.js 20 ou superior. Testado com Python 3.14 e Node 24.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
# Edite o .env e preencha SECRET_KEY (o comando para gerar a chave está no próprio arquivo)
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\python -m app.cli criar-usuario --nome "Seu Nome" --email voce@exemplo.com
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

A documentação da API fica em http://localhost:8000/docs.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Acesse http://localhost:5173 e entre com o usuário criado.

### Testes do backend

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

## Documentos

- [docs/prompt-base.txt](docs/prompt-base.txt): visão completa do produto e plano em fases.
- [docs/decisoes.md](docs/decisoes.md): decisões tomadas e perguntas em aberto.

## Como trabalhar em equipe

- Branch principal: `main` (protegida, só recebe alterações por Pull Request).
- Cada tarefa vira uma Issue e uma branch `feature/<numero>-<descricao-curta>`.
- Commits e Pull Requests em português.
- Nada de arquivos de teste, bancos de dados ou credenciais no repositório (veja `.gitignore`).
