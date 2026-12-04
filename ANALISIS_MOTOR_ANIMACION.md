# Evaluación de motor de animación real — DramaShorts

Fecha de revisión: 2026-11-30  
Rama: `prueba-video-ep1`

## Decisión provisional

No se activa todavía ningún servicio ni se descargan pesos. La ruta que merece una prueba técnica controlada es **Wan 2.1 VACE 1.3B** para image-to-video / edición guiada por referencias, sujeto a validar compatibilidad exacta, memoria y licencia de los pesos antes de ejecutar.

## Hallazgos verificados

### Wan 2.1
- Repositorio oficial: https://github.com/Wan-Video/Wan2.1
- El proyecto publica variantes 1.3B y 14B; incluye VACE 1.3B y 14B, además de modelos de texto-a-video e imagen-a-video.
- El README oficial indica que el modelo T2V 1.3B necesita alrededor de 8.19 GB de VRAM y que su generación recomendada es 480p; 720p puede ser menos estable.
- El repositorio declara Apache 2.0 para el código/modelos, sujeto a confirmar los términos de la descarga concreta y los componentes auxiliares.
- Fuente: https://github.com/Wan-Video/Wan2.1

### LTX
- El repositorio original LTX-Video está archivado como línea anterior; su página recomienda LTX-2.5 para nuevos proyectos.
- El repositorio actual de LTX-Desktop documenta requisitos locales elevados: GPU NVIDIA con CUDA y memoria de video sustancial, además de mucho espacio de almacenamiento. Los requisitos varían por modelo y modo.
- LTX-2.5 usa una licencia comunitaria para los pesos, distinta de la licencia Apache-2.0 del repositorio legacy; revisar condiciones antes de un uso comercial.
- Fuentes:
  - https://github.com/Lightricks/LTX-Video
  - https://github.com/Lightricks/LTX-2
  - https://github.com/Lightricks/LTX-Desktop

## Restricciones de nuestro entorno

- El teléfono Vivo Y39 5G no es una estación CUDA/NVIDIA y no es una ruta realista para ejecutar estos modelos de video localmente.
- GitHub Actions estándar usado por este repositorio no proporciona una GPU de video dedicada; sirve para pruebas, preparación y empaquetado, no para inferencia cinematográfica.
- No se debe enviar material de personajes/guiones a un servicio externo sin autorización.
- No se permite activar APIs pagas, pruebas con tarjeta, créditos promocionales ni facturación.
- Por tanto, no prometer que Wan o LTX se pueden ejecutar gratis en el teléfono o en el runner actual.

## Próximo experimento seguro

1. Construir un adaptador Wan desacoplado, pero desactivado por defecto.
2. Añadir un comprobador de entorno que solo inspeccione Python, CUDA, GPU/VRAM, espacio de disco y archivos de modelo; no descarga pesos ni inicia inferencia.
3. Validar primero el flujo con un clip de referencia autorizado y sin datos privados.
4. Si no existe GPU compatible y gratuita disponible, detener la generación y mantener el pipeline listo; no sustituir la animación por zoom de imagen fija.
5. Solo después de una prueba real de movimiento, evaluar sincronización labial por separado.

## Estado honesto

- Motor real conectado: **NO**.
- Generación image-to-video ejecutada: **NO**.
- Prueba técnica del pipeline y del validador: **SÍ**, GitHub Actions ejecución 14.
- Video de ejecución 14: artefacto técnico con imágenes de prueba y audio simulado; **no es el piloto animado**.

## Criterio de aceptación

El motor solo se considera integrado cuando genera un MP4 de un personaje reconocible con movimiento perceptible de cara y cuerpo, sin zoom falso, y la ejecución queda reproducible mediante un proveedor explícito.
