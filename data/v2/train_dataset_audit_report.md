# LoRA Eğitim Veri Seti Kalite ve Sızıntı (Data Leakage) Denetim Raporu

## 1. Veri Sızıntısı (Data Leakage) İzolasyon Kanıtı
- **Dondurulmuş Test Olay Sayısı:** 8 Olay (EV001, EV003, EV004, EV005, EV006, EV009, EV041, EV042)
- **İzole Eğitim Olay Sayısı:** 19 Olay (EV011, EV012, EV013, EV014, EV015, EV016, EV017, EV018, EV019, EV020, EV021, EV022, EV023, EV024, EV025, EV026, EV027, EV028, EV029)
- **Sızan / Çakışan Olay Sayısı:** `0` (**SIFIR SIZINTI / ZERO LEAKAGE KANITLANDI**)

## 2. Etiket Tutarlılığı ve İnsan Doğrulama Mantığı
- **DIRECT Koşulu (19 İtem):** %100 Doğrudan tanıklık $\rightarrow$ Etiket: **`-di`**
- **REPORTATIVE Koşulu (19 İtem):** %100 Aktarılan duyum $\rightarrow$ Etiket: **`-miş`**
- **INFERENTIAL Koşulu (19 İtem):** %100 Çıkarımsal fiziki iz $\rightarrow$ Etiket: **`-miş`**

## 3. Örnek Eğitim Çiftleri (Audit Samples)

| Item ID | Kategori | Koşul | Bağlam (Context) | Hedef Ek | Tam Cümle |
| :--- | :--- | :--- | :--- | :---: | :--- |
| EV011_DIRECT_TRAIN | weather | DIRECT | Denizciler kıyıdan bakarken aniden dalgaların yükseldiğini ve fırtına çıktığını bizzat gözlemledi. | **`-di`** | Denizde rüzgar şiddetlendi ve fırtına çık-di. |
| EV011_REPORTATIVE_TRAIN | weather | REPORTATIVE | Sahil güvenlik yetkilisi telsizden balıkçılara açılan teknelerin fırtına çıktığını haber verdiğini aktardı. | **`-miş`** | Denizde rüzgar şiddetlendi ve fırtına çık-miş. |
| EV011_INFERENTIAL_TRAIN | weather | INFERENTIAL | Liman yetkilileri sabah sahil şeridinde devrilmiş direkleri ve kıyıya vurmuş enkaz parçalarını gördü. | **`-miş`** | Denizde rüzgar şiddetlendi ve fırtına çık-miş. |
| EV012_DIRECT_TRAIN | weather | DIRECT | Sürücü virajı dönerken görüş mesafesinin birden sıfıra düştüğünü ve sis çöktüğünü gözleriyle gördü. | **`-di`** | Vadinin üzerine yoğun sis çök-di. |
| EV012_REPORTATIVE_TRAIN | weather | REPORTATIVE | Trafik radyosu spikeri otoyoldan geçen sürücülerin vadide sis çöktüğünü bildirdiğini duyurdu. | **`-miş`** | Vadinin üzerine yoğun sis çök-miş. |
| EV012_INFERENTIAL_TRAIN | weather | INFERENTIAL | Dağcılar zirveden aşağı baktıklarında köy binalarının tamamen beyaz örtünün altında kaybolduğunu fark etti. | **`-miş`** | Vadinin üzerine yoğun sis çök-miş. |
| EV013_DIRECT_TRAIN | weather | DIRECT | Pencerenin kenarında oturan çocuk camlara vurarak sektiren iri dolu tanelerini izledi. | **`-di`** | Öğleden sonra aniden iri taneli dolu yağ-di. |
| EV013_REPORTATIVE_TRAIN | weather | REPORTATIVE | Tarım il müdürü komşu köydeki çiftçilerin tarlalara dolu yağdığını rapor ettiğini söyledi. | **`-miş`** | Öğleden sonra aniden iri taneli dolu yağ-miş. |
| EV013_INFERENTIAL_TRAIN | weather | INFERENTIAL | Çiftçi bahçeye çıktığında tüm meyve ağaçlarının yapraklarının delindiğini ve yere saçıldığını gördü. | **`-miş`** | Öğleden sonra aniden iri taneli dolu yağ-miş. |
| EV014_DIRECT_TRAIN | infrastructure | DIRECT | Yoldan geçen yayalar asfaltın yarılıp tazyikli suyun havaya fışkırdığı anı canlı izledi. | **`-di`** | Ana caddenin altındaki su borusu patla-di. |
| EV014_REPORTATIVE_TRAIN | infrastructure | REPORTATIVE | Belediye çağrı merkezi görevlisi mahalle sakinlerinin ana caddede boru patladığını bildirdiğini iletti. | **`-miş`** | Ana caddenin altındaki su borusu patla-miş. |
| EV014_INFERENTIAL_TRAIN | infrastructure | INFERENTIAL | Bölge sakini sabah sokağa çıktığında caddenin göle döndüğünü ve asfaltın çöküp çamurla dolduğunu gördü. | **`-miş`** | Ana caddenin altındaki su borusu patla-miş. |
| EV015_DIRECT_TRAIN | infrastructure | DIRECT | Yolcu ilk sefer saatinde istasyona inerek kurdelenin kesildiğini ve trenin yanaştığını gördü. | **`-di`** | Yeni metro hattı hizmete açıl-di. |
| EV015_REPORTATIVE_TRAIN | infrastructure | REPORTATIVE | Haber spikeri Ulaştırma Bakanlığı yetkililerinin hatta seferlerin başladığını duyurduğunu aktardı. | **`-miş`** | Yeni metro hattı hizmete açıl-miş. |
| EV015_INFERENTIAL_TRAIN | infrastructure | INFERENTIAL | Semt sakini turnikelerin çalıştığını ve insanların ellerinde biletlerle istasyondan çıktığını gördü. | **`-miş`** | Yeni metro hattı hizmete açıl-miş. |