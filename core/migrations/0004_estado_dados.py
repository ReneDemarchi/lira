from django.db import migrations

# Valores do antigo Tarefa.Estado (lista fixa) -> colunas padrão de cada Projeto.
PADRAO = [('A_FAZER', 'A fazer', False), ('FAZENDO', 'Fazendo', False), ('FEITO', 'Feito', True)]


def copiar(apps, schema_editor):
    Projeto, Estado, Tarefa = (apps.get_model('core', m) for m in ('Projeto', 'Estado', 'Tarefa'))
    for projeto in Projeto.objects.all():
        por_codigo = {
            codigo: Estado.objects.create(projeto=projeto, nome=nome, ordem=i, conclui=conclui)
            for i, (codigo, nome, conclui) in enumerate(PADRAO)
        }
        for codigo, estado in por_codigo.items():
            Tarefa.objects.filter(projeto=projeto, estado=codigo).update(estado_novo=estado)


def voltar(apps, schema_editor):
    Tarefa = apps.get_model('core', 'Tarefa')
    codigo_por_nome = {nome: codigo for codigo, nome, _ in PADRAO}
    for t in Tarefa.objects.select_related('estado_novo'):
        t.estado = codigo_por_nome.get(t.estado_novo.nome, 'A_FAZER')
        t.save(update_fields=['estado'])


class Migration(migrations.Migration):
    dependencies = [('core', '0003_estado')]
    operations = [migrations.RunPython(copiar, voltar)]
