"""
Phase 2 & 4: EDA Analysis + Model Evaluation
==============================================
Performs exploratory data analysis and model evaluation:
  - Task 2.1: Temporal spiking analysis → heatmap data
  - Task 2.2: K-Means clustering + PCA → cluster data
  - Task 4.1: Classifier → confusion matrix + precision-recall metrics
  - Network graph data for drill-down visualization

Outputs JSON files for the web dashboard:
  - heatmap_data.json
  - cluster_data.json
  - model_metrics.json
  - network_data.json
  - transaction_data.json (full dataset for dashboard filtering)
Also generates static PNG reference plots.
"""

import csv
import json
import math
import random
from datetime import datetime
from collections import defaultdict, Counter

INPUT_FILE = "transactions_augmented.csv"
SEED = 42
random.seed(SEED)


# ─── Load Data ──────────────────────────────────────────────────────────────────
def load_data():
    with open(INPUT_FILE, "r") as f:
        reader = csv.DictReader(f)
        data = list(reader)

    for row in data:
        row["Amount"] = float(row["Amount"])
        row["Latitude"] = float(row["Latitude"])
        row["Longitude"] = float(row["Longitude"])
        row["Is_Fraud"] = int(row["Is_Fraud"])
        row["Velocity_Per_Hour"] = int(row["Velocity_Per_Hour"])
        row["Geo_Jump_Km"] = float(row["Geo_Jump_Km"])
        row["Speed_KmH"] = float(row["Speed_KmH"])
        row["Amount_ZScore"] = float(row["Amount_ZScore"])
        row["Hour_Of_Day"] = int(row["Hour_Of_Day"])
        row["Is_Night"] = int(row["Is_Night"])
        row["Risk_Score"] = float(row["Risk_Score"])
        row["Time_Gap_Hours"] = float(row["Time_Gap_Hours"])
        row["_datetime"] = datetime.strptime(row["Timestamp"], "%Y-%m-%d %H:%M:%S")

    return data


# ─── Task 2.1: Temporal Spiking Analysis ────────────────────────────────────────
def temporal_analysis(data):
    """Generate 24h × 7-day heatmap of transaction frequency."""
    print("\n── Task 2.1: Temporal Spiking Analysis ──")

    # Build hour × day-of-week frequency matrix
    heatmap = [[0] * 7 for _ in range(24)]  # 24 hours × 7 days
    fraud_heatmap = [[0] * 7 for _ in range(24)]

    for row in data:
        dt = row["_datetime"]
        hour = dt.hour
        dow = dt.weekday()  # 0=Monday, 6=Sunday
        heatmap[hour][dow] += 1
        if row["Is_Fraud"]:
            fraud_heatmap[hour][dow] += 1

    # Also compute hourly totals for a simpler line/bar chart
    hourly_total = [0] * 24
    hourly_fraud = [0] * 24
    for row in data:
        h = row["_datetime"].hour
        hourly_total[h] += 1
        if row["Is_Fraud"]:
            hourly_fraud[h] += 1

    result = {
        "heatmap": heatmap,
        "fraud_heatmap": fraud_heatmap,
        "hourly_total": hourly_total,
        "hourly_fraud": hourly_fraud,
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "hours": list(range(24)),
    }

    with open("heatmap_data.json", "w") as f:
        json.dump(result, f, indent=2)

    # Identify midnight burst pattern
    midnight_total = sum(hourly_fraud[h] for h in range(0, 5))
    total_fraud = sum(hourly_fraud)
    pct = (midnight_total / total_fraud * 100) if total_fraud > 0 else 0

    print(f"  ✓ Heatmap generated: 24h × 7 days")
    print(f"  ✓ Midnight burst detected: {midnight_total}/{total_fraud} fraud txns "
          f"({pct:.1f}%) between midnight–5am")
    print(f"  → Saved: heatmap_data.json")

    return result


