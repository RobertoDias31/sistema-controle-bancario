# Sistema de Controle Bancário (Python OO + Web + SQLite + CSV)

Projeto Integrador de **Orientação a Objetos, Modelagem UML e Desenvolvimento de Sistemas**.

## Arquitetura e Modularização

```text
banco_app/
├── domain/                  # Cérebro Orientado a Objetos (zero dependências externas)
│   ├── exceptions.py        # Hierarquia ErroBancario
│   ├── cliente.py           # Cliente com validação de CPF (módulo 11) e e-mail
│   ├── transacao.py         # Transacao imutável e Enum TipoTransacao
│   ├── conta.py             # Conta (ABC), ContaCorrente e ContaPoupanca (polimorfismo)
│   └── banco.py             # Agregador Banco (operações, transferências e fechamento mensal)
├── infrastructure/          # Persistência e interoperabilidade
│   ├── database.py          # RepositorioSQLite (tabelas clientes, contas, transacoes)
│   └── csv_io.py            # Exportação de extratos/contas e importação de clientes em CSV
└── web/                     # Camada de apresentação
    ├── server.py            # Servidor HTTP Python + API REST JSON/CSV
    └── static/              # Frontend HTML5, CSS3 e JavaScript
docs/
└── UML.md                   # Diagramas UML (Classes, Sequência, Estados e Casos de Uso)
tests/
├── test_dominio.py          # Testes unitários do núcleo OO
└── test_infra_e_web.py      # Testes de persistência SQLite, CSV e API HTTP
main.py                      # Ponto de entrada da aplicação
```

## Como Executar

1. **Iniciar a aplicação web** (Python 3.10+ sem dependências externas):
   ```bash
   python3 main.py --port 8000
   ```
   Acesse `http://127.0.0.1:8000` no navegador. Na primeira execução, o banco SQLite (`data/banco.sqlite3`) é criado automaticamente com dados iniciais de demonstração.

2. **Executar a suíte de testes automatizados**:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
