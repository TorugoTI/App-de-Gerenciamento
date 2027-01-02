# Integração Direta no data/database.py (Sem depender de backup)

1. No topo de `data/database.py`, importe:
   ```python
   from core.sync_live import notificar_registro_salvo, notificar_registro_excluido
   ```
2. Após `commit()` de um atendimento (novo, pago ou concluído):
   ```python
   notificar_registro_salvo(
       modulo=self.modulo,
       tipo="atendimento",
       item_id=atendimento_id,
       cliente=cliente_nome,
       pet=pet_nome,
       servico=servico,
       data=data_atendimento,
       hora=hora_atendimento,
       valor=valor,
       pagamento=forma_pagamento,
       status=status,
       aba="agenda",
   )
   ```
3. Após `commit()` de tutor, pet ou gasto:
   ```python
   notificar_registro_salvo(
       modulo=self.modulo,
       tipo="tutor",  # ou "pet" / "gasto"
       item_id=registro_id,
       cliente=nome,
       valor=valor,
       aba="cadastros",
   )
   ```
4. Após `DELETE` + `commit()`:
   ```python
   notificar_registro_excluido(modulo=self.modulo, tipo="atendimento", item_id=registro_id)
   ```
