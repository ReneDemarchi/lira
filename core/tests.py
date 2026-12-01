"""Testes dos casos de uso UC01 Manter Projeto, UC02 Gerenciar Membros, UC03 Manter Tarefas,
mais Board (mudar Estado) e Comentários.

Cada teste cobre um caminho dos diagramas de atividades/sequência em docs/diagramas.
"""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Comentario, Etiqueta, Participacao, Projeto, Tarefa, Usuario

ADMIN, COORD, COLAB = Participacao.Papel.ADMIN, Participacao.Papel.COORD, Participacao.Papel.COLAB


class Base(TestCase):
    def setUp(self):
        self.ana = Usuario.objects.create_user('ana@lira.dev', 'x', first_name='Ana')
        self.beto = Usuario.objects.create_user('beto@lira.dev', 'x', first_name='Beto')
        self.caio = Usuario.objects.create_user('caio@lira.dev', 'x', first_name='Caio')
        self.projeto = Projeto.objects.create(nome='LIRA')
        self.projeto.iniciar(self.ana)  # ana = Administradora
        self.a_fazer, self.fazendo, self.feito = self.projeto.estados.all()
        self.client.force_login(self.ana)

    def entrar(self, usuario, papel):
        self.projeto.participacoes.create(usuario=usuario, papel=papel)
        self.client.force_login(usuario)

    def papel_de(self, usuario):
        return self.projeto.participacoes.get(usuario=usuario).papel


class UC01ManterProjeto(Base):
    def test_criar_torna_criador_administrador_e_cria_etiquetas_padrao(self):
        r = self.client.post(reverse('projeto_novo'), {'nome': 'Novo', 'descricao': ''})
        projeto = Projeto.objects.get(nome='Novo')
        self.assertRedirects(r, reverse('projeto', args=[projeto.pk]))
        self.assertEqual(projeto.participacoes.get().papel, ADMIN)
        self.assertCountEqual(projeto.etiquetas.values_list('nome', flat=True), Etiqueta.PADRAO)

    def test_criar_sem_nome_reexibe_formulario(self):
        r = self.client.post(reverse('projeto_novo'), {'nome': ''})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Projeto.objects.filter(nome='').exists())

    def test_administrador_edita(self):
        self.client.post(reverse('projeto_editar', args=[self.projeto.pk]), {'nome': 'LIRA 2'})
        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.nome, 'LIRA 2')

    def test_nao_membro_recebe_404_e_coordenador_403(self):
        self.client.force_login(self.caio)
        self.assertEqual(self.client.get(reverse('projeto_editar', args=[self.projeto.pk])).status_code, 404)
        self.entrar(self.beto, COORD)
        self.assertEqual(self.client.get(reverse('projeto_editar', args=[self.projeto.pk])).status_code, 403)

    def test_excluir_exige_nome_identico(self):
        url = reverse('projeto_excluir', args=[self.projeto.pk])
        self.client.post(url, {'confirmacao': 'lira'})
        self.assertTrue(Projeto.objects.filter(pk=self.projeto.pk).exists())
        Tarefa.objects.create(projeto=self.projeto, titulo='T')
        r = self.client.post(url, {'confirmacao': 'LIRA'})
        self.assertRedirects(r, reverse('home'))
        self.assertFalse(Projeto.objects.exists())
        self.assertFalse(Tarefa.objects.exists())


