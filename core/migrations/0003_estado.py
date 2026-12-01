import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0002_participacao_projeto_participacao_projeto_etiqueta_and_more')]

    operations = [
        migrations.CreateModel(
            name='Estado',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=40)),
                ('ordem', models.PositiveSmallIntegerField(default=0)),
                ('conclui', models.BooleanField(default=False, verbose_name='conclui a tarefa')),
                ('projeto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='estados', to='core.projeto')),
            ],
            options={'ordering': ['ordem', 'id']},
        ),
        migrations.AddConstraint(
            model_name='estado',
            constraint=models.UniqueConstraint(fields=('projeto', 'nome'), name='estado_unico_no_projeto'),
        ),
        migrations.AddField(
            model_name='tarefa',
            name='estado_novo',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.estado'),
        ),
    ]
