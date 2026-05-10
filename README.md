# 🐧 YoctoGPT: The Embedded Linux Assistant

YoctoGPT is a specialized CLI tool powered by a custom Retrieval-Augmented Generation (RAG) pipeline to help Embedded Linux engineers navigate the Yocto Project without dealing with LLM hallucinations.

## 🚀 The Problem it Solves
General-purpose LLMs struggle with BitBake syntax, often outputting outdated variables (like `_append`) or hallucinating solutions to complex QA errors. YoctoGPT solves this by grounding its responses in a custom Vector Database built from:
* Official Yocto Project Documentation
* Curated Stack Overflow Threads & Bugzilla Patches
* A Custom **Golden Dataset** of explicit, modern syntax fixes for the most common BitBake errors.

## 🧠 Architecture
* **LLM Engine:** Gemini 2.5 Flash (via `google-genai` SDK)
* **Vector Database:** ChromaDB 
* **Embeddings:** `all-MiniLM-L6-v2`
* **Memory:** SQLite-backed session history for continuous CLI conversations.

## 🛠️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)[YOUR-USERNAME]/YoctoGPT.git
   cd YoctoGPT
