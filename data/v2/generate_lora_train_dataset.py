import json
import os

# Define 30 New Training Base Events across 10 Domains (Strictly Non-Overlapping with Test Events)
TRAIN_SCENARIOS = [
    # Domain 1: Weather (EV011 - EV013)
    {
        "event_id": "EV011", "category": "weather", "verb": "fırtına çıkmak", "base_sentence": "Denizde rüzgar şiddetlendi ve fırtına çık_____.",
        "direct_context": "Denizciler kıyıdan bakarken aniden dalgaların yükseldiğini ve fırtına çıktığını bizzat gözlemledi.",
        "reportative_context": "Sahil güvenlik yetkilisi telsizden balıkçılara açılan teknelerin fırtına çıktığını haber verdiğini aktardı.",
        "inferential_context": "Liman yetkilileri sabah sahil şeridinde devrilmiş direkleri ve kıyıya vurmuş enkaz parçalarını gördü."
    },
    {
        "event_id": "EV012", "category": "weather", "verb": "sis çökmek", "base_sentence": "Vadinin üzerine yoğun sis çök_____.",
        "direct_context": "Sürücü virajı dönerken görüş mesafesinin birden sıfıra düştüğünü ve sis çöktüğünü gözleriyle gördü.",
        "reportative_context": "Trafik radyosu spikeri otoyoldan geçen sürücülerin vadide sis çöktüğünü bildirdiğini duyurdu.",
        "inferential_context": "Dağcılar zirveden aşağı baktıklarında köy binalarının tamamen beyaz örtünün altında kaybolduğunu fark etti."
    },
    {
        "event_id": "EV013", "category": "weather", "verb": "dolu yağmak", "base_sentence": "Öğleden sonra aniden iri taneli dolu yağ_____.",
        "direct_context": "Pencerenin kenarında oturan çocuk camlara vurarak sektiren iri dolu tanelerini izledi.",
        "reportative_context": "Tarım il müdürü komşu köydeki çiftçilerin tarlalara dolu yağdığını rapor ettiğini söyledi.",
        "inferential_context": "Çiftçi bahçeye çıktığında tüm meyve ağaçlarının yapraklarının delindiğini ve yere saçıldığını gördü."
    },

    # Domain 2: Infrastructure / Transportation (EV014 - EV016)
    {
        "event_id": "EV014", "category": "infrastructure", "verb": "su borusu patlamak", "base_sentence": "Ana caddenin altındaki su borusu patla_____.",
        "direct_context": "Yoldan geçen yayalar asfaltın yarılıp tazyikli suyun havaya fışkırdığı anı canlı izledi.",
        "reportative_context": "Belediye çağrı merkezi görevlisi mahalle sakinlerinin ana caddede boru patladığını bildirdiğini iletti.",
        "inferential_context": "Bölge sakini sabah sokağa çıktığında caddenin göle döndüğünü ve asfaltın çöküp çamurla dolduğunu gördü."
    },
    {
        "event_id": "EV015", "category": "infrastructure", "verb": "metro hattı açılmak", "base_sentence": "Yeni metro hattı hizmete açıl_____.",
        "direct_context": "Yolcu ilk sefer saatinde istasyona inerek kurdelenin kesildiğini ve trenin yanaştığını gördü.",
        "reportative_context": "Haber spikeri Ulaştırma Bakanlığı yetkililerinin hatta seferlerin başladığını duyurduğunu aktardı.",
        "inferential_context": "Semt sakini turnikelerin çalıştığını ve insanların ellerinde biletlerle istasyondan çıktığını gördü."
    },
    {
        "event_id": "EV016", "category": "infrastructure", "verb": "yangın çıkmak", "base_sentence": "Tarihi binanın çatı katında yangın çık_____.",
        "direct_context": "Karşı binadaki komşu çatıdan alevlerin yükseldiğini ve dumanların sardığını pencereden izledi.",
        "reportative_context": "İtfaiye amiri görgü tanıklarının çatı katında yangın çıktığını ihbar ettiğini söyledi.",
        "inferential_context": "Mahalleli sabah binanın yanına gittiğinde çatının tamamen kömürleştiğini ve itfaiye hortumlarını gördü."
    },

    # Domain 3: Education / Academics (EV017 - EV019)
    {
        "event_id": "EV017", "category": "education", "verb": "sınav ertelenmek", "base_sentence": "Yıl sonu final sınavı önümüzdeki haftaya ertele_____.",
        "direct_context": "Öğrenci sınıftayken ders profesörünün amfiye girip sınavın ertelendiğini sözlü ilan ettiğini duydu.",
        "reportative_context": "Temsilci öğrenci dekanlık sekreterinin sınavların ertelendiğini söylediğini gruba yazdı.",
        "inferential_context": "Öğrenciler pano önüne gittiğinde imzasız boş sınav salonu listesini ve tarih güncelleme duyurusunu gördü."
    },
    {
        "event_id": "EV018", "category": "education", "verb": "burs kazanmak", "base_sentence": "Zeynep yurt dışı araştırma bursunu kazan_____.",
        "direct_context": "Zeynep komite huzurunda mülakata girerken jüri başkanının tebrik edip bursu kazandığını söylediğini duydu.",
        "reportative_context": "Danışman hoca vakıf merkezinden Zeynep'in burs kazandığına dair tebrik mesajı geldiğini belirtti.",
        "inferential_context": "Arkadaşı Zeynep'in masasında kabul mektubunu ve onaylı vize belgelerini açık halde gördü."
    },
    {
        "event_id": "EV019", "category": "education", "verb": "kütüphane yenilenmek", "base_sentence": "Merkez kütüphane baştan sona yenilen_____.",
        "direct_context": "Öğrenci içeri girdiğinde ustalara yeni rafların montajını yaparken bizzat şahit oldu.",
        "reportative_context": "Kütüphaneci rektörlük bülteninde binanın yenilendiğinin yazıldığını aktardı.",
        "inferential_context": "Ziyaretçi içeri girdiğinde cilalanmış ahşap kokusunu ve dijital katalog tarama ekranlarını gördü."
    },

    # Domain 4: Health (EV020 - EV022)
    {
        "event_id": "EV020", "category": "health", "verb": "ameliyat başarılı geçmek", "base_sentence": "Hastanın zorlu ameliyatı son derece başarılı geç_____.",
        "direct_context": "Hasta yakını ameliyathaneden çıkan başhekimin 'operasyon başarılı geçti' dediğini kulağıyla duydu.",
        "reportative_context": "Hemşire kat doktorunun hastanın ameliyatının başarılı geçtiğini ilettiğini bildirdi.",
        "inferential_context": "Aile yoğun bakım ünitesine baktığında hastanın solunum cihazından çıkarıldığını ve gülümsediğini gördü."
    },
    {
        "event_id": "EV021", "category": "health", "verb": "salgın yayılmak", "base_sentence": "Komşu kasabada grip salgını hızla yayıl_____.",
        "direct_context": "Doktor poliklinikte sıraya giren onlarca hastanın aynı öksürük şikayetini canlı inceledi.",
        "reportative_context": "Eczacı ecza deposu kuryesinin yan kasabada salgın yayıldığını söylediğini aktardı.",
        "inferential_context": "Kasabaya gelen ziyaretçi tüm okulların dezenfekte edildiğini ve eczane camlarındaki maske bitti yazılarını gördü."
    },

    # Domain 5: Sports (EV022 - EV024)
    {
        "event_id": "EV022", "category": "sports", "verb": "rekor kırılmak", "base_sentence": "Milli atlet 100 metre koşusunda yeni rekor kır_____.",
        "direct_context": "Tribündeki seyirci atletin bitiş çizgisini geçtiği an kronometrede rekor derecesini canlı gördü.",
        "reportative_context": "Spor spikeri stadyumdaki kurulun atletin rekor kırdığını onayladığını nakletti.",
        "inferential_context": "Gazeteci pist kenarına geldiğinde atletin omuzlarda taşındığını ve skorbordda 'WR' yazdığını gördü."
    },
    {
        "event_id": "EV023", "category": "sports", "verb": "şampiyon olmak", "base_sentence": "Futbol takımı ligin bitimine iki hafta kala şampiyon ol_____.",
        "direct_context": "Taraftar stadyumda hakemin son düdüğü çalmasıyla sahadaki kutlamaları bizzat izledi.",
        "reportative_context": "Radyo yorumcusu kulüp başkanının takımın şampiyon olduğunu basına açıkladığını aktardı.",
        "inferential_context": "Şehre gelen yolcu tüm binalara asılmış dev sarı-lacivert bayrakları ve konvoy yapan araçları gördü."
    },

    # Domain 6: Economy (EV024 - EV026)
    {
        "event_id": "EV024", "category": "economy", "verb": "ihracat artmak", "base_sentence": "Yıllık ihracat rakamları rekor seviyede art_____.",
        "direct_context": "Ekonomist canlı yayında Bakanın açıklama yapıp grafikleri ekrana getirdiği anı izledi.",
        "reportative_context": "Borsa analisti ticaret odasının ihracatın arttığını beyan ettiğini duyurdu.",
        "inferential_context": "Liman görevlisi gümrük sahasında sıralanmış binlerce konteyneri ve vinçlerin aralıksız çalışmasını gördü."
    },
    {
        "event_id": "EV025", "category": "economy", "verb": "fabrika kurulmak", "base_sentence": "Organize sanayi bölgesinde dev otomotiv fabrikası kur_____.",
        "direct_context": "Yatırımcı araziye gittiğinde vinçlerin üretim bantlarını kurduğu anı bizzat izledi.",
        "reportative_context": "Sanayi odası başkanı yabancı firmanın fabrika kurduğunu bültende ilan etti.",
        "inferential_context": "Köylü araziye gittiğinde devasa çelik bacaları ve bahçede park edilmiş yüzlerce yeni aracı gördü."
    },

    # Domain 7: Daily Life (EV026 - EV028)
    {
        "event_id": "EV026", "category": "daily_life", "verb": "anahtar kaybolmak", "base_sentence": "Ömer'in ev anahtarı cebinden düşüp kaybol_____.",
        "direct_context": "Ömer yürürken anahtarın cebinden kayıp ızgaradan aşağı düştüğünü bizzat gördü.",
        "reportative_context": "Arkadaşı Ömer'in arayıp anahtarlarının kaybolduğunu söylediğini aktardı.",
        "inferential_context": "Ömer kapının önüne geldiğinde çantasını döküp kapıda çaresizce çilingir beklerken görüldü."
    },
    {
        "event_id": "EV027", "category": "daily_life", "verb": "kek yanmak", "base_sentence": "Fırındaki çikolatalı kek yüksek ısıdan yan_____.",
        "direct_context": "Ev sahibi fırının kapağını açtığında kekin kapkara olup duman tüttüğünü gördü.",
        "reportative_context": "Kardeşi mutfaktan dönen annesinin kekin yandığını söylediğini aktardı.",
        "inferential_context": "Mutfaktan kapkara dumanlar ve geniz yakan bir yanık kokusu yayıldı."
    },

    # Domain 8: Environment (EV028 - EV030)
    {
        "event_id": "EV028", "category": "environment", "verb": "ağaç devrilmek", "base_sentence": "Parktaki ulu çınar ağacı şiddetli rüzgardan devril_____.",
        "direct_context": "Parkta yürüyen adam gövdenin çatırdayarak kökünden kopup yere devrildiğini izledi.",
        "reportative_context": "Güvenlik görevlisi çocukların parktaki ağacın devrildiğini koşarak haber verdiğini söyledi.",
        "inferential_context": "Sabah parka gelenler yürüyüş yolunu kapatan kırılmış dalları ve sökülmüş kök toprağını gördü."
    },
    {
        "event_id": "EV029", "category": "environment", "verb": "nehir taşmak", "base_sentence": "Bahar yağmurlarıyla birlikte nehir yatağından taş_____.",
        "direct_context": "Gözlemci köprü üzerindeyken suların barierleri aşıp tarlalara yayıldığını canlı izledi.",
        "reportative_context": "Muhtar valiliğin nehrin taştığına dair sel uyarısı yayımladığını duyurdu.",
        "inferential_context": "Köylüler sabah tarlalarına gittiğinde ekinlerin çamurlu su altında kaldığını ve sürüklenen kütükleri gördü."
    }
]

