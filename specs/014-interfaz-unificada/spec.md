# Especificación: interfaz unificada de España y Rodalies

**Paquete**: `014-interfaz-unificada` · **Creado**: 2026-12-23 · **Estado**: Aprobado para implementación (el propietario eligió unificar con Rodalies como base)
**Capas afectadas**: `.spectra/16-release.md` (BR-045..BR-048, INV-018).
**Depende de**: `013-espana-frescura-horario`.

## Problema
Cambiar de red parece cambiar de aplicación: distinta marca, colores, filtros, lista, ficha y leyenda. En España, a 375 px, cuatro líneas de texto técnico tapan el mapa y la leyenda no aparece. En Rodalies, un aviso modal bloquea la primera visita y el enlace a la otra red mide 20 px de alto.

## Escenarios de aceptación
- **AC-053 · Mismo marco**: Dadas `/espana/` y `/rodalies/`, entonces ambas tienen la marca «Vía libre», el mismo selector España | Rodalies con la red actual señalada, y en el mismo orden: estado, mapa, cifras, filtros, trenes con retraso, sobre los datos y atribución.
- **AC-054 · Mismo significado**: Dado un tren con un nivel de retraso (menos de 5, de 5 a 14, 15 o más, sin dato), entonces su color y su texto en la leyenda son iguales en las dos redes.
- **AC-055 · Sin bloqueo inicial**: Dada una primera visita, entonces ninguna de las dos vistas abre un aviso modal y las dos muestran siempre que la aplicación no es oficial ni un sistema de seguridad.
- **AC-056 · Datos técnicos a demanda**: Dada la vista España, entonces el recuento de posiciones, las fuentes y sus horas están en «Sobre los datos», plegado al entrar; si la hora está corregida, se dice sin desplegar nada.
- **AC-057 · Móvil**: Dada una pantalla de 375 × 812, entonces no hay desplazamiento horizontal, el selector de red mide al menos 44 px de alto, y la leyenda y los controles del mapa se ven sin solaparse.
- **AC-058 · España conserva lo suyo**: Entonces sigue mostrando origen y destino, hora prevista y estimada, filtros de producto, filtro por zona, trenes con GPS antiguo diferenciados y selección por teclado.
- **AC-059 · Vigilancia plegada**: Dada la vista Rodalies, entonces la vigilancia del feed va al final del panel y plegada, con el número de avisos abiertos y su límite de uso a la vista.

## Requisitos
- **FR-060**: Las dos vistas cargan la misma hoja de estilos base y la misma de componentes comunes; cada red solo añade lo que la otra no tiene.
- **FR-061**: El selector de red es un `nav` con dos enlaces y `aria-current="page"` en el actual.
- **FR-062**: El aviso modal se sustituye en las vistas publicadas por una línea permanente. La vista de ensayo `app/index.html` conserva el suyo (BR-008, AC-008).
- **FR-063**: España agrupa sus datos técnicos en un `details` «Sobre los datos» y usa el mismo formato de estado, cifras, filtros, lista y ficha que Rodalies.
- **FR-064**: La captura y las cifras de la landing se actualizan.

## Criterios de éxito
- **SC-018**: Con datos reales, las dos vistas se comprueban a 375 × 812 y 1366 × 768 sin solapes ni desplazamiento horizontal; comprobación manual registrada.

## Fuera de alcance
Reglas de datos, cálculo de retrasos, vigilancia en España, unificar el código de los dos mapas, despliegue en producción y evaluación independiente.
