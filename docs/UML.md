# Modelagem UML — Sistema de Controle Bancário

Este documento apresenta a modelagem UML completa do **Sistema de Controle Bancário**, alinhada diretamente às classes e pacotes implementados em `banco_app/domain/`.

---

## 1. Diagrama de Classes (Domínio OO)

Representa as 6 classes principais exigidas (`Banco`, `Cliente`, `Conta`, `ContaCorrente`, `ContaPoupanca`, `Transacao`), além da enumeração `TipoTransacao` e da hierarquia de exceções `ErroBancario`.

- **Agregação (`o--`)**: `Banco` gerencia `Cliente` (clientes podem existir independentemente das contas).
- **Composição (`*--`)**: `Banco` compõe/controla o ciclo de vida das instâncias de `Conta`, e `Conta` compõe seu histórico de `Transacao` (o extrato pertence exclusivamente à conta).
- **Associação (`-->`)**: Cada `Conta` referencia um `Cliente` titular (`titular`).
- **Herança / Generalização (`<|--`)**: `ContaCorrente` e `ContaPoupanca` estendem a classe abstrata `Conta`.

```mermaid
classDiagram
    direction TB

    class Banco {
        -__nome: str
        -__codigo: str
        -__agencia_padrao: str
        -__clientes: dict~str, Cliente~
        -__contas: dict~str, Conta~
        -__proximo_numero_conta: int
        +cadastrar_cliente(nome, cpf, email, telefone) Cliente
        +buscar_cliente_por_id(cliente_id) Cliente
        +buscar_cliente_por_cpf(cpf) Cliente
        +listar_clientes() list~Cliente~
        +abrir_conta_corrente(cliente_id, saldo_inicial, limite_cheque_especial, tarifa_mensal) ContaCorrente
        +abrir_conta_poupanca(cliente_id, saldo_inicial, taxa_rendimento, limite_saques_mensais) ContaPoupanca
        +buscar_conta(numero) Conta
        +listar_contas(cliente_id) list~Conta~
        +depositar(numero_conta, valor, descricao) Transacao
        +sacar(numero_conta, valor, descricao) Transacao
        +transferir(numero_origem, numero_destino, valor, descricao) tuple~Transacao, Transacao~
        +processar_fechamento_mensal() dict~str, list~Transacao~~
        +encerrar_conta(numero_conta) Conta
        +reativar_conta(numero_conta) Conta
        +resumo_financeiro() dict
    }

    class Cliente {
        -__id: str
        -__nome: str
        -__cpf: str
        -__email: str
        -__telefone: str
        -__data_cadastro: datetime
        +id() str
        +cpf() str
        +cpf_formatado() str
        +nome() str
        +email() str
        +telefone() str
        +to_dict() dict
    }

    class Conta {
        <<abstract>>
        -__numero: str
        -__agencia: str
        -__titular: Cliente
        -__saldo: Decimal
        -__ativa: bool
        -__data_abertura: datetime
        -__transacoes: list~Transacao~
        +tipo_conta()* str
        +saldo_disponivel()* Decimal
        +depositar(valor, descricao) Transacao
        +sacar(valor, descricao)* Transacao
        +debitar_transferencia(valor, conta_destino, descricao) Transacao
        +creditar_transferencia(valor, conta_origem, descricao) Transacao
        +aplicar_rotina_mensal()* list~Transacao~
        +regras_modalidade()* dict
        +extrato(tipo) tuple~Transacao~
        +encerrar() None
        +reativar() None
        #_creditar(tipo, valor, descricao, conta_relacionada) Transacao
        #_debitar(tipo, valor, descricao, conta_relacionada) Transacao
        #_validar_conta_ativa() None
    }

    class ContaCorrente {
        -__limite_cheque_especial: Decimal
        -__tarifa_mensal: Decimal
        -__taxa_juros_cheque_especial: Decimal
        +tipo_conta() str
        +saldo_disponivel() Decimal
        +sacar(valor, descricao) Transacao
        +aplicar_rotina_mensal() list~Transacao~
        +regras_modalidade() dict
    }

    class ContaPoupanca {
        -__taxa_rendimento: Decimal
        -__limite_saques_mensais: int
        -__saques_realizados_mes: int
        +tipo_conta() str
        +saldo_disponivel() Decimal
        +sacar(valor, descricao) Transacao
        +aplicar_rotina_mensal() list~Transacao~
        +regras_modalidade() dict
    }

    class Transacao {
        -__id: str
        -__tipo: TipoTransacao
        -__valor: Decimal
        -__saldo_apos: Decimal
        -__descricao: str
        -__conta_relacionada: str
        -__data_hora: datetime
        +natureza() str
        +to_dict() dict
    }

    class TipoTransacao {
        <<enumeration>>
        DEPOSITO
        SAQUE
        TRANSFERENCIA_ENVIADA
        TRANSFERENCIA_RECEBIDA
        TARIFA
        RENDIMENTO
        +eh_credito() bool
    }

    Banco "1" o-- "0..*" Cliente : gerencia
    Banco "1" *-- "0..*" Conta : mantém
    Conta "0..*" --> "1" Cliente : titular
    Conta "1" *-- "0..*" Transacao : compõe extrato
    Transacao --> "1" TipoTransacao : classifica
    Conta <|-- ContaCorrente
    Conta <|-- ContaPoupanca
```

