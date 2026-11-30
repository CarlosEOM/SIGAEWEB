import time

from sistema import SIGAE, ErroSistema
from structures import AVL, HashTable


def ok(cond, texto):
    assert cond, "FALHOU: " + texto
    print("  ok -", texto)


def erra(fn, *args):
    try:
        fn(*args)
    except ErroSistema:
        return True
    return False


def t1_ordem_de_chamada():
    print("Teste 1 - pacientes fora de ordem cronológica, prioridades repetidas")
    s = SIGAE()
    s.cadastrar_medico("Dra. Teste", "CRM-1")
    for nome, risco, chegada in (("A", 3, 100), ("B", 1, 300), ("C", 3, 50), ("D", 1, 300), ("E", 5, 10)):
        s.cadastrar_paciente(nome, risco, chegada)
    cron = [p.nome for _, p in s.por_chegada.em_ordem()]
    ok(cron == ["E", "C", "A", "B", "D"], "ordem cronológica = %s" % cron)
    ordem = []
    while True:
        try:
            a = s.chamar_proximo()
        except ErroSistema:
            break
        ordem.append(a.paciente_nome)
        s.concluir(a.id)
    ok(ordem == ["B", "D", "C", "A", "E"],
       "ordem efetiva de chamada = %s (risco > chegada; empate: chegada, depois ID)" % ordem)
    ok(s.verificar() == [], "invariantes consistentes")


def t2_empates_de_medicos():
    print("Teste 2 - três médicos com o mesmo total: todos os desempates")
    s = SIGAE()
    m1, m2, m3 = (s.cadastrar_medico("M%d" % i, "CRM-%d" % i) for i in (1, 2, 3))
    for i in range(6):
        s.cadastrar_paciente("P%d" % i, 3, i)
    a = [s.chamar_proximo() for _ in range(3)]
    ok([x.medico_id for x in a] == [m1.id, m2.id, m3.id], "ninguém recebeu antes -> menor ID primeiro")
    for i in (2, 0, 1):                                   # conclusão fora de ordem
        s.concluir(a[i].id)
    b = [s.chamar_proximo() for _ in range(3)]
    ok([x.medico_id for x in b] == [m1.id, m2.id, m3.id],
       "mesmo total (1 cada) -> quem está há mais tempo sem receber paciente, não quem liberou antes")
    ok(s.verificar() == [], "invariantes consistentes")


def t3_distribuicao_de_carga():
    print("Teste 3 - chamadas simultâneas, indisponíveis, menor carga")
    s = SIGAE()
    m1, m2, m3 = (s.cadastrar_medico("M%d" % i, "CRM-%d" % i) for i in (1, 2, 3))
    s.alterar_disponibilidade(m2.id, "Indisponível")
    s.alterar_disponibilidade(m3.id, "Indisponível")
    for i in range(5):
        s.cadastrar_paciente("P%d" % i, 3, i)
    for _ in range(2):
        s.concluir(s.chamar_proximo().id)
    ok(m1.concluidas == 2 and m2.concluidas == 0 and m3.concluidas == 0, "só M1 atendeu (2 consultas)")
    s.alterar_disponibilidade(m2.id, "Disponível")
    s.alterar_disponibilidade(m3.id, "Disponível")
    a = [s.chamar_proximo() for _ in range(3)]
    ok([x.medico_id for x in a] == [m2.id, m3.id, m1.id], "menos carregados primeiro; M1 (2 consultas) por último")
    ok(erra(s.alterar_disponibilidade, m1.id, "Indisponível"), "médico em atendimento não pode ficar indisponível")
    ok(s.verificar() == [], "invariantes consistentes")

    s = SIGAE()
    ms = [s.cadastrar_medico("M%d" % i, "CRM-%d" % i) for i in (1, 2, 3)]
    for i in range(30):
        s.cadastrar_paciente("P%d" % i, 1 + i % 5, i)
    x = 7
    for _ in range(10):
        ativos = [s.chamar_proximo() for _ in range(3)]
        ok_busy = all(m.situacao == "Em atendimento" for m in ms)
        assert ok_busy and erra(s.chamar_proximo), "médico ocupado não pode ser escalado"
        for _ in range(3):                                 # conclui em ordem pseudoaleatória
            x = (x * 1103515245 + 12345) % 2147483648
            s.concluir(ativos.pop(x % len(ativos)).id)
    ok([m.concluidas for m in ms] == [10, 10, 10], "30 consultas -> 10 por médico; ocupado nunca escalado de novo")
    ok(s.verificar() == [], "invariantes consistentes")


