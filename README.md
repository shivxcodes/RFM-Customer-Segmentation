# 🛒 Customer Segmentation using RFM Analysis

> **Intermediate-Level Data Analytics Project**  
> Classifying e-commerce customers into actionable segments using RFM (Recency, Frequency, Monetary) analysis with Python and SQL.

---

## 📌 Project Overview

This project applies **RFM Analysis** — a proven, industry-standard technique used by companies like Amazon, Flipkart, and Myntra — to segment customers based on their purchase behaviour.

Customers are scored on three dimensions and assigned to business-meaningful segments:

| Segment | Description | Action |
|---|---|---|
| 🏆 **Champions** | Recent, frequent, high-spend buyers | Reward & retain |
| 💚 **Loyal Customers** | Regular buyers with solid spend | Upsell & engage |
| 🔵 **Potential Loyalists** | Recent buyers, low frequency | Nurture with offers |
| 🟡 **Recent Customers** | Bought recently but infrequently | Onboard & educate |
| 🟠 **At-Risk Customers** | Haven't bought in a while | Win-back campaigns |
| 🔴 **Cannot Lose Them** | Were high-value, now inactive | Aggressive re-engagement |
| ⚫ **Lost Customers** | Low on all three metrics | Discount + re-activate |
| ⚪ **Hibernating** | Inactive with moderate history | Low-cost nudge |

---

## 🎯 Objectives

- Identify high-value and low-engagement customers
- Enable data-driven, personalised marketing strategies
- Build a reusable, scalable RFM pipeline
- Deliver actionable insights for business stakeholders

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| 🐍 **Python** (Pandas, NumPy) | Data processing & RFM calculation |
| 📊 **Matplotlib / Seaborn** | Data visualisation |
| 🗄️ **SQL** (SQLite) | Data querying & metric extraction |
| 📓 **Jupyter Notebook** | Interactive analysis & presentation |

---

## 📂 Project Structure

```
rfm-customer-segmentation/
│
├── data/
│   ├── generate_data.py        # Script to create synthetic dataset
│   └── transactions.csv        # Generated e-commerce transactions
│
├── sql/
│   └── rfm_analysis.sql        # SQL queries: RFM metrics + scoring + segmentation
│
├── notebooks/
│   └── RFM_Analysis.ipynb      # Step-by-step interactive Jupyter notebook
│
├── outputs/
│   ├── rfm_segments.csv        # Final segmented customer data
│   └── segment_summary.csv     # Summary stats per segment
│
├── images/                     # All saved visualisation charts
│
├── rfm_analysis.py             # Main Python script (runs full pipeline)
├── requirements.txt            # Python dependencies
├── .gitignore
└── README.md
```

---

## ⚙️ How to Run

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/rfm-customer-segmentation.git
cd rfm-customer-segmentation
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Generate the dataset
```bash
python data/generate_data.py
```

### 4. Run the full analysis
```bash
python rfm_analysis.py
```

### 5. (Optional) Explore interactively in Jupyter
```bash
jupyter notebook notebooks/RFM_Analysis.ipynb
```

---

## 📊 Visualisations

### Customer Count by Segment
![Segment Bar Chart](images/01_segment_bar.png)

### Segment Distribution
![Segment Pie Chart](images/02_segment_pie.png)

### RFM Score Heatmap
![RFM Heatmap](images/03_rfm_heatmap.png)

### Monetary Value Distribution
![Monetary Boxplot](images/04_monetary_boxplot.png)

### Recency vs Frequency Scatter
![Scatter Plot](images/05_recency_freq_scatter.png)

---

## 📈 Key Insights

Based on analysis of 1,000 customers across ~8,000 transactions:

- **Champions (32.8%)** account for the majority of total revenue — focus retention efforts here
- **Lost Customers (33.2%)** represent a significant re-engagement opportunity
- **At-Risk Customers** show high past monetary value — early win-back campaigns can recover revenue
- Customers buying within **7 days** show significantly higher repeat purchase likelihood

---

## 🔄 RFM Scoring Logic

```python
# Recency Score: lower days = higher score
r_score = pd.qcut(recency_days, 5, labels=[5,4,3,2,1])

# Frequency Score: higher count = higher score
f_score = pd.qcut(frequency.rank(), 5, labels=[1,2,3,4,5])

# Monetary Score: higher spend = higher score
m_score = pd.qcut(monetary_value.rank(), 5, labels=[1,2,3,4,5])
```

Scores range from **1 (lowest)** to **5 (highest)**.  
A customer with RFM score `"555"` is a perfect Champion.

---

## 🗄️ SQL Approach

The `sql/rfm_analysis.sql` file contains production-ready SQL views:

```sql
-- Calculate raw RFM metrics
CREATE VIEW rfm_base AS
SELECT customer_id,
       DATEDIFF(CURDATE(), MAX(transaction_date)) AS recency_days,
       COUNT(transaction_id)                       AS frequency,
       SUM(purchase_amount)                        AS monetary_value
FROM transactions
GROUP BY customer_id;
```

Compatible with **SQLite**, **MySQL**, and **PostgreSQL**.

---

## 🚀 Future Enhancements

- [ ] Power BI / Tableau interactive dashboard
- [ ] Real-time segmentation with streaming data (Kafka)
- [ ] Machine Learning: Customer Lifetime Value (CLV) prediction
- [ ] Personalised marketing recommendation engine
- [ ] REST API for real-time segment lookup

---

## 📌 Dataset

This project uses a **synthetically generated** e-commerce dataset (1,000 customers, ~8,000 transactions) created with realistic buying patterns to simulate different customer profiles.

You can replace `data/transactions.csv` with any real dataset having these columns:
- `transaction_id` · `customer_id` · `transaction_date` · `purchase_amount`

---

## 🧠 Skills Demonstrated

✅ Data cleaning & preprocessing with Pandas  
✅ SQL querying, joins, and window functions (NTILE)  
✅ RFM business logic implementation  
✅ Customer behaviour analysis  
✅ Data visualisation with Matplotlib & Seaborn  
✅ End-to-end analytics pipeline design  

---

## 👤 About Me

**[Your Name]**  
BCA Graduate | Aspiring Data Analyst  
📧 your.email@gmail.com  
🔗 [LinkedIn](https://linkedin.com/in/yourprofile) · [GitHub](https://github.com/yourusername)

---

*⭐ If you found this project useful, consider giving it a star!*
