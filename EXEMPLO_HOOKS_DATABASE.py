from core.sync_live import notificar_registro_salvo, notificar_registro_excluido

# Exemplo ao salvar/atualizar um atendimento no SQLite:
# notificar_registro_salvo(
#     modulo="petshop",
#     tipo="atendimento",
#     item_id=atendimento_id,
#     cliente=nome_tutor,
#     pet=nome_pet,
#     servico=servico,
#     data=data_atendimento,
#     hora=hora_atendimento,
#     valor=valor,
#     pagamento=forma_pagamento,
#     status=status,
#     aba="agenda",
# )

# Exemplo ao excluir um registro:
# notificar_registro_excluido(modulo="petshop", tipo="atendimento", item_id=atendimento_id)
