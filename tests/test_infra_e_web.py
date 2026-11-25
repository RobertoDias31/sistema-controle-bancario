"""Testes de integração: persistência SQLite, CSV e handler HTTP."""

import io
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from banco_app.domain import Banco, ContaCorrente, ContaPoupanca
from banco_app.infrastructure import (
    RepositorioSQLite,
    exportar_extrato_csv,
    importar_clientes_csv,
    popular_dados_demonstracao,
)
from banco_app.web.server import EstadoAplicacao, criar_aplicacao_handler


class _FakeSocket:
    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args, **kwargs):
        return self._rfile if "r" in mode else self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)


class _FakeServer:
    def __init__(self, estado: EstadoAplicacao) -> None:
        self.estado = estado


class TestSQLiteECSV(unittest.TestCase):
    def test_persistencia_roundtrip_sqlite_e_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "teste.sqlite3"
            repo = RepositorioSQLite(db_path)

            banco = Banco()
            cli = banco.cadastrar_cliente("Camila Lima", "39053344705", "camila@email.com")
            cc = banco.abrir_conta_corrente(cli.id, saldo_inicial=600, limite_cheque_especial=400)
            cp = banco.abrir_conta_poupanca(cli.id, saldo_inicial=1000)
            banco.transferir(cc.numero, cp.numero, 200, "Reserva")
            repo.salvar_banco(banco)

            banco_recarregado = repo.carregar_banco()
            self.assertEqual(len(banco_recarregado.listar_clientes()), 1)
            cc_db = banco_recarregado.buscar_conta(cc.numero)
            cp_db = banco_recarregado.buscar_conta(cp.numero)

            self.assertIsInstance(cc_db, ContaCorrente)
            self.assertIsInstance(cp_db, ContaPoupanca)
            self.assertEqual(cc_db.saldo, Decimal("400.00"))
            self.assertEqual(cp_db.saldo, Decimal("1200.00"))
            self.assertEqual(len(cc_db.transacoes), 2)

            csv_extrato = exportar_extrato_csv(cc_db)
            self.assertIn("TRANSFERENCIA_ENVIADA", csv_extrato)
            self.assertIn("200.00", csv_extrato)

            novos = importar_clientes_csv(
                banco_recarregado,
                "nome;cpf;email;telefone\nPedro Alves;52998224725;pedro@email.com;11999998888\n",
            )
            self.assertEqual(len(novos), 1)
            self.assertEqual(novos[0].nome, "Pedro Alves")


class TestAPIHTTP(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "api.sqlite3"
        repo = RepositorioSQLite(self.db_path)
        banco = repo.carregar_banco()
        popular_dados_demonstracao(banco)
        repo.salvar_banco(banco)
        self.estado = EstadoAplicacao(repositorio=repo, banco=banco)
        self.handler_cls = criar_aplicacao_handler()

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _despachar(
        self, metodo: str, path: str, payload: dict | None = None
    ) -> tuple[int, dict[str, str], bytes]:
        body = json.dumps(payload).encode("utf-8") if payload is not None else b""
        cabecalhos = [f"{metodo} {path} HTTP/1.1", "Host: localhost"]
        if payload is not None:
            cabecalhos.append("Content-Type: application/json")
            cabecalhos.append(f"Content-Length: {len(body)}")
        raw_req = ("\r\n".join(cabecalhos) + "\r\n\r\n").encode("utf-8") + body

        sock = _FakeSocket(raw_req)
        self.handler_cls(sock, ("127.0.0.1", 0), _FakeServer(self.estado))
        raw_resp = sock._wfile.getvalue()
        head_bytes, resp_body = raw_resp.split(b"\r\n\r\n", 1)
        linhas = head_bytes.decode("utf-8").split("\r\n")
        status = int(linhas[0].split()[1])
        headers = {
            k.strip().lower(): v.strip()
            for linha in linhas[1:]
            if ":" in linha
            for k, v in [linha.split(":", 1)]
        }
        return status, headers, resp_body

    def _req_json(self, metodo: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
        status, _, body = self._despachar(metodo, path, payload)
        return status, json.loads(body.decode("utf-8"))

    def test_fluxo_completo_api_e_estaticos(self) -> None:
        st_html, _, body_html = self._despachar("GET", "/")
        self.assertEqual(st_html, 200)
        self.assertIn("Banco Horizonte", body_html.decode("utf-8"))

        st_res, resumo = self._req_json("GET", "/api/resumo")
        self.assertEqual(st_res, 200)
        self.assertEqual(resumo["total_clientes"], 3)
        self.assertEqual(resumo["total_contas"], 4)

        st_cli, novo_cli = self._req_json(
            "POST",
            "/api/clientes",
            {
                "nome": "Daniela Martins",
                "cpf": "71428793860",
                "email": "daniela@email.com",
                "telefone": "11988887777",
            },
        )
        self.assertEqual(st_cli, 201)
        cli_id = novo_cli["cliente"]["id"]

        st_cnt, nova_cnt = self._req_json(
            "POST",
            "/api/contas",
            {
                "cliente_id": cli_id,
                "tipo_conta": "POUPANCA",
                "saldo_inicial": 300,
                "taxa_rendimento": 0.01,
                "limite_saques_mensais": 3,
            },
        )
        self.assertEqual(st_cnt, 201)
        num_conta = nova_cnt["conta"]["numero"]

        st_err, err_body = self._req_json(
            "POST",
            "/api/operacoes/saque",
            {"numero_conta": num_conta, "valor": 999},
        )
        self.assertEqual(st_err, 422)
        self.assertEqual(err_body["tipo_erro"], "SaldoInsuficienteError")

        st_fec, _ = self._req_json("POST", "/api/banco/fechamento-mensal", {})
        self.assertEqual(st_fec, 200)

        st_ext, ext_body = self._req_json("GET", f"/api/contas/{num_conta}/extrato")
        self.assertEqual(st_ext, 200)
        self.assertEqual(ext_body["saldo"], 303.0)

        st_csv, headers_csv, body_csv = self._despachar("GET", f"/api/contas/{num_conta}/extrato.csv")
        self.assertEqual(st_csv, 200)
        self.assertIn("text/csv", headers_csv.get("content-type", ""))
        self.assertIn("RENDIMENTO", body_csv.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
