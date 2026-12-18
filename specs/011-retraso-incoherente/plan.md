# Plan: 011-retraso-incoherente
- Adaptador (`app/rodalies/adaptador.js`): tras calcular el retraso (BR-034/BR-035), aplicar FR-046/FR-047 con la última llegada programada del viaje en el horario del día; marcar `retIncoherente`. Constantes en una sola tabla (120, 240, −30 min).
- Interfaz (`app/app.js`, modo Rodalies): `data-ret-incoherente`, texto de la ficha y recuento junto a `horario-dia` (`data-testid="incoherentes"`).
- Constructor y evaluador independientes; regresión con `ensayo/evaluator5`.
