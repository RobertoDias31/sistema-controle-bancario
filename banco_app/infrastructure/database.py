"""Persistência relacional em SQLite hidratando objetos de domínio."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from banco_app.domain import (
    Banco,
    Cliente,
    ContaCorrente,
    ContaPoupanca,
    TipoTransacao,
    Transacao,
)


class RepositorioSQLite:
    """Gerencia a persistência do agregado Banco em banco de dados SQLite."""

    def __init__(self, caminho_db: str | Path = "data/banco.sqlite3") -> None:
        self.__caminho_db = Path(caminho_db)
        if str(self.__caminho_db) != ":memory:":
            self.__caminho_db.parent.mkdir(parents=True, exist_ok=True)
        self._inicializar_esquema()

    def _conectar(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.__caminho_db))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inicializar_esquema(self) -> None:
        with self._conectar() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS clientes (
                    id TEXT PRIMARY KEY,
                    nome TEXT NOT NULL,
                    cpf TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL,
                    telefone TEXT NOT NULL DEFAULT '',
                    data_cadastro TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS contas (
                    numero TEXT PRIMARY KEY,
                    agencia TEXT NOT NULL,
                    tipo_conta TEXT NOT NULL CHECK (tipo_conta IN ('CORRENTE', 'POUPANCA')),
                    cliente_id TEXT NOT NULL,
                    saldo TEXT NOT NULL,
                    ativa INTEGER NOT NULL,
                    data_abertura TEXT NOT NULL,
                    limite_cheque_especial TEXT,
                    tarifa_mensal TEXT,
                    taxa_juros_cheque_especial TEXT,
                    taxa_rendimento TEXT,
                    limite_saques_mensais INTEGER,
                    saques_realizados_mes INTEGER,
                    FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS transacoes (
                    id TEXT PRIMARY KEY,
                    conta_numero TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    valor TEXT NOT NULL,
                    saldo_apos TEXT NOT NULL,
                    descricao TEXT NOT NULL,
                    conta_relacionada TEXT,
                    data_hora TEXT NOT NULL,
                    ordem INTEGER NOT NULL,
                    FOREIGN KEY (conta_numero) REFERENCES contas(numero) ON DELETE CASCADE
                );
                """
            )

    def carregar_banco(
        self,
        nome: str = "Banco Horizonte S.A.",
        codigo: str = "001",
        agencia_padrao: str = "0001",
    ) -> Banco:
        """Reconstrói em memória o objeto Banco com todos os clientes, contas e transações."""
        banco = Banco(nome=nome, codigo=codigo, agencia_padrao=agencia_padrao)

        with self._conectar() as conn:
            rows_clientes = conn.execute(
                "SELECT id, nome, cpf, email, telefone, data_cadastro FROM clientes"
            ).fetchall()

            clientes_por_id: dict[str, Cliente] = {}
            for row in rows_clientes:
                cliente = Cliente(
                    cliente_id=row["id"],
                    nome=row["nome"],
                    cpf=row["cpf"],
                    email=row["email"],
                    telefone=row["telefone"],
                    data_cadastro=datetime.fromisoformat(row["data_cadastro"]),
                )
                clientes_por_id[cliente.id] = cliente
                banco.adicionar_cliente_existente(cliente)

            rows_contas = conn.execute("SELECT * FROM contas ORDER BY numero ASC").fetchall()
            for row in rows_contas:
                rows_tx = conn.execute(
                    """
                    SELECT id, tipo, valor, saldo_apos, descricao, conta_relacionada, data_hora
                    FROM transacoes
                    WHERE conta_numero = ?
                    ORDER BY ordem ASC
                    """,
                    (row["numero"],),
                ).fetchall()

                transacoes = [
                    Transacao(
                        transacao_id=tx["id"],
                        tipo=TipoTransacao(tx["tipo"]),
                        valor=Decimal(tx["valor"]),
                        saldo_apos=Decimal(tx["saldo_apos"]),
                        descricao=tx["descricao"],
                        conta_relacionada=tx["conta_relacionada"],
                        data_hora=datetime.fromisoformat(tx["data_hora"]),
                    )
                    for tx in rows_tx
                ]

                titular = clientes_por_id[row["cliente_id"]]
                data_abertura = datetime.fromisoformat(row["data_abertura"])
                ativa = bool(row["ativa"])

                if row["tipo_conta"] == "CORRENTE":
                    conta = ContaCorrente(
                        numero=row["numero"],
                        titular=titular,
                        agencia=row["agencia"],
                        saldo=Decimal(row["saldo"]),
                        limite_cheque_especial=Decimal(row["limite_cheque_especial"] or "500.00"),
                        tarifa_mensal=Decimal(row["tarifa_mensal"] or "19.90"),
                        taxa_juros_cheque_especial=Decimal(row["taxa_juros_cheque_especial"] or "0.05"),
                        ativa=ativa,
                        data_abertura=data_abertura,
                        transacoes=transacoes,
                    )
                else:
                    conta = ContaPoupanca(
                        numero=row["numero"],
                        titular=titular,
                        agencia=row["agencia"],
                        saldo=Decimal(row["saldo"]),
                        taxa_rendimento=Decimal(row["taxa_rendimento"] or "0.006"),
                        limite_saques_mensais=int(row["limite_saques_mensais"] or 5),
                        saques_realizados_mes=int(row["saques_realizados_mes"] or 0),
                        ativa=ativa,
                        data_abertura=data_abertura,
                        transacoes=transacoes,
                    )

                banco.adicionar_conta_existente(conta)

        return banco

    def salvar_banco(self, banco: Banco) -> None:
        """Persiste de forma atômica o estado atual do Banco no SQLite."""
        with self._conectar() as conn:
            for cliente in banco.listar_clientes():
                conn.execute(
                    """
                    INSERT INTO clientes (id, nome, cpf, email, telefone, data_cadastro)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        nome = excluded.nome,
                        email = excluded.email,
                        telefone = excluded.telefone
                    """,
                    (
                        cliente.id,
                        cliente.nome,
                        cliente.cpf,
                        cliente.email,
                        cliente.telefone,
                        cliente.data_cadastro.isoformat(),
                    ),
                )

            for conta in banco.listar_contas():
                if isinstance(conta, ContaCorrente):
                    params_especificos = (
                        str(conta.limite_cheque_especial),
                        str(conta.tarifa_mensal),
                        str(conta.taxa_juros_cheque_especial),
                        None,
                        None,
                        None,
                    )
                elif isinstance(conta, ContaPoupanca):
                    params_especificos = (
                        None,
                        None,
                        None,
                        str(conta.taxa_rendimento),
                        conta.limite_saques_mensais,
                        conta.saques_realizados_mes,
                    )
                else:
                    params_especificos = (None, None, None, None, None, None)

                conn.execute(
                    """
                    INSERT INTO contas (
                        numero, agencia, tipo_conta, cliente_id, saldo, ativa, data_abertura,
                        limite_cheque_especial, tarifa_mensal, taxa_juros_cheque_especial,
                        taxa_rendimento, limite_saques_mensais, saques_realizados_mes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(numero) DO UPDATE SET
                        saldo = excluded.saldo,
                        ativa = excluded.ativa,
                        limite_cheque_especial = excluded.limite_cheque_especial,
                        tarifa_mensal = excluded.tarifa_mensal,
                        taxa_juros_cheque_especial = excluded.taxa_juros_cheque_especial,
                        taxa_rendimento = excluded.taxa_rendimento,
                        limite_saques_mensais = excluded.limite_saques_mensais,
                        saques_realizados_mes = excluded.saques_realizados_mes
                    """,
                    (
                        conta.numero,
                        conta.agencia,
                        conta.tipo_conta,
                        conta.titular.id,
                        str(conta.saldo),
                        1 if conta.ativa else 0,
                        conta.data_abertura.isoformat(),
                        *params_especificos,
                    ),
                )

                for ordem, tx in enumerate(conta.transacoes, start=1):
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO transacoes (
                            id, conta_numero, tipo, valor, saldo_apos,
                            descricao, conta_relacionada, data_hora, ordem
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            tx.id,
                            conta.numero,
                            tx.tipo.value,
                            str(tx.valor),
                            str(tx.saldo_apos),
                            tx.descricao,
                            tx.conta_relacionada,
                            tx.data_hora.isoformat(),
                            ordem,
                        ),
                    )


