import json
import os
import sys
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

# Set style aesthetics
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#cccccc'
plt.rcParams['axes.linewidth'] = 0.8


def generate_benchmark_visualizations(results_file="results_v2.json", output_dir=None):
    """Generate graphical reports and plots from evaluation results JSON."""
    if not os.path.exists(results_file):
        if os.path.exists("results.json"):
            results_file = "results.json"
        else:
            print(f"Uyarı: {results_file} bulunamadı. Lütfen önce main.py çalıştırarak sonuç dosyasını oluşturun.")
            return

    if output_dir is None or output_dir == "plots":
        output_dir = "plots/v2" if "v2" in results_file.lower() else "plots/v1"

    with open(results_file, "r", encoding="utf-8") as f:
        summary_list = json.load(f)

    os.makedirs(output_dir, exist_ok=True)

    for summary in summary_list:
        dataset_name = summary.get("dataset_name", "Benchmark")
        safe_name = dataset_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("-", "_")
        category_stats = summary.get("category_stats", {})
        test_type_stats = summary.get("test_type_stats", {})
        condition_stats = summary.get("condition_stats", {})
        details = summary.get("details", [])

        # Graphic 1: Category Accuracy
        if category_stats:
            categories = list(category_stats.keys())
            accuracies = [(category_stats[cat]["correct"] / category_stats[cat]["total"] * 100) if category_stats[cat]["total"] > 0 else 0 for cat in categories]
            totals = [category_stats[cat]["total"] for cat in categories]

            fig, ax = plt.subplots(figsize=(10, max(5, len(categories) * 0.45)))
            bars = ax.barh(categories, accuracies, color="#3498db", edgecolor="#2980b9", height=0.55)

            ax.set_xlabel("Başarı Oranı (%)", fontsize=12, fontweight='bold', labelpad=10)
            ax.set_title(f"Kategoriye Göre Doğruluk Oranı - {dataset_name}", fontsize=13, fontweight='bold', pad=15)
            ax.set_xlim(0, 105)
            ax.xaxis.set_major_formatter(mtick.PercentFormatter())

            for bar, acc, tot in zip(bars, accuracies, totals):
                width = bar.get_width()
                ax.text(width + 2, bar.get_y() + bar.get_height()/2, f"{acc:.1f}% ({int(round(acc*tot/100))}/{tot})",
                        va='center', ha='left', fontsize=10, fontweight='bold', color='#2c3e50')

            plt.tight_layout()
            cat_plot_path = os.path.join(output_dir, f"{safe_name}_accuracy_by_category.png")
            plt.savefig(cat_plot_path, dpi=300)
            plt.close()
            print(f"Grafik kaydedildi: {cat_plot_path}")

        # Graphic 2: Test Type Accuracy
        if test_type_stats:
            test_types = list(test_type_stats.keys())
            type_accs = [(test_type_stats[tt]["correct"] / test_type_stats[tt]["total"] * 100) if test_type_stats[tt]["total"] > 0 else 0 for tt in test_types]
            type_totals = [test_type_stats[tt]["total"] for tt in test_types]

            fig, ax = plt.subplots(figsize=(8, 5))
            colors = ["#2ecc71", "#e67e22", "#9b59b6"]
            bar_colors = [colors[i % len(colors)] for i in range(len(test_types))]

            bars = ax.bar(test_types, type_accs, color=bar_colors, width=0.45, edgecolor="#7f8c8d")

            ax.set_ylabel("Başarı Oranı (%)", fontsize=12, fontweight='bold', labelpad=10)
            ax.set_title(f"Test Türüne Göre Başarı Oranı - {dataset_name}", fontsize=13, fontweight='bold', pad=15)
            ax.set_ylim(0, 110)
            ax.yaxis.set_major_formatter(mtick.PercentFormatter())

            for bar, acc, tot in zip(bars, type_accs, type_totals):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2, height + 2, f"{acc:.1f}%\n({int(round(acc*tot/100))}/{tot})",
                        ha='center', va='bottom', fontsize=10, fontweight='bold', color='#2c3e50')

            plt.tight_layout()
            type_plot_path = os.path.join(output_dir, f"{safe_name}_accuracy_by_test_type.png")
            plt.savefig(type_plot_path, dpi=300)
            plt.close()
            print(f"Grafik kaydedildi: {type_plot_path}")


def generate_qwen_and_multi_model_plots(output_dir="plots/v2"):
    """Generate comparative charts for Gemma Reasoning OFF, Gemma Reasoning ON, and Qwen3-4B."""
    os.makedirs(output_dir, exist_ok=True)

    files_map = {
        "Gemma 4 (Reasoning OFF)": "results_gemma_reasoning_off.json",
        "Gemma 4 (Reasoning ON)": "results_gemma_reasoning_on.json",
        "Qwen3-4B-2507 (Non-Reasoning)": "results_qwen3_4b.json"
    }

    loaded = {}
    for label, path in files_map.items():
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                loaded[label] = json.load(f)[0]

    if len(loaded) < 2:
        print("Uyarı: Çoklu model karşılaştırması için yeterli dosya bulunamadı.")
        return

    conds = ["DIRECT", "REPORTATIVE", "INFERENTIAL"]
    labels = list(loaded.keys())

    # 3-Way Condition Comparison Bar Chart
    x = np.arange(len(conds))
    width = 0.25

    fig, ax = plt.subplots(figsize=(11, 6))

    colors_palette = ['#e74c3c', '#2ecc71', '#3498db']

    for i, (m_label, data) in enumerate(loaded.items()):
        accs = []
        for c in conds:
            c_data = data.get("condition_stats", {}).get(c, {})
            tot = c_data.get("total", 0)
            corr = c_data.get("correct", 0)
            accs.append((corr / tot * 100) if tot > 0 else 0)

        offset = (i - 1) * width
        rects = ax.bar(x + offset, accs, width, label=m_label, color=colors_palette[i % len(colors_palette)], edgecolor='#34495e')

        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.1f}%', xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')

    ax.set_ylabel('Başarı Oranı (%)', fontsize=12, fontweight='bold')
    ax.set_title('Çapraz Model Karşılaştırması: Bilgiye Erişim Türü Başarısı\n(Gemma 4 ON/OFF vs Qwen3-4B)', fontsize=14, fontweight='bold', pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(['Doğrudan Kanıt\n(DIRECT: -di)', 'Aktarılan Duyum\n(REPORTATIVE: -miş)', 'Çıkarımsal Kanıt\n(INFERENTIAL: -miş)'], fontsize=11, fontweight='bold')
    ax.set_ylim(0, 115)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.legend(fontsize=11)

    plt.tight_layout()
    chart_path = os.path.join(output_dir, "multi_model_3way_condition_comparison.png")
    plt.savefig(chart_path, dpi=300)
    plt.close()
    print(f"Çoklu Model Grafiği Kaydedildi: {chart_path}")


if __name__ == "__main__":
    results_file = sys.argv[1] if len(sys.argv) > 1 else "results_v2.json"
    generate_benchmark_visualizations(results_file=results_file)
    generate_qwen_and_multi_model_plots()
