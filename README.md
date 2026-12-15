# DoubleCheck

Plataforma de validação de deploys: organiza testes de regressão e testes específicos de cada deploy, registra a execução manual com evidências e mantém o histórico das validações.

Status: planejamento (nenhum código ainda).

## Documentos

- [docs/prompt-base.txt](docs/prompt-base.txt): visão completa do produto e plano em fases.
- [docs/decisoes.md](docs/decisoes.md): decisões tomadas e perguntas em aberto.

## Como trabalhar em equipe

- Branch principal: `main` (protegida, só recebe alterações por Pull Request).
- Cada tarefa vira uma Issue e uma branch `feature/<numero>-<descricao-curta>`.
- Commits e Pull Requests em português.
- Nada de arquivos de teste, bancos de dados ou credenciais no repositório (veja `.gitignore`).
