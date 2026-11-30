# Sistema de Controle Bancário

Aplicação de demonstração para cadastro de clientes, abertura de contas e movimentações bancárias. O projeto foi desenvolvido em Python com orientação a objetos, interface web, API HTTP e persistência em SQLite. Não há dependências externas de execução.

> Projeto didático. Os dados iniciais são fictícios e a aplicação não implementa autenticação; não deve ser usada para operações bancárias reais.

## Funcionalidades

- Cadastro de clientes com validação de CPF, nome, e-mail e telefone.
- Abertura de conta corrente e poupança para clientes cadastrados.
- Depósitos, saques e transferências entre contas.
- Consulta de saldo, extrato e resumo financeiro.
- Encerramento de conta com saldo zerado e posterior reativação.
- Fechamento mensal: tarifa e juros de cheque especial na conta corrente; rendimento e reinício da contagem de saques na poupança.
- Exportação de contas e extratos em CSV.

## Executar localmente

Requer **Python 3.10 ou superior**. Na raiz do repositório:

```bash
python3 main.py
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000). No Windows, use `python main.py` caso `python3` não esteja disponível. Encerre o servidor com `Ctrl+C`.

Na primeira execução com um banco vazio, a aplicação cria `data/banco.sqlite3` e cadastra clientes, contas e movimentações fictícias para demonstração. As alterações feitas pela interface ou pela API são salvas nesse arquivo. Para começar novamente com os dados de exemplo, encerre o servidor, remova o arquivo SQLite e inicie a aplicação. Faça uma cópia antes se quiser preservar os dados.

Para escolher endereço, porta ou arquivo do banco:

```bash
python3 main.py --host 127.0.0.1 --port 8080 --db data/outro-banco.sqlite3
```

Os valores padrão são `127.0.0.1`, `8000` e `data/banco.sqlite3`. O endereço padrão limita o acesso à máquina local.

## Regras principais

| Modalidade | Saques | Fechamento mensal |
| --- | --- | --- |
| Corrente | Permite usar o saldo e o limite de cheque especial configurado. | Cobra juros sobre saldo negativo e tarifa de manutenção. |
| Poupança | Exige saldo suficiente e respeita o limite de saques configurado. | Reinicia a contagem de saques e credita rendimento sobre saldo positivo. |

A rotina de fechamento é acionada manualmente; não existe agendamento automático. Evite executá-la mais de uma vez para o mesmo período, pois cada execução aplica novamente os lançamentos. Para encerrar uma conta, o saldo precisa estar zerado.

## Estrutura

| Caminho | Responsabilidade |
| --- | --- |
| `banco_app/domain/` | Clientes, contas, transações, regras de negócio e exceções. |
| `banco_app/infrastructure/` | Leitura e gravação no SQLite; funções de importação e exportação CSV. |
| `banco_app/web/server.py` | Servidor HTTP, rotas da API e entrega da interface. |
| `banco_app/web/static/` | Interface em HTML, CSS e JavaScript. |
| `main.py` | Argumentos de inicialização e execução do servidor. |
| `tests/` | Testes de domínio, persistência, CSV e HTTP. |

A função de importação de clientes por CSV existe em `banco_app/infrastructure/csv_io.py`, mas não possui uma rota HTTP nem controle na interface.

## API e modelagem

A API recebe JSON nas operações de escrita e responde em JSON, exceto nas rotas de download CSV. Consulte [docs/API.md](docs/API.md) para as rotas, campos e exemplos. Os diagramas de classes, sequência e estados estão em [docs/UML.md](docs/UML.md).

## Testes

Na raiz do repositório:

```bash
python3 -m unittest discover -s tests -v
```
