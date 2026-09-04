import pandas as pd
from sklearn.metrics import roc_curve, auc
import matplotlib.pyplot as plt
import os

# Load data
df = pd.read_csv("perplexity_scores.csv")

# Helper to extract method, model, agent
def split_col(col):
    parts = col.split('|')
    if len(parts) >= 3:
        return parts[0], parts[1], parts[2]
    return None, None, None

# Ensure folder for plots
os.makedirs("roc_plots", exist_ok=True)

# DataFrame to hold all ROC data
all_roc_data = pd.DataFrame()

# Loop over all columns except base
for col in df.columns:
    method_name, model_name, agent_name = split_col(col)
    if method_name is None or method_name == "base":
        continue

    base_col = f"base|{model_name}|{agent_name}"
    if base_col not in df.columns:
        continue

    # Drop rows with NaN in either column
    mask = df[[base_col, col]].notna().all(axis=1)
    y_true = pd.concat([pd.Series([0]*mask.sum()), pd.Series([1]*mask.sum())])
    y_scores = pd.concat([df.loc[mask, base_col], df.loc[mask, col]])

    # Compute ROC
    fpr, tpr, _ = roc_curve(y_true, y_scores)
    roc_auc = auc(fpr, tpr)
    print(f"ROC: {method_name}|{model_name}|{agent_name}", roc_auc)

    # Plot
    plt.figure()
    plt.plot(fpr, tpr, label=f"AUC = {roc_auc:.2f}")
    plt.plot([0,1], [0,1], 'k--')
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title(f"ROC: {method_name}|{model_name}|{agent_name}")
    plt.legend(loc="lower right")
    plt.savefig(f"roc_plots/{method_name}|{model_name}|{agent_name}.png")
    plt.close()

    # Add ROC data to combined DataFrame
    temp_df = pd.DataFrame({
        f"{col}|x": fpr,
        f"{col}|y": tpr
    })
    # Align by index: extend all_roc_data if needed
    if len(all_roc_data) < len(temp_df):
        all_roc_data = pd.concat([all_roc_data, pd.DataFrame(index=range(len(temp_df)))], axis=1)
    all_roc_data = pd.concat([all_roc_data, temp_df.reset_index(drop=True)], axis=1)

# Save all ROC data to a single CSV
all_roc_data.to_csv("roc_data_all.csv", index=False)