---

## 2. Diagrama de Sequência — Saque Polimórfico e Transferência

### 2.1 Saque Polimórfico (`Banco.sacar`)

Demonstra como `Banco` invoca `conta.sacar(valor)` sem conhecer se a instância é `ContaCorrente` (cheque especial) ou `ContaPoupanca` (saldo estrito + cota mensal de saques).

```mermaid
sequenceDiagram
    actor Usuario as Usuário / Web UI
    participant B as Banco
    participant C as Conta (Polimórfica)
    participant T as Transacao

    Usuario->>B: sacar(numero_conta, valor)
    B->>B: buscar_conta(numero_conta)
    B->>C: sacar(valor, descricao)
    C->>C: _validar_conta_ativa()
    alt ContaCorrente
        C->>C: verificar valor <= saldo + limite_cheque_especial
        C->>C: _debitar(SAQUE, valor)
    else ContaPoupanca
        C->>C: verificar saques_realizados_mes < limite_saques_mensais
        C->>C: verificar valor <= saldo
        C->>C: incrementar saques_realizados_mes
        C->>C: _debitar(SAQUE, valor)
    end
    C->>T: <<create>> Transacao(SAQUE, valor, saldo_apos)
    C-->>B: transacao
    B-->>Usuario: transacao (ou SaldoInsuficienteError / LimiteExcedidoError)
```

### 2.2 Transferência entre Contas (`Banco.transferir`)

```mermaid
sequenceDiagram
    actor Usuario as Usuário / Web UI
    participant B as Banco
    participant Origem as Conta Origem
    participant Destino as Conta Destino

    Usuario->>B: transferir(origem, destino, valor)
    B->>B: validar origem != destino
    B->>Origem: _validar_conta_ativa()
    B->>Destino: _validar_conta_ativa()
    B->>Origem: debitar_transferencia(valor, destino.numero)
    Note over Origem: Usa saldo_disponivel polimórfico
    Origem-->>B: tx_saida
    B->>Destino: creditar_transferencia(valor, origem.numero)
    Destino-->>B: tx_entrada
    B-->>Usuario: (tx_saida, tx_entrada)
```

---

## 3. Diagrama de Estados da `Conta`

```mermaid
stateDiagram-v2
    [*] --> Ativa : abrir_conta_corrente() / abrir_conta_poupanca()
    Ativa --> Ativa : depositar() / sacar() / transferir() / aplicar_rotina_mensal()
    Ativa --> Encerrada : encerrar() [saldo == 0.00]
    Encerrada --> Ativa : reativar()
```

---

## 4. Diagrama de Casos de Uso

```mermaid
flowchart LR
    Operador(["Operador / Cliente"])
    Sistema(["Sistema de Controle Bancário"])

    UC1["Cadastrar Cliente (Validação CPF)"]
    UC2["Abrir Conta Corrente ou Poupança"]
    UC3["Realizar Depósito"]
    UC4["Realizar Saque Polimórfico"]
    UC5["Transferir entre Contas"]
    UC6["Consultar e Exportar Extrato (CSV)"]
    UC7["Executar Fechamento Mensal (Tarifas e Rendimentos)"]
    UC8["Encerrar / Reativar Conta"]

    Operador --> UC1
    Operador --> UC2
    Operador --> UC3
    Operador --> UC4
    Operador --> UC5
    Operador --> UC6
    Operador --> UC7
    Operador --> UC8
```

---

## 5. Checklist dos Pilares de OO no Código

| Pilar / Requisito | Onde foi implementado |
| :--- | :--- |
| **Mínimo 6 classes de domínio** | `Banco`, `Cliente`, `Conta`, `ContaCorrente`, `ContaPoupanca`, `Transacao` (+ `TipoTransacao` e `ErroBancario`). |
| **Atributos privados e encapsulamento** | Prefixos `__` (`__saldo`, `__cpf`, `__transacoes`, etc.) + `@property` e setters validados; `transacoes` retorna `tuple` imutável. |
| **Construtores consistentes** | Todos os `__init__` validam invariantes (CPF módulo 11, e-mail, valor > 0, saldo inicial não negativo na abertura, limites válidos). |
| **Relacionamentos** | Agregação (`Banco` -> `Cliente`), Composição (`Banco` -> `Conta`, `Conta` -> `Transacao`), Associação (`Conta` -> `Cliente`), Herança (`ContaCorrente`/`ContaPoupanca` -> `Conta`). |
| **Herança e Polimorfismo** | `Conta(ABC)` define `tipo_conta`, `saldo_disponivel`, `sacar`, `aplicar_rotina_mensal` e `regras_modalidade`, especializados em `ContaCorrente` e `ContaPoupanca`. |
| **Modularização e Coesão** | Separação limpa entre `domain/` (cérebro OO puro), `infrastructure/` (SQLite + CSV) e `web/` (HTTP + HTML/CSS/JS). |
| **Tratamento de erros** | Hierarquia `ErroBancario` (`ValidacaoError`, `SaldoInsuficienteError`, `LimiteExcedidoError`, `ContaInativaError`, `ContaNaoEncontradaError`, `ClienteNaoEncontradoError`, `RegraNegocioError`). |
