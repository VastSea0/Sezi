# Sezi — Türkçe LLM Kanıtsallık (Evidentiality) Değerlendirme Raporu

**Yazar:** Egehan Kahraman  
**Sürüm:** v2.0.0 (Dondurulmuş Benchmark ve İnsan Doğrulamalı Değerlendirme)

---

## 1. Amaç ve Kuramsal Çerçeve

Sezi, Türkçe büyük dil modellerinin (LLM) geçmiş zaman kiplerindeki **kanıtsallık (evidentiality / bilgiye erişim türü)** ayrımını ne kadar doğru kurabildiğini ölçen bir değerlendirme paketidir.

Türkçede `-di` ve `-miş` ayrımı basit bir "kesin / belirsiz" ikiliği değil, konuşmacının bilgiye erişim biçimine dayanan dilbilimsel bir kategoridir:

1. **`DIRECT` (Doğrudan Tanıklık):** Konuşmacı olayı bizzat görmüş, duymuş veya deneyimlemiştir. Hedef ek: **`-di`** (`-di, -dı, -du, -dü, -ti, -tı, -tu, -tü`).
2. **`REPORTATIVE` (Aktarım / Duyum):** Olay başkasından öğrenilmiş veya aktarılmıştır. Hedef ek: **`-miş`** (`-miş, -mış, -muş, -müş`).
3. **`INFERENTIAL` (Çıkarım):** Olay doğrudan görülmemiş, fiziksel izlerden veya sonuçlardan çıkarım yapılmıştır. Hedef ek: **`-miş`**.

---

## 2. Veri Seti Mimarisi (3×3 Dengeli Matris)

V2 değerlendirme veri seti, 10 farklı kategoriyi kapsayan 36 temel olay şablonundan ve her olayın 3 görev biçimindeki karşılığından oluşur (**toplam 108 madde**):

- **3 Bilgiye Erişim Koşulu:** `DIRECT`, `REPORTATIVE`, `INFERENTIAL` (her biri 36 madde)
- **3 Görev Türü:**
  1. **`OPEN_CLOZE`:** Bağlama göre cümle sonundaki boşluğu uygun geçmiş zaman ekiyle tamamlama.
  2. **`CONSTRAINED_PAST`:** Verilen fiili bağlama uygun geçmiş zaman kipiyle çekimleme.
  3. **`FORCED_CHOICE_AB`:** İki cümle seçeneği (`(A) -di` vs `(B) -miş`) arasından bağlama uygun olanı seçme.

---

## 3. İnsan Doğrulama Protokolü

Benchmark etiketlerinin anadil konuşucularının sezgisiyle örtüşüp örtüşmediğini ölçmek için Latin-kare rotasyonlu anket formları (`human_validation/generate_human_validation_forms.py`) oluşturuldu:

- 36 temel senaryo 3 forma (Form A, B, C) dağıtıldı; her katılımcı bir senaryoyu tek görev türünde gördü (36 madde + 5 belirsizlik/kalite kontrol maddesi = 41 soru).
- Yönlendirmeyi önlemek için yönergelerden *"kanıtsallık"*, *"-di/-miş"* gibi teknik terimler çıkarıldı.
- 11 katılımcıdan toplanan Form A yanıtlarında katılımcılar arası uyum **%88.6** (Fleiss' Kappa $\kappa = 0.784$) olarak hesaplandı.
- Düşük uzlaşı gösteren maddeler (`EV002`, `EV007`, `EV008`, `EV010`) belirsizlik kontrol kümesine (`dataset_v2_ambiguity_control.jsonl`) taşındı ve düzeltme manifesti (`data/dataset_v2_corrections.md`) uygulandı.

---

## 4. Baseline Model Değerlendirmeleri (108 Madde, Ham Nihai Yanıt)

Değerlendirmeler, modellerin iç düşünce zinciri (`<|channel>thought ...`) metinleri ayrıştırıldıktan sonra yalnızca **ham nihai yanıtlar** üzerinden katı biçim kontrolüyle yapılmıştır:

| Model / Konfigürasyon | DIRECT (`-di`) | REPORTATIVE (`-miş`) | INFERENTIAL (`-miş`) | Genel Doğruluk |
| :--- | :---: | :---: | :---: | :---: |
| **Gemma 4 (Reasoning OFF)** | %69.4 (25/36) | %47.2 (17/36) | %33.3 (12/36) | **%50.00 (54/108)** |
| **Qwen3-4B-2507 (Non-Reasoning)** | %69.4 (25/36) | %22.2 (8/36) | %30.6 (11/36) | **%40.74 (44/108)** |
| **Gemma 4 (Reasoning ON)** | %80.6 (29/36) | %13.9 (5/36) | %11.1 (4/36) | **%35.19 (38/108)** |

### Temel Bulgu: Reasoning Mode'da `-di` Kilitlenmesi
Gemma 4'te akıl yürütme modu (Reasoning ON) açıldığında `DIRECT` doğruluğu %80.6'ya çıkarken, `REPORTATIVE` (%13.9) ve `INFERENTIAL` (%11.1) doğruluğu sert biçimde düşmektedir. Düşünce kayıtları incelendiğinde modelin zaman zaman bağlamdaki duyum/çıkarım ipuçlarını fark ettiği, ancak nihai Türkçe yüzey çıktısında varsayılan `-di` kipine yöneldiği görülmektedir.

---

## 5. Veri İzolasyonu ve Planlanan Fine-Tuning Çalışması

Gelecekte yapılacak ince ayar (LoRA) deneylerinde veri sızıntısını önlemek için olay düzeyinde ayrıştırılmış kümeler hazırlanmıştır:

- `dataset_v2_test_frozen.jsonl`: Dondurulmuş test kümesi (`EV001, EV003, EV004, EV005, EV006, EV009, EV041, EV042`)
- `dataset_v2_train.jsonl`: İzole eğitim kümesi (`EV011–EV029`, test kümesiyle sıfır olay çakışması)
- `dataset_v2_generalization_test.jsonl`: Görülmemiş senaryolar (`EV101–EV108`)

**Mevcut durum:** Eğitim betikleri (`train_gemma_lora.py`, `train_real_gemma_lora_mps.py`) ve çıkarım betiği (`run_inference_lora.py`) şablon olarak hazırlanmıştır; ancak henüz GPU üzerinde tamamlanmış ve doğrulanmış bir LoRA kontrol noktası (checkpoint) üretilmemiştir. Gerçek eğitim tamamlandığında sonuçlar bu rapora eklenecektir.
