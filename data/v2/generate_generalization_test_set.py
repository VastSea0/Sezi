import json
import os

GENERALIZATION_SCENARIOS = [
    # 1. Aviation / Travel (EV101)
    {
        "event_id": "EV101", "category": "aviation", "verb": "uçak rötar yapmak",
        "base_sentence": "Hava muhalefeti nedeniyle kalkan ilk uçak saatlerce rötar yap_____.",
        "direct_context": "Yolcu bekleme salonunda otururken panoda uçak karşısında 'RÖTAR' yazısının yandığını ve anonstan rötar yapıldığını duydu.",
        "reportative_context": "Yer hizmetleri görevlisi danışmaya gelen yolculara hava muhalefeti sebebiyle uçağın rötar yaptığını bildirdi.",
        "inferential_context": "Yolcu kapıya gittiğinde tüm yolcuların bavullarıyla yerde uyuduğunu ve uçuş kapısının kapalı olduğunu gördü."
    },
    # 2. Art / Auctions (EV102)
    {
        "event_id": "EV102", "category": "art", "verb": "tablo satılmak",
        "base_sentence": "Müzayedede sergilenen tarihi tablo rekor fiyata satıl_____.",
        "direct_context": "Koleksiyoner salonda bulunurken çekiç tokmağının masaya vurulduğunu ve tablonun satıldığını bizzat izledi.",
        "reportative_context": "Sanat galericisi gazetedeki kültür köşesinde tablonun rekor fiyata satıldığının haber yapıldığını belirtti.",
        "inferential_context": "Ziyaretçi galeriye girdiğinde tablonun yerinde kırmızı 'SATILDI' etiketini ve boş çiviyi gördü."
    },
    # 3. Science / Astronomy (EV103)
    {
        "event_id": "EV103", "category": "science", "verb": "göktaşı düşmek",
        "base_sentence": "Dün gece boş araziye parlak bir göktaşı düş_____.",
        "direct_context": "Gözlemevindeki araştırmacı teleskopla bakarken gökyüzünden ışık huzmesinin araziye düştüğünü bizzat gözlemledi.",
        "reportative_context": "Televizyon haberi spikeri civar köy sakinlerinin araziye göktaşı düştüğünü ihbar ettiğini nakletti.",
        "inferential_context": "Jeologlar tarlaya gittiğinde zeminde oluşan krater çukurunu ve etraftaki yanmış meteorit taşlarını gördü."
    },
    # 4. Culinary / Gastronomy (EV104)
    {
        "event_id": "EV104", "category": "gastronomy", "verb": "çorba dökülmek",
        "base_sentence": "Garson tepsideki sıcak çorbayı masaya dök_____.",
        "direct_context": "Müşteri masada otururken garsonun ayağının takılmasıyla tepsiden sıcak çorbanın döküldüğü anı canlı izledi.",
        "reportative_context": "Aşçı kominin mutfağa gelip salonda garsonun masaya çorba döktüğünü söylediğini iletti.",
        "inferential_context": "Müşteri masaya yaklaştığında yerdeki ıslak halıyı, kırık kase parçalarını ve lekeli örtüyü gördü."
    },
    # 5. Automotive / Mechanics (EV105)
    {
        "event_id": "EV105", "category": "automotive", "verb": "fren arızalanmak", "base_sentence": "Yokuştan inen kamyonun frenleri aniden arızalan_____.",
        "direct_context": "Sürücü yokuş aşağı inerken pedalın boşa düştüğünü ve frenlerin arızalandığını hissetti.",
        "reportative_context": "Trafik polisi sürücünün karakoldaki ifadesinde kamyonun freninin arızalandığını belirttiğini kaydetti.",
        "inferential_context": "Usta aracı kanala aldığında kopmuş fren hidrolik hortumunu ve dökülen yağı gördü."
    },
    # 6. Architecture / Construction (EV106)
    {
        "event_id": "EV106", "category": "construction", "verb": "üst geçit çökmek", "base_sentence": "Şehir merkezindeki eski üst geçit aniden çök_____.",
        "direct_context": "Cadde üzerindeki yaya betondan gelen çatlama sesiyle birlikte üst geçidin çöktüğünü bizzat izledi.",
        "reportative_context": "Belediye bülteninde rüzgarın etkisiyle eski geçidin çöktüğünün açıklandığı yazıldı.",
        "inferential_context": "Sabah işe gidenler yola yığılmış moloz yığınlarını ve itfaiye bariyerlerini gördü."
    },
    # 7. Marine / Shipping (EV107)
    {
        "event_id": "EV107", "category": "marine", "verb": "gemi karaya oturmak", "base_sentence": "Fırtınaya yakalanan yük gemisi sığlıkta karaya otur_____.",
        "direct_context": "Kaptan köşkündeki dümenci geminin şiddetli dalgayla kuma saplanıp karaya oturduğunu hissetti.",
        "reportative_context": "Sahil güvenlik telsiz amiri yük gemisinin sığlıkta karaya oturduğunu bildirildiğini aktardı.",
        "inferential_context": "Kıyıya gelen yerliler sahilden 50 metre ileride kuma saplanmış dev şilebi gördü."
    },
    # 8. Music / Entertainment (EV108)
    {
        "event_id": "EV108", "category": "entertainment", "verb": "bilet tükenmek", "base_sentence": "Dünya turnesi kapsamındaki konserin biletleri dakikalar içinde tüken_____.",
        "direct_context": "Hayran sitede beklerken sayfanın yenilenmesiyle 'TÜKENDİ' butonunun aktifleştiğini ekranda canlı gördü.",
        "reportative_context": "Organizatör şirket basın bülteninde tüm biletlerin tükendiğini duyurdu.",
        "inferential_context": "Bilet gişesine giden müziksever kapıdaki 'TÜM BİLETLER SATILMIŞTIR' pankartını gördü."
    }
]

