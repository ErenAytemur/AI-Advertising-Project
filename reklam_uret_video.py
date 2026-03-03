# reklam_uret_video.py
# GUI + Gemini Veo ile reklam senaryosu ve video üretimi
# + Gemini ile slogan üretimi
# + ElevenLabs ile otomatik seslendirme
# + Sesin videonun son kısmına gömülmesi

import os
import time
import shutil
import subprocess
from pathlib import Path

import requests  # ElevenLabs HTTP isteği için

from google import genai
from google.genai import types

import tkinter as tk
from tkinter import ttk, messagebox


# ================== MODEL / VIDEO AYARLARI ================== #

VIDEO_MODEL_NAME = "veo-3.1-generate-preview"
TEXT_MODEL_NAME = "gemini-2.0-flash"   # slogan üretimi için

ALLOWED_DURATIONS = [4, 6, 8]
ASPECT_RATIO = "16:9"
RESOLUTION = "720p"


# ================== YARDIMCI FONKSİYONLAR ================== #

def en_yakin_sure(sure_saniye: int) -> int:
    return min(ALLOWED_DURATIONS, key=lambda x: abs(x - sure_saniye))


def client_olustur():
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError(
            "API key bulunamadı! "
            "GOOGLE_API_KEY veya GEMINI_API_KEY ortam değişkenini tanımlayın."
        )
    return genai.Client(api_key=key)


def ffmpeg_var_mi():
    return shutil.which("ffmpeg") is not None


def ffprobe_var_mi():
    return shutil.which("ffprobe") is not None


def medya_suresi_saniye(path: Path) -> float | None:
    """ffprobe ile medya dosyasının süresini saniye cinsinden döndürür."""
    if not ffprobe_var_mi():
        return None
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True
        )
        return float(result.stdout.strip())
    except Exception:
        return None


# ================== SENARYO OLUŞTURUCU ================== #

def senaryo_olustur(urun, marka, tarz, ortam, sure_saniye, duygu):
    sahne_sayisi = 4
    sahne_suresi = sure_saniye / sahne_sayisi

    senaryo = []
    senaryo.append("=== REKLAM SENARYOSU ===\n")
    senaryo.append(f"Ürün : {urun}")
    senaryo.append(f"Marka : {marka}")
    senaryo.append(f"Tarz  : {tarz}")
    senaryo.append(f"Ortam : {ortam}")
    senaryo.append(f"Duygu : {duygu}")
    senaryo.append(f"Süre  : {sure_saniye} saniye")
    senaryo.append("\n--- Zaman Çizelgesi (Sahne Sahne) ---\n")

    baslangic = 0.0

    # 1. Sahne
    bitis = baslangic + sahne_suresi
    senaryo.append(f"Sahne 1 ({baslangic:.1f} – {bitis:.1f} sn):")
    senaryo.append(
        f"- {ortam} ortamında {marka} kimliğini hissettiren geniş açı açılış.\n"
        f"- {tarz} estetikle ışık ve renkler oturtulur.\n"
        f"- {urun} henüz tam odakta değildir; atmosfer ve {duygu} hissi verilir.\n"
        f"- Kamera yavaşça ürüne doğru yaklaşarak 2. sahneye hazırlık yapar."
    )

    # 2. Sahne
    baslangic = bitis
    bitis = baslangic + sahne_suresi
    senaryo.append(f"\nSahne 2 ({baslangic:.1f} – {bitis:.1f} sn):")
    senaryo.append(
        f"- Kamera, 1. sahnedeki hareketi devam ettirerek {marka} {urun} üzerine yakınlaşır.\n"
        f"- Tarz: {tarz}. Ürün kadrajın merkezinde, dinamik highlight’lar.\n"
        f"- Arka plan ve renk paleti, 1. sahne ile aynı histe devam eder.\n"
        f"- Sahneden çıkarken kamera hafifçe döner, kullanım anlarına bağlanır."
    )

    # 3. Sahne
    baslangic = bitis
    bitis = baslangic + sahne_suresi
    senaryo.append(f"\nSahne 3 ({baslangic:.1f} – {bitis:.1f} sn):")
    senaryo.append(
        f"- 2. sahnedeki ürün yakın planından, kadraj akıcı şekilde kullanıcıların "
        f"{urun}u gerçek kullanım anlarına kayar.\n"
        f"- Kullanıcı enerjisi {duygu} duygusunu taşır.\n"
        f"- Kamera hem ürüne hem deneyime ritmik ama yumuşak geçişlerle kesmeler yapar.\n"
        f"- Sona doğru kamera hareketi yavaşlayarak 4. sahnedeki sakin finale zemin hazırlar."
    )

    # 4. Sahne
    baslangic = bitis
    bitis = float(sure_saniye)
    senaryo.append(f"\nSahne 4 ({baslangic:.1f} – {bitis:.1f} sn):")
    senaryo.append(
        f"- 3. sahnede yavaşlayan hareket, akıcı bir geçişle sade bir arka plana evrilir.\n"
        f"- {marka} {urun} tek başına hero kadraja alınır; hareket minimuma iner.\n"
        f"- Güçlü final hissi; slogan ve logo için temiz bir final kadrajı oluşturulur."
    )

    senaryo.append("\n--- Seslendirme (Voice-over) ---")
    senaryo.append(
        f"\"{marka} {urun}. {ortam} ruhunu {duygu} bir enerjiyle yaşa.\""
    )

    senaryo.append("\n--- Müzik Önerisi ---")
    senaryo.append(
        f"- {duygu} hissini taşıyan, sahneler arası yumuşak geçişli bir müzik.\n"
        f"- Estetik: {tarz}"
    )

    return "\n".join(senaryo)


