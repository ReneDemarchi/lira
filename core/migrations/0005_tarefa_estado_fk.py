import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0004_estado_dados')]

    operations = [
        migrations.RemoveField(model_name='tarefa', name='estado'),
        migrations.RenameField(model_name='tarefa', old_name='estado_novo', new_name='estado'),
        migrations.AlterField(
            model_name='tarefa',
            name='estado',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='tarefas', to='core.estado'),
        ),
    ]