class UC02GerenciarMembros(Base):
    def test_adicionar_por_email(self):
        self.client.post(reverse('membro_adicionar', args=[self.projeto.pk]), {'email': 'BETO@lira.dev', 'papel': COORD})
        self.assertEqual(self.papel_de(self.beto), COORD)

    def test_adicionar_email_inexistente_ou_membro_repetido(self):
        url = reverse('membro_adicionar', args=[self.projeto.pk])
        r = self.client.post(url, {'email': 'ninguem@lira.dev', 'papel': COLAB})
        self.assertContains(r, 'Nenhum usuário cadastrado')
        r = self.client.post(url, {'email': 'ana@lira.dev', 'papel': COLAB})
        self.assertContains(r, 'já é membro')
        self.assertEqual(self.projeto.participacoes.count(), 1)

    def test_alterar_papel(self):
        p = self.projeto.participacoes.create(usuario=self.beto, papel=COLAB)
        self.client.post(reverse('membro_papel', args=[self.projeto.pk, p.pk]), {'papel': COORD})
        self.assertEqual(self.papel_de(self.beto), COORD)

    def test_unico_administrador_nao_pode_ser_rebaixado_nem_removido(self):
        p = self.projeto.participacoes.get(usuario=self.ana)
        self.client.post(reverse('membro_papel', args=[self.projeto.pk, p.pk]), {'papel': COLAB})
        self.client.post(reverse('membro_remover', args=[self.projeto.pk, p.pk]))
        self.assertEqual(self.papel_de(self.ana), ADMIN)

    def test_remover_deixa_tarefas_sem_responsavel(self):
        p = self.projeto.participacoes.create(usuario=self.beto, papel=COLAB)
        tarefa = Tarefa.objects.create(projeto=self.projeto, titulo='T', responsavel=self.beto)
        self.client.post(reverse('membro_remover', args=[self.projeto.pk, p.pk]))
        tarefa.refresh_from_db()
        self.assertIsNone(tarefa.responsavel)
        self.assertFalse(self.projeto.participacoes.filter(usuario=self.beto).exists())

    def test_colaborador_nao_gerencia_membros(self):
        self.entrar(self.beto, COLAB)
        r = self.client.post(reverse('membro_adicionar', args=[self.projeto.pk]), {'email': 'caio@lira.dev', 'papel': ADMIN})
        self.assertEqual(r.status_code, 403)


