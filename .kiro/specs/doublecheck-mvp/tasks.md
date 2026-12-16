# Tarefas: DoubleCheck MVP

Marque `[x]` ao concluir. Cada tarefa vira uma branch e um Pull Request.

## Etapa 0: Esqueleto
- [x] 0.1 Criar backend FastAPI com estrutura de módulos, configuração por `.env` e `.env.example`
- [x] 0.2 Configurar SQLAlchemy e Alembic com SQLite
- [x] 0.3 Implementar usuários, login com hash de senha e token JWT (R1)
- [x] 0.4 Criar comando de configuração inicial para o primeiro usuário
- [x] 0.5 Criar frontend React + TypeScript + Vite com tela de login e layout base
- [x] 0.6 Registrar log de erros e `audit_log` base (R10)
- [x] 0.7 Documentar no README como instalar e rodar

## Etapa 1: Produtos e ambientes
- [x] 1.1 CRUD de produtos (R2)
- [x] 1.2 CRUD de ambientes, módulos e categorias por produto
- [x] 1.3 Telas de produtos, ambientes, módulos e categorias
- [ ] 1.4 Cadastrar o produto piloto

## Etapa 2: Biblioteca de testes
- [x] 2.1 Interface `FileStorage` e `LocalFileStorage` (R8)
- [x] 2.2 Upload e download autenticados, com SHA-256 e limite configurável
- [x] 2.3 Modelo e API de testes com versões imutáveis (R3)
- [x] 2.4 Anexar arquivos de entrada, referência e apoio às versões
- [x] 2.5 Telas de lista, filtro, edição e histórico de versões
- [x] 2.6 Testes automatizados do versionamento imutável

## Etapa 3: Deploys e checklist
- [x] 3.1 Modelo e API de deploys e itens de demanda (R4)
- [x] 3.2 Montagem do checklist com testes padrão e específicos (R5)
- [x] 3.3 Telas de criação, lista e detalhe do deploy
- [x] 3.4 Testes automatizados do isolamento por produto

## Etapa 4: Execução manual
- [x] 4.1 API de execução: resultado, observações, anexos e histórico de eventos (R6)
- [x] 4.2 Tela de execução com instruções, downloads, uploads e resultado
- [x] 4.3 Regra de observação obrigatória para Reprovado e Bloqueado
- [x] 4.4 Indicadores de pendente, em andamento e concluído na lista

## Etapa 5: Decisão, dashboard e histórico
- [ ] 5.1 Consolidado do deploy e status sugerido (R7)
- [ ] 5.2 Decisão final com justificativa e auditoria
- [ ] 5.3 Dashboard com filtros (R9)
- [ ] 5.4 Histórico por deploy e por teste, mostrando a versão usada
- [ ] 5.5 Validação ponta a ponta com o fluxo piloto

## Pendências de decisão
- [ ] Forma de acesso dos colegas (rede local, Tailscale ou Cloudflare Tunnel)
- [ ] Controle de tarefas: JIRA ou Issues do GitHub
- [x] Testes padrão pré-selecionados no deploy: todos vêm marcados, com atalhos "Só Crítica e Alta" e "Nenhum"
- [ ] Fluxo e arquivos do piloto (Paulo fornece)
