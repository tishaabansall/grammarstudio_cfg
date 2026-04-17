# Grammar Studio: Formal Grammar Transformation Suite

![Grammar Studio Dashboard](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Backend-Flask%20%2F%20Python-blue) ![Frontend](https://img.shields.io/badge/Frontend-Vanilla%20JS%2FCSS-orange) ![Deployment](https://img.shields.io/badge/Deployment-Vercel-black)

**Grammar Studio** is an interactive academic visualizer designed to transform Context-Free Grammars (CFG) into Chomsky Normal Form (CNF) and Greibach Normal Form (GNF). Built with a robust Python/Flask backend and an incredibly clean, zero-dependency modern frontend, it breaks down complex algorithmic transformations into transparent, step-by-step execution pipelines to make formal language theory easy to understand.

## ✨ Features

- **Step-by-Step Visualization:** Breaks down the CNF/GNF transformations into highly detailed atomic steps (e.g., removing unit productions, eliminating epsilon rules, binarizing rules).
- **Interactive Highlighting:** Visually tracks exactly which variables and production rules are modified between each step.
- **Built-in Examples Library:** Includes 15 curated formal grammar examples ranging from simple regular languages to deep mathematical derivation chains.
- **Syntax Validator:** Validates user inputs instantly to catch invalid non-terminals, missing arrows, or malformed rules before processing.
- **Themes & Aesthetics:** Completely custom UI with both Light Mode (high contrast) and Dark Mode ("Syntactic Noir").

---

## 🛠️ Tech Stack

- **Backend:** Python (Algorithms), Flask (Web Server API)
- **Frontend:** Vanilla JS, HTML5, Vanilla CSS
- **Deployment Ready:** Configured for seamless serverless deployment via Vercel (`vercel.json` included).

---

## 💻 Running Locally

### 1. Requirements
- Python 3.8+
- `pip` package manager

### 2. Setup
Clone the repository and install the dependencies:
```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/YOUR_REPOSITORY.git
cd cfg__
pip install -r requirements.txt
```

### 3. Start the Application
Run the Flask server locally:
```bash
python app.py
```
*Your application will be live at `http://localhost:5000`.*

---

## 🚀 Deployment (Vercel)

This application is structurally configured for zero-setup deployment on [Vercel](https://vercel.com).
The `vercel.json` file dictates that `app.py` should be handled by Vercel's Serverless Python runtimes instead of searching for static assets.

1. Publish this repository to your GitHub account.
2. Log into the Vercel Dashboard using your GitHub account.
3. Click **Add New** > **Project** and import this repository.
4. Leave all default build settings as they are, and click **Deploy**.
5. Within 60 seconds, your CFG logic simulator will be live to the world!

---

### License
MIT License - Free to use, modify, and distribute for academic & educational purposes.
