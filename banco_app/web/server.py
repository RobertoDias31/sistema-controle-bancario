"""Servidor HTTP em Python puro expondo API REST e frontend estático."""

from __future__ import annotations

import json
import mimetypes
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from banco_app.domain import (
    Banco,
    ClienteNaoEncontradoError,
    ContaInativaError,
    ContaNaoEncontradaError,
    ErroBancario,
    LimiteExcedidoError,
    RegraNegocioError,
    SaldoInsuficienteError,
    TipoTransacao,
    ValidacaoError,
)
from banco_app.infrastructure import (
    RepositorioSQLite,
    exportar_contas_csv,
    exportar_extrato_csv,
    popular_dados_demonstracao,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


class EstadoAplicacao:
    """Mantém o agregado Banco sincronizado com SQLite sob trava de thread."""

    def __init__(self, repositorio: RepositorioSQLite, banco: Banco) -> None:
        self.repositorio = repositorio
        self.banco = banco
        self.lock = threading.Lock()


class BancoHTTPServer(ThreadingHTTPServer):
    """Servidor HTTP com referência tipada ao estado da aplicação."""

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        estado: EstadoAplicacao,
    ) -> None:
        self.estado = estado
        super().__init__(server_address, handler_class)


def _mapear_status_erro(exc: ErroBancario) -> HTTPStatus:
    if isinstance(exc, (ClienteNaoEncontradoError, ContaNaoEncontradaError)):
        return HTTPStatus.NOT_FOUND
    if isinstance(
        exc, (SaldoInsuficienteError, LimiteExcedidoError, ContaInativaError, RegraNegocioError)
    ):
        return HTTPStatus.UNPROCESSABLE_ENTITY
    if isinstance(exc, ValidacaoError):
        return HTTPStatus.BAD_REQUEST
    return HTTPStatus.BAD_REQUEST