# ================== PROMPT ÜRETİMİ ================== #

def video_prompt_tek_parca(urun, marka, tarz, ortam, duygu):
    return (
        f"A cohesive, cinematic commercial for {marka} {urun}. "
        f"Start with a wide establishing shot in a {ortam} environment, "
        f"then smoothly move into a hero product shot, "
        f"then into people using the product, and finally a calm hero logo shot. "
        f"Visual style: {tarz}. Emotion: {duygu}. "
        f"All transitions should feel fluid and motivated by natural camera movement, "
        f"with consistent lighting and color palette, no abrupt cuts, "
        f"no on-screen text or rendered logos, 16:9."
    )


def sahne_promptlari_olustur(urun, marka, tarz, ortam, duygu):
    return [
        (
            # SCENE 1
            f"Scene 1 of a four-part {marka} {urun} commercial. "
            f"Start with a wide establishing shot in a {ortam} environment. "
            f"Visual style: {tarz}. Emotion: {duygu}. "
            f"Introduce the world and brand mood, with fluid camera movement slowly "
            f"pushing towards where the product will appear later. "
            f"Set a consistent lighting and color palette that will be reused in later scenes. "
            f"No text, no logos, cinematic 16:9."
        ),
        (
            # SCENE 2 – CONTINUE LAST FRAME OF SCENE 1
            f"Scene 2 of the same {marka} {urun} commercial. "
            f"The very first frame of this scene must look like a direct continuation "
            f"of the LAST frame of Scene 1: same camera angle, subject placement, "
            f"lighting and color grading. Treat the last frame of Scene 1 as the "
            f"starting keyframe of Scene 2 and keep the motion continuous. "
            f"From that continuation, resolve into a hero close-up of the {marka} {urun}. "
            f"Visual style: {tarz}. Emotion: {duygu}. "
            f"The camera subtly orbits or glides around the product, and towards the end of "
            f"this scene, naturally shift the framing so it can flow into people using the "
            f"product in Scene 3. No text, no logos, 16:9."
        ),
        (
            # SCENE 3 – CONTINUE LAST FRAME OF SCENE 2
            f"Scene 3 of the same {marka} {urun} commercial. "
            f"The first frame of this scene should continue directly from the LAST frame "
            f"of Scene 2: same composition, camera direction and lighting, as if the camera "
            f"never cut. From that continued frame, drift into shots of people using the "
            f"{marka} {urun} in the {ortam} environment. "
            f"Maintain the same {tarz} visual style and {duygu} emotion. "
            f"Use fluid camera motion or match cuts so there are no harsh visual jumps. "
            f"Towards the end of this scene, gradually slow down movement and simplify "
            f"the background to prepare for a calm hero shot in Scene 4. "
            f"No text, no logos, 16:9."
        ),
        (
            # SCENE 4 – CONTINUE LAST FRAME OF SCENE 3
            f"Scene 4, the final part of the same {marka} {urun} commercial. "
            f"The first frame of this scene should be a direct continuation of the LAST "
            f"frame of Scene 3: same camera position, subjects, lighting and color palette. "
            f"From that starting frame, ease into a minimal, clean final hero shot of the "
            f"{marka} {urun}. The camera movement should gently settle and feel calm, "
            f"as if it has finally come to rest. "
            f"Keep everything visually consistent with previous scenes so the transition "
            f"feels natural, not abrupt. "
            f"Leave negative space where a slogan and logo could be added later "
            f"(do NOT render text). "
            f"Style: {tarz}. Emotion: {duygu}. Cinematic, 16:9, no text."
        ),
    ]


