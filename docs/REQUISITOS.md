# Requisitos — Sistema de Controle Bancário

## Problema e objetivo

O trabalho representa operações de um banco fictício para demonstrar orientação a objetos. A aplicação permite manter clientes e contas, movimentar valores, consultar históricos e aplicar regras distintas para conta corrente e poupança. O objetivo é oferecer um fluxo funcional que evidencie encapsulamento, herança, polimorfismo, relacionamentos entre objetos e tratamento de erros.

## Escopo

Inclui uma interface web local, API HTTP, armazenamento em SQLite e exportação CSV. O sistema cria registros fictícios no primeiro uso de um banco vazio. Não integra instituições financeiras, não executa pagamentos reais e não possui autenticação, autorização ou agendamento de tarefas. A função de importação de clientes CSV existe no módulo de infraestrutura, mas não está disponível na interface ou na API.

## Atores

| Ator | Papel |
| --- | --- |
| Operador | Usa a interface ou a API para cadastrar clientes, abrir contas, consultar dados e executar operações. |
| Sistema | Valida regras, registra transações e grava o estado no SQLite. |

O termo operador descreve quem utiliza a aplicação; o software não diferencia perfis de acesso.

## Requisitos funcionais

| ID | Requisito | Implementação |
| --- | --- | --- |
| RF01 | Cadastrar cliente com nome, CPF, e-mail e telefone opcional. | `Banco.cadastrar_cliente`, `POST /api/clientes` |
| RF02 | Consultar clientes e localizar um cliente por identificador ou CPF no domínio. | `Banco.buscar_cliente_por_id`, `Banco.buscar_cliente_por_cpf`, `GET /api/clientes` |
| RF03 | Abrir conta corrente ou poupança para cliente existente, com saldo inicial opcional. | `Banco.abrir_conta_corrente`, `Banco.abrir_conta_poupanca`, `POST /api/contas` |
| RF04 | Consultar contas, filtrá-las por cliente e obter resumo consolidado. | `GET /api/contas`, `GET /api/resumo` |
| RF05 | Depositar e sacar em conta ativa, respeitando a modalidade. | `Banco.depositar`, `Banco.sacar` |
| RF06 | Transferir entre duas contas ativas distintas, registrando saída e entrada. | `Banco.transferir` |
| RF07 | Consultar extrato completo ou por tipo de transação. | `GET /api/contas/<numero>/extrato` |
| RF08 | Exportar contas e extrato para CSV. | `GET /api/contas.csv`, `GET /api/contas/<numero>/extrato.csv` |
| RF09 | Encerrar conta com saldo zerado e reativar conta encerrada. | `Banco.encerrar_conta`, `Banco.reativar_conta` |
| RF10 | Aplicar fechamento mensal às contas ativas. | `Banco.processar_fechamento_mensal` |
| RF11 | Salvar clientes, contas e transações e recuperar esses dados após reiniciar o servidor. | `RepositorioSQLite` |

## Regras de negócio

| ID | Regra |
| --- | --- |
| RN01 | O CPF deve ter 11 dígitos válidos e não pode estar cadastrado para outro cliente. |
| RN02 | Nome precisa ter pelo menos três caracteres; e-mail deve ter formato válido; telefone preenchido deve ter ao menos oito dígitos. |
| RN03 | Saldo inicial não pode ser negativo; valores de transação devem ser maiores que zero. |
| RN04 | Conta corrente pode sacar até o saldo disponível, calculado com o limite de cheque especial. |
| RN05 | Poupança só permite saque com saldo suficiente e abaixo da cota de saques do ciclo atual. |
| RN06 | Transferência exige origem e destino distintos e ativos; registra uma transação em cada conta. |
| RN07 | Conta só pode ser encerrada com saldo exatamente zero; conta encerrada não aceita movimentação. |
| RN08 | O fechamento, acionado pelo operador, cobra juros sobre saldo negativo e tarifa na corrente; na poupança, zera o contador de saques e credita rendimento sobre saldo positivo. |
| RN09 | Cada execução do fechamento aplica novamente as regras; o código não verifica se o mês já foi processado. |

## Requisitos técnicos e limitações

- Linguagem Python 3.10 ou superior; execução local sem pacotes externos.
- Domínio organizado em `banco_app/domain/`; persistência e CSV em `banco_app/infrastructure/`; apresentação em `banco_app/web/`.
- SQLite em `data/banco.sqlite3` por padrão. A interface e a API usam um servidor HTTP com trava para acesso ao estado compartilhado.
- Dados monetários são tratados como `Decimal` no domínio e armazenados como texto no SQLite; a serialização JSON os converte em número.
- O sistema é um protótipo didático. Não atende aos requisitos de segurança ou auditoria de um banco de produção.

## Entidades e relacionamentos

| Entidade | Responsabilidade |
| --- | --- |
| `Cliente` | Dados cadastrais e validação do CPF. |
| `Conta` | Estado comum de contas, saldo, histórico, depósito, transferência e ciclo de vida. |
| `ContaCorrente` | Cheque especial, saque, tarifa e juros. |
| `ContaPoupanca` | Saques limitados e rendimento. |
| `Transacao` | Registro de valor, tipo, data, descrição e saldo após operação. |
| `Banco` | Cadastro e coordenação de clientes, contas e movimentações. |

`ContaCorrente` e `ContaPoupanca` especializam `Conta`. Cada conta possui um titular `Cliente` e um histórico de `Transacao`. O agregado `Banco` mantém os clientes e contas. Os detalhes de classes e fluxos estão em `docs/UML.md` e nos diagramas complementares da branch de modelagem.
