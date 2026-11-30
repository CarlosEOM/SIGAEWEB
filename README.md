# SIGAE WEB

**Sistema Inteligente de Gerenciamento de Atendimentos de Emergência**
Trabalho Final — Estrutura de Dados Avançados · Universidade de Vassouras · Engenharia de Software

**Integrantes:** Carlos Eduardo Oliveira de Melo, Ana Carolina Siqueira Machado

**Docente:** Márcio Garrido

> Simulação exclusivamente acadêmica. Todos os dados são fictícios.

## O que é

Aplicação web que controla cadastro e triagem de pacientes, fila de espera por prioridade e distribuição de consultas entre médicos clínicos. As estruturas de dados foram **implementadas do zero**, sem bibliotecas externas.

## Como executar

Requer Python 3.8+ (nada a instalar).

```bash
python server.py        # depois abra http://127.0.0.1:8000
python test_sigae.py    # testes automatizados
```

Na tela inicial, o botão **Carregar dados de demonstração** preenche o sistema com dados fictícios.

## Estruturas escolhidas

| Necessidade | Estrutura | Chave | Custo | Por que, e o que foi descartado |
|---|---|---|---|---|
| Busca por ID | **Tabela hash** (encadeamento, redimensionamento) | ID | O(1) médio; O(n) no pior caso | Busca exata sem precisar de ordem. Descartadas: AVL (mais lenta no uso comum) e árvore simples (IDs sequenciais a degeneram) |
| Organização por chegada | **Árvore AVL** | (chegada, ID) | O(log n); percurso em ordem O(n) | Inserção fora de ordem e listagem cronológica. Descartadas: lista ordenada (inserção O(n)) e heap (não percorre em ordem) |
| Prioridade dos pacientes | **Heap de mínimo** | (risco, chegada, ID) | próximo em O(1); demais O(log n) | Cancelar e reclassificar em O(log n), pois cada item guarda sua posição. Descartadas: lista ordenada, fila simples e uma fila por risco |
| Busca por nome | **Árvore AVL** | (nome sem acento e em minúsculas, ID) | O(log n + k) para k resultados | Busca por prefixo (digitar "mar" acha Maria e Marcos), em ordem alfabética, com o ID desempatando nomes repetidos. Descartada: hash (só acharia o nome completo e exato) |
| Distribuição de médicos | **Heap de mínimo**, só com médicos disponíveis | (consultas concluídas, última atribuição, ID) | escolha em O(1); demais O(log n) | Médico ocupado ou indisponível não está no heap, então não pode ser escalado. Descartada: varrer a lista a cada chamada |

Também usam essas estruturas: hash para o registro profissional (impede repetição) e AVL para médicos, atendimentos e histórico.

## Regras principais

- O **risco prevalece** sobre a chegada. Empate: menor horário de chegada, depois menor ID.
- Recebe o paciente o médico disponível com **menos consultas concluídas**. Empate: há mais tempo sem receber; depois, menor ID.
- O contador do médico só sobe **ao concluir** a consulta. Cancelar ou desfazer antes disso não conta.
- Sem médico disponível, a chamada é recusada e **o paciente continua na fila**.
- Desfazer a chamada devolve o paciente à fila com a mesma prioridade e libera o médico, restaurando sua última atribuição.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `structures.py` | AVL, tabela hash e heap |
| `sistema.py` | Regras de negócio e verificação de consistência |
| `server.py` | API JSON e entrega da página (`http.server`, `json`) |
| `index.html` | Interface web |
| `test_sigae.py` | 9 testes: ordem de chamada, desempates, carga, cancelamento, 3.000 operações aleatórias, casos adversos e busca por nome |
| `evidencias_testes.txt` | Saída registrada dos testes |

## Limitações

Dados apenas em memória, sem autenticação e com o servidor atendendo uma requisição por vez.