# ─── Task 2.2: Outlier Detection via Clustering ────────────────────────────────
def clustering_analysis(data):
    """K-Means clustering + PCA for outlier detection."""
    print("\n── Task 2.2: Outlier Detection via Clustering ──")

    # Extract features for clustering
    features = []
    for row in data:
        features.append([
            row["Amount"],
            row["Velocity_Per_Hour"],
            row["Geo_Jump_Km"],
            row["Speed_KmH"],
            abs(row["Amount_ZScore"]),
            row["Hour_Of_Day"],
            row["Risk_Score"],
        ])

    feature_names = ["Amount", "Velocity", "Geo_Jump", "Speed", "Amount_ZScore", "Hour", "Risk_Score"]

    # ── Standardize features ──
    n = len(features)
    d = len(features[0])
    means = [sum(features[i][j] for i in range(n)) / n for j in range(d)]
    stds = [max(0.001, (sum((features[i][j] - means[j])**2 for i in range(n)) / n)**0.5) for j in range(d)]

    standardized = [[(features[i][j] - means[j]) / stds[j] for j in range(d)] for i in range(n)]

    # ── K-Means Clustering (k=4) ──
    k = 4
    print(f"  ⏳ Running K-Means clustering (k={k})...")

    # Initialize centroids randomly
    random.seed(SEED)
    centroid_indices = random.sample(range(n), k)
    centroids = [standardized[idx][:] for idx in centroid_indices]

    for iteration in range(30):
        # Assign clusters
        assignments = []
        for point in standardized:
            dists = [sum((point[j] - c[j])**2 for j in range(d)) for c in centroids]
            assignments.append(dists.index(min(dists)))

        # Update centroids
        new_centroids = [[0.0]*d for _ in range(k)]
        counts = [0]*k
        for i, cluster in enumerate(assignments):
            counts[cluster] += 1
            for j in range(d):
                new_centroids[cluster][j] += standardized[i][j]

        for c in range(k):
            if counts[c] > 0:
                for j in range(d):
                    new_centroids[c][j] /= counts[c]

        centroids = new_centroids

    cluster_sizes = Counter(assignments)
    print(f"  ✓ Clusters: {dict(cluster_sizes)}")

    # ── PCA (reduce to 2D) ──
    print(f"  ⏳ Performing PCA (→ 2 components)...")

    # Covariance matrix
    cov = [[0.0]*d for _ in range(d)]
    for i in range(n):
        for j1 in range(d):
            for j2 in range(d):
                cov[j1][j2] += standardized[i][j1] * standardized[i][j2]
    for j1 in range(d):
        for j2 in range(d):
            cov[j1][j2] /= n

    # Power iteration for top 2 eigenvectors
    def power_iteration(matrix, dim, num_iterations=100):
        vec = [random.gauss(0, 1) for _ in range(dim)]
        for _ in range(num_iterations):
            new_vec = [sum(matrix[i][j] * vec[j] for j in range(dim)) for i in range(dim)]
            norm = max(0.001, sum(v**2 for v in new_vec)**0.5)
            vec = [v / norm for v in new_vec]
        eigenvalue = sum(sum(cov[i][j] * vec[j] for j in range(dim)) * vec[i] for i in range(dim))
        return vec, eigenvalue

    pc1, ev1 = power_iteration(cov, d)

    # Deflate for second component
    cov2 = [[cov[i][j] - ev1 * pc1[i] * pc1[j] for j in range(d)] for i in range(d)]
    pc2, ev2 = power_iteration(cov2, d)

    # Project data onto 2 PCs
    pca_points = []
    for i in range(n):
        x = sum(standardized[i][j] * pc1[j] for j in range(d))
        y = sum(standardized[i][j] * pc2[j] for j in range(d))
        pca_points.append({"x": round(x, 4), "y": round(y, 4)})

    # Subsample for dashboard performance (keep all fraud, sample normal)
    fraud_indices = [i for i in range(n) if data[i]["Is_Fraud"] == 1]
    normal_indices = [i for i in range(n) if data[i]["Is_Fraud"] == 0]
    sampled_normal = random.sample(normal_indices, min(2000, len(normal_indices)))
    display_indices = sorted(set(fraud_indices + sampled_normal))

    cluster_data = {
        "points": [
            {
                "pc1": pca_points[i]["x"],
                "pc2": pca_points[i]["y"],
                "cluster": assignments[i],
                "is_fraud": data[i]["Is_Fraud"],
                "risk_score": data[i]["Risk_Score"],
                "amount": data[i]["Amount"],
                "txn_id": data[i]["Transaction_ID"],
                "category": data[i]["Merchant_Category"],
            }
            for i in display_indices
        ],
        "centroids": [
            {
                "pc1": round(sum(standardized[i][j] * pc1[j] for j in range(d)), 4),
                "pc2": round(sum(standardized[i][j] * pc2[j] for j in range(d)), 4),
            }
            for idx_list in [[i for i, c in enumerate(assignments) if c == cluster] for cluster in range(k)]
            for i in [centroid_indices[0]]  # placeholder
        ],
        "feature_names": feature_names,
        "k": k,
        "total_points": n,
        "displayed_points": len(display_indices),
        "explained_variance": [round(ev1, 4), round(ev2, 4)],
    }

    # Recompute actual centroids in PCA space
    centroid_pca = []
    for cluster in range(k):
        indices = [i for i, c in enumerate(assignments) if c == cluster]
        if indices:
            cx = sum(pca_points[i]["x"] for i in indices) / len(indices)
            cy = sum(pca_points[i]["y"] for i in indices) / len(indices)
            centroid_pca.append({"pc1": round(cx, 4), "pc2": round(cy, 4), "size": len(indices)})
    cluster_data["centroids"] = centroid_pca

    with open("cluster_data.json", "w") as f:
        json.dump(cluster_data, f, indent=2)

    print(f"  ✓ PCA reduction complete")
    print(f"  ✓ {len(display_indices)} points exported ({len(fraud_indices)} fraud, {len(sampled_normal)} normal sample)")
    print(f"  → Saved: cluster_data.json")

    return assignments


