/**
 * Google Apps Script — Automatically Creates Form A, B, and C in Google Drive
 * 
 * HOW TO USE:
 * 1. Open https://script.google.com or Google Drive -> New -> More -> Google Apps Script
 * 2. Paste this entire code into Code.gs
 * 3. Click 'Run' -> select 'createAllForms'
 * 4. All 3 Google Forms (Form A, Form B, Form C) will be created automatically in your Google Drive!
 */

function createAllForms() {
  Logger.log('Starting Google Forms generation...');
  var formAUrl = createSingleForm('Form A');
  var formBUrl = createSingleForm('Form B');
  var formCUrl = createSingleForm('Form C');
  Logger.log('FINISHED! Created 3 Google Forms:');
  Logger.log('Form A Edit URL: ' + formAUrl);
  Logger.log('Form B Edit URL: ' + formBUrl);
  Logger.log('Form C Edit URL: ' + formCUrl);
}

function createSingleForm(formName) {
  var formTitle = 'Türkçe Doğal Dil Kullanım Anketi — ' + formName;
  var form = FormApp.create(formTitle);
  form.setDescription('Değerli katılımcı, aşağıda günlük hayatta karşılaşabileceğimiz farklı kısa durumlar yer almaktadır. Lütfen her durumu dikkatlice okuyup Türkçe anadil sezginize göre size en doğal gelen ve ilk aklınıza gelen cümleyi yazınız/işaretleyiniz. Doğru veya yanlış cevap yoktur, tamamen doğal sezginiz önemlidir. Katılımınız için teşekkür ederiz.');
  form.setCollectEmail(false);
  form.setAllowResponseEdits(false);

  var idItem = form.addTextItem();
  idItem.setTitle('Katılımcı Kodunuz / Adınız (İsteğe Bağlı)');
  idItem.setHelpText('Rumuz veya rastgele bir kod yazabilirsiniz (örn. K01)');
  idItem.setRequired(false);

  var itemsMap = getFormItems(formName);
  for (var i = 0; i < itemsMap.length; i++) {
    var item = itemsMap[i];
    var qNum = i + 1;
    var titleText = 'Soru ' + qNum + '\nDurum: ' + item.context;
    
    if (item.taskType === 'FORCED_CHOICE_AB') {
      var opts = getABOptions(item);
      var mcItem = form.addMultipleChoiceItem();
      mcItem.setTitle(titleText);
      mcItem.setHelpText('Bu durum için kulağınıza en doğal gelen seçeneği işaretleyiniz.');
      mcItem.setChoiceValues([opts.optionA, opts.optionB]);
      mcItem.setRequired(true);
    } else if (item.taskType === 'CONSTRAINED_PAST') {
      var textItem = form.addTextItem();
      textItem.setTitle(titleText + '\nCümle: ' + item.promptSentence);
      textItem.setHelpText('Yukarıdaki durumu göz önüne alarak parantez içindeki fiili cümlenin akışına en uygun şekilde çekimleyip yazınız.');
      textItem.setRequired(true);
    } else {
      var textItem = form.addTextItem();
      textItem.setTitle(titleText + '\nCümle: ' + item.promptSentence);
      textItem.setHelpText('Yukarıdaki durumu düşündüğünüzde, boş bırakılan yeri anadil sezginizle en doğal şekilde tamamlayınız.');
      textItem.setRequired(true);
    }
  }
  return form.getEditUrl();
}

/**
 * Her event ID için temel cümle ve fiil eki bilgilerini tutar.
 * optionA = görülen geçmiş (-dı/-di/-du/-dü)
 * optionB = duyulan/çıkarımsal geçmiş (-mış/-miş/-muş/-müş)
 */
