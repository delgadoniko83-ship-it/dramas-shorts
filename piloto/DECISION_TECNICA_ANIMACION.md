# Decisión técnica — animación real del piloto

Fecha de revisión: 2026-11-30  
Rama de trabajo: `prueba-video-ep1`

## Objetivo

Animar los fotogramas de Lina y Marco con movimiento corporal y facial real, preservando identidad, vestuario, colgante, gafas y continuidad del salón. El montaje con Ken Burns no cuenta como animación de personajes.

## Diagnóstico del proyecto

- `generar_imagenes.py` genera imágenes desde texto con proveedores externos, o importa imágenes locales; no aplica las referencias maestras como condicionamiento de identidad.
- `crear_videos.py` monta imágenes fijas con paneo/zoom, audio, subtítulos y fundidos. No contiene rig, animación facial, generación de movimiento ni sincronización labial.
- El workflow `.github/workflows/main.yml` no debe ejecutarse para validar animación: pertenece al flujo antiguo de montaje.
- El workflow `.github/workflows/prueba-video-ep1.yml` es de diagnóstico y validación; no genera el video final.

## Restricciones no negociables

1. Cero gasto: no activar facturación, API paga, créditos ni servicios con tarjeta.
2. No subir imágenes de Lina, Marco ni del escenario a servicios de terceros sin autorización explícita.
3. No reemplazar ni renombrar las referencias maestras.
4. No publicar como resultado final un video hecho solo con imágenes estáticas, zoom o tarjetas de prueba.
5. Primero validar una toma corta; solo después ampliar a las cuatro tomas.

## Evaluación preliminar de motores abiertos

### LTX-Video (repositorio original)

El repositorio original de LTX-Video documenta image-to-video y keyframe conditioning y declara licencia Apache-2.0. Sin embargo, el propio proyecto anuncia LTX-2.5 como sucesor y dice que el repositorio original ya no está en desarrollo activo. Se conserva como referencia técnica, no como elección de producción sin una prueba de compatibilidad y licencia de los pesos concretos.

### HunyuanVideo

El repositorio oficial documenta HunyuanVideo-I2V y HunyuanVideo-Avatar. La documentación del modelo base indica necesidades de memoria de GPU muy altas (45 GB para 544×960 y 60 GB para 720×1280 en los parámetros publicados). No es viable ejecutarlo en el teléfono disponible ni en un runner estándar de GitHub Actions.

### Wan 2.2

El repositorio oficial ofrece image-to-video. La configuración I2V A14B publicada indica una GPU de al menos 80 GB de VRAM para la ejecución de una sola GPU. No es viable en el teléfono ni en un runner estándar de GitHub Actions. La variante 5B debe evaluarse por separado antes de recomendarla; no asumir que corre sin GPU.

## Decisión de arquitectura por ahora

- GitHub se usa para versionar guion, referencias, prompts, metadatos y pruebas automatizadas; no para inferencia de video en Actions.
- No descargar pesos gigantes ni instalar modelos en Actions hasta conocer un entorno GPU real y gratuito disponible.
- No integrar endpoints de API comercial ni servicios de generación en la nube.
- La primera prueba debe ser una toma de 3–5 segundos con una sola imagen de referencia, salida vertical, movimiento discreto y revisión manual de identidad.
- La sincronización labial y las voces se incorporan después de aprobar el movimiento visual; no simular lip-sync con subtítulos.

## Puerta de aprobación antes de generar

Antes de enviar cualquier referencia fuera del repositorio o usar un proveedor remoto, pedir autorización explícita y confirmar que el uso es realmente gratuito, sin tarjeta, sin prueba que se convierta en pago y sin consumo de créditos.

## Próxima tarea

Identificar un entorno de inferencia gratuito y utilizable desde el flujo actual. Si no existe una opción verificable sin GPU remota ni créditos, detener la generación y presentar las alternativas reales al usuario en vez de producir un montaje engañoso.


## Opciones gratuitas de cómputo revisadas

### Google Colab gratuito

Google confirma que ofrece acceso sin coste a GPU/TPU, pero los recursos no están garantizados, los límites cambian y el acceso a GPU puede ser muy limitado. Por tanto, no se puede prometer que esté disponible para renderizar una toma cuando se necesite. No se conectará como servicio permanente ni se comprará saldo.

### Kaggle Notebooks

La documentación oficial de Kaggle describe acceso gratuito a GPU, incluida Tesla P100, con disponibilidad limitada y posible cola. Es una alternativa para investigar una prueba pequeña, pero no se ha demostrado que la memoria de esa GPU alcance para los modelos de video seleccionados. No descargar pesos ni subir referencias hasta verificar memoria real, licencia y compatibilidad.

### Conclusión

Hay opciones de cómputo gratuito ocasional, pero ninguna garantiza una GPU con memoria suficiente para los motores de mayor calidad. La siguiente prueba técnica debe ser solo un diagnóstico de hardware en un notebook gratuito, sin cargar imágenes personales ni ejecutar generación. Si el hardware no alcanza, se detiene ahí; no se activa un servicio pago.