class UC03ManterTarefas(Base):
    def dados(self, **extra):
        return {'titulo': 'Login', 'estado': self.a_fazer.pk, 'prioridade': Tarefa.Prioridade.MEDIA, **extra}

    def test_coordenador_cria_tarefa_com_etiqueta_e_responsavel(self):
        self.entrar(self.beto, COORD)
        bug = self.projeto.etiquetas.get(nome='Bug')
        self.client.post(reverse('tarefa_nova', args=[self.projeto.pk]),
                         self.dados(responsavel=self.ana.pk, etiquetas=[bug.pk]))
        tarefa = self.projeto.tarefas.get()
        self.assertEqual(tarefa.responsavel, self.ana)
        self.assertEqual(list(tarefa.etiquetas.all()), [bug])

    def test_responsavel_precisa_ser_membro(self):
        r = self.client.post(reverse('tarefa_nova', args=[self.projeto.pk]), self.dados(responsavel=self.caio.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(self.projeto.tarefas.exists())

    def test_editar_e_excluir(self):
        tarefa = Tarefa.objects.create(projeto=self.projeto, titulo='Velho')
        self.client.post(reverse('tarefa_editar', args=[self.projeto.pk, tarefa.pk]), self.dados(titulo='Novo'))
        tarefa.refresh_from_db()
        self.assertEqual(tarefa.titulo, 'Novo')
        self.client.post(reverse('tarefa_excluir', args=[self.projeto.pk, tarefa.pk]))
        self.assertFalse(Tarefa.objects.exists())

    def test_colaborador_nao_cria_tarefa(self):
        self.entrar(self.beto, COLAB)
        r = self.client.post(reverse('tarefa_nova', args=[self.projeto.pk]), self.dados())
        self.assertEqual(r.status_code, 403)


class BoardMudarEstado(Base):
    """RF09, RF14, RN05: mudar o Estado arrastando no Board ou pela tela da Tarefa."""

    def setUp(self):
        super().setUp()
        self.tarefa = Tarefa.objects.create(projeto=self.projeto, titulo='T')
        self.url = reverse('tarefa_estado', args=[self.projeto.pk, self.tarefa.pk])

    def mover(self, estado, **headers):
        return self.client.post(self.url, {'estado': getattr(estado, 'pk', estado)}, **headers)

    def estado(self):
        self.tarefa.refresh_from_db()
        return self.tarefa.estado

    def test_coordenador_move_pelo_board_e_recebe_json(self):
        self.entrar(self.beto, COORD)
        r = self.mover(self.fazendo, headers={'Accept': 'application/json'})
        self.assertEqual(r.json(), {'estado': self.fazendo.pk, 'atrasada': False})
        self.assertEqual(self.estado(), self.fazendo)

    def test_pela_tela_da_tarefa_redireciona(self):
        r = self.mover(self.feito)
        self.assertRedirects(r, reverse('tarefa', args=[self.projeto.pk, self.tarefa.pk]))
        self.assertEqual(self.estado(), self.feito)

    def test_colaborador_responsavel_move(self):
        self.entrar(self.beto, COLAB)
        self.tarefa.responsavel = self.beto
        self.tarefa.save()
        self.mover(self.fazendo)
        self.assertEqual(self.estado(), self.fazendo)

    def test_colaborador_nao_responsavel_recebe_403(self):
        self.entrar(self.beto, COLAB)
        self.assertEqual(self.mover(self.fazendo).status_code, 403)
        self.assertEqual(self.estado(), self.a_fazer)

    def test_nao_membro_404_e_estado_invalido_400(self):
        self.assertEqual(self.mover('PERDIDO').status_code, 400)
        outro = Projeto.objects.create(nome='Outro')
        outro.iniciar(self.ana)
        self.assertEqual(self.mover(outro.estados.last()).status_code, 404)  # coluna de outro Projeto
        self.client.force_login(self.caio)
        self.assertEqual(self.mover(self.feito).status_code, 404)
        self.assertEqual(self.estado(), self.a_fazer)

    def test_board_so_deixa_arrastar_o_que_pode_mover(self):
        outra = Tarefa.objects.create(projeto=self.projeto, titulo='Do Beto', responsavel=self.beto)
        self.entrar(self.beto, COLAB)
        r = self.client.get(reverse('projeto', args=[self.projeto.pk]))
        self.assertContains(r, reverse('tarefa_estado', args=[self.projeto.pk, outra.pk]))
        self.assertNotContains(r, self.url)

    def test_tarefa_atrasada_deixa_de_ser_ao_ir_para_feito(self):
        self.tarefa.data_limite = timezone.localdate() - timedelta(days=1)
        self.tarefa.save()
        self.assertTrue(self.tarefa.atrasada)
        r = self.mover(self.feito, headers={'Accept': 'application/json'})
        self.assertFalse(r.json()['atrasada'])


class Comentarios(Base):
    """RF10: qualquer membro comenta; o Comentário fica mesmo se o autor sair do Projeto."""

    def setUp(self):
        super().setUp()
        self.tarefa = Tarefa.objects.create(projeto=self.projeto, titulo='T')
        self.url = reverse('comentario_novo', args=[self.projeto.pk, self.tarefa.pk])

    def test_colaborador_comenta_e_comentario_aparece(self):
        self.entrar(self.beto, COLAB)
        r = self.client.post(self.url, {'texto': '  Comecei hoje  '}, follow=True)
        c = self.tarefa.comentarios.get()
        self.assertEqual((c.autor, c.texto), (self.beto, 'Comecei hoje'))
        self.assertContains(r, 'Comecei hoje')

    def test_comentario_vazio_reexibe_com_erro(self):
        r = self.client.post(self.url, {'texto': '   '})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Comentario.objects.exists())

    def test_nao_membro_nao_comenta(self):
        self.client.force_login(self.caio)
        self.assertEqual(self.client.post(self.url, {'texto': 'oi'}).status_code, 404)

    def test_comentario_permanece_apos_autor_sair(self):
        p = self.projeto.participacoes.create(usuario=self.beto, papel=COLAB)
        Comentario.objects.create(tarefa=self.tarefa, autor=self.beto, texto='fica')
        p.remover()
        self.assertTrue(self.tarefa.comentarios.filter(texto='fica').exists())


class ColunasDoBoard(Base):
    """Cada Projeto define suas colunas (Estados): criar, renomear, reordenar, marcar se concluem, excluir."""

    def setUp(self):
        super().setUp()
        self.url = reverse('estados', args=[self.projeto.pk])

    def nomes(self):
        return list(self.projeto.estados.values_list('nome', flat=True))

    def test_projeto_nasce_com_tres_colunas_e_so_feito_conclui(self):
        self.assertEqual(self.nomes(), ['A fazer', 'Fazendo', 'Feito'])
        self.assertEqual([e.conclui for e in self.projeto.estados.all()], [False, False, True])

    def test_criar_coluna_entra_no_fim_e_aparece_no_board(self):
        self.client.post(self.url, {'nome': 'Revisão'})
        self.assertEqual(self.nomes(), ['A fazer', 'Fazendo', 'Feito', 'Revisão'])
        self.assertContains(self.client.get(reverse('projeto', args=[self.projeto.pk])), 'Revisão')

    def test_nome_repetido_e_recusado(self):
        r = self.client.post(self.url, {'nome': 'feito'})
        self.assertContains(r, 'Já existe uma coluna')
        self.assertEqual(len(self.nomes()), 3)

    def test_renomear_e_marcar_que_conclui(self):
        self.client.post(self.url, {'id': self.fazendo.pk, 'nome': 'Em andamento', 'conclui': 'on'})
        self.fazendo.refresh_from_db()
        self.assertEqual((self.fazendo.nome, self.fazendo.conclui), ('Em andamento', True))

    def ordenar(self, *estados):
        return self.client.post(self.url, {'acao': 'ordenar', 'ordem': ','.join(str(e.pk) for e in estados)})

    def test_salvar_ordem(self):
        self.ordenar(self.feito, self.a_fazer, self.fazendo)
        self.assertEqual(self.nomes(), ['Feito', 'A fazer', 'Fazendo'])

    def test_telas_mostram_a_ordem_salva(self):
        Tarefa.objects.create(projeto=self.projeto, titulo='T', estado=self.fazendo)  # força a contagem por coluna
        self.ordenar(self.feito, self.a_fazer, self.fazendo)
        for nome_url in ('estados', 'projeto'):
            html = self.client.get(reverse(nome_url, args=[self.projeto.pk])).content.decode()
            posicoes = [html.index(n) for n in ('Feito', 'A fazer', 'Fazendo')]
            self.assertEqual(posicoes, sorted(posicoes), nome_url)

    def test_navegador_nao_guarda_copia_do_board(self):
        r = self.client.get(reverse('projeto', args=[self.projeto.pk]))
        self.assertIn('no-store', r['Cache-Control'])

    def test_ordem_incompleta_ou_de_outro_projeto_e_recusada(self):
        outro = Projeto.objects.create(nome='Outro')
        outro.iniciar(self.ana)
        self.ordenar(self.feito, self.a_fazer)  # faltou uma coluna
        self.ordenar(self.feito, self.a_fazer, outro.estados.first())
        self.ordenar(self.feito, self.feito, self.a_fazer)
        self.assertEqual(self.nomes(), ['A fazer', 'Fazendo', 'Feito'])
        r = self.client.post(self.url, {'acao': 'ordenar', 'ordem': '1,x'})
        self.assertEqual(r.status_code, 400)

    def test_excluir_so_coluna_vazia_e_nunca_a_ultima(self):
        Tarefa.objects.create(projeto=self.projeto, titulo='T', estado=self.fazendo)
        self.client.post(self.url, {'id': self.fazendo.pk, 'acao': 'excluir'})
        self.assertIn('Fazendo', self.nomes())
        self.client.post(self.url, {'id': self.feito.pk, 'acao': 'excluir'})
        self.client.post(self.url, {'id': self.a_fazer.pk, 'acao': 'excluir'})
        self.assertEqual(self.nomes(), ['Fazendo'])
        Tarefa.objects.all().delete()
        self.client.post(self.url, {'id': self.fazendo.pk, 'acao': 'excluir'})
        self.assertEqual(self.nomes(), ['Fazendo'])

    def test_tarefa_nova_comeca_na_primeira_coluna(self):
        self.ordenar(self.feito, self.a_fazer, self.fazendo)
        self.assertEqual(Tarefa.objects.create(projeto=self.projeto, titulo='T').estado, self.feito)

    def test_coluna_que_conclui_tira_o_atraso(self):
        ontem = timezone.localdate() - timedelta(days=1)
        t = Tarefa.objects.create(projeto=self.projeto, titulo='T', data_limite=ontem, estado=self.fazendo)
        self.assertTrue(t.atrasada)
        self.fazendo.conclui = True
        self.fazendo.save()
        t.refresh_from_db()
        self.assertFalse(t.atrasada)

    def test_colaborador_nao_gerencia_colunas(self):
        self.entrar(self.beto, COLAB)
        self.assertEqual(self.client.post(self.url, {'nome': 'X'}).status_code, 403)