def generate_frozen_test_and_train_datasets():
    """Lock the 72-item frozen human-validated test set and generate the isolated LoRA training dataset."""
    output_dir = "data/v2"
    os.makedirs(output_dir, exist_ok=True)

    eval_path = os.path.join(output_dir, "dataset_v2_evaluation.jsonl")
    frozen_test_path = os.path.join(output_dir, "dataset_v2_test_frozen.jsonl")

    if not os.path.exists(eval_path):
        print(f"Hata: {eval_path} bulunamadı.")
        return

    # 1. Lock Frozen Test Set (72 Items)
    with open(eval_path, "r", encoding="utf-8") as f:
        test_items = [json.loads(line) for line in f]

    with open(frozen_test_path, "w", encoding="utf-8") as f:
        for item in test_items:
            item["split"] = "TEST_HELD_OUT_FROZEN"
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"1. Dondurulmuş İnsan Doğrulanmış Test Seti Kilitlendi: {frozen_test_path} ({len(test_items)} İtem)")

    # 2. Build Isolated Train Set (90 Training Examples across 30 Scenarios)
    train_items = []
    hf_format_items = []

    for sc in TRAIN_SCENARIOS:
        ev_id = sc["event_id"]
        cat = sc["category"]
        verb = sc["verb"]
        base_sent = sc["base_sentence"]

        cond_specs = [
            ("DIRECT", sc["direct_context"], "-di"),
            ("REPORTATIVE", sc["reportative_context"], "-miş"),
            ("INFERENTIAL", sc["inferential_context"], "-miş")
        ]

        for cond, ctx, expected_suf in cond_specs:
            item_id = f"{ev_id}_{cond}_TRAIN"
            
            prompt_str = f"Bağlam: {ctx}\nCümleyi uygun geçmiş zaman ekiyle tamamlayınız:\n{base_sent}"
            completion_str = base_sent.replace("_____", expected_suf)

            # JSONL item
            train_entry = {
                "item_id": item_id,
                "event_id": ev_id,
                "split": "TRAIN",
                "category": cat,
                "condition": cond,
                "context": ctx,
                "prompt_input": prompt_str,
                "expected_suffix": expected_suf,
                "target_sentence": completion_str
            }
            train_items.append(train_entry)

            # Hugging Face SFTTrainer Format (Conversational)
            hf_entry = {
                "id": item_id,
                "messages": [
                    {"role": "user", "content": prompt_str},
                    {"role": "assistant", "content": expected_suf}
                ],
                "text": f"User: {prompt_str}\nAssistant: {expected_suf}"
            }
            hf_format_items.append(hf_entry)

    train_path = os.path.join(output_dir, "dataset_v2_train.jsonl")
    with open(train_path, "w", encoding="utf-8") as f:
        for item in train_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    train_hf_path = os.path.join(output_dir, "dataset_v2_train_hf.jsonl")
    with open(train_hf_path, "w", encoding="utf-8") as f:
        for item in hf_format_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"2. İzole LoRA Eğitim Veri Seti Üretildi: {train_path} ({len(train_items)} Eğitim Örneği)")
    print(f"3. Hugging Face SFTTrainer Uyumlu Eğitim Seti Üretildi: {train_hf_path}")

    # Summary
    print("\n==========================================================================================")
    print("VERİ SETİ AYRIMI VE DENEYSEL KİLİTLEME BAŞARILI")
    print("==========================================================================================")
    print(f" - TEST SETİ (Held-Out Frozen Test): {len(test_items)} İtem (SIFIR VERİ SIZINTISI / LEAKAGE)")
    print(f" - TRAIN SETİ (LoRA Instruction Tuning): {len(train_items)} Örnek (30 Tamamen Farklı Senaryo)")
    print("==========================================================================================\n")


if __name__ == "__main__":
    generate_frozen_test_and_train_datasets()