# ================== VİDEO ÜRETİMİ ================== #

def video_uret_ve_kaydet(prompt, sure_saniye, cikti_yolu: Path, max_retry=2):
    client = client_olustur()
    sure_saniye = en_yakin_sure(sure_saniye)

    last_err = None
    for _ in range(max_retry):
        try:
            operation = client.models.generate_videos(
                model=VIDEO_MODEL_NAME,
                prompt=prompt,
                config=types.GenerateVideosConfig(
                    duration_seconds=sure_saniye,
                    aspect_ratio=ASPECT_RATIO,
                    resolution=RESOLUTION,
                    number_of_videos=1,
                ),
            )

            while not getattr(operation, "done", False):
                print("Video üretiliyor...")
                time.sleep(4)
                operation = client.operations.get(operation)

            resp = getattr(operation, "response", None)
            gen_videos = getattr(resp, "generated_videos", None) if resp else None

            if not gen_videos:
                raise RuntimeError(
                    "Video üretimi tamamlandı ancak response boş geldi (operation.response=None)."
                )

            generated = gen_videos[0]
            client.files.download(file=generated.video)
            generated.video.save(str(cikti_yolu))
            return cikti_yolu, sure_saniye

        except Exception as e:
            last_err = e
            time.sleep(2)

    raise RuntimeError(f"Video üretimi başarısız oldu: {last_err}")


def reklam_kliplerini_uret(urun, marka, tarz, ortam, duygu, toplam_sure):
    base_dir = Path(__file__).resolve().parent
    prompts = sahne_promptlari_olustur(urun, marka, tarz, ortam, duygu)

    hedef_sahne = max(4, round(toplam_sure / 4))
    hedef_sahne = en_yakin_sure(hedef_sahne)

    klipler = []
    for i, p in enumerate(prompts, start=1):
        dosya = base_dir / f"{marka}_{urun}_sahne{i}.mp4"
        yol, gercek_sure = video_uret_ve_kaydet(p, hedef_sahne, dosya)
        klipler.append(yol)
        print(f"✅ Sahne {i} kaydedildi ({gercek_sure}s) → {yol.name}")
    return klipler


def klipleri_birlestir(klipler, cikti_adi):
    base_dir = Path(__file__).resolve().parent
    liste = base_dir / "concat_list.txt"

    with open(liste, "w", encoding="utf-8") as f:
        for k in klipler:
            f.write(f"file '{Path(k).resolve().as_posix()}'\n")

    final_yol = base_dir / cikti_adi
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(liste),
        "-c", "copy",
        str(final_yol),
    ]
    subprocess.run(cmd, check=True)
    return final_yol


# ================== SLOGAN + ELEVENLABS SES ================== #

def slogan_uret(urun, marka, tarz, ortam, duygu) -> str:
    """
    Gemini ile marka+ürün odaklı kısa bir Türkçe reklam cümlesi üretir.
    ÇIKTI METNİNDE HER ZAMAN 'Marka Ürün' ifadesi yer alacak şekilde
    sonradan da zorunlu ekleme yapıyoruz.
    Örn: 'inca pantolon ile tarzını her adımda hisset.'
    """
    client = client_olustur()
    birlesik = f"{marka} {urun}"

    prompt = (
        "Aşağıdaki bilgilerden yola çıkarak Türkçe, tek cümlelik, "
        "kısa ve vurucu bir reklam sloganı üret.\n"
        "Slogan içinde mutlaka tam olarak şu ifade geçsin: "
        f"'{birlesik}'.\n"
        "En fazla 12 kelime olsun, tırnak işareti kullanma.\n\n"
        f"Ürün: {urun}\n"
        f"Marka: {marka}\n"
        f"Tarz: {tarz}\n"
        f"Ortam: {ortam}\n"
        f"Duygu: {duygu}\n"
    )

    resp = client.models.generate_content(
        model=TEXT_MODEL_NAME,
        contents=prompt,
    )
    text = resp.text.strip() if hasattr(resp, "text") else ""
    slogan = text.splitlines()[0]

    # Güvenlik: marka+ürün ifadesi yoksa zorla ekle
    if birlesik.lower() not in slogan.lower():
        # Örn: "inca pantolon – her adımda özgür stil."
        slogan = f"{birlesik} - {slogan}"

    return slogan



