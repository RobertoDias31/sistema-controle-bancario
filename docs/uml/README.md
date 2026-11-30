# Diagramas complementares

O arquivo [UML.md](../UML.md) contém os diagramas de classes e sequência. Os quatro diagramas restantes exigidos no trabalho estão nesta pasta:

| Diagrama | Fonte editável | Operação representada |
| --- | --- | --- |
| Objetos | [objetos.puml](objetos.puml) | Estado de clientes, contas e transações após transferência de R$ 150,00. |
| Pacotes | [pacotes.puml](pacotes.puml) | Dependências entre domínio, infraestrutura, web, interface e testes. |
| Comunicação | [comunicacao.puml](comunicacao.puml) | Mensagens do handler ao domínio e à persistência durante transferência. |
| Atividades | [atividades.puml](atividades.puml) | Decisões, erros e execução da transferência. |

Os arquivos `.puml` são as fontes editáveis do PlantUML. Para visualizar ou exportar imagens, abra cada arquivo em um editor com suporte a PlantUML. Os valores do diagrama de objetos são fictícios e reproduzem o cenário do teste `test_transferencia_entre_contas_e_validacoes`: a corrente começa com R$ 500,00, a poupança com R$ 200,00, e R$ 150,00 são transferidos.

Os diagramas representam o comportamento implementado no código. A rotina de fechamento mensal é acionada manualmente; não há agendamento implícito.
