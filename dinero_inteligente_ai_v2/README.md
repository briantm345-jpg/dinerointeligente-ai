# Dinero Inteligente AI — versión 2.0 (0 €)

Fábrica de vídeos en GitHub Actions, sin ordenador encendido.

## Qué produce
- Dos vídeos verticales al día (objetivo), con voz masculina española.
- Guiones originales sobre IA, automatización y pequeños negocios.
- Imágenes ilustrativas localizadas en Wikimedia Commons, con atribuciones.
- Subtítulos incrustados, movimiento suave de cámara y música opcional desactivada por defecto.
- Descripción, hashtags, fuentes y lista de comprobaciones.
- Artefacto descargable desde GitHub Actions.

## Límites importantes
- No existe garantía de ingresos ni de que el plan gratuito siga disponible sin límites.
- Gemini API puede tener nivel gratuito sujeto a región, cuotas y cambios. GitHub Actions también tiene cuotas.
- Wikimedia Commons no garantiza imágenes para todos los temas. Si no encuentra imágenes adecuadas, el sistema usa un fondo gráfico propio.
- La voz usa Edge TTS, un servicio online no oficial; disponibilidad y condiciones pueden cambiar.
- El sistema NO publica directamente en redes. Separa la generación de la publicación para evitar errores, spam o incumplimientos de permisos. Revisa antes de publicar.
- El formato es vídeo corto. No se generan documentales largos automáticamente en esta versión: hacerlo bien requiere guion con fuentes, estructura visual y comprobación más profunda.

## Puesta en marcha
1. Crea un repositorio privado o público en https://github.com/new.
2. Descomprime este ZIP y sube el contenido de la carpeta `dinero_inteligente_ai_v2` al repositorio.
3. En GitHub: Settings → Secrets and variables → Actions → New repository secret.
4. Nombre exacto: `GEMINI_API_KEY`. Valor: tu clave de https://aistudio.google.com/apikey.
5. Abre Actions y habilita workflows si GitHub lo solicita.
6. Ejecuta `Daily video factory v2` → Run workflow.
7. Descarga el artefacto `dinero-inteligente-ai-v2` al finalizar.

El horario automático está configurado a las 10:00 y 18:00 UTC. GitHub puede retrasar los eventos programados.

## Archivos resultantes
- `video_1.mp4`, `video_2.mp4`
- `guion_1.txt`, `guion_2.txt`
- `descripcion_1.txt`, `descripcion_2.txt`
- `fuentes_1.txt`, `fuentes_2.txt`
- `revision_1.txt`, `revision_2.txt`

## Seguridad
No compartas ni subas tu clave API. Nunca incluyas datos personales ni afirmaciones de ingresos garantizados. Verifica precios, funciones, términos y fuentes antes de publicar.