def elevenlabs_ses_uret(metin: str, cikti_yolu: Path) -> Path | None:
    """
    ElevenLabs TTS ile sesi üretir. Başarılı olursa dosya yolunu döndürür.
    Ortam değişkenlerinden API key ve voice id okunur.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    voice_id = os.getenv("ELEVENLABS_VOICE_ID")

    if not api_key or not voice_id:
        print("⚠ ELEVENLABS_API_KEY veya ELEVENLABS_VOICE_ID tanımlı değil, ses üretimi atlandı.")
        return None

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "text": metin,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.6,
            "similarity_boost": 0.8
        }
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=60)
        r.raise_for_status()
        cikti_yolu.write_bytes(r.content)
        print(f"🎙 ElevenLabs ses dosyası oluşturuldu → {cikti_yolu.name}")
        return cikti_yolu
    except Exception as e:
        print(f"⚠ ElevenLabs çağrısında hata: {e}")
        return None


def sesi_sona_gomme(video_yolu: Path, ses_yolu: Path, cikti_adi: str) -> Path:
    """
    Slogan sesini videonun son kısmına yerleştirir.
    - ffprobe ile süreler alınır
    - Ses, mümkünse tam videonun sonuna oturacak şekilde offsetlenir
    """
    base_dir = Path(__file__).resolve().parent
    cikti = base_dir / cikti_adi

    vid_dur = medya_suresi_saniye(video_yolu)
    aud_dur = medya_suresi_saniye(ses_yolu)

    if vid_dur is not None and aud_dur is not None:
        offset = max(vid_dur - aud_dur, 0.0)
        delay_ms = int(offset * 1000)
        delay_str = f"{delay_ms}|{delay_ms}"
        filter_complex = (
            f"[1:a]adelay={delay_str}[sloga];"
            f"[0:a][sloga]amix=inputs=2:normalize=1"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_yolu),
            "-i", str(ses_yolu),
            "-filter_complex", filter_complex,
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(cikti),
        ]
    else:
        # Süre ölçülemezse sesi baştan itibaren bindir
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_yolu),
            "-i", str(ses_yolu),
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(cikti),
        ]

    subprocess.run(cmd, check=True)
    return cikti


# ================== REKLAM OLUŞTURUCU ================== #

def reklam_olustur(urun, marka, tarz, ortam, duygu, sure):
    base_dir = Path(__file__).resolve().parent

    # 1) Senaryo
    senaryo = senaryo_olustur(urun, marka, tarz, ortam, sure, duygu)
    print("\n========================================")
    print("OLUŞTURULAN SENARYO")
    print("========================================\n")
    print(senaryo)

    txt_dosya = base_dir / f"{marka}_{urun}_senaryo.txt"
    txt_dosya.write_text(senaryo, encoding="utf-8")
    print(f"\n📝 Senaryo kaydedildi → {txt_dosya.name}")

    # 2) Video
    if sure <= 8:
        print("\n🎥 Kısa süre tespit edildi → tek klip üretiliyor...")
        prompt = video_prompt_tek_parca(urun, marka, tarz, ortam, duygu)
        hedef = en_yakin_sure(sure)
        final_video = base_dir / f"{marka}_{urun}_reklam_final.mp4"
        video_uret_ve_kaydet(prompt, hedef, final_video)
    else:
        print("\n🎥 4 sahnelik klipler üretiliyor...")
        klipler = reklam_kliplerini_uret(urun, marka, tarz, ortam, duygu, sure)

        if not ffmpeg_var_mi():
            print("\n⚠ FFmpeg bulunamadı. Klipler üretildi ama birleştirme yapılamadı.")
            for k in klipler:
                print(" -", Path(k).name)
            return None

        print("\n🧩 Klipler birleştiriliyor...")
        final_video = klipleri_birlestir(klipler, f"{marka}_{urun}_reklam_final.mp4")

    print(f"\n🎬 Sessiz video hazır → {final_video}")

    # 3) Slogan + Ses
    if not ffmpeg_var_mi():
        print("⚠ FFmpeg yok, ses gömme atlandı.")
        return str(final_video)

    try:
        slogan = slogan_uret(urun, marka, tarz, ortam, duygu)
        print(f"\n🗣 Üretilen slogan: {slogan}")
    except Exception as e:
        print(f"⚠ Slogan üretiminde hata, ses gömme atlandı: {e}")
        return str(final_video)

    ses_dosya = base_dir / f"{marka}_{urun}_slogan.wav"
    ses_path = elevenlabs_ses_uret(slogan, ses_dosya)
    if not ses_path:
        return str(final_video)

    try:
        print("\n🎵 Slogan sesi videonun sonuna yerleştiriliyor...")
        sesli_video = sesi_sona_gomme(
            final_video,
            ses_path,
            f"{marka}_{urun}_reklam_sesli.mp4",
        )
        print(f"\n🎬 Sesli final video hazır → {sesli_video}")
        print(f"📁 Kayıt konumu → {sesli_video}")
        return str(sesli_video)
    except Exception as e:
        print(f"⚠ Ses gömme sırasında hata, sessiz video kullanılacak: {e}")
        return str(final_video)


# ================== WINDOWS 11 STİLİNDE TKINTER ARAYÜZ ================== #

def gui_calistir():
    root = tk.Tk()
    root.title("AI Reklam Video Oluşturucu")
    root.geometry("620x420")
    root.resizable(False, False)

    # Win11 dark tarzı renkler
    bg = "#000000"       # dış arka plan
    card_bg = "#10192B"  # kart arka planı
    accent = "#488dfc"   # mavi vurgu
    text_primary = "#000000"
    text_secondary = "#9ca3af"

    root.configure(bg=bg)

    style = ttk.Style()
    for theme in ("vista", "xpnative", "clam"):
        try:
            style.theme_use(theme)
            break
        except Exception:
            continue

    style.configure("Dark.TFrame", background=bg)
    style.configure("Card.TFrame", background=card_bg)
    style.configure("Header.TFrame", background=card_bg)

    style.configure("Title.TLabel",
                    background=card_bg,
                    foreground=text_primary,
                    font=("Segoe UI Semibold", 14))
    style.configure("Sub.TLabel",
                    background=card_bg,
                    foreground=text_secondary,
                    font=("Segoe UI", 9))
    style.configure("Field.TLabel",
                    background=card_bg,
                    foreground=text_primary,
                    font=("Segoe UI", 10))

    style.configure(
        "Modern.TEntry",
        fieldbackground="#020617",
        foreground=text_primary
    )

    style.configure("Accent.TButton",
                    font=("Segoe UI Semibold", 10),
                    padding=6)

    # Dış koyu arka plan
    outer = ttk.Frame(root, style="Dark.TFrame", padding=24)
    outer.pack(fill="both", expand=True)

    # Kart
    card = ttk.Frame(outer, style="Card.TFrame", padding=20)
    card.pack(fill="both", expand=True)

    # Üst başlık ve accent çizgi
    header = ttk.Frame(card, style="Header.TFrame")
    header.grid(row=0, column=0, columnspan=2, sticky="ew")

    title_lbl = ttk.Label(header,
                          text="AI Reklam Video Oluşturucu",
                          style="Title.TLabel")
    title_lbl.pack(anchor="w")

    accent_line = tk.Frame(header, bg=accent, height=2)
    accent_line.pack(fill="x", pady=(6, 0))

    sub_lbl = ttk.Label(
        card,
        text="Ürün, marka, tarz, ortam, duygu ve süreyi gir; gerisini AI halletsin.",
        style="Sub.TLabel",
    )
    sub_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 8))

    form = ttk.Frame(card, style="Card.TFrame")
    form.grid(row=2, column=0, columnspan=2, sticky="nsew")
    card.rowconfigure(2, weight=1)
    card.columnconfigure(1, weight=1)

    # Değişkenler
    urun_var = tk.StringVar()
    marka_var = tk.StringVar()
    tarz_var = tk.StringVar()
    ortam_var = tk.StringVar()
    duygu_var = tk.StringVar()
    sure_var = tk.StringVar(value="")

    placeholders = {
        "urun": "",
        "marka": "",
        "tarz": "",
        "ortam": "",
        "duygu": "",
    }

    def add_entry_row(text, var, row, placeholder_key=None):
        lbl = ttk.Label(form, text=text, style="Field.TLabel")
        lbl.grid(row=row, column=0, sticky="w", pady=4, padx=(0, 14))

        ent = ttk.Entry(form, textvariable=var, width=16, style="Modern.TEntry")
        ent.grid(row=row, column=1, sticky="w", pady=4)

        if placeholder_key:
            placeholder = placeholders[placeholder_key]
            var.set(placeholder)

            def on_focus_in(event, v=var, p=placeholder):
                if v.get() == p:
                    v.set("")

            def on_focus_out(event, v=var, p=placeholder):
                if not v.get():
                    v.set(p)

            ent.bind("<FocusIn>", on_focus_in)
            ent.bind("<FocusOut>", on_focus_out)

        return ent

    # Alanlar
    e_urun = add_entry_row("Ürün", urun_var, 0, "urun")
    e_marka = add_entry_row("Marka", marka_var, 1, "marka")
    e_tarz  = add_entry_row("Tarz",  tarz_var,  2, "tarz")
    e_ortam = add_entry_row("Ortam", ortam_var, 3, "ortam")
    e_duygu = add_entry_row("Duygu", duygu_var, 4, "duygu")

    # Süre
    lbl_sure = ttk.Label(form, text="Süre (saniye)", style="Field.TLabel")
    lbl_sure.grid(row=5, column=0, sticky="w", pady=4, padx=(0, 14))
    e_sure = ttk.Entry(form, textvariable=sure_var, width=16, style="Modern.TEntry")
    e_sure.grid(row=5, column=1, sticky="w", pady=4)

    # Örnek
    hint_lbl = ttk.Label(
        form,
        text="Örnek: ürün=ayakkabı, marka=nike, tarz=sportif, ortam=orman, duygu=enerjik, süre=32",
        style="Sub.TLabel",
    )
    hint_lbl.grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 8))

    form.columnconfigure(1, weight=1)

    # Buton
    def on_olustur():
        urun = urun_var.get().strip()
        marka = marka_var.get().strip()
        tarz = tarz_var.get().strip()
        ortam = ortam_var.get().strip()
        duygu = duygu_var.get().strip()
        sure_txt = sure_var.get().strip()

        if urun == placeholders["urun"]:
            urun = ""
        if marka == placeholders["marka"]:
            marka = ""
        if tarz == placeholders["tarz"]:
            tarz = ""
        if ortam == placeholders["ortam"]:
            ortam = ""
        if duygu == placeholders["duygu"]:
            duygu = ""

        if not all([urun, marka, tarz, ortam, duygu, sure_txt]):
            messagebox.showerror("Hata", "Lütfen tüm alanları doldurun.")
            return

        try:
            sure = int(sure_txt)
            if sure <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Hata", "Süre için pozitif bir sayı girin.")
            return

        messagebox.showinfo(
            "Bilgi",
            "Reklam oluşturma işlemi terminalde başlayacak.\n"
            "İlerlemeyi VS Code terminalinden takip edebilirsin."
        )

        root.destroy()

        try:
            final_yol = reklam_olustur(urun, marka, tarz, ortam, duygu, sure)
            if final_yol:
                print(f"\n[TAMAMLANDI] Video: {final_yol}")
        except Exception as e:
            print(f"\n⚠ İşlem sırasında hata: {e}")

    btn = ttk.Button(
        card,
        text="Reklam Oluştur",
        style="Accent.TButton",
        command=on_olustur,
    )
    btn.grid(row=3, column=0, columnspan=2, pady=(12, 0), sticky="ew")

    e_urun.focus_set()
    root.mainloop()


# ================== GİRİŞ NOKTASI ================== #

if __name__ == "__main__":
    gui_calistir()