def popular_dados_demonstracao(banco: Banco) -> bool:
    """Popula clientes, contas e movimentações iniciais caso o banco esteja vazio."""
    if banco.listar_clientes() or banco.listar_contas():
        return False

    c1 = banco.cadastrar_cliente(
        nome="Ana Clara Ribeiro",
        cpf="52998224725",
        email="ana.ribeiro@email.com",
        telefone="(11) 98765-4321",
    )
    c2 = banco.cadastrar_cliente(
        nome="Bruno Henrique Costa",
        cpf="11144477735",
        email="bruno.costa@email.com",
        telefone="(21) 99123-4567",
    )
    c3 = banco.cadastrar_cliente(
        nome="Camila Ferreira Lima",
        cpf="39053344705",
        email="camila.lima@email.com",
        telefone="(31) 98456-7890",
    )

    cc1 = banco.abrir_conta_corrente(
        c1.id, saldo_inicial=Decimal("2500.00"), limite_cheque_especial=Decimal("1000.00"), tarifa_mensal=Decimal("19.90")
    )
    cp1 = banco.abrir_conta_poupanca(
        c1.id, saldo_inicial=Decimal("4200.00"), taxa_rendimento=Decimal("0.006"), limite_saques_mensais=5
    )
    cc2 = banco.abrir_conta_corrente(
        c2.id, saldo_inicial=Decimal("850.00"), limite_cheque_especial=Decimal("600.00"), tarifa_mensal=Decimal("14.90")
    )
    cp3 = banco.abrir_conta_poupanca(
        c3.id, saldo_inicial=Decimal("1800.00"), taxa_rendimento=Decimal("0.007"), limite_saques_mensais=4
    )

    banco.sacar(cc1.numero, Decimal("300.00"), "Saque em terminal 24h")
    banco.transferir(cc1.numero, cc2.numero, Decimal("450.00"), "Pagamento de consultoria")
    banco.depositar(cp1.numero, Decimal("500.00"), "Reserva mensal")
    banco.sacar(cp3.numero, Decimal("200.00"), "Saque para despesas")
    return True
