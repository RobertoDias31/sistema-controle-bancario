# Testes e apresentação

## Execução automatizada

Comando executado na raiz do repositório, em Python 3:

```bash
python3 -m unittest discover -s tests -v
```

Resultado observado em 30/11/2026: **9 testes passaram, nenhum erro ou falha**. A execução usa banco SQLite temporário nos testes de integração e não depende do arquivo `data/banco.sqlite3` da aplicação. Esse resultado corresponde ao código da branch `main` usado para preparar os documentos; as branches de documentação não alteram a lógica executável.

| Arquivo | Testes | Casos cobertos |
| --- | ---: | --- |
| `tests/test_dominio.py` | 6 | Cadastro e CPF, encapsulamento, conta corrente, poupança, transferência, encerramento e buscas inválidas. |
| `tests/test_infra_e_web.py` | 3 | Persistência e exportação/importação CSV; interface estática e fluxo HTTP com cadastro, abertura, saque inválido, fechamento, extrato e CSV. |

### Exemplos com valores verificáveis

| Caso | Entrada | Resultado esperado e verificado |
| --- | --- | --- |
| Corrente usa cheque especial | Saldo R$ 100,00, limite R$ 300,00, saque R$ 250,00 | Saldo R$ -150,00; tentativa posterior de sacar R$ 200,00 gera `SaldoInsuficienteError`. |
| Fechamento da corrente | Saldo R$ -150,00, juros de 5%, tarifa R$ 20,00 | Duas transações; saldo final R$ -177,50. |
| Limite da poupança | Saldo R$ 1.000,00; dois saques de R$ 100,00; limite de dois saques | Terceiro saque gera `LimiteExcedidoError`. Fechamento a 1% credita R$ 8,00 e saldo passa a R$ 808,00. |
| Transferência | Corrente R$ 500,00 → poupança R$ 200,00; valor R$ 150,00 | Duas transações; saldos finais R$ 350,00 em ambas. |
| Encerramento | Conta com R$ 50,00 | Erro até zerar saldo; após encerrar, depósito gera `ContaInativaError`; reativação volta a permitir operações. |
| HTTP: saque inválido | Saque de R$ 999,00 em poupança recém-aberta com R$ 300,00 | HTTP 422 e `SaldoInsuficienteError`. |
| Persistência | Gravar banco, carregar de novo e consultar contas | Cliente, modalidades, saldos e histórico são recuperados. |

Os testes de HTTP invocam o handler com um socket simulado. Eles verificam as respostas do servidor, mas não equivalem a um teste manual em navegador. Também não há teste automatizado para cada rota e cada erro possível.

## Verificação manual para a apresentação

Execute em Linux ou em ambiente com Python 3.10+:

```bash
python3 main.py --db data/apresentacao.sqlite3
```

Abra `http://127.0.0.1:8000`. Em um arquivo novo, o sistema carrega dados fictícios de demonstração. Na interface:

1. Mostre clientes e contas pré-cadastrados; escolha uma conta e abra o extrato.
2. Cadastre um cliente com CPF válido ainda não usado, abra uma conta e faça um depósito.
3. Efetue saque e transferência; confira os dois lançamentos de transferência nos extratos das contas envolvidas.
4. Tente sacar acima do saldo disponível ou cadastrar CPF duplicado e explique a mensagem de erro.
5. Exporte CSV e execute o fechamento mensal **uma vez**; confira a tarifa ou o rendimento.
6. Encerre o servidor e reinicie com o mesmo caminho de banco para mostrar a persistência.

A sequência acima é um **roteiro proposto**, não uma execução manual já concluída. Use apenas dados fictícios e um arquivo de banco separado para a apresentação. O fechamento não controla período; repetir a operação gera novas cobranças ou rendimentos.

## Divisão sugerida da explicação individual

Cada integrante deve conseguir explicar um objeto, uma operação que altera seu estado, um relacionamento, a regra aplicada e um erro. Uma divisão possível para três pessoas:

| Pessoa | Demonstração | Código e diagramas |
| --- | --- | --- |
| 1 | Cadastrar cliente e abrir conta; tentar CPF inválido. | `Cliente`, `Banco`, associação titular–conta, diagrama de classes e objetos. |
| 2 | Sacar em corrente e poupança; mostrar limite e saldo insuficiente. | `Conta`, subclasses, encapsulamento, polimorfismo e diagrama de sequência. |
| 3 | Transferir, consultar extratos e reiniciar o servidor. | `Banco.transferir`, `Transacao`, SQLite, diagramas de comunicação e atividades. |

Antes da entrega, o grupo deve executar o roteiro no ambiente da apresentação e conferir a renderização ou exportação dos arquivos `.puml`. A apresentação individual ainda depende de cada integrante.