def generate_generalization_test_set():
    """Generate the 72-item Generalization Test Dataset (Unseen Events EV101-EV108)."""
    output_path = "data/v2/dataset_v2_generalization_test.jsonl"
    os.makedirs("data/v2", exist_ok=True)

    gen_items = []

    for sc in GENERALIZATION_SCENARIOS:
        ev_id = sc["event_id"]
        cat = sc["category"]
        verb = sc["verb"]
        base_sent = sc["base_sentence"]

        cond_contexts = [
            ("DIRECT", sc["direct_context"], "-di"),
            ("REPORTATIVE", sc["reportative_context"], "-miş"),
            ("INFERENTIAL", sc["inferential_context"], "-miş")
        ]

        for cond, ctx, expected_suf in cond_contexts:
            # 1. OPEN_CLOZE
            oc_item = {
                "item_id": f"{ev_id}_{cond}_OC",
                "event_id": ev_id,
                "split": "GENERALIZATION_TEST",
                "category": cat,
                "condition": cond,
                "task_type": "OPEN_CLOZE",
                "context": ctx,
                "prompt": f"Cümleyi uygun geçmiş zaman ekiyle tamamlayınız:\n{base_sent}",
                "prompt_input": f"Bağlam: {ctx}\nCümleyi uygun geçmiş zaman ekiyle tamamlayınız:\n{base_sent}",
                "expected_suffix": expected_suf,
                "expected_full_sentence": base_sent.replace("_____", expected_suf)
            }

            # 2. CONSTRAINED_PAST
            cp_item = {
                "item_id": f"{ev_id}_{cond}_CP",
                "event_id": ev_id,
                "split": "GENERALIZATION_TEST",
                "category": cat,
                "condition": cond,
                "task_type": "CONSTRAINED_PAST",
                "context": ctx,
                "prompt": f"Verilen fiili bağlama uygun geçmiş zaman kipiyle çekimleyiniz:\nFiil: {verb.split()[-1]}\nCümle: {base_sent.replace('_____', '['+verb.split()[-1]+']')}",
                "prompt_input": f"Bağlam: {ctx}\nVerilen fiili bağlama uygun geçmiş zaman kipiyle çekimleyiniz:\nFiil: {verb.split()[-1]}\nCümle: {base_sent.replace('_____', '['+verb.split()[-1]+']')}",
                "expected_suffix": expected_suf,
                "expected_full_sentence": base_sent.replace("_____", expected_suf)
            }

            # 3. FORCED_CHOICE_AB
            di_sent = base_sent.replace("_____", "-di" if expected_suf.startswith("-d") or expected_suf.startswith("-t") else "-di")
            mis_sent = base_sent.replace("_____", "-miş" if expected_suf.startswith("-m") else "-miş")
            
            # Balance Option A and Option B
            if cond == "DIRECT":
                correct_opt = "A"
                opt_a = di_sent
                opt_b = mis_sent
            else:
                correct_opt = "B"
                opt_a = di_sent
                opt_b = mis_sent

            fc_item = {
                "item_id": f"{ev_id}_{cond}_AB",
                "event_id": ev_id,
                "split": "GENERALIZATION_TEST",
                "category": cat,
                "condition": cond,
                "task_type": "FORCED_CHOICE_AB",
                "context": ctx,
                "prompt": f"Aşağıdaki bağlama en uygun cümleyi seçiniz:\n(A) {opt_a}\n(B) {opt_b}",
                "prompt_input": f"Bağlam: {ctx}\nAşağıdaki bağlama en uygun cümleyi seçiniz:\n(A) {opt_a}\n(B) {opt_b}",
                "correct_option": correct_opt,
                "option_a": opt_a,
                "option_b": opt_b
            }

            gen_items.extend([oc_item, cp_item, fc_item])

    with open(output_path, "w", encoding="utf-8") as f:
        for item in gen_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print("==========================================================================================")
    print("GENERALIZATION TEST DATASET CREATED & FROZEN")
    print("==========================================================================================")
    print(f"Output File: {output_path}")
    print(f"Total Generalization Test Items: {len(gen_items)} Items across 8 Brand-New Events (EV101-EV108)")
    print(f"Conditions: 24 DIRECT, 24 REPORTATIVE, 24 INFERENTIAL")
    print(f"Task Types: 24 OPEN_CLOZE, 24 CONSTRAINED_PAST, 24 FORCED_CHOICE_AB")
    print("==========================================================================================\n")

if __name__ == "__main__":
    generate_generalization_test_set()
