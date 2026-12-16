# Design: DoubleCheck MVP

## Visão geral

Monólito modular. O frontend React consome a API REST do FastAPI. O backend grava dados em SQLite e arquivos em `storage/`.

```
Navegador (React) -> API FastAPI -> SQLite
                                 -> storage/ (via FileStorage)
```

## Estrutura de pastas

```
doublecheck/
  backend/
    app/
      core/          # configuração, banco, segurança, logging
      modules/
        identity/ products/ test_library/ deploys/
        executions/ files/ audit/ dashboard/
      main.py
    migrations/      # Alembic
    tests/
  frontend/
    src/ api/ components/ features/ pages/
  docs/
  storage/           # ignorado pelo git
  .env.example
```

Cada módulo contém `models.py`, `schemas.py`, `service.py` e `router.py`. Os routers ficam finos e a regra de negócio fica no `service`.

## Modelo de dados

- `users(id, name, email, password_hash, active, created_at)`
- `products(id, name, description, settings_json, created_at)`
- `environments(id, product_id, name, type, url)`
- `product_modules(id, product_id, name)`
- `test_categories(id, product_id, name)`
- `test_cases(id, product_id, module_id, category_id, execution_type, kind, active)`, onde `kind` é `padrao` (regressão) ou `especifico` (criado para um deploy). A versão vigente é a de maior `version_no`, sem `current_version_id`, para evitar chave circular e inconsistência
- `test_case_versions(id, test_case_id, version_no, name, description, objective, preconditions, steps, expected_result, expected_evidence, criticality, est_minutes, created_by, created_at)`. Imutável.
- `files(id, storage_key, filename, size, sha256, mime, uploaded_by, created_at)`
- `test_case_version_files(version_id, file_id, role)`, role em `entrada|referencia|apoio`.
- `deploys(id, product_id, environment_id, version_label, deployed_at, responsible_id, description, status, decided_by, decided_at, decision_note)`
- `deploy_items(id, deploy_id, key, title)`: demandas digitadas manualmente.
- `executions(id, deploy_id, test_case_version_id, scope, result, executed_by, started_at, finished_at, notes)`
- `execution_attachments(id, execution_id, file_id, kind)`, kind em `evidencia|resultado`.
- `execution_events(id, execution_id, actor_id, from_result, to_result, note, at)`: histórico do resultado.
- `audit_log(id, entity, entity_id, action, actor_id, diff_json, at)`

Regras de integridade:
- `test_case_versions` nunca recebe UPDATE. Editar cria uma linha nova e atualiza `current_version_id`.
- `executions.test_case_version_id` aponta para a versão fixa escolhida ao montar o checklist.
- Todo acesso filtra por `product_id`.

## Armazenamento

Interface `FileStorage` com `save`, `open`, `delete` e `exists`. A implementação `LocalFileStorage` grava em `storage/<aaaa>/<mm>/<uuid>`. O nome original fica só no banco. A implementação futura `S3FileStorage` usa a mesma interface.

## API (resumo)

Prefixo `/api`. Documentação automática em `/docs`.
- `POST /auth/login`, `GET /auth/me`, `POST /users`
- `/products`, `/products/{id}/environments`, `/products/{id}/modules`, `/products/{id}/categories`
- `/products/{id}/tests`, `POST /tests/{id}/versions`
- `/deploys`, `/deploys/{id}/checklist`, `/deploys/{id}/decision`, `/deploys/{id}/summary`
- `/executions/{id}`, `POST /executions/{id}/result`, `POST /executions/{id}/attachments`
- `/files/{id}/download`
- `/dashboard`

## Segurança

- Senha com hash forte (argon2 ou bcrypt). Sessão por token JWT com expiração.
- Segredos em `.env`. Valida tamanho e tipo no upload e nunca usa o nome original como caminho.
- CORS restrito à origem do frontend. Download só autenticado.
- Acesso externo dos colegas: a definir (rede local, Tailscale ou Cloudflare Tunnel). Nunca expor sem HTTPS fora da rede privada.

## Evolução prevista (sem implementar agora)

- `comparator/`: pacote independente de módulos de deploy e execução.
- `integrations/`: adaptadores de JIRA, IA e automação por interfaces. `deploy_items` ganha `source` e `external_id`.
- PostgreSQL: trocar a URL do banco e rodar as migrações.

## Estratégia de testes

Testes automatizados do backend para as regras críticas: versionamento imutável, isolamento por produto, decisão final e consolidado. Testes do frontend ficam para depois do MVP, a menos que você peça antes.
