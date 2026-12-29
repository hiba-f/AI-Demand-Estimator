# AI Demand Estimator

### Search-Volume-Based Demand Estimation System

## Overview

AI Demand Estimator is a Python-based web application designed to estimate and compare the relative demand for user-provided questions using publicly available search-volume data.

The system identifies relevant keywords and related search queries, collects estimated monthly search volumes, aggregates the results for each question, and ranks questions based on estimated search demand.

## Objectives

- Estimate public search interest for different questions.
- Identify important keywords and related search queries.
- Use publicly available keyword search-volume estimates.
- Compare the relative demand across multiple questions.
- Generate a structured PDF report containing the results.

## Methodology

The system follows these steps:

1. **Question Input:** Accepts questions from the user.
2. **Keyword Identification:** Identifies important keywords associated with each question.
3. **Related Query Identification:** Finds related search queries.
4. **Search-Volume Collection:** Uses publicly available keyword research data.
5. **Demand Aggregation:** Aggregates the search-volume estimates associated with each question.
6. **Question Ranking:** Compares questions based on estimated search demand.
7. **Report Generation:** Generates a PDF report containing the analysis and findings.

## Technology Stack

- Python
- Streamlit
- Pandas
- Ahrefs Keyword Generator
- CSV data processing
- PDF report generation

## Data Source

The project uses search-volume estimates obtained through Ahrefs Keyword Generator.

The collected data represents estimated Google search interest for selected keywords, with India as the target geographical location.

Search-volume ranges are retained where exact monthly estimates are unavailable.

## Project Structure

```text
AI-Demand-Estimator/
│
├── app.py
├── ahrefs.py
├── engine.py
├── report.py
├── ahrefs_keyword_data.csv
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/hiba-f/AI-Demand-Estimator.git
```

### 2. Navigate to the project directory

```bash
cd AI-Demand-Estimator
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m streamlit run app.py
```

Open the application at:

`http://localhost:8501`

## Limitations

- Search-volume data represents estimated Google search interest, not actual AI-platform prompt volume.
- Search-volume estimates may be presented as ranges rather than exact values.
- Related search queries may overlap, potentially affecting aggregated demand estimates.
- Results depend on the availability and accuracy of the external keyword research data.
- The estimated demand should be interpreted as an approximation rather than an exact measurement of user interest.

## Conclusion

The AI Demand Estimator provides a structured approach to estimating relative question demand using publicly available search data. It demonstrates how keyword research, data processing, demand aggregation