def criar_aplicacao_handler() -> type[BaseHTTPRequestHandler]:
    """Cria a classe handler vinculada ao estado do servidor."""

    class BancoRequestHandler(BaseHTTPRequestHandler):
        server: BancoHTTPServer  # type: ignore[assignment]

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _enviar_json(self, status: int, payload: Any) -> None:
            corpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def _enviar_csv(self, nome_arquivo: str, conteudo: str) -> None:
            corpo = ("\ufeff" + conteudo).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{nome_arquivo}"')
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def _enviar_arquivo_estatico(self, caminho_relativo: str) -> None:
            alvo = (STATIC_DIR / caminho_relativo).resolve()
            if not str(alvo).startswith(str(STATIC_DIR.resolve())) or not alvo.is_file():
                self._enviar_json(HTTPStatus.NOT_FOUND, {"erro": "Recurso não encontrado."})
                return
            mime, _ = mimetypes.guess_type(str(alvo))
            conteudo = alvo.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(conteudo)))
            self.end_headers()
            self.wfile.write(conteudo)

        def _ler_json(self) -> dict[str, Any]:
            tamanho = int(self.headers.get("Content-Length", "0") or 0)
            bruto = self.rfile.read(tamanho) if tamanho > 0 else b"{}"
            try:
                dados = json.loads(bruto.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise ValidacaoError("Corpo da requisição não é um JSON válido.") from exc
            if not isinstance(dados, dict):
                raise ValidacaoError("Payload JSON deve ser um objeto.")
            return dados

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            query = parse_qs(parsed.query)
            estado = self.server.estado

            try:
                if path == "/":
                    self._enviar_arquivo_estatico("index.html")
                    return
                if path.startswith("/static/"):
                    self._enviar_arquivo_estatico(path.removeprefix("/static/"))
                    return

                with estado.lock:
                    banco = estado.banco

                    if path == "/api/resumo":
                        self._enviar_json(HTTPStatus.OK, banco.resumo_financeiro())
                        return

                    if path == "/api/clientes":
                        clientes = [c.to_dict() for c in banco.listar_clientes()]
                        self._enviar_json(HTTPStatus.OK, {"clientes": clientes})
                        return

                    if path == "/api/contas":
                        cliente_id = query.get("cliente_id", [None])[0]
                        contas = [c.to_dict() for c in banco.listar_contas(cliente_id=cliente_id)]
                        self._enviar_json(HTTPStatus.OK, {"contas": contas})
                        return

                    if path == "/api/contas.csv":
                        csv_texto = exportar_contas_csv(banco.listar_contas())
                        self._enviar_csv("contas_bancarias.csv", csv_texto)
                        return

                    if path.startswith("/api/contas/") and path.endswith("/extrato"):
                        partes = path.strip("/").split("/")
                        if len(partes) == 4:
                            numero = partes[2]
                            conta = banco.buscar_conta(numero)
                            tipo_param = query.get("tipo", [None])[0]
                            filtro_tipo = TipoTransacao(tipo_param) if tipo_param else None
                            dados = conta.to_dict(incluir_transacoes=False)
                            dados["transacoes"] = [t.to_dict() for t in conta.extrato(filtro_tipo)]
                            self._enviar_json(HTTPStatus.OK, dados)
                            return

                    if path.startswith("/api/contas/") and path.endswith("/extrato.csv"):
                        partes = path.strip("/").split("/")
                        if len(partes) == 4:
                            numero = partes[2]
                            conta = banco.buscar_conta(numero)
                            self._enviar_csv(f"extrato_{numero}.csv", exportar_extrato_csv(conta))
                            return

                self._enviar_json(HTTPStatus.NOT_FOUND, {"erro": "Rota não encontrada."})
            except ValueError as exc:
                self._enviar_json(
                    HTTPStatus.BAD_REQUEST,
                    {"erro": f"Parâmetro inválido: {exc}", "tipo_erro": "ValidacaoError"},
                )
            except ErroBancario as exc:
                self._enviar_json(
                    _mapear_status_erro(exc),
                    {"erro": str(exc), "tipo_erro": exc.__class__.__name__},
                )

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            estado = self.server.estado

            try:
                dados = self._ler_json()
                with estado.lock:
                    banco = estado.banco

                    if path == "/api/clientes":
                        cliente = banco.cadastrar_cliente(
                            nome=str(dados.get("nome", "")),
                            cpf=str(dados.get("cpf", "")),
                            email=str(dados.get("email", "")),
                            telefone=str(dados.get("telefone", "")),
                        )
                        estado.repositorio.salvar_banco(banco)
                        self._enviar_json(HTTPStatus.CREATED, {"cliente": cliente.to_dict()})
                        return

                    if path == "/api/contas":
                        tipo = str(dados.get("tipo_conta", "")).upper().strip()
                        cliente_id = str(dados.get("cliente_id", ""))
                        saldo_inicial = dados.get("saldo_inicial", 0)

                        if tipo == "CORRENTE":
                            conta = banco.abrir_conta_corrente(
                                cliente_id=cliente_id,
                                saldo_inicial=saldo_inicial,
                                limite_cheque_especial=dados.get("limite_cheque_especial", 500),
                                tarifa_mensal=dados.get("tarifa_mensal", 19.90),
                            )
                        elif tipo == "POUPANCA":
                            conta = banco.abrir_conta_poupanca(
                                cliente_id=cliente_id,
                                saldo_inicial=saldo_inicial,
                                taxa_rendimento=dados.get("taxa_rendimento", 0.006),
                                limite_saques_mensais=int(dados.get("limite_saques_mensais", 5)),
                            )
                        else:
                            raise ValidacaoError(
                                "Modalidade inválida. Informe 'CORRENTE' ou 'POUPANCA'."
                            )

                        estado.repositorio.salvar_banco(banco)
                        self._enviar_json(
                            HTTPStatus.CREATED, {"conta": conta.to_dict(incluir_transacoes=True)}
                        )
                        return

                    if path == "/api/operacoes/deposito":
                        tx = banco.depositar(
                            numero_conta=str(dados.get("numero_conta", "")),
                            valor=dados.get("valor", 0),
                            descricao=str(dados.get("descricao", "")),
                        )
                        conta = banco.buscar_conta(str(dados.get("numero_conta", "")))
                        estado.repositorio.salvar_banco(banco)
                        self._enviar_json(
                            HTTPStatus.OK,
                            {"transacao": tx.to_dict(), "conta": conta.to_dict()},
                        )
                        return

                    if path == "/api/operacoes/saque":
                        tx = banco.sacar(
                            numero_conta=str(dados.get("numero_conta", "")),
                            valor=dados.get("valor", 0),
                            descricao=str(dados.get("descricao", "")),
                        )
                        conta = banco.buscar_conta(str(dados.get("numero_conta", "")))
                        estado.repositorio.salvar_banco(banco)
                        self._enviar_json(
                            HTTPStatus.OK,
                            {"transacao": tx.to_dict(), "conta": conta.to_dict()},
                        )
                        return

                    if path == "/api/operacoes/transferencia":
                        tx_saida, tx_entrada = banco.transferir(
                            numero_origem=str(dados.get("numero_origem", "")),
                            numero_destino=str(dados.get("numero_destino", "")),
                            valor=dados.get("valor", 0),
                            descricao=str(dados.get("descricao", "")),
                        )
                        estado.repositorio.salvar_banco(banco)
                        self._enviar_json(
                            HTTPStatus.OK,
                            {
                                "transacao_origem": tx_saida.to_dict(),
                                "transacao_destino": tx_entrada.to_dict(),
                            },
                        )
                        return

                    if path.startswith("/api/contas/") and path.endswith("/encerrar"):
                        partes = path.strip("/").split("/")
                        if len(partes) == 4:
                            conta = banco.encerrar_conta(partes[2])
                            estado.repositorio.salvar_banco(banco)
                            self._enviar_json(HTTPStatus.OK, {"conta": conta.to_dict()})
                            return

                    if path.startswith("/api/contas/") and path.endswith("/reativar"):
                        partes = path.strip("/").split("/")
                        if len(partes) == 4:
                            conta = banco.reativar_conta(partes[2])
                            estado.repositorio.salvar_banco(banco)
                            self._enviar_json(HTTPStatus.OK, {"conta": conta.to_dict()})
                            return

                    if path == "/api/banco/fechamento-mensal":
                        resultados = banco.processar_fechamento_mensal()
                        estado.repositorio.salvar_banco(banco)
                        resumo = {
                            num: [tx.to_dict() for tx in txs]
                            for num, txs in resultados.items()
                        }
                        self._enviar_json(
                            HTTPStatus.OK,
                            {"fechamento": resumo, "resumo": banco.resumo_financeiro()},
                        )
                        return

                self._enviar_json(HTTPStatus.NOT_FOUND, {"erro": "Rota não encontrada."})
            except (TypeError, ValueError) as exc:
                self._enviar_json(
                    HTTPStatus.BAD_REQUEST,
                    {"erro": f"Dados inválidos: {exc}", "tipo_erro": "ValidacaoError"},
                )
            except ErroBancario as exc:
                self._enviar_json(
                    _mapear_status_erro(exc),
                    {"erro": str(exc), "tipo_erro": exc.__class__.__name__},
                )

    return BancoRequestHandler


def iniciar_servidor(
    host: str = "127.0.0.1",
    port: int = 8000,
    caminho_db: str | Path = "data/banco.sqlite3",
    popular_demo: bool = True,
) -> BancoHTTPServer:
    """Inicializa repositório SQLite, carrega o domínio e cria o servidor HTTP."""
    repositorio = RepositorioSQLite(caminho_db)
    banco = repositorio.carregar_banco()
    if popular_demo and popular_dados_demonstracao(banco):
        repositorio.salvar_banco(banco)
    estado = EstadoAplicacao(repositorio=repositorio, banco=banco)
    return BancoHTTPServer((host, port), criar_aplicacao_handler(), estado)