var EVENT_SENTENCES = {
  // EV001: kesilmek — Mahallede elektrikler kesil___
  'EV001': { base: 'Mahallede elektrikler kesil', di: 'di', mis: 'miş' },
  // EV002: yağmak — Gece boyunca şiddetli yağmur yağ___
  'EV002': { base: 'Gece boyunca şiddetli yağmur yağ', di: 'dı', mis: 'mış' },
  // EV003: devrilmek — Anayolda büyük bir kamyon devril___
  'EV003': { base: 'Anayolda büyük bir kamyon devril', di: 'di', mis: 'miş' },
  // EV004: ertelemek — Matematik öğretmeni sınavı ertele___
  'EV004': { base: 'Matematik öğretmeni sınavı ertele', di: 'di', mis: 'miş' },
  // EV005: taşınmak — Karşı komşu apartmandan taşın___
  'EV005': { base: 'Karşı komşu apartmandan taşın', di: 'dı', mis: 'mış' },
  // EV006: olmak (grip) — Can mevsimsel grip ol___
  'EV006': { base: 'Can mevsimsel grip ol', di: 'du', mis: 'muş' },
  // EV007: kazanmak — Ev sahibi takım maçı kazan___
  'EV007': { base: 'Ev sahibi takım maçı kazan', di: 'dı', mis: 'mış' },
  // EV008: çökmek — Ana sunucu sistemi çök___
  'EV008': { base: 'Ana sunucu sistemi çök', di: 'tü', mis: 'müş' },
  // EV009: çıkmak — Köyün yakınındaki ormanda yangın çık___
  'EV009': { base: 'Köyün yakınındaki ormanda yangın çık', di: 'tı', mis: 'mış' },
  // EV010: açılmak — Tarihi köprü yeniden trafiğe açıl___
  'EV010': { base: 'Tarihi köprü yeniden trafiğe açıl', di: 'dı', mis: 'mış' },
  // EV041: patlamak — Caddede ana su borusu patla___
  'EV041': { base: 'Caddede ana su borusu patla', di: 'dı', mis: 'mış' },
  // EV042: olmak (deprem) — Kıyı kasabasında şiddetli deprem ol___
  'EV042': { base: 'Kıyı kasabasında şiddetli deprem ol', di: 'du', mis: 'muş' }
};

/**
 * FORCED_CHOICE_AB sorusu için optionA (görülen geçmiş) ve optionB (duyulan geçmiş) üretir.
 * item.optionA/optionB dolu ise bunları kullanır; boşsa EVENT_SENTENCES haritasından türetir.
 */
function getABOptions(item) {
  if (item.optionA && item.optionB) {
    return { optionA: item.optionA, optionB: item.optionB };
  }
  // Event ID'sini item.id'den çıkar (örn. 'EV007_REPORTATIVE_AB' -> 'EV007')
  var evId = item.id.split('_')[0];
  var ev = EVENT_SENTENCES[evId];
  if (!ev) {
    // Bilinmeyen event: generic placeholder
    return { optionA: '[Görülen geçmiş]', optionB: '[Duyulan geçmiş]' };
  }
  return {
    optionA: ev.base + ev.di,      // görülen geçmiş (-dı/-di/-du/-dü)
    optionB: ev.base + ev.mis      // duyulan/çıkarımsal geçmiş (-mış/-miş/-muş/-müş)
  };
}

