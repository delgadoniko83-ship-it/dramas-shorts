# Estado de producción del video piloto

## Objetivo aprobado en el proyecto
- Serie: La Heredera de Ceniza.
- Episodio: ¿Lina?
- Duración objetivo: 12 segundos (4 planos de 3 segundos).
- Formato: vertical 9:16.
- Personajes: Lina Shen y Marco Han.
- Requisitos: actuación corporal y facial visible, dos voces diferenciadas en español latino y sincronización labial.

## Estado real
- Las imágenes maestras de Lina, Marco y el salón están registradas en el repositorio.
- El manifiesto y la biblia visual describen identidad, vestuario, acciones y diálogos.
- El montador anterior solo aplica movimiento de cámara tipo Ken Burns a imágenes fijas. No cumple el criterio de animación real.
- Todavía no existe un MP4 animado que cumpla los criterios de aprobación.
- El workflow antiguo `.github/workflows/main.yml` fue bloqueado: su job tiene una condición falsa y no descarga dependencias, no llama a Cloudflare/Hugging Face y no procesa imágenes.

## Puerta de seguridad antes de generar
No descargar pesos/modelos, no instalar runtimes grandes, no enviar referencias a servicios externos y no consumir créditos/cuotas sin autorización explícita del propietario del proyecto.

Antes de la primera prueba de animación se debe:
1. Elegir un motor de imagen-a-video que admita las referencias de personaje.
2. Comprobar que el entorno gratuito disponible tiene GPU y memoria suficientes.
3. Mostrar qué archivos y dependencias se descargarían, su tamaño aproximado y dónde se ejecutarían.
4. Obtener autorización explícita antes de realizar esas descargas o enviar imágenes.
5. Generar primero una toma de prueba de 3–5 segundos; revisarla antes de producir los cuatro planos.

## No confundir
- Un diagnóstico de GPU no es una generación.
- Un plan JSON no es un video.
- Un MP4 con zoom sobre una imagen fija no es animación de personajes.
- La disponibilidad de una GPU gratuita no está garantizada.
