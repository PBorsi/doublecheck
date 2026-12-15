# Decisões do projeto DoubleCheck

Atualizado em 15/12/2026.

## Decididas

| # | Tema | Decisão |
|---|---|---|
| 1 | Nome | DoubleCheck |
| 2 | Idioma | Português (interface e documentação) |
| 3 | Usuários | Até 10 pessoas, todas com o mesmo nível de acesso (sem perfis diferentes no MVP) |
| 4 | Custo | Gratuito no início, com segurança |
| 5 | Armazenamento de arquivos | Local, na máquina do responsável, atrás de uma interface de storage para trocar por S3 depois |
| 6 | Tamanho dos arquivos | Arquivos-base pequenos, abaixo de 100 MB. Limite de projeto: 1 GB |
| 7 | Aprovação final | Feita pelo mesmo usuário que executou os testes. O registro de auditoria guarda quem decidiu |
| 8 | Itens específicos do deploy | Sempre validação manual |
| 9 | Automação | Só os testes de regressão, em fase futura |
| 10 | Versionamento | Repositório online, trabalho por Issues e Pull Requests |
| 11 | Layout e cores | Seguirão outro projeto. Referências serão enviadas depois |
| 12 | Fluxo piloto e arquivos reais | Paulo produzirá os arquivos e desenhará os fluxos depois |

## Em aberto

1. **Acesso dos colegas à aplicação.** Se a aplicação e os arquivos ficam na máquina do Paulo, os outros 9 usuários precisam alcançá-la. Opções gratuitas: mesma rede local ou VPN da empresa; Tailscale (rede privada gratuita); Cloudflare Tunnel. Isso afeta a segurança e a disponibilidade (a máquina precisa estar ligada).
2. ~~Onde hospedar o repositório online.~~ Decidido: GitHub (repositório privado, gratuito, com colaboradores ilimitados). O Bitbucket foi descartado porque o plano gratuito aceita no máximo 5 usuários.
3. **Gatilho para montar o checklist do deploy.** Ideia atual: usar um status do JIRA para disparar. Definir na Fase 3, com o fluxo e o nome do status.
4. **Quais testes padrões entram por padrão num deploy.** Todos, ou só Crítica e Alta.
5. **Banco de dados.** Proposta: SQLite no início (sem instalar nada, gratuito, adequado a 10 usuários), com SQLAlchemy e migrações para trocar por PostgreSQL depois.

## Consequências das decisões

- Sem perfis: a tabela de papéis sai do MVP. Fica apenas a lista de usuários.
- Aprovação pelo executor: não há regra de "outra pessoa aprova". A rastreabilidade (quem, quando, justificativa) passa a ser a garantia principal.
- Docker não está instalado na máquina atual. O MVP deve rodar sem Docker (Python e Node instalados).