function getFormItems(formName) {
  var data = {
    'Form A': [
      {
        id: 'EV002_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Selin sabah balkona çıktığında bahçedeki kovaların ağzına kadar suyla dolduğunu ve çamur birikintilerini gördü.',
        promptSentence: 'Fiil: yağmak Cümle: Gece boyunca şiddetli yağmur yağ[yağmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Leyla masada çalışırken avizelerin sallandığını, dolap kapaklarının vurulduğunu ve yerin sarsıldığını hissetti.',
        promptSentence: 'Kıyı kasabasında şiddetli deprem ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Ahmet salonda televizyon izlerken birden tüm ışıklar söndü ve sokak lambaları dahil her yer karanlığa büründü.',
        promptSentence: 'Mahallede elektrikler kesil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Kaan yola koyulduğunda bariyerlerin büküldüğünü, yere saçılmış kolileri ve asfalttaki uzun fren izlerini gördü.',
        promptSentence: 'Fiil: devrilmek Cümle: Anayolda büyük bir kamyon devril[devrilmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Tarık iş gezisindeyken arkadaşı telefon açıp kendi takımlarının kupayı kaldırdığı müjdesini paylaştı.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Deniz sınıfta otururken öğretmen kürsüye geçip sınavı haftaya ertelediğini sözlü olarak duyurdu.',
        promptSentence: 'Matematik öğretmeni sınavı ertele_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Efe öğle arasındayken yazılım ekibindeki meslektaşı arayıp merkezin veri tabanının erişime kapandığını bildirdi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Ahmet eve girdiğinde dijital saatlerin hepsinin sıfırlandığını ve buzdolabındaki buzların tamamen eridiğini gördü.',
        promptSentence: 'Fiil: kesilmek Cümle: Mahallede elektrikler kesil[kesilmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Tarık sokağa çıktığında herkesin forma giydiğini, konvoyların davul çaldığını ve konfetilerin yerlerde olduğunu gördü.',
        promptSentence: 'Fiil: kazanmak Cümle: Ev sahibi takım maçı kazan[kazanmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Gökhan sokağa çıktığında yerlerin çamurlu suyla kaplı olduğunu ve belediye ekiplerinin kazı yaptığını gördü.',
        promptSentence: 'Fiil: patlamak Cümle: Caddede ana su borusu patla[patlamak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Boran odaya girdiğinde masanın üstünde reçeteli antibiyotikler, ateş ölçer ve bolca kullanılmış mendil gördü.',
        promptSentence: 'Fiil: olmak Cümle: Can mevsimsel grip ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Zeynep kasabadaki fırına uğradığında fırıncı komşu vadi tarafında ağaçların tutuştuğunu anlattı.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Leyla uzaktaki teyzesini aradığında teyzesi sahildeki binaların sarsıntı nedeniyle sokağa döküldüğünü söyledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Efe sistem odasındayken monitördeki tüm süreçlerin aniden kırmızıya dönüştüğünü ve sunucunun kapandığını kendi gözleriyle gördü.',
        promptSentence: 'Ana sunucu sistemi çök_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL004',
        taskType: 'OPEN_CLOZE',
        context: 'Doktor muayene sonrası hastanın ciğerlerini dinledi ve eski filmlerle karşılaştırarak enfeksiyonun tamamen temizlendiğini gözlemledi.',
        promptSentence: 'Hasta tamamen iyileş_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Gökhan kaldırımda yürürken asfalttan aniden tazyikli suların fışkırdığını ve sokağın göle döndüğünü gördü.',
        promptSentence: 'Caddede ana su borusu patla_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL001',
        taskType: 'OPEN_CLOZE',
        context: 'Tarihçi Osman Bey, 1923 yılında mecliste Cumhuriyet\'in ilan edildiği anı arşiv belgelerinden inceledi ve meclis tutanaklarını okudu.',
        promptSentence: '29 Ekim\'de Cumhuriyet ilan edil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Deniz okula gelemediği gün sıra arkadaşı arayıp öğretmenin sınav tarihini değiştirdiğini söyledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Boran annesini aradığında annesi Can\'ın birkaç gündür yataktan çıkamadığını ve hastalandığını iletti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Murat nehir kıyısına geldiğinde bariyerlerin kaldırıldığını ve araçların köprü üzerinde düzenli aktığını gördü.',
        promptSentence: 'Fiil: açılmak Cümle: Tarihi köprü yeniden trafiğe açıl[açılmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Zeynep tepedeki seyir terasındayken karşı ormanlık alandan birden alevlerin yükseldiğini gördü.',
        promptSentence: 'Köyün yakınındaki ormanda yangın çık_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Selin sabah kahvaltıda kardeşinden gece boyunca kentin üstüne sağanak yağdığını öğrendi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Murat kurdele kesim töreninde en ön sırada durdu ve ilk araçların tarihi köprüden geçişini izledi.',
        promptSentence: 'Tarihi köprü yeniden trafiğe açıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Kaan radyoyu açtığında sunucu az önce otoyolun ortasında ticari bir aracın yola devrildiğini aktardı.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Ahmet akşam eve döndüğünde yan dairedeki komşusu öğleden sonra mahallede saatlerce elektrik olmadığını söyledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL003',
        taskType: 'OPEN_CLOZE',
        context: 'Ali sabah pencereye yaklaştı; dağların zirvesi bembeyazdı. Köylüler her yıl bu zamanlar kar yağdığını bilirdi.',
        promptSentence: 'Dağlara ilk kar yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Deniz sınıfa girdiğinde tahtada gelecek haftanın ders programında sınav yazısını ve tarih güncellemesini gördü.',
        promptSentence: 'Fiil: ertelemek Cümle: Matematik öğretmeni sınavı ertele[ertelemek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Kaan otoyolda ilerlerken önündeki nakliye kamyonunun aniden kontrolden çıkıp devrilişine tanık oldu.',
        promptSentence: 'Anayolda büyük bir kamyon devril_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Zeynep penceriyi açtığında gökyüzünü kaplayan kül bulutlarını ve burnuna gelen yoğun yanık çam kokusunu fark etti.',
        promptSentence: 'Fiil: çıkmak Cümle: Köyün yakınındaki ormanda yangın çık[çıkmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL005',
        taskType: 'OPEN_CLOZE',
        context: 'Müdür sabah masasında istifa dilekçesini buldu. İnsan kaynakları da durumdan haberdardı.',
        promptSentence: 'Mühendis işten ayrıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Boran doktora giden kardeşi Can\'ın yanında durdu, yüksek ateşine ve titremelerine bizzat eşlik etti.',
        promptSentence: 'Can mevsimsel grip ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Tarik stadyumdaki tribünden maçı son saniyeye kadar izledi ve bitiş düdüğüyle takımının galibiyetine şahit oldu.',
        promptSentence: 'Ev sahibi takım maçı kazan_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Merve bina görevlisiyle karşılaştığında görevli üst kat sakininin dün mahalleyi terk ettiğini belirtti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Merve kapıyı açtığında karşı dairenin kapısının açık olduğunu, içeride hiç eşya kalmadığını ve anahtarın kapıda bırakıldığını gördü.',
        promptSentence: 'Fiil: taşınmak Cümle: Karşı komşu apartmandan taşın[taşınmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Gökhan dükkana girdiğinde esnaf bir sokak arkada altyapı hattının yarıldığını ve suların fışkırdığını söyledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Selin gece yarısı cam kapının kenarında oturup çakan şimşekleri izledi ve aralıksız yağan yağmuru seyretti.',
        promptSentence: 'Gece boyunca şiddetli yağmur yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_REPORTATIVE_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Murat akşam babasıyla sohbet ederken babası uzun süredir kapalı duran geçidin bugün araçlara verildiğini söyledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Efe ekrana baktığında yüzlerce kullanıcının yarım kalan işlemlerine dair hata günlüklerini ve kesinti raporlarını inceledi.',
        promptSentence: 'Fiil: çökmek Cümle: Ana sunucu sistemi çök[çökmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_INFERENTIAL_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Leyla odaya döndüğünde duvardaki tabloların yere düştüğünü, vazoların kırıldığını ve sıvaların döküldüğünü gördü.',
        promptSentence: 'Fiil: olmak Cümle: Kıyı kasabasında şiddetli deprem ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_DIRECT_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Merve sabah koridorda dururken karşı komşusunun eşyaları nakliye kamyonuna yükleyip binadan ayrılışını izledi.',
        promptSentence: 'Karşı komşu apartmandan taşın_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL002',
        taskType: 'OPEN_CLOZE',
        context: 'Pınar çantasını iyice aradıktan sonra cebini kontrol etti fakat anahtarını bulamadı. Dün akşam nerede bıraktığını hatırlamıyordu.',
        promptSentence: 'Anahtarını evde unut_____.',
        optionA: '',
        optionB: ''
      },
    ],
    'Form B': [
      {
        id: 'EV004_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Deniz sınıfta otururken öğretmen kürsüye geçip sınavı haftaya ertelediğini sözlü olarak duyurdu.',
        promptSentence: 'Fiil: ertelemek Cümle: Matematik öğretmeni sınavı ertele[ertelemek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Selin sabah kahvaltıda kardeşinden gece boyunca kentin üstüne sağanak yağdığını öğrendi.',
        promptSentence: 'Gece boyunca şiddetli yağmur yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL004',
        taskType: 'OPEN_CLOZE',
        context: 'Doktor muayene sonrası hastanın ciğerlerini dinledi ve eski filmlerle karşılaştırarak enfeksiyonun tamamen temizlendiğini gözlemledi.',
        promptSentence: 'Hasta tamamen iyileş_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Efe sistem odasındayken monitördeki tüm süreçlerin aniden kırmızıya dönüştüğünü ve sunucunun kapandığını kendi gözleriyle gördü.',
        promptSentence: 'Fiil: çökmek Cümle: Ana sunucu sistemi çök[çökmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Merve kapıyı açtığında karşı dairenin kapısının açık olduğunu, içeride hiç eşya kalmadığını ve anahtarın kapıda bırakıldığını gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Ahmet akşam eve döndüğünde yan dairedeki komşusu öğleden sonra mahallede saatlerce elektrik olmadığını söyledi.',
        promptSentence: 'Mahallede elektrikler kesil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Merve bina görevlisiyle karşılaştığında görevli üst kat sakininin dün mahalleyi terk ettiğini belirtti.',
        promptSentence: 'Karşı komşu apartmandan taşın_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Leyla odaya döndüğünde duvardaki tabloların yere düştüğünü, vazoların kırıldığını ve sıvaların döküldüğünü gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Kaan radyoyu açtığında sunucu az önce otoyolun ortasında ticari bir aracın yola devrildiğini aktardı.',
        promptSentence: 'Anayolda büyük bir kamyon devril_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Ahmet salonda televizyon izlerken birden tüm ışıklar söndü ve sokak lambaları dahil her yer karanlığa büründü.',
        promptSentence: 'Fiil: kesilmek Cümle: Mahallede elektrikler kesil[kesilmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Boran annesini aradığında annesi Can\'ın birkaç gündür yataktan çıkamadığını ve hastalandığını iletti.',
        promptSentence: 'Can mevsimsel grip ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Tarik stadyumdaki tribünden maçı son saniyeye kadar izledi ve bitiş düdüğüyle takımının galibiyetine şahit oldu.',
        promptSentence: 'Fiil: kazanmak Cümle: Ev sahibi takım maçı kazan[kazanmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Deniz okula gelemediği gün sıra arkadaşı arayıp öğretmenin sınav tarihini değiştirdiğini söyledi.',
        promptSentence: 'Matematik öğretmeni sınavı ertele_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Leyla uzaktaki teyzesini aradığında teyzesi sahildeki binaların sarsıntı nedeniyle sokağa döküldüğünü söyledi.',
        promptSentence: 'Kıyı kasabasında şiddetli deprem ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Efe ekrana baktığında yüzlerce kullanıcının yarım kalan işlemlerine dair hata günlüklerini ve kesinti raporlarını inceledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Selin sabah balkona çıktığında bahçedeki kovaların ağzına kadar suyla dolduğunu ve çamur birikintilerini gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL005',
        taskType: 'OPEN_CLOZE',
        context: 'Müdür sabah masasında istifa dilekçesini buldu. İnsan kaynakları da durumdan haberdardı.',
        promptSentence: 'Mühendis işten ayrıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Leyla masada çalışırken avizelerin sallandığını, dolap kapaklarının vurulduğunu ve yerin sarsıldığını hissetti.',
        promptSentence: 'Fiil: olmak Cümle: Kıyı kasabasında şiddetli deprem ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL001',
        taskType: 'OPEN_CLOZE',
        context: 'Tarihçi Osman Bey, 1923 yılında mecliste Cumhuriyet\'in ilan edildiği anı arşiv belgelerinden inceledi ve meclis tutanaklarını okudu.',
        promptSentence: '29 Ekim\'de Cumhuriyet ilan edil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL003',
        taskType: 'OPEN_CLOZE',
        context: 'Ali sabah pencereye yaklaştı; dağların zirvesi bembeyazdı. Köylüler her yıl bu zamanlar kar yağdığını bilirdi.',
        promptSentence: 'Dağlara ilk kar yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Murat akşam babasıyla sohbet ederken babası uzun süredir kapalı duran geçidin bugün araçlara verildiğini söyledi.',
        promptSentence: 'Tarihi köprü yeniden trafiğe açıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Efe öğle arasındayken yazılım ekibindeki meslektaşı arayıp merkezin veri tabanının erişime kapandığını bildirdi.',
        promptSentence: 'Ana sunucu sistemi çök_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Tarık sokağa çıktığında herkesin forma giydiğini, konvoyların davul çaldığını ve konfetilerin yerlerde olduğunu gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Tarık iş gezisindeyken arkadaşı telefon açıp kendi takımlarının kupayı kaldırdığı müjdesini paylaştı.',
        promptSentence: 'Ev sahibi takım maçı kazan_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Boran doktora giden kardeşi Can\'ın yanında durdu, yüksek ateşine ve titremelerine bizzat eşlik etti.',
        promptSentence: 'Fiil: olmak Cümle: Can mevsimsel grip ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Kaan yola koyulduğunda bariyerlerin büküldüğünü, yere saçılmış kolileri ve asfalttaki uzun fren izlerini gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Kaan otoyolda ilerlerken önündeki nakliye kamyonunun aniden kontrolden çıkıp devrilişine tanık oldu.',
        promptSentence: 'Fiil: devrilmek Cümle: Anayolda büyük bir kamyon devril[devrilmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Deniz sınıfa girdiğinde tahtada gelecek haftanın ders programında sınav yazısını ve tarih güncellemesini gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Boran odaya girdiğinde masanın üstünde reçeteli antibiyotikler, ateş ölçer ve bolca kullanılmış mendil gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Gökhan sokağa çıktığında yerlerin çamurlu suyla kaplı olduğunu ve belediye ekiplerinin kazı yaptığını gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Ahmet eve girdiğinde dijital saatlerin hepsinin sıfırlandığını ve buzdolabındaki buzların tamamen eridiğini gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Gökhan dükkana girdiğinde esnaf bir sokak arkada altyapı hattının yarıldığını ve suların fışkırdığını söyledi.',
        promptSentence: 'Caddede ana su borusu patla_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Murat nehir kıyısına geldiğinde bariyerlerin kaldırıldığını ve araçların köprü üzerinde düzenli aktığını gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Murat kurdele kesim töreninde en ön sırada durdu ve ilk araçların tarihi köprüden geçişini izledi.',
        promptSentence: 'Fiil: açılmak Cümle: Tarihi köprü yeniden trafiğe açıl[açılmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Selin gece yarısı cam kapının kenarında oturup çakan şimşekleri izledi ve aralıksız yağan yağmuru seyretti.',
        promptSentence: 'Fiil: yağmak Cümle: Gece boyunca şiddetli yağmur yağ[yağmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_INFERENTIAL_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Zeynep penceriyi açtığında gökyüzünü kaplayan kül bulutlarını ve burnuna gelen yoğun yanık çam kokusunu fark etti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL002',
        taskType: 'OPEN_CLOZE',
        context: 'Pınar çantasını iyice aradıktan sonra cebini kontrol etti fakat anahtarını bulamadı. Dün akşam nerede bıraktığını hatırlamıyordu.',
        promptSentence: 'Anahtarını evde unut_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Merve sabah koridorda dururken karşı komşusunun eşyaları nakliye kamyonuna yükleyip binadan ayrılışını izledi.',
        promptSentence: 'Fiil: taşınmak Cümle: Karşı komşu apartmandan taşın[taşınmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_REPORTATIVE_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Zeynep kasabadaki fırına uğradığında fırıncı komşu vadi tarafında ağaçların tutuştuğunu anlattı.',
        promptSentence: 'Köyün yakınındaki ormanda yangın çık_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Gökhan kaldırımda yürürken asfalttan aniden tazyikli suların fışkırdığını ve sokağın göle döndüğünü gördü.',
        promptSentence: 'Fiil: patlamak Cümle: Caddede ana su borusu patla[patlamak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_DIRECT_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Zeynep tepedeki seyir terasındayken karşı ormanlık alandan birden alevlerin yükseldiğini gördü.',
        promptSentence: 'Fiil: çıkmak Cümle: Köyün yakınındaki ormanda yangın çık[çıkmak].',
        optionA: '',
        optionB: ''
      },
    ],
    'Form C': [
      {
        id: 'CTRL002',
        taskType: 'OPEN_CLOZE',
        context: 'Pınar çantasını iyice aradıktan sonra cebini kontrol etti fakat anahtarını bulamadı. Dün akşam nerede bıraktığını hatırlamıyordu.',
        promptSentence: 'Anahtarını evde unut_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Kaan yola koyulduğunda bariyerlerin büküldüğünü, yere saçılmış kolileri ve asfalttaki uzun fren izlerini gördü.',
        promptSentence: 'Anayolda büyük bir kamyon devril_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Murat akşam babasıyla sohbet ederken babası uzun süredir kapalı duran geçidin bugün araçlara verildiğini söyledi.',
        promptSentence: 'Fiil: açılmak Cümle: Tarihi köprü yeniden trafiğe açıl[açılmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Murat nehir kıyısına geldiğinde bariyerlerin kaldırıldığını ve araçların köprü üzerinde düzenli aktığını gördü.',
        promptSentence: 'Tarihi köprü yeniden trafiğe açıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Deniz okula gelemediği gün sıra arkadaşı arayıp öğretmenin sınav tarihini değiştirdiğini söyledi.',
        promptSentence: 'Fiil: ertelemek Cümle: Matematik öğretmeni sınavı ertele[ertelemek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV010_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Murat kurdele kesim töreninde en ön sırada durdu ve ilk araçların tarihi köprüden geçişini izledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Efe ekrana baktığında yüzlerce kullanıcının yarım kalan işlemlerine dair hata günlüklerini ve kesinti raporlarını inceledi.',
        promptSentence: 'Ana sunucu sistemi çök_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Tarık iş gezisindeyken arkadaşı telefon açıp kendi takımlarının kupayı kaldırdığı müjdesini paylaştı.',
        promptSentence: 'Fiil: kazanmak Cümle: Ev sahibi takım maçı kazan[kazanmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Merve kapıyı açtığında karşı dairenin kapısının açık olduğunu, içeride hiç eşya kalmadığını ve anahtarın kapıda bırakıldığını gördü.',
        promptSentence: 'Karşı komşu apartmandan taşın_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Efe öğle arasındayken yazılım ekibindeki meslektaşı arayıp merkezin veri tabanının erişime kapandığını bildirdi.',
        promptSentence: 'Fiil: çökmek Cümle: Ana sunucu sistemi çök[çökmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Kaan otoyolda ilerlerken önündeki nakliye kamyonunun aniden kontrolden çıkıp devrilişine tanık oldu.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Gökhan dükkana girdiğinde esnaf bir sokak arkada altyapı hattının yarıldığını ve suların fışkırdığını söyledi.',
        promptSentence: 'Fiil: patlamak Cümle: Caddede ana su borusu patla[patlamak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Zeynep tepedeki seyir terasındayken karşı ormanlık alandan birden alevlerin yükseldiğini gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Ahmet salonda televizyon izlerken birden tüm ışıklar söndü ve sokak lambaları dahil her yer karanlığa büründü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Merve bina görevlisiyle karşılaştığında görevli üst kat sakininin dün mahalleyi terk ettiğini belirtti.',
        promptSentence: 'Fiil: taşınmak Cümle: Karşı komşu apartmandan taşın[taşınmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Deniz sınıfta otururken öğretmen kürsüye geçip sınavı haftaya ertelediğini sözlü olarak duyurdu.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Gökhan kaldırımda yürürken asfalttan aniden tazyikli suların fışkırdığını ve sokağın göle döndüğünü gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Selin sabah balkona çıktığında bahçedeki kovaların ağzına kadar suyla dolduğunu ve çamur birikintilerini gördü.',
        promptSentence: 'Gece boyunca şiddetli yağmur yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL003',
        taskType: 'OPEN_CLOZE',
        context: 'Ali sabah pencereye yaklaştı; dağların zirvesi bembeyazdı. Köylüler her yıl bu zamanlar kar yağdığını bilirdi.',
        promptSentence: 'Dağlara ilk kar yağ_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Selin gece yarısı cam kapının kenarında oturup çakan şimşekleri izledi ve aralıksız yağan yağmuru seyretti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Tarık sokağa çıktığında herkesin forma giydiğini, konvoyların davul çaldığını ve konfetilerin yerlerde olduğunu gördü.',
        promptSentence: 'Ev sahibi takım maçı kazan_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Ahmet eve girdiğinde dijital saatlerin hepsinin sıfırlandığını ve buzdolabındaki buzların tamamen eridiğini gördü.',
        promptSentence: 'Mahallede elektrikler kesil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV008_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Efe sistem odasındayken monitördeki tüm süreçlerin aniden kırmızıya dönüştüğünü ve sunucunun kapandığını kendi gözleriyle gördü.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Boran annesini aradığında annesi Can\'ın birkaç gündür yataktan çıkamadığını ve hastalandığını iletti.',
        promptSentence: 'Fiil: olmak Cümle: Can mevsimsel grip ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Leyla uzaktaki teyzesini aradığında teyzesi sahildeki binaların sarsıntı nedeniyle sokağa döküldüğünü söyledi.',
        promptSentence: 'Fiil: olmak Cümle: Kıyı kasabasında şiddetli deprem ol[olmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV003_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Kaan radyoyu açtığında sunucu az önce otoyolun ortasında ticari bir aracın yola devrildiğini aktardı.',
        promptSentence: 'Fiil: devrilmek Cümle: Anayolda büyük bir kamyon devril[devrilmek].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL005',
        taskType: 'OPEN_CLOZE',
        context: 'Müdür sabah masasında istifa dilekçesini buldu. İnsan kaynakları da durumdan haberdardı.',
        promptSentence: 'Mühendis işten ayrıl_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV041_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Gökhan sokağa çıktığında yerlerin çamurlu suyla kaplı olduğunu ve belediye ekiplerinin kazı yaptığını gördü.',
        promptSentence: 'Caddede ana su borusu patla_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV007_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Tarik stadyumdaki tribünden maçı son saniyeye kadar izledi ve bitiş düdüğüyle takımının galibiyetine şahit oldu.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Leyla odaya döndüğünde duvardaki tabloların yere düştüğünü, vazoların kırıldığını ve sıvaların döküldüğünü gördü.',
        promptSentence: 'Kıyı kasabasında şiddetli deprem ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL004',
        taskType: 'OPEN_CLOZE',
        context: 'Doktor muayene sonrası hastanın ciğerlerini dinledi ve eski filmlerle karşılaştırarak enfeksiyonun tamamen temizlendiğini gözlemledi.',
        promptSentence: 'Hasta tamamen iyileş_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Zeynep kasabadaki fırına uğradığında fırıncı komşu vadi tarafında ağaçların tutuştuğunu anlattı.',
        promptSentence: 'Fiil: çıkmak Cümle: Köyün yakınındaki ormanda yangın çık[çıkmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV004_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Deniz sınıfa girdiğinde tahtada gelecek haftanın ders programında sınav yazısını ve tarih güncellemesini gördü.',
        promptSentence: 'Matematik öğretmeni sınavı ertele_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV009_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Zeynep penceriyi açtığında gökyüzünü kaplayan kül bulutlarını ve burnuna gelen yoğun yanık çam kokusunu fark etti.',
        promptSentence: 'Köyün yakınındaki ormanda yangın çık_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV042_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Leyla masada çalışırken avizelerin sallandığını, dolap kapaklarının vurulduğunu ve yerin sarsıldığını hissetti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_INFERENTIAL_OC',
        taskType: 'OPEN_CLOZE',
        context: 'Boran odaya girdiğinde masanın üstünde reçeteli antibiyotikler, ateş ölçer ve bolca kullanılmış mendil gördü.',
        promptSentence: 'Can mevsimsel grip ol_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'CTRL001',
        taskType: 'OPEN_CLOZE',
        context: 'Tarihçi Osman Bey, 1923 yılında mecliste Cumhuriyet\'in ilan edildiği anı arşiv belgelerinden inceledi ve meclis tutanaklarını okudu.',
        promptSentence: '29 Ekim\'de Cumhuriyet ilan edil_____.',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV002_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Selin sabah kahvaltıda kardeşinden gece boyunca kentin üstüne sağanak yağdığını öğrendi.',
        promptSentence: 'Fiil: yağmak Cümle: Gece boyunca şiddetli yağmur yağ[yağmak].',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV005_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Merve sabah koridorda dururken karşı komşusunun eşyaları nakliye kamyonuna yükleyip binadan ayrılışını izledi.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV006_DIRECT_AB',
        taskType: 'FORCED_CHOICE_AB',
        context: 'Boran doktora giden kardeşi Can\'ın yanında durdu, yüksek ateşine ve titremelerine bizzat eşlik etti.',
        promptSentence: '',
        optionA: '',
        optionB: ''
      },
      {
        id: 'EV001_REPORTATIVE_CP',
        taskType: 'CONSTRAINED_PAST',
        context: 'Ahmet akşam eve döndüğünde yan dairedeki komşusu öğleden sonra mahallede saatlerce elektrik olmadığını söyledi.',
        promptSentence: 'Fiil: kesilmek Cümle: Mahallede elektrikler kesil[kesilmek].',
        optionA: '',
        optionB: ''
      },
    ],
  };
  return data[formName] || [];
}
