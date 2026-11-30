# API HTTP

O servidor usa como base `http://127.0.0.1:8000`, salvo se iniciado com outra porta ou endereço. As rotas de escrita aceitam um objeto JSON; envie `Content-Type: application/json`. Os exemplos abaixo usam os dados de demonstração criados no primeiro acesso a um banco vazio.

## Consultas

| Método | Rota | Resultado |
| --- | --- | --- |
| GET | `/api/resumo` | Totais de clientes, contas, transações e saldos consolidados. |
| GET | `/api/clientes` | Lista de clientes, em `clientes`. |
| GET | `/api/contas` | Lista de contas, em `contas`. Aceita `?cliente_id=<id>`. |
| GET | `/api/contas/<numero>/extrato` | Dados da conta e lista `transacoes`. Aceita `?tipo=<tipo>`. |
| GET | `/api/contas.csv` | Download da lista de contas em CSV. |
| GET | `/api/contas/<numero>/extrato.csv` | Download do extrato em CSV. |

Os valores aceitos em `tipo` são `DEPOSITO`, `SAQUE`, `TRANSFERENCIA_ENVIADA`, `TRANSFERENCIA_RECEBIDA`, `TARIFA` e `RENDIMENTO`. O filtro se aplica ao extrato JSON.

## Operações

| Método | Rota | Campos JSON |
| --- | --- | --- |
| POST | `/api/clientes` | `nome`, `cpf`, `email`; `telefone` opcional. |
| POST | `/api/contas` | `cliente_id`, `tipo_conta` (`CORRENTE` ou `POUPANCA`); demais campos abaixo. |
| POST | `/api/operacoes/deposito` | `numero_conta`, `valor`; `descricao` opcional. |
| POST | `/api/operacoes/saque` | `numero_conta`, `valor`; `descricao` opcional. |
| POST | `/api/operacoes/transferencia` | `numero_origem`, `numero_destino`, `valor`; `descricao` opcional. |
| POST | `/api/contas/<numero>/encerrar` | Corpo JSON vazio (`{}`). Requer saldo zerado. |
| POST | `/api/contas/<numero>/reativar` | Corpo JSON vazio (`{}`). |
| POST | `/api/banco/fechamento-mensal` | Corpo JSON vazio (`{}`). Aplica a rotina a todas as contas ativas. |

Na abertura de conta, `saldo_inicial` é opcional e começa em zero. Para `CORRENTE`, podem ser enviados `limite_cheque_especial` (padrão 500) e `tarifa_mensal` (padrão 19,90). Para `POUPANCA`, podem ser enviados `taxa_rendimento` (padrão 0,006, ou 0,6%) e `limite_saques_mensais` (padrão 5). O servidor não oferece alteração posterior desses parâmetros pela API.

## Exemplo de uso

Cadastre um cliente:

```bash
curl -X POST http://127.0.0.1:8000/api/clientes \
  -H "Content-Type: application/json" \
  -d '{"nome":"Cliente Exemplo","cpf":"52998224725","email":"cliente@exemplo.com"}'
```

Use um CPF válido que ainda não esteja cadastrado. **No banco padrão de demonstração, o CPF do exemplo já está em uso**, então essa chamada retornará erro de duplicidade. Você pode consultar `GET /api/clientes` e aproveitar o `id` de um cliente existente para abrir uma conta:

```bash
curl -X POST http://127.0.0.1:8000/api/contas \
  -H "Content-Type: application/json" \
  -d '{"cliente_id":"ID_DO_CLIENTE","tipo_conta":"POUPANCA","saldo_inicial":"100.00"}'
```

Depois, consulte `GET /api/contas` para obter o `numero` da conta e seu extrato em `/api/contas/<numero>/extrato`. Valores monetários podem ser enviados como strings decimais, como `"100.00"`.

## Respostas e erros

O cadastro de cliente e a abertura de conta retornam **201**. Consultas e outras operações bem-sucedidas retornam **200**. Erros de validação retornam **400**, cliente ou conta inexistente retorna **404**, e violações de regras de negócio, como saldo insuficiente, retornam **422**. Erros de domínio usam um objeto com `erro` e `tipo_erro`; rota inexistente responde com `erro`.

A aplicação não possui autenticação ou controle de permissões. Execute o servidor apenas em um ambiente de estudo confiável.
