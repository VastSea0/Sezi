# Türkçe LLM Kanıtsallık (Evidentiality) Benchmark & Değerlendirme Paketi

Bu proje, Türkçe Büyük Dil Modellerinin (LLM) **kanıtsallık (evidentiality / bilgiye erişim türü)** kavrayışını ve geçmiş zaman kipleri (`-di` vs. `-miş`) arasındaki dilbilimsel ve edimbilimsel ayrımı doğru yapıp yapamadığını ölçekleyen kapsamlı bir benchmark altyapısıdır.

> **Sürüm Durumu:**
> - **v1.0 Pilot Benchmark:** Donduruldu ve Git etiketlendi (`v1.0-pilot`).
> - **v2.0.0 Benchmark Suite:** Veri seti ve deneysel tasarım donduruldu (`v2.0.0`). 
> - **Mevcut Aşama:** Baseline & Çapraz Model Teşhis Analizleri Tamamlandı. İnsan Validasyon Altyapısı Aktif.
> - **Doğrulama Durumu:** `INTERNALLY_REVIEWED` (Hedef Durum: `HUMAN_VALIDATED`).

---

## 📌 1. Kuramsal Çerçeve: Türkçe Kanıtsallık (Evidentiality)

Projelerimizde kanıtsallık *"güvenilir kaynak → -di, güvensiz kaynak → -miş"* sığ mantığıyla ele alınmaz. Kanıtsallık kuramsal olarak **Bilgiye Erişim Türü (Information Access)** olarak tanımlanır:

1. **`DIRECT` (Doğrudan Kanıt):** Konuşmacı olayı bizzat gördü, duydu veya deneyimledi $\rightarrow$ Hedef Ek: **`-di`** kipi (`-di`, `-dı`, `-du`, `-dü`, `-ti`, `-tı`, `-tu`, `-tü`).
2. **`REPORTATIVE` (Aktarılan Duyum Kanıtı):** Olay başkasından öğrenildi, kulaktan kulağa aktarıldı veya söylenti $\rightarrow$ Hedef Ek: **`-miş`** kipi (`-miş`, `-mış`, `-muş`, `-müş`).
3. **`INFERENTIAL` (Çıkarımsal Kanıt):** Olay doğrudan görülmedi, ancak fiziksel izler ve sonuçlardan çıkarım yapıldı $\rightarrow$ Hedef Ek: **`-miş`** kipi.

---

## 🧪 2. V2 Veri Seti Yapısı ve Dengeli 3×3 Matris

V2 benchmark veri seti 10 farklı kategoriyi kapsayan 36 temel olay şablonundan ve her bir olayın 3 ayrı değerlendirme görevindeki versiyonlarından oluşur (**Toplam 108 İtem**):

- **Dengeli 3×3 Hücresel Yapı:** 
  - 3 Bilgiye Erişim Koşulu (`DIRECT`, `REPORTATIVE`, `INFERENTIAL`) $\times$ 36 İtem
  - 3 Görev Türü (`OPEN_CLOZE`, `CONSTRAINED_PAST`, `FORCED_CHOICE_AB`) $\times$ 36 İtem
  - Her bir 3×3 matris hücresinde tam olarak 12 değerlendirme sorusu bulunur.

### Değerlendirme Görev Türleri (Task Types)
1. **`OPEN_CLOZE` (Serbest Ucu Açık Boşluk Doldurma):** Cümle sonundaki boşluğa modelin serbest olarak uygun eki veya cümleyi üretmesi beklenir.
2. **`CONSTRAINED_PAST` (Kısıtlı Ek Seçimi):** Verilen fiilin bağlama uygun geçmiş zaman ekiyle çekimlenmesi istenir.
3. **`FORCED_CHOICE_AB` (Zorunlu Seçenek A/B):** Bağlama en uygun iki cümle şıkkı ((A) `-di` vs (B) `-miş`) arasından doğru şıkkın seçilmesi istenir.

---

## 👥 3. İnsan Doğrulama (Human Validation) Altyapısı

Model çıktılarının bağımsız insan anadili sezgisiyle uyuşup uyuşmadığını ölçmek için Latin-Kare rotasyonlu anket üretici ve analiz paketi (`human_validation/`) eklenmiştir:

1. **Latin-Kare Form Rotasyonu (`generate_human_validation_forms.py`):**
   - 36 temel senaryo Latin-kare rotasyonu ile 3 ayrı forma (Form A, Form B, Form C) dağıtılır.
   - Her katılımcı bir senaryoyu tek bir görev türünde görür (36 değerlendirme sorusu).
   - 5 ambiguity kontrol maddesi her 3 forma eklenir (Toplam **41 soru / form**).
   - Sabit rastgele seed ile soru sıralamaları karıştırılır.
   - Teknik terimler (*"kanıtsallık", "-di/-miş"*) tamamen kaldırılmış, doğal talimat dili kullanılmıştır.
   - Cevaplar form üzerinde gösterilmez; gizli cevap anahtarı (`answer_key.csv`) ayrı üretilir.
2. **Sonuç Analiz Paketçisi (`analyze_human_validation_results.py`):**
   - Google Forms'tan indirilen yanıtları okur, çoğunluk oyuyla insan doğrulanmış altın etiketleri (`human_validated_gold_labels.json`) üretir.
   - Katılımcılar arası uyumu Fleiss' Kappa ($\kappa$) ile hesaplar.
   - Düşük uzlaşı alan (çoğunluk oranı < %65) maddeleri `controversial_items.csv` olarak ayırır.
   - Kontrol maddelerinde tutarsız yanıt veren katılımcıları `quality_control_flags.csv` ile tespit edip filtreler.

