import os, re, sys, json, math, html, subprocess, textwrap, random
from pathlib import Path
from urllib.parse import quote
import requests

ROOT = Path(__file__).parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "DineroInteligenteAI/2.0 (educational video generator; contact: owner)"})

def run(cmd):
    subprocess.run(cmd, check=True)

def gemini_json(prompt, cfg):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Falta el secreto GEMINI_API_KEY en GitHub Actions.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['gemini_model']}:generateContent?key={key}"
    response = S.post(url, json={
        "contents":[{"parts":[{"text":prompt}]}],
        "generationConfig":{"temperature":0.65,"responseMimeType":"application/json"}
    }, timeout=90)
    response.raise_for_status()
    raw = response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    return json.loads(raw)

def make_script(cfg, idx, used_topics):
    prompt = f"""
Crea una idea y guion ORIGINAL para el vídeo {idx} del canal {cfg['channel_name']}.
Canal: {cfg['topic']}. Público: {cfg['audience']}. Idioma: {cfg['language']}.
Evita estos temas ya usados hoy: {', '.join(used_topics) if used_topics else 'ninguno'}.
Elige un consejo práctico, demostración conceptual o caso de uso de IA para pequeños negocios.
Duración objetivo: unos {cfg['target_seconds']} segundos, 105-135 palabras.
No inventes precios, funciones, estadísticas, testimonios, resultados ni estudios.
No prometas ingresos. No recomiendes inversiones. Si nombras una herramienta, evita atribuirle funciones que no puedas verificar.
Estructura: gancho concreto; problema; tres pasos o ejemplo práctico; limitación/precaución; cierre breve.
Sugiere 3 búsquedas visuales concretas en inglés para encontrar imágenes ilustrativas de Wikimedia Commons.
Devuelve SOLO JSON válido con:
"title": título de máximo 65 caracteres,
"hook": gancho de máximo 12 palabras,
"narration": texto locutado,
"description": descripción breve,
"hashtags": lista de 4-6 hashtags,
"visual_queries": lista de exactamente 3 búsquedas visuales concretas,
"source_note": qué afirmaciones/herramientas debe comprobar el editor antes de publicar.
"""
    d = gemini_json(prompt, cfg)
    for k in ("title","narration","description"):
        if not d.get(k): raise ValueError(f"Falta {k} en el guion")
    d["visual_queries"] = (d.get("visual_queries") or ["artificial intelligence computer","small business office","digital technology"] )[:3]
    return d

def commons_image(query, dest):
    # Wikimedia Commons search API. Prefer images with a thumbnail and source metadata.
    params = {
      "action":"query","format":"json","generator":"search","gsrsearch":f"filetype:bitmap {query}",
      "gsrnamespace":6,"gsrlimit":8,
      "prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200
    }
    try:
        r = S.get("https://commons.wikimedia.org/w/api.php", params=params, timeout=30)
        r.raise_for_status()
        pages = (r.json().get("query") or {}).get("pages") or {}
        candidates = list(pages.values())
        random.shuffle(candidates)
        for page in candidates:
            info = (page.get("imageinfo") or [{}])[0]
            url = info.get("thumburl") or info.get("url")
            if not url: continue
            data = S.get(url, timeout=40)
            data.raise_for_status()
            if len(data.content) < 12000: continue
            dest.write_bytes(data.content)
            meta = info.get("extmetadata") or {}
            def clean(k):
                val = meta.get(k,{}).get("value","")
                return re.sub("<[^>]+>","",html.unescape(val)).strip()
            attribution = f"{page.get('title','Wikimedia Commons')}\nAutor: {clean('Artist') or 'No indicado'}\nLicencia: {clean('LicenseShortName') or 'Consultar ficha'}\nURL: https://commons.wikimedia.org/wiki/{quote(page.get('title','').replace(' ','_'))}\n"
            return attribution
    except Exception as e:
        print("Aviso: búsqueda de imagen fallida:", e)
    return None

def escape_drawtext(s):
    return s.replace("\\","\\\\").replace(":","\\:").replace("'","\\'").replace("%","\\%").replace(",","\\,").replace("[","\\[").replace("]","\\]")

def make_srt(text, duration, path):
    # Sentence-level captions distributed across audio duration.
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [x.strip() for x in sentences if x.strip()]
    if not sentences: sentences=[text.strip()]
    weights=[max(1,len(x.split())) for x in sentences]
    total=sum(weights); cursor=0.0
    def ts(t):
        ms=int(t*1000); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    chunks=[]
    for i,(sent,w) in enumerate(zip(sentences,weights),1):
        start=cursor
        end=cursor+duration*w/total
        cursor=end
        # Break long captions into readable lines.
        words=sent.split()
        lines=[]; line=""
        for word in words:
            if len(line)+len(word)+1 > 36:
                lines.append(line); line=word
            else: line=(line+" "+word).strip()
        if line: lines.append(line)
        caption="\\N".join(lines[:2])
        chunks.append(f"{i}\n{ts(start)} --> {ts(end)}\n{caption}\n")
    path.write_text("\n".join(chunks),encoding="utf-8")