def t4_sem_medico_disponivel():
    print("Teste 4 - sem médico disponível a fila não perde ninguém")
    s = SIGAE()
    p = s.cadastrar_paciente("Zé", 1, 1)
    ok(erra(s.chamar_proximo), "chamada sem médico é recusada")
    ok(p.situacao == "Aguardando" and len(s.fila) == 1, "paciente continua aguardando na fila")
    m = s.cadastrar_medico("M", "CRM-1")
    s.alterar_disponibilidade(m.id, "Indisponível")
    ok(erra(s.chamar_proximo) and len(s.fila) == 1, "médico indisponível também não é escalado")
    s.alterar_disponibilidade(m.id, "Disponível")
    ok(s.chamar_proximo().paciente_id == p.id, "voltando a ficar disponível, o paciente é chamado")


def t5_cancelar_desfazer_reclassificar():
    print("Teste 5 - cancelamento, desfazimento e reclassificação")
    s = SIGAE()
    m1, m2 = s.cadastrar_medico("M1", "CRM-1"), s.cadastrar_medico("M2", "CRM-2")
    p1, p2 = s.cadastrar_paciente("P1", 1, 10), s.cadastrar_paciente("P2", 2, 5)
    a = s.chamar_proximo()
    ok(a.paciente_id == p1.id and a.medico_id == m1.id, "P1 (risco 1) é chamado com M1")
    s.desfazer_chamada(a.id)
    ok(p1.situacao == "Aguardando" and m1.concluidas == 0 and m1.situacao == "Disponível",
       "desfazer: paciente volta à fila, médico livre, contador intacto")
    a2 = s.chamar_proximo()
    ok(a2.paciente_id == p1.id and a2.medico_id == m1.id, "mantém prioridade e o 'tempo sem receber' do médico")
    s.cancelar_paciente(p1.id)
    ok(p1.situacao == "Cancelado" and m1.concluidas == 0 and m1.situacao == "Disponível",
       "cancelar em atendimento não conta como consulta e libera o médico")
    ok(erra(s.cancelar_paciente, p1.id), "cancelar duas vezes é recusado")
    p3 = s.cadastrar_paciente("P3", 5, 1)
    s.reclassificar(p3.id, 1)
    ok(s.chamar_proximo().paciente_id == p3.id, "reclassificado (5->1, chegada mais antiga) passa à frente de P2")
    ok(len(s.pacientes) == 3 and len(s.por_chegada) == 3, "sem duplicação nem registros órfãos")
    ok(s.verificar() == [], "invariantes consistentes")


