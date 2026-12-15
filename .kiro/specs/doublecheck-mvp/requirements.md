# Requisitos: DoubleCheck MVP

## Introdução

O DoubleCheck permite registrar deploys, montar o checklist de validação, executar os testes manualmente com arquivos e evidências, e consultar o histórico. O MVP atende um produto, até 10 usuários com o mesmo acesso, e roda sem custo.

## Glossário

- **Produto:** sistema validado.
- **Deploy:** publicação de uma versão de um produto em um ambiente.
- **Teste:** procedimento reutilizável da biblioteca, com versões imutáveis.
- **Execução:** ocorrência de uma versão de teste dentro de um deploy.
- **Escopo da execução:** `padrao` (regressão) ou `especifico` (demanda do deploy).

## Requisitos

### R1. Acesso
**História:** como usuário, quero entrar com e-mail e senha para usar a plataforma.
1. O sistema exige autenticação em todas as telas e rotas da API, exceto o login.
2. Senhas são armazenadas apenas como hash.
3. Qualquer usuário autenticado pode cadastrar outros usuários. Não há perfis diferentes.
4. O primeiro usuário é criado por um comando de linha de configuração inicial.

### R2. Produtos e ambientes
1. O usuário cadastra produto com nome e descrição.
2. Cada produto tem ambientes (Desenvolvimento, Homologação, Produção), com nome, tipo e URL.
3. Cada produto tem módulos e categorias de teste.
4. Os dados de um produto não aparecem em outro.

### R3. Biblioteca de testes
1. O usuário cadastra teste com nome, descrição, objetivo, módulo, categoria, pré-requisitos, passos, resultado esperado, evidências esperadas, criticidade (Crítica, Alta, Média, Baixa), tempo estimado e tipo de execução.
2. Cada alteração de conteúdo cria uma nova versão. Versões antigas permanecem consultáveis e inalteradas.
3. O usuário anexa arquivos ao teste, com papel de entrada, referência ou apoio.
4. A lista permite filtrar por módulo, categoria e criticidade.

### R4. Deploys
1. O usuário registra deploy com produto, versão, ambiente, data, responsável, descrição e itens de demanda digitados manualmente (chave e título).
2. O status inicial é "Aguardando validação".
3. Status possíveis: Aguardando validação, Em validação, Aprovado com ressalvas, Aprovado, Reprovado.
4. O deploy lista todo o histórico por produto e ambiente.

### R5. Checklist do deploy
1. Ao criar o deploy, o usuário seleciona quais testes padrão entram (todos ou parte).
2. O usuário adiciona testes específicos ao deploy, usando um teste da biblioteca ou criando um novo, com escopo `especifico`.
3. Cada item do checklist guarda a versão do teste vigente no momento da seleção.
4. Itens de demanda do deploy sempre são validados manualmente.

### R6. Execução manual
1. O usuário abre um teste do deploy e vê instruções, pré-requisitos e resultado esperado.
2. O usuário baixa os arquivos do teste.
3. O usuário envia arquivos resultantes e evidências (capturas de tela e outros) e escreve observações.
4. Resultados possíveis: Aprovado, Reprovado, Bloqueado, Não executado, Aprovado com ressalvas.
5. Reprovado e Bloqueado exigem observação.
6. A execução registra quem executou e quando.
7. Reabrir ou alterar o resultado fica registrado no histórico da execução.

### R7. Decisão final
1. O sistema mostra o consolidado: total, por resultado, pendentes e itens críticos não aprovados.
2. O sistema sugere um status, sem aplicá-lo automaticamente.
3. O usuário que executou testes do deploy registra a decisão final com justificativa.
4. A decisão grava usuário, data e justificativa.

### R8. Arquivos
1. Arquivos ficam em `storage/` na máquina do servidor, por meio de uma interface de armazenamento.
2. O sistema guarda nome, tamanho, SHA-256 e tipo de cada arquivo.
3. O limite de upload é configurável (padrão 100 MB).
4. O download exige autenticação.

### R9. Dashboard e histórico
1. O dashboard mostra deploys recentes, aguardando validação, aprovados e reprovados, testes pendentes, executados e bloqueados, e taxa de aprovação.
2. Permite filtrar por produto, ambiente, período e versão.
3. A consulta de uma execução antiga mostra a versão do teste usada na época.

### R10. Rastreabilidade
1. Toda criação, alteração e decisão grava ator, data e o que mudou.
2. Erros são registrados em log, sem expor detalhes internos ao usuário.

## Fora do escopo do MVP
Comparação de arquivos, JIRA, Release Notes, IA, MCP, automação de navegador, perfis de acesso.