def audio_duration(path):
    out=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],text=True)
    return float(out.strip())

def render(data, cfg, idx):
    folder=OUT/f"video_{idx}_assets"
    folder.mkdir(exist_ok=True)
    voice=folder/"voice.mp3"
    run([sys.executable,"-m","edge_tts","--voice",cfg["voice"],"--text",data["narration"],"--write-media",str(voice)])
    dur=audio_duration(voice)
    srt=folder/"captions.srt"
    make_srt(data["narration"],dur,srt)

    images=[]; attributions=[]
    for n,q in enumerate(data["visual_queries"][:cfg["max_images_per_video"]],1):
        dest=folder/f"img{n}.jpg"
        attr=commons_image(q,dest)
        if attr:
            images.append(dest); attributions.append(attr)

    # Build short visual segments with gentle pan/zoom. If no Commons images exist, use generated abstract backgrounds.
    segments=[]
    seglen=dur/max(1,len(images))
    for n,img in enumerate(images):
        seg=folder/f"seg{n}.mp4"
        frames=max(1,int(seglen*25))
        vf=f"scale=1200:2134:force_original_aspect_ratio=increase,crop=1200:2134,zoompan=z='min(zoom+0.0007,1.12)':d={frames}:s=1080x1920:fps=25,setsar=1"
        run(["ffmpeg","-y","-loop","1","-i",str(img),"-vf",vf,"-t",str(seglen),"-an","-c:v","libx264","-pix_fmt","yuv420p",str(seg)])
        segments.append(seg)

    concat=folder/"concat.txt"
    if segments:
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in segments),encoding="utf-8")
        visual=folder/"visual.mp4"
        run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(visual)])
    else:
        visual=folder/"visual.mp4"
        run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=#071426:s=1080x1920:r=25:d={dur}",
             "-vf","drawgrid=width=120:height=120:thickness=1:color=0x1B5365@0.35","-t",str(dur),"-an","-c:v","libx264","-pix_fmt","yuv420p",str(visual)])

    title=escape_drawtext(data["title"][:70])
    # Burn subtitles with safe filename path.
    srt_path=srt.as_posix().replace(":","\\:").replace("'","\\'")
    vf=(f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"drawbox=x=0:y=0:w=iw:h=250:color=0x071426@0.60:t=fill,"
        f"drawtext=text='{title}':fontcolor=white:fontsize=52:x=(w-text_w)/2:y=75:"
        f"box=1:boxcolor=0x071426@0.3:boxborderw=18,"
        f"subtitles='{srt_path}':force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=230'")
    output=OUT/f"video_{idx}.mp4"
    run(["ffmpeg","-y","-i",str(visual),"-i",str(voice),"-vf",vf,"-t",str(dur),
         "-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","128k","-shortest",str(output)])

    (OUT/f"guion_{idx}.txt").write_text(data["narration"],encoding="utf-8")
    (OUT/f"descripcion_{idx}.txt").write_text(data["description"]+"\n\n"+" ".join(data.get("hashtags",[])),encoding="utf-8")
    (OUT/f"fuentes_{idx}.txt").write_text(
        "Imágenes ilustrativas de Wikimedia Commons. Comprueba siempre la ficha y las condiciones de reutilización antes de publicar.\n\n"+
        ("\n---\n".join(attributions) if attributions else "No se encontraron imágenes externas; se utilizó fondo gráfico propio.")+
        "\n\nComprobación editorial: "+data.get("source_note","")+"\n",encoding="utf-8")
    (OUT/f"revision_{idx}.txt").write_text(
        "REVISION HUMANA ANTES DE PUBLICAR\n"
        "1. Comprueba la exactitud de cada afirmación y las funciones actuales de las herramientas.\n"
        "2. Revisa las licencias y atribuciones de las imágenes.\n"
        "3. Escucha la voz y mira el vídeo completo.\n"
        "4. Añade fuentes fiables y disclosure de afiliados si corresponde.\n"
        "5. No prometas ingresos ni presentes ejemplos como resultados garantizados.\n\n"
        "Comprobación propuesta por IA: "+data.get("source_note","")+"\n",encoding="utf-8")
    print("Generado",output)

def main():
    cfg=json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
    used=[]
    count=int(os.environ.get("VIDEOS_PER_RUN",cfg.get("videos_per_run",2)))
    for i in range(1,count+1):
        data=make_script(cfg,i,used)
        used.append(data["title"])
        render(data,cfg,i)

if __name__=="__main__":
    main()