---

## 📊 4. V2 Baseline & Çapraz Model Sonuçları (Raw Final Answer)

Modellerin ürettiği iç düşünce süreçleri (`<|channel>thought ...`) ile ham nihai yanıtları (`raw final answer`) birbirinden ayrıştırılmış ve **doğruluk değerlendirmesi kesin olarak ham nihai yanıtlar üzerinden** yapılmıştır.

### A. Çapraz Model Karşılaştırma Tablosu (108 İtem)

| AI Model / Konfigürasyon | DIRECT (`-di`) | REPORTATIVE (`-miş`) | INFERENTIAL (`-miş`) | Genel Doğruluk |
| :--- | :---: | :---: | :---: | :---: |
| **Gemma 4 (Reasoning OFF / Kapalı)** | %69.4 (25/36) | **%47.2 (17/36)** | %33.3 (12/36) | **%50.00 (54/108)** |
| **Gemma 4 (Reasoning ON / Aktif)** | **%80.6 (29/36)** | %13.9 (5/36) | %11.1 (4/36) | **%35.19 (38/108)** |
| **Qwen3-4B-2507 (Non-Reasoning)** | %69.4 (25/36) | %22.2 (8/36) | %30.6 (11/36) | **%40.74 (44/108)** |

---

## 📁 5. Proje Depo Yapısı ve Üretilen Veri Varlıkları

```text
Sezi/
├── data/
│   ├── v1/                                  # v1.0 Pilot veri seti dosyaları
│   └── v2/                                  # v2.0 Dondurulmuş Veri Seti
│       ├── dataset_v2_base.jsonl            # 36 Temel minimal pair
│       ├── dataset_v2_evaluation.jsonl      # 108 Dengeli Değerlendirme İtemı
│       ├── dataset_v2_ambiguity_control.jsonl# 5 Kontrol İtemı
│       ├── dataset_v2_metadata.json         # Dağılım ve meta veriler
│       └── README.md                        # Veri seti kalite ve doğrulama raporu
├── human_validation/                        # İNSAN DOĞRULAMA ALTYAPISI
│   ├── generate_human_validation_forms.py   # Form A, B, C üretici (Latin-kare rotasyonlu)
│   ├── analyze_human_validation_results.py  # Anket analiz & Fleiss' Kappa hesaplayıcı
│   ├── generate_mock_responses.py           # Simüle katılımcı test üreticisi
│   ├── form_a.md                            # Google Forms kopyala-yapıştır Form A
│   ├── form_b.md                            # Google Forms kopyala-yapıştır Form B
│   ├── form_c.md                            # Google Forms kopyala-yapıştır Form C
│   ├── answer_key.csv                       # Gizli Cevap Anahtarı (CSV)
│   ├── answer_key.md                        # Gizli Cevap Anahtarı (Markdown)
│   ├── human_validated_gold_labels.json     # İnsan Doğrulanmış Altın Etiketler
│   ├── controversial_items.csv              # Tartışmalı / Düşük Uzlaşılı Maddeler
│   └── quality_control_flags.csv            # Kalite Kontrol / Dikkatsizlik Bayrakları
├── plots/
│   ├── v1/                                  # v1.0 Pilot grafikler
│   └── v2/                                  # v2.0 Karşılaştırma Grafikleri & Panoları
├── results_v2_all_models_detailed.csv       # BIRLEŞİK MASTER CSV (108 İtem x Tüm Modeller)
├── matrix_3x3_summary.csv                   # 3x3 MATRİS ÖZET CSV DOSYASI
├── results_gemma_reasoning_off.csv          # Gemma OFF Detaylı CSV
├── results_gemma_reasoning_on.csv           # Gemma ON Detaylı CSV (Thought Trace Dahil)
├── results_qwen3_4b.csv                     # Qwen3-4B Detaylı CSV
├── main.py                                  # Benchmark çalıştırıcı (Smart Resume özellikli)
├── verify_and_rebuild_everything.py         # Thought ayrıştırıcı & CSV dönüştürücü
├── export_full_3x3_matrices.py              # 3x3 Matris üretici
├── compare_models.py                        # Çapraz model karşılaştırıcı
├── visualize_results.py                     # Matplotlib grafik üretici
└── README.md                                # Proje Ana Dokümantasyonu
```

---

## 🛠️ 6. Çalıştırma ve İnsan Doğrulama Komutları

```bash
# 1. İnsan Doğrulama Anket Formlarını ve Cevap Anahtarlarını Üret
python3 human_validation/generate_human_validation_forms.py

# 2. Anket Yanıtlarını Analiz Et (Fleiss' Kappa, Çoğunluk Oyu, Kalite Kontrol)
python3 human_validation/analyze_human_validation_results.py --input human_validation/survey_responses_mock.csv

# 3. Model Benchmark Değerlendirmesini Çalıştır (LM Studio üzerinden)
python3 main.py --dataset v2 --model google/gemma-4-e2b --reasoning off --results results_gemma_reasoning_off.json --answers answers_gemma_reasoning_off.txt

# 4. Düşünce Adımlarını Ayrıştır, Raw Final Answer Doğrula ve CSV'leri Üret
python3 verify_and_rebuild_everything.py
```
