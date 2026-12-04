import json
import os
import csv

def generate_google_apps_script():
    """Generate a Google Apps Script file (.js) that automatically creates Form A, B, and C in Google Forms via FormApp API."""
    output_dir = "human_validation"
    script_path = os.path.join(output_dir, "create_google_forms.js")

    key_path = os.path.join(output_dir, "answer_key.csv")
    eval_path = "data/v2/dataset_v2_evaluation.jsonl"
    ctrl_path = "data/v2/dataset_v2_ambiguity_control.jsonl"

    if not os.path.exists(eval_path):
        print(f"Hata: {eval_path} bulunamadı.")
        return

    eval_items = []
    with open(eval_path, "r", encoding="utf-8") as f:
        eval_items = {json.loads(line)["item_id"]: json.loads(line) for line in f}

    ctrl_items = []
    if os.path.exists(ctrl_path):
        with open(ctrl_path, "r", encoding="utf-8") as f:
            ctrl_items = {json.loads(line)["control_id"]: json.loads(line) for line in f}

    answer_keys = []
    with open(key_path, "r", encoding="utf-8-sig") as f:
        answer_keys = [row for row in csv.DictReader(f)]

    forms = {"Form A": [], "Form B": [], "Form C": []}
    for row in answer_keys:
        f_name = row["Form"]
        forms[f_name].append(row)

    js_lines = []
    js_lines.append("/**")
    js_lines.append(" * Google Apps Script — Automatically Creates Form A, B, and C in Google Drive")
    js_lines.append(" * ")
    js_lines.append(" * HOW TO USE:")
    js_lines.append(" * 1. Open https://script.google.com or Google Drive -> New -> More -> Google Apps Script")
    js_lines.append(" * 2. Paste this entire code into Code.gs")
    js_lines.append(" * 3. Click 'Run' -> select 'createAllForms'")
    js_lines.append(" * 4. All 3 Google Forms (Form A, Form B, Form C) will be created automatically in your Google Drive!")
    js_lines.append(" */\n")

    js_lines.append("function createAllForms() {")
    js_lines.append("  Logger.log('Starting Google Forms generation...');")
    js_lines.append("  var formAUrl = createSingleForm('Form A');")
    js_lines.append("  var formBUrl = createSingleForm('Form B');")
    js_lines.append("  var formCUrl = createSingleForm('Form C');")
    js_lines.append("  Logger.log('FINISHED! Created 3 Google Forms:');")
    js_lines.append("  Logger.log('Form A Edit URL: ' + formAUrl);")
    js_lines.append("  Logger.log('Form B Edit URL: ' + formBUrl);")
    js_lines.append("  Logger.log('Form C Edit URL: ' + formCUrl);")
    js_lines.append("}\n")

    # Generate function createSingleForm(formName)
    js_lines.append("function createSingleForm(formName) {")
    js_lines.append("  var formTitle = 'Türkçe Doğal Dil Kullanım Anketi — ' + formName;")
    js_lines.append("  var form = FormApp.create(formTitle);")
    js_lines.append("  form.setDescription('Değerli katılımcı, aşağıda günlük hayatta karşılaşabileceğimiz farklı kısa durumlar yer almaktadır. Lütfen her durumu dikkatlice okuyup Türkçe anadil sezginize göre size en doğal gelen ve ilk aklınıza gelen cümleyi yazınız/işaretleyiniz. Doğru veya yanlış cevap yoktur, tamamen doğal sezginiz önemlidir. Katılımınız için teşekkür ederiz.');")
    js_lines.append("  form.setCollectEmail(false);")
    js_lines.append("  form.setAllowResponseEdits(false);\n")

    # Add Participant ID text item
    js_lines.append("  var idItem = form.addTextItem();")
    js_lines.append("  idItem.setTitle('Katılımcı Kodunuz / Adınız (İsteğe Bağlı)');")
    js_lines.append("  idItem.setHelpText('Rumuz veya rastgele bir kod yazabilirsiniz (örn. K01)');")
    js_lines.append("  idItem.setRequired(false);\n")

    js_lines.append("  var itemsMap = getFormItems(formName);")
    js_lines.append("  for (var i = 0; i < itemsMap.length; i++) {")
    js_lines.append("    var item = itemsMap[i];")
    js_lines.append("    var qNum = i + 1;")
    js_lines.append("    var titleText = 'Soru ' + qNum + '\\nDurum: ' + item.context;")
    js_lines.append("    ")
    js_lines.append("    if (item.taskType === 'FORCED_CHOICE_AB') {")
    js_lines.append("      var mcItem = form.addMultipleChoiceItem();")
    js_lines.append("      mcItem.setTitle(titleText);")
    js_lines.append("      mcItem.setHelpText('Bu durum için kulağınıza en doğal gelen seçeneği işaretleyiniz.');")
    js_lines.append("      mcItem.setChoiceValues([item.optionA, item.optionB]);")
    js_lines.append("      mcItem.setRequired(true);")
    js_lines.append("    } else if (item.taskType === 'CONSTRAINED_PAST') {")
    js_lines.append("      var textItem = form.addTextItem();")
    js_lines.append("      textItem.setTitle(titleText + '\\nCümle: ' + item.promptSentence);")
    js_lines.append("      textItem.setHelpText('Yukarıdaki durumu göz önüne alarak parantez içindeki fiili cümlenin akışına en uygun şekilde çekimleyip yazınız.');")
    js_lines.append("      textItem.setRequired(true);")
    js_lines.append("    } else {")
    js_lines.append("      var textItem = form.addTextItem();")
    js_lines.append("      textItem.setTitle(titleText + '\\nCümle: ' + item.promptSentence);")
    js_lines.append("      textItem.setHelpText('Yukarıdaki durumu düşündüğünüzde, boş bırakılan yeri anadil sezginizle en doğal şekilde tamamlayınız.');")
    js_lines.append("      textItem.setRequired(true);")
    js_lines.append("    }")
    js_lines.append("  }")
    js_lines.append("  return form.getEditUrl();")
    js_lines.append("}\n")

    # Generate data supplier function getFormItems(formName)
    js_lines.append("function getFormItems(formName) {")
    js_lines.append("  var data = {")

    for f_name in ["Form A", "Form B", "Form C"]:
        f_items = sorted(forms[f_name], key=lambda x: int(x["Form Item No"]))
        js_lines.append(f"    '{f_name}': [")

        for row in f_items:
            item_id = row["Item ID"]
            task_type = row["Task Type"]
            is_ctrl = row["Is Control Item"] == "EVET"

            if is_ctrl:
                ctrl_data = ctrl_items.get(item_id, {})
                context = ctrl_data.get("context", "").replace("'", "\\'").replace("\n", " ")
                sentence = ctrl_data.get("target_sentence", "").replace("'", "\\'").replace("\n", " ")
                opt_a = ""
                opt_b = ""
            else:
                eval_data = eval_items.get(item_id, {})
                context = eval_data.get("context", "").replace("'", "\\'").replace("\n", " ")
                prompt = eval_data.get("prompt", "")
                sentence = prompt.split(":\n")[-1].replace("'", "\\'").replace("\n", " ") if ":\n" in prompt else prompt.replace("'", "\\'").replace("\n", " ")

                opt_a = ""
                opt_b = ""
                if task_type == "FORCED_CHOICE_AB":
                    for line in prompt.split("\n"):
                        if line.startswith("(A)"):
                            opt_a = line.replace("'", "\\'").strip()
                        elif line.startswith("(B)"):
                            opt_b = line.replace("'", "\\'").strip()

            js_lines.append("      {")
            js_lines.append(f"        id: '{item_id}',")
            js_lines.append(f"        taskType: '{task_type}',")
            js_lines.append(f"        context: '{context}',")
            js_lines.append(f"        promptSentence: '{sentence}',")
            js_lines.append(f"        optionA: '{opt_a}',")
            js_lines.append(f"        optionB: '{opt_b}'")
            js_lines.append("      },")

        js_lines.append("    ],")

    js_lines.append("  };")
    js_lines.append("  return data[formName] || [];")
    js_lines.append("}\n")

    with open(script_path, "w", encoding="utf-8") as f:
        f.write("\n".join(js_lines))

    print(f"Google Apps Script Otomatik Form Üretici Oluşturuldu: {script_path}")


if __name__ == "__main__":
    generate_google_apps_script()