def t6_estresse_com_invariantes():
    print("Teste 6 - 3000 operações aleatórias (reprodutíveis), invariantes após cada uma")
    s = SIGAE()
    meds = [s.cadastrar_medico("M%d" % i, "CRM-%d" % i) for i in range(4)]
    x = 12345

    def rnd(n):
        nonlocal x
        x = (x * 1103515245 + 12345) % 2147483648
        return (x >> 8) % n

    for _ in range(3000):
        op = rnd(7)
        try:
            if op == 0:
                s.cadastrar_paciente("P", 1 + rnd(5), rnd(1000))
            elif op == 1:
                s.reclassificar(1001 + rnd(s._pid - 1000), 1 + rnd(5))
            elif op == 2:
                s.cancelar_paciente(1001 + rnd(s._pid - 1000))
            elif op == 3:
                s.chamar_proximo()
            elif op == 4 and s._aid:
                s.concluir(1 + rnd(s._aid))
            elif op == 5 and s._aid:
                s.desfazer_chamada(1 + rnd(s._aid))
            elif op == 6:
                m = meds[rnd(4)]
                s.alterar_disponibilidade(m.id, "Indisponível" if m.situacao == "Disponível" else "Disponível")
        except ErroSistema:
            pass
        erros = s.verificar()
        assert erros == [], "invariante violada: %s" % erros
    total = s._pid - 1000
    ok(len(s.pacientes) == len(s.por_chegada) == total == sum(s.cont_p), "%d pacientes, nenhum duplicado ou órfão" % total)
    ok(sum(m.concluidas for m in meds) == len(s.concluidos), "consultas concluídas batem com o histórico")
    print("  situação final:", s.painel()["aguardando"], "aguardando,", s.painel()["em_atendimento"], "em atendimento")


def t7_casos_adversos():
    print("Teste 7 - casos adversos para as estruturas escolhidas")
    n = 20000
    t = time.time()
    a = AVL()
    for i in range(n):                                     # IDs ordenados: pior caso de uma BST simples
        a.inserir(i, i)
    h, dt = a.altura(), time.time() - t
    ok(h <= 1.45 * (n + 2).bit_length(), "AVL com %d chaves ordenadas: altura %d (BST simples teria %d); %.2fs" % (n, h, n, dt))
    ok(all(a.buscar(i) == i for i in range(0, n, 97)) and a.valida() == [], "buscas corretas e árvore válida")
    for i in range(0, n, 2):
        a.remover(i)
    ok(len(a) == n // 2 and a.valida() == [] and a.buscar(2) is None and a.buscar(3) == 3,
       "remoção de metade das chaves mantém balanceamento")

    t = time.time()
    s = SIGAE()
    s.cadastrar_medico("M", "CRM-1")
    N = 5000
    for i in range(N):                                     # mesma prioridade, chegadas ordenadas (muito empate)
        s.cadastrar_paciente("P", 5, i)
    for i in range(N):                                     # muitas atualizações
        s.reclassificar(1001 + (i * 37) % N, 1 + i % 5)
    ok(s.verificar() == [], "%d pacientes + %d reclassificações: estruturas consistentes" % (N, N))
    anterior, cont = None, 0
    while len(s.fila):
        a = s.chamar_proximo()
        p = s.pacientes.buscar(a.paciente_id)
        chave = (p.risco, p.chegada, p.id)
        assert anterior is None or anterior <= chave, "ordem de chamada quebrada"
        anterior, cont = chave, cont + 1
        s.concluir(a.id)
    ok(cont == N, "%d chamadas em ordem não decrescente de (risco, chegada, ID); %.2fs" % (cont, time.time() - t))


