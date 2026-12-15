---
inclusion: always
---

# DoubleCheck: contexto do projeto

Plataforma web para validar deploys: biblioteca de testes reutilizáveis, execução manual com evidências e histórico imutável das validações. Idioma da interface, dos commits e da documentação: português do Brasil.

Referências: `docs/prompt-base.txt` (visão completa), `docs/decisoes.md` (decisões e pendências), `.kiro/specs/doublecheck-mvp/` (requisitos, design e tarefas).

## Regras de escopo

- O MVP cobre apenas as etapas 0 a 5 do `tasks.md`. Não implementar comparador, JIRA, Release Notes, IA, MCP nem Playwright. Apenas não fechar portas para eles.
- Se faltar informação sobre o produto validado, perguntar. Não inventar integrações, credenciais, endpoints nem comportamentos.
- A decisão final de um deploy é sempre humana.

## Stack

- Backend: Python + FastAPI, SQLAlchemy, Alembic. Banco SQLite no início, com código compatível com PostgreSQL.
- Frontend: React + TypeScript + Vite.
- Arquivos: disco local em `storage/` (fora do git), sempre acessados por uma interface `FileStorage` para permitir trocar por S3.
- Sem Docker no MVP. Deve rodar com Python e Node instalados.

## Regras de arquitetura

- Monólito modular: um pacote por contexto (`identity`, `products`, `test_library`, `deploys`, `executions`, `files`, `audit`, `dashboard`).
- Toda entidade de negócio pertence a um produto (`product_id`, direto ou por relação). Nada de regra fixa para um único sistema.
- Versões de teste são imutáveis. Cada execução guarda `test_case_version_id`. Editar um teste cria uma versão nova.
- Estruturar passos, pré-condições e resultados esperados como JSON, para permitir automação futura.
- Registrar em `audit_log` toda criação, alteração e decisão.
- Todos os usuários têm o mesmo nível de acesso. Quem executou os testes pode decidir o deploy.

## Convenções

- Segredos em `.env` (nunca versionar). Manter `.env.example` atualizado.
- Arquivos de usuário e bancos de dados ficam fora do git (ver `.gitignore`).
- Uma tarefa por branch (`feature/<id>-<descricao>`), integração por Pull Request na `main`.
- Commits curtos, em português, no imperativo ("Adiciona cadastro de produtos").
- Ao concluir uma etapa: informar o que foi feito, como testar e as pendências.