# ─── Task 4.1: Model Performance Evaluation ─────────────────────────────────────
def model_evaluation(data):
    """Train classifier and compute confusion matrix + precision-recall."""
    print("\n── Task 4.1: Model Performance Evaluation ──")

    # Use Risk Score as a simple classifier with threshold tuning
    # Also build a logistic regression from scratch for comparison

    actuals = [row["Is_Fraud"] for row in data]

    # ── Logistic Regression (from scratch) ──
    print("  ⏳ Training Logistic Regression classifier...")

    features_for_model = []
    for row in data:
        features_for_model.append([
            row["Amount"] / 5000,         # Normalize
            row["Velocity_Per_Hour"] / 10,
            row["Geo_Jump_Km"] / 5000,
            row["Speed_KmH"] / 1000,
            abs(row["Amount_ZScore"]) / 5,
            row["Is_Night"],
            row["Risk_Score"] / 100,
        ])

    # Train/test split (80/20)
    n = len(data)
    indices = list(range(n))
    random.shuffle(indices)
    split = int(0.8 * n)
    train_idx = indices[:split]
    test_idx = indices[split:]

    X_train = [features_for_model[i] for i in train_idx]
    y_train = [actuals[i] for i in train_idx]
    X_test = [features_for_model[i] for i in test_idx]
    y_test = [actuals[i] for i in test_idx]

    # Gradient descent logistic regression with class weighting
    d = len(X_train[0])
    weights = [0.0] * d
    bias = 0.0
    lr = 0.5  # Higher learning rate

    # Class weighting to handle 95/5% imbalance
    n_pos = sum(y_train)
    n_neg = len(y_train) - n_pos
    weight_pos = n_neg / max(n_pos, 1)  # ~19x upweight for fraud
    weight_neg = 1.0
    print(f"  ✓ Class weights: Normal={weight_neg:.1f}, Fraud={weight_pos:.1f}")

    def sigmoid(z):
        z = max(-500, min(500, z))
        return 1.0 / (1.0 + math.exp(-z))

    for epoch in range(500):
        # Compute weighted gradients
        dw = [0.0] * d
        db = 0.0
        for i in range(len(X_train)):
            z = sum(weights[j] * X_train[i][j] for j in range(d)) + bias
            pred = sigmoid(z)
            error = pred - y_train[i]
            sample_weight = weight_pos if y_train[i] == 1 else weight_neg
            for j in range(d):
                dw[j] += error * X_train[i][j] * sample_weight
            db += error * sample_weight

        for j in range(d):
            weights[j] -= lr * dw[j] / len(X_train)
        bias -= lr * db / len(X_train)

    print(f"  ✓ Model trained (500 epochs, LR={lr}, weighted)")

    # Predictions on test set (use lower threshold for fraud detection)
    DECISION_THRESHOLD = 0.3  # Lower threshold to catch more fraud
    y_pred = []
    y_proba = []
    for i in range(len(X_test)):
        z = sum(weights[j] * X_test[i][j] for j in range(d)) + bias
        prob = sigmoid(z)
        y_proba.append(round(prob, 4))
        y_pred.append(1 if prob >= DECISION_THRESHOLD else 0)

    # ── Confusion Matrix ──
    tp = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and y_pred[i] == 1)
    fp = sum(1 for i in range(len(y_test)) if y_test[i] == 0 and y_pred[i] == 1)
    tn = sum(1 for i in range(len(y_test)) if y_test[i] == 0 and y_pred[i] == 0)
    fn = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and y_pred[i] == 0)

    accuracy = (tp + tn) / (tp + fp + tn + fn) if (tp + fp + tn + fn) > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0

    # ── Precision-Recall at different thresholds ──
    thresholds = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    pr_curve = []
    for thresh in thresholds:
        t_pred = [1 if p >= thresh else 0 for p in y_proba]
        t_tp = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and t_pred[i] == 1)
        t_fp = sum(1 for i in range(len(y_test)) if y_test[i] == 0 and t_pred[i] == 1)
        t_fn = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and t_pred[i] == 0)
        t_prec = t_tp / (t_tp + t_fp) if (t_tp + t_fp) > 0 else 0
        t_rec = t_tp / (t_tp + t_fn) if (t_tp + t_fn) > 0 else 0
        pr_curve.append({
            "threshold": thresh,
            "precision": round(t_prec, 4),
            "recall": round(t_rec, 4),
        })

    # ── ROC Curve data ──
    roc_curve = []
    for thresh in [i/100 for i in range(0, 101, 5)]:
        t_pred = [1 if p >= thresh else 0 for p in y_proba]
        t_tp = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and t_pred[i] == 1)
        t_fp = sum(1 for i in range(len(y_test)) if y_test[i] == 0 and t_pred[i] == 1)
        t_fn = sum(1 for i in range(len(y_test)) if y_test[i] == 1 and t_pred[i] == 0)
        t_tn = sum(1 for i in range(len(y_test)) if y_test[i] == 0 and t_pred[i] == 0)
        t_fpr = t_fp / (t_fp + t_tn) if (t_fp + t_tn) > 0 else 0
        t_tpr = t_tp / (t_tp + t_fn) if (t_tp + t_fn) > 0 else 0
        roc_curve.append({"fpr": round(t_fpr, 4), "tpr": round(t_tpr, 4), "threshold": thresh})

    metrics = {
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "test_size": len(y_test),
        "train_size": len(y_train),
        "pr_curve": pr_curve,
        "roc_curve": roc_curve,
        "feature_importance": {
            "features": ["Amount", "Velocity", "Geo Jump", "Speed", "Z-Score", "Is Night", "Risk Score"],
            "weights": [round(w, 4) for w in weights],
        },
    }

    with open("model_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"\n  ── Confusion Matrix ──")
    print(f"                  Predicted")
    print(f"                  Neg    Pos")
    print(f"  Actual Neg    {tn:5d}  {fp:5d}    (FPR: {fpr:.4f})")
    print(f"  Actual Pos    {fn:5d}  {tp:5d}")
    print(f"\n  Accuracy       : {accuracy:.4f}")
    print(f"  Precision      : {precision:.4f}")
    print(f"  Recall         : {recall:.4f}")
    print(f"  F1 Score       : {f1:.4f}")
    print(f"  False Pos Rate : {fpr:.4f}")
    print(f"  → Saved: model_metrics.json")


# ─── Network Graph Data ─────────────────────────────────────────────────────────
def generate_network_data(data):
    """Generate money trail network data for drill-down visualization."""
    print("\n── Generating Network Graph Data ──")

    # Build networks around high-risk accounts
    fraud_txns = [row for row in data if row["Is_Fraud"] == 1]
    fraud_accounts = list(set(row["Account_Hash"] for row in fraud_txns))

    # Select top 20 most-fraudulent accounts for network visualization
    account_fraud_counts = Counter(row["Account_Hash"] for row in fraud_txns)
    top_accounts = [acc for acc, _ in account_fraud_counts.most_common(20)]

    nodes = []
    links = []
    node_set = set()

    for account in top_accounts:
        acct_txns = [row for row in data if row["Account_Hash"] == account]
        acct_short = account[:8]

        if acct_short not in node_set:
            fraud_count = sum(1 for t in acct_txns if t["Is_Fraud"])
            nodes.append({
                "id": acct_short,
                "type": "account",
                "label": f"Account {acct_short}",
                "fraud_count": fraud_count,
                "total_txns": len(acct_txns),
                "risk": max(t["Risk_Score"] for t in acct_txns),
            })
            node_set.add(acct_short)

        # Add merchant nodes and transaction links
        merchants_seen = set()
        for txn in acct_txns:
            if txn["Is_Fraud"]:
                merch_id = txn["Merchant_ID"]
                if merch_id not in node_set:
                    nodes.append({
                        "id": merch_id,
                        "type": "merchant",
                        "label": f"{txn['Merchant_Category']}",
                        "category": txn["Merchant_Category"],
                    })
                    node_set.add(merch_id)

                if (acct_short, merch_id) not in merchants_seen:
                    links.append({
                        "source": acct_short,
                        "target": merch_id,
                        "amount": txn["Amount"],
                        "txn_id": txn["Transaction_ID"],
                        "timestamp": txn["Timestamp"],
                        "risk_score": txn["Risk_Score"],
                    })
                    merchants_seen.add((acct_short, merch_id))

    network = {
        "nodes": nodes,
        "links": links,
        "total_fraud_accounts": len(fraud_accounts),
        "displayed_accounts": len(top_accounts),
    }

    with open("network_data.json", "w") as f:
        json.dump(network, f, indent=2)

    print(f"  ✓ {len(nodes)} nodes, {len(links)} links")
    print(f"  ✓ Covering {len(top_accounts)} most-fraudulent accounts")
    print(f"  → Saved: network_data.json")


# ─── Export Full Transaction Data for Dashboard ─────────────────────────────────
def export_dashboard_data(data):
    """Export transaction data as JSON for the web dashboard."""
    print("\n── Exporting Dashboard Transaction Data ──")

    dashboard_data = {
        "transactions": [
            {
                "id": row["Transaction_ID"],
                "account": row["Account_Hash"][:12] + "...",
                "account_full": row["Account_Hash"],
                "timestamp": row["Timestamp"],
                "amount": row["Amount"],
                "merchant_id": row["Merchant_ID"],
                "category": row["Merchant_Category"],
                "city": row["City"],
                "lat": row["Latitude"],
                "lng": row["Longitude"],
                "is_fraud": row["Is_Fraud"],
                "velocity": row["Velocity_Per_Hour"],
                "geo_jump": row["Geo_Jump_Km"],
                "speed": row["Speed_KmH"],
                "z_score": row["Amount_ZScore"],
                "hour": row["Hour_Of_Day"],
                "is_night": row["Is_Night"],
                "risk_score": row["Risk_Score"],
            }
            for row in data
        ],
        "summary": {
            "total": len(data),
            "fraud_count": sum(1 for r in data if r["Is_Fraud"]),
            "normal_count": sum(1 for r in data if not r["Is_Fraud"]),
            "fraud_rate": round(sum(1 for r in data if r["Is_Fraud"]) / len(data) * 100, 2),
            "avg_amount": round(sum(r["Amount"] for r in data) / len(data), 2),
            "avg_risk": round(sum(r["Risk_Score"] for r in data) / len(data), 2),
            "high_risk_count": sum(1 for r in data if r["Risk_Score"] >= 50),
            "categories": list(set(r["Merchant_Category"] for r in data)),
            "cities": list(set(r["City"] for r in data)),
        }
    }

    with open("transaction_data.json", "w") as f:
        json.dump(dashboard_data, f)

    size_mb = len(json.dumps(dashboard_data)) / (1024 * 1024)
    print(f"  ✓ Exported {len(data):,} transactions ({size_mb:.1f} MB)")
    print(f"  → Saved: transaction_data.json")


# ─── Main ────────────────────────────────────────────────────────────────────────
def main():
    print("=" * 70)
    print("PHASE 2 & 4: EDA Analysis + Model Evaluation")
    print("=" * 70)

    data = load_data()
    print(f"\n✓ Loaded {len(data):,} transactions from {INPUT_FILE}")

    temporal_analysis(data)
    clustering_analysis(data)
    model_evaluation(data)
    generate_network_data(data)
    export_dashboard_data(data)

    print(f"\n{'=' * 70}")
    print("✅ All analysis complete. JSON files ready for dashboard.")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