def t8_tabela_hash():
    print("Teste 8 - tabela hash: redimensionamento, texto e colisões")
    h = HashTable()
    cap0 = len(h.baldes)
    N = 5000
    for i in range(1, N + 1):
        h.inserir(1000 + i, i)
    st = h.estatisticas()
    ok(len(h) == N and h.valida() == [], "%d chaves inseridas; tabela válida" % N)
    ok(st["redimensionamentos"] > 0 and st["fator_carga"] <= 0.75,
       "redimensionou %d vezes (capacidade %d -> %d, fator de carga %.2f)"
       % (st["redimensionamentos"], cap0, st["capacidade"], st["fator_carga"]))
    ok(all(h.buscar(1000 + i) == i for i in range(1, N + 1)), "nenhuma chave perdida após os redimensionamentos")
    ok(h.inserir(1001, 99) is False and len(h) == N and h.buscar(1001) == 99, "chave repetida substitui o valor, sem duplicar")
    for i in range(1, N + 1, 2):
        h.remover(1000 + i)
    ok(len(h) == N // 2 and h.buscar(1001) is None and h.buscar(1002) == 2 and h.valida() == [],
       "remoção de metade das chaves mantém a tabela válida")
    t = HashTable()
    for i in range(2000):
        t.inserir("CRM-%04d" % i, i)
    ok(all(t.buscar("CRM-%04d" % i) == i for i in range(2000)) and t.buscar("CRM-9999") is None and t.valida() == [],
       "chaves de texto (registro profissional) funcionam")

    ruim, bom = HashTable(funcao=lambda k: k // 1000), HashTable()     # ruim: ignora os 3 últimos dígitos
    for i in range(N):
        ruim.inserir(1001 + i, i)
        bom.inserir(1001 + i, i)
    tempos = []
    for tab in (ruim, bom):
        t0 = time.time()
        certo = all(tab.buscar(1001 + i) == i for i in range(N))
        tempos.append(time.time() - t0)
        assert certo, "busca incorreta"
    cr, cb = ruim.estatisticas()["maior_cadeia"], bom.estatisticas()["maior_cadeia"]
    ok(cr > 100 and cb <= 20,
       "IDs sequenciais: função ruim -> maior cadeia %d (%.3fs); função adotada -> %d (%.3fs)" % (cr, tempos[0], cb, tempos[1]))
    ok(True, "mesmo com colisões em massa os resultados continuam corretos (só o custo muda: O(n) no pior caso)")


def t9_busca_por_nome():
    print("Teste 9 - busca por nome (AVL por nome, prefixo, sem acento e sem diferenciar maiúsculas)")
    a = AVL()
    for i in range(0, 100, 2):
        a.inserir(i, i)
    ok([k for k, _ in a.em_ordem_a_partir(51)][:2] == [52, 54] and len(list(a.em_ordem_a_partir(51))) == 24,
       "percurso a partir de uma chave mínima devolve só as chaves >= mínimo, em ordem")
    s = SIGAE()
    for nome in ("Maria Silva", "Marcos Souza", "Marta Lima", "José Alves", "Ângela Reis", "maria silva", "Joana Prado"):
        s.cadastrar_paciente(nome, 3, 1)
    nomes = lambda txt: [p.nome for p in s.buscar_por_nome(txt)[0]]
    ok(nomes("mar") == ["Marcos Souza", "Maria Silva", "maria silva", "Marta Lima"],
       "prefixo 'mar' em ordem alfabética; nomes repetidos desempatam pelo ID")
    ok(nomes("JOSE") == ["José Alves"] and nomes("josé") == ["José Alves"], "ignora acentos e maiúsculas")
    ok(nomes("angela") == ["Ângela Reis"] and nomes("  maria   silva ") == ["Maria Silva", "maria silva"],
       "acento no cadastro e espaços extras na busca")
    ok(nomes("xyz") == [] and nomes("silva") == [], "sem resultado; só o início do nome é considerado")
    ok(erra(s.buscar_por_nome, "   "), "busca vazia é recusada")
    p = s.buscar_por_nome("joana")[0][0]
    s.cancelar_paciente(p.id)
    ok(nomes("joana") == ["Joana Prado"], "paciente cancelado continua consultável pelo nome")
    for i in range(120):
        s.cadastrar_paciente("Paciente %03d" % i, 5, i)
    achados, truncado = s.buscar_por_nome("paciente")
    ok(len(achados) == 50 and truncado, "limite de 50 resultados, com aviso de que há mais")
    ok(s.verificar() == [], "invariantes consistentes (índice de nomes incluído)")


if __name__ == "__main__":
    for teste in (t1_ordem_de_chamada, t2_empates_de_medicos, t3_distribuicao_de_carga,
                  t4_sem_medico_disponivel, t5_cancelar_desfazer_reclassificar,
                  t6_estresse_com_invariantes, t7_casos_adversos, t8_tabela_hash, t9_busca_por_nome):
        teste()
    print("\nTODOS OS TESTES PASSARAM")
