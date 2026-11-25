"""Importação e exportação de dados bancários no formato CSV."""

from __future__ import annotations

import csv
import io

from banco_app.domain import Banco, Cliente, Conta


def exportar_extrato_csv(conta: Conta) -> str:
    """Gera o conteúdo CSV do extrato de uma conta."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(
        [
            "conta_numero",
            "tipo_conta",
            "titular",
            "transacao_id",
            "data_hora",
            "tipo",
            "natureza",
            "valor",
            "saldo_apos",
            "conta_relacionada",
            "descricao",
        ]
    )
    for tx in conta.transacoes:
        writer.writerow(
            [
                conta.numero,
                conta.tipo_conta,
                conta.titular.nome,
                tx.id,
                tx.data_hora.isoformat(),
                tx.tipo.value,
                tx.natureza,
                f"{tx.valor:.2f}",
                f"{tx.saldo_apos:.2f}",
                tx.conta_relacionada or "",
                tx.descricao,
            ]
        )
    return buffer.getvalue()


def exportar_contas_csv(contas: list[Conta]) -> str:
    """Exporta um resumo tabular de todas as contas em CSV."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(
        [
            "numero",
            "agencia",
            "tipo_conta",
            "titular_nome",
            "titular_cpf",
            "saldo",
            "saldo_disponivel",
            "ativa",
            "total_transacoes",
        ]
    )
    for c in contas:
        writer.writerow(
            [
                c.numero,
                c.agencia,
                c.tipo_conta,
                c.titular.nome,
                c.titular.cpf_formatado,
                f"{c.saldo:.2f}",
                f"{c.saldo_disponivel:.2f}",
                "SIM" if c.ativa else "NAO",
                len(c.transacoes),
            ]
        )
    return buffer.getvalue()


def importar_clientes_csv(banco: Banco, conteudo_csv: str) -> list[Cliente]:
    """Importa clientes a partir de texto CSV (colunas: nome, cpf, email, telefone)."""
    leitor = csv.DictReader(io.StringIO(conteudo_csv.strip()), delimiter=";")
    if not leitor.fieldnames or "cpf" not in leitor.fieldnames:
        leitor = csv.DictReader(io.StringIO(conteudo_csv.strip()), delimiter=",")

    importados: list[Cliente] = []
    for linha in leitor:
        cliente = banco.cadastrar_cliente(
            nome=linha.get("nome", ""),
            cpf=linha.get("cpf", ""),
            email=linha.get("email", ""),
            telefone=linha.get("telefone", ""),
        )
        importados.append(cliente)
    return importados
