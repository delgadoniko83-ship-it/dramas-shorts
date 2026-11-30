# Plan de animación cinematográfica — DramaShorts

## Objetivo
Evolucionar de un montaje de imágenes fijas con zoom a escenas animadas con personajes consistentes, actuación corporal y facial, diálogos en español y sincronización labial.

## Estado actual comprobado
- `generar_imagenes.py` genera imágenes fijas o tarjetas de prueba.
- `crear_videos.py` aplica movimientos de cámara tipo zoom/paneo a imágenes fijas, monta narración, música y subtítulos.
- El flujo de GitHub Actions actual usa imágenes de prueba y TTS simulado. Sirve para validar el empaquetado MP4, no para demostrar animación de personajes.
- No hay todavía un motor de animación, rig de personajes ni sincronización labial.

## Criterio visual
- Estilo: anime cinematográfico / manhwa de alta calidad.
- Continuidad: fichas maestras por personaje (rostro, cabello, ojos, vestuario, accesorios, proporciones y paleta).
- Interpretación: expresiones faciales, mirada, postura, gestos y movimiento corporal motivados por cada diálogo.
- Diálogo: voces españolas diferenciadas por personaje y sincronización de boca con audio.
- Cinematografía: planos, continuidad de eje, encuadres, iluminación y transiciones coherentes.
- Entrega: video vertical 9:16, MP4 H.264/AAC, subtítulos revisados y control de calidad.

## Prueba piloto propuesta
Escena breve de 8–12 segundos entre Lina y Marco:
1. Plano medio de Lina entrando o enfrentándolo.
2. Lina pronuncia una frase breve; se ve movimiento facial y de labios.
3. Marco reacciona con sorpresa y un gesto corporal visible.
4. Plano de reacción y cierre dramático.

La prueba debe mostrar personajes en pantalla y actuación perceptible. Un zoom sobre una ilustración fija no cuenta como animación aprobada.

## Fases de implementación
1. **Preparación visual:** definir hojas de modelo y referencias consistentes de Lina y Marco; crear poses y expresiones clave.
2. **Prueba de movimiento:** evaluar un método de animación de imagen/personaje y verificar que preserve identidad, manos, rostro y vestuario.
3. **Voces y labios:** generar o grabar diálogos por personaje, alinear audio y sincronización labial; comprobar pronunciación en español.
4. **Montaje cinematográfico:** combinar planos, actuación, ambiente, música y subtítulos.
5. **Control de calidad:** revisar continuidad de identidad, fluidez, sincronía, artefactos, audio, duración y resolución.
6. **Aprobación humana:** no publicar ni reemplazar episodios sin revisión explícita.

## Restricciones de costo y ejecución
- No activar servicios de pago, suscripciones, facturación ni consumir créditos sin autorización explícita.
- GitHub Actions se usa para pruebas de código, validación y empaquetado; no se debe presentar como motor gratuito de generación cinematográfica.
- Los modelos locales de video pueden requerir una GPU con memoria considerable. Antes de elegir motor, medir requisitos y comprobar si existe una ruta viable sin costo.
- Si una herramienta gratuita tiene límites, colas, licencia no comercial o requisitos de hardware, documentarlos antes de adoptarla.

## Puerta de aceptación del piloto
La prueba solo se considera aprobada si:
- aparecen Lina y Marco como personajes reconocibles y consistentes;
- se percibe movimiento facial y corporal, no solo movimiento de cámara;
- cada personaje tiene diálogo/voz identificable en español;
- la sincronización labial es razonable en los planos de habla;
- no hay cambios notorios de rostro, ropa o accesorios entre planos;
- el MP4 se reproduce y supera la revisión técnica y visual.

## Próximo trabajo técnico
Separar el proyecto en módulos: manifiesto de personajes, escenas/planos, diálogos por personaje, proveedor de animación configurable y validador de salida. No integrar un proveedor hasta verificar costo, licencia, requisitos y resultados de una prueba pequeña.
