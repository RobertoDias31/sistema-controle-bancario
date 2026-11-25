"""Testes unitários do núcleo de domínio orientado a objetos."""

import unittest
from decimal import Decimal

from banco_app.domain import (
    Banco,
    Cliente,
    ClienteNaoEncontradoError,
    ContaCorrente,
    ContaInativaError,
    ContaNaoEncontradaError,
    ContaPoupanca,
    LimiteExcedidoError,
    RegraNegocioError,
    SaldoInsuficienteError,
    TipoTransacao,
    ValidacaoError,
)


class TestClienteEncapsulamento(unittest.TestCase):
    def test_criacao_valida_e_cpf_formatado(self) -> None:
        cli = Cliente("Ana Clara", "529.982.247-25", "ANA@EMAIL.COM", "(11) 99999-0000")
        self.assertEqual(cli.cpf, "52998224725")
        self.assertEqual(cli.cpf_formatado, "529.982.247-25")
        self.assertEqual(cli.email, "ana@email.com")

    def test_validacao_cpf_invalido_e_imutabilidade(self) -> None:
        with self.assertRaises(ValidacaoError):
            Cliente("Teste", "12345678900", "teste@email.com")
        with self.assertRaises(ValidacaoError):
            Cliente("Teste", "11111111111", "teste@email.com")
        with self.assertRaises(ValidacaoError):
            Cliente("Ab", "52998224725", "teste@email.com")
        with self.assertRaises(ValidacaoError):
            Cliente("Ana Maria", "52998224725", "email_invalido")

        cli = Cliente("Ana Maria", "52998224725", "ana@email.com")
        with self.assertRaises(AttributeError):
            cli.cpf = "11144477735"  # type: ignore[misc]


class TestContasHerancaEPolimorfismo(unittest.TestCase):
    def setUp(self) -> None:
        self.banco = Banco()
        self.c1 = self.banco.cadastrar_cliente("Ana Clara", "52998224725", "ana@email.com")
        self.c2 = self.banco.cadastrar_cliente("Bruno Costa", "11144477735", "bruno@email.com")

    def test_conta_corrente_usa_cheque_especial_e_cobra_tarifa_e_juros(self) -> None:
        cc = self.banco.abrir_conta_corrente(
            self.c1.id, saldo_inicial=100, limite_cheque_especial=300, tarifa_mensal=20
        )
        self.assertIsInstance(cc, ContaCorrente)
        self.assertEqual(cc.saldo_disponivel, Decimal("400.00"))

        cc.sacar(250, "Compra débito")
        self.assertEqual(cc.saldo, Decimal("-150.00"))
        self.assertEqual(cc.saldo_disponivel, Decimal("150.00"))

        with self.assertRaises(SaldoInsuficienteError):
            cc.sacar(200)

        txs = cc.aplicar_rotina_mensal()
        self.assertEqual(len(txs), 2)  # Juros de 5% sobre 150 (=7.50) + tarifa 20.00
        self.assertEqual(cc.saldo, Decimal("-177.50"))

    def test_conta_poupanca_nao_permite_negativo_limita_saques_e_rende(self) -> None:
        cp = self.banco.abrir_conta_poupanca(
            self.c2.id, saldo_inicial=1000, taxa_rendimento=Decimal("0.01"), limite_saques_mensais=2
        )
        self.assertIsInstance(cp, ContaPoupanca)
        self.assertEqual(cp.saldo_disponivel, Decimal("1000.00"))

        with self.assertRaises(SaldoInsuficienteError):
            cp.sacar(1000.01)

        cp.sacar(100)
        cp.sacar(100)
        with self.assertRaises(LimiteExcedidoError):
            cp.sacar(50)

        txs = cp.aplicar_rotina_mensal()
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].tipo, TipoTransacao.RENDIMENTO)
        self.assertEqual(txs[0].valor, Decimal("8.00"))  # 1% de 800
        self.assertEqual(cp.saldo, Decimal("808.00"))
        self.assertEqual(cp.saques_realizados_mes, 0)

    def test_transferencia_entre_contas_e_validacoes(self) -> None:
        cc = self.banco.abrir_conta_corrente(self.c1.id, saldo_inicial=500)
        cp = self.banco.abrir_conta_poupanca(self.c2.id, saldo_inicial=200)

        tx_out, tx_in = self.banco.transferir(cc.numero, cp.numero, Decimal("150.00"), "PIX")
        self.assertEqual(tx_out.tipo, TipoTransacao.TRANSFERENCIA_ENVIADA)
        self.assertEqual(tx_in.tipo, TipoTransacao.TRANSFERENCIA_RECEBIDA)
        self.assertEqual(cc.saldo, Decimal("350.00"))
        self.assertEqual(cp.saldo, Decimal("350.00"))

        with self.assertRaises(RegraNegocioError):
            self.banco.transferir(cc.numero, cc.numero, 10)

        with self.assertRaises(ValidacaoError):
            self.banco.depositar(cc.numero, -50)

    def test_encerramento_exige_saldo_zero_e_bloqueia_operacoes(self) -> None:
        cp = self.banco.abrir_conta_poupanca(self.c1.id, saldo_inicial=50)
        with self.assertRaises(RegraNegocioError):
            self.banco.encerrar_conta(cp.numero)

        self.banco.sacar(cp.numero, 50)
        self.banco.encerrar_conta(cp.numero)
        self.assertFalse(cp.ativa)

        with self.assertRaises(ContaInativaError):
            self.banco.depositar(cp.numero, 10)

        self.banco.reativar_conta(cp.numero)
        self.assertTrue(cp.ativa)

    def test_composicao_extrato_protegido_e_buscas(self) -> None:
        cc = self.banco.abrir_conta_corrente(self.c1.id, saldo_inicial=100)
        self.assertIsInstance(cc.transacoes, tuple)
        with self.assertRaises(ClienteNaoEncontradoError):
            self.banco.buscar_cliente_por_cpf("39053344705")
        with self.assertRaises(ContaNaoEncontradaError):
            self.banco.buscar_conta("999999")


if __name__ == "__main__":
    unittest.main()
