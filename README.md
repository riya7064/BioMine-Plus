# BioMine+ 🧬

**BioMine+** is a cutting-edge biomedical literature retrieval system that searches **real-time PubMed/PMC databases** using the NCBI Entrez API. It features an advanced multi-strategy search algorithm and a stunning 3D-animated interface powered by Three.js.

![BioMine+ Interface](https://img.shields.io/badge/Status-Active-brightgreen) ![Python](https://img.shields.io/badge/Python-3.8+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green) ![PubMed](https://img.shields.io/badge/PubMed-Live%20Data-orange)

## 🌟 Features

- **🔴 LIVE PubMed Integration**: Real-time search across 35+ million biomedical research articles
- **🎯 Multi-Strategy Search**: 
  - Searches exact query on PubMed
  - Breaks down into individual terms
  - Adds related biomedical topics automatically
- **💾 Intelligent Caching**: Saves API results to avoid rate limits
- **🌌 3D Animated Interface**: Beautiful Three.js particle background with rotating molecular models
- **📊 Comprehensive Results**: Real PMIDs, titles, and abstracts from actual research papers
- **🚀 Fast & Responsive**: Optimized search with relevance scoring
- **🔍 Smart Query Expansion**: Automatically broadens searches (e.g., "gene" → includes "genetics", "genomics")

## 🆕 Latest Updates

- ✅ **Real PubMed Data**: No more sample data - fetches live articles from NCBI
- ✅ **Broader Search**: Returns diverse results including related research areas
- ✅ **Improved UI**: Ultra-bold title, one-line search controls, compact quick search buttons
- ✅ **Enhanced Info Page**: Comprehensive documentation with 6 detailed sections
- ✅ **Better Back Button**: Top-left corner with arrow, transparent design
- ✅ **CORS Support**: Enables cross-origin requests for seamless API integration

## 🏗️ How It Works

### Architecture Overview

```
┌──────────────┐
│  User Query  │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────┐
│   Multi-Strategy Search      │
│  1. Exact query on PubMed    │
│  2. Individual terms          │
│  3. Related topics            │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│    NCBI Entrez API           │
│  • ESearch (get PMIDs)       │
│  • EFetch (get metadata)     │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│   Intelligent Caching        │
│  (Avoids rate limits)        │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│  Scoring & Ranking           │
│  • Term frequency            │
│  • Title boost               │
│  • Deduplication             │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│   Results Display            │
│  (3D Animated Interface)     │
└──────────────────────────────┘
```

### Multi-Strategy Search Algorithm

**Strategy 1: Exact Query Search**
- Searches your exact query on PubMed
- Example: "BRCA1 mutations" → searches for articles containing both terms

**Strategy 2: Individual Term Search**
- If insufficient results, searches each term individually
- Example: "BRCA1" separately, "mutations" separately
- Combines results from all terms

**Strategy 3: Related Topics**
- Automatically adds related biomedical topics based on keywords:
  - `gene`, `mutation`, `dna` → adds "genetics", "genomics"
  - `alzheimer`, `dementia` → adds "neurodegenerative diseases"
  - `cancer`, `tumor` → adds "oncology"
  - `covid`, `coronavirus` → adds "COVID-19 research"

**Result Scoring:**
- **Term frequency**: +0.3 points per occurrence
- **Title match**: +1.0 bonus if term appears in title
- **Minimum score**: 0.1 (ensures diverse results)
- **Deduplication**: Removes duplicate PMIDs across strategies

### Components

#### **Frontend Layer**
- **Single-page HTML application** (174 lines)
- **Three.js 3D Graphics**: 800 particle background with rotating molecular models
- **Responsive Design**: Flexbox layouts with backdrop blur effects
- **Pages**: Home, Search (with 8 quick search buttons), Info (6 sections)

#### **Backend Layer** 
- **FastAPI REST API**: `/search` endpoint with CORS support
- **PubMed Integration**: Real-time NCBI Entrez API queries
- **Caching System**: In-memory dictionary to avoid rate limits
- **XML Parsing**: Extracts PMIDs, titles, abstracts from PubMed responses

## 📊 Data Source

### PubMed/PMC Database
- **35+ million** biomedical research citations
- **Daily updates** with latest research
- **Comprehensive coverage**: genetics, oncology, neuroscience, immunology, virology, and more
- **Access method**: NCBI Entrez E-utilities API (ESearch + EFetch)

### Data Structure
Each article returned contains:
```json
{
  "pmid": "12345678",
  "title": "Research Article Title",
  "text": "Full abstract text...",
  "score": 0.95
}
```

### API Rate Limits
- **Without API key**: 3 requests/second
- **With API key**: 10 requests/second
- **Caching**: Results cached in memory to minimize API calls

## 🛠️ Technologies

### Backend Stack
- **FastAPI**: Modern Python web framework
- **Uvicorn**: ASGI server
- **Requests**: HTTP library for PubMed API calls
- **XML Parser**: Built-in `xml.etree.ElementTree`

### Frontend Stack
- **Three.js r128**: 3D graphics and particle animations
- **Vanilla JavaScript**: ES6+ with async/await
- **CSS3**: Flexbox, backdrop-filter, keyframe animations
- **Google Fonts**: Syne (headings), Inter (body text)

### APIs
- **NCBI Entrez E-utilities**:
  - ESearch: Query PubMed and retrieve PMIDs
  - EFetch: Retrieve article metadata in XML format

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Internet connection (for PubMed API access)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/BioMine-Plus.git
cd BioMine-Plus
```

2. **Create virtual environment**
```bash
python -m venv .venv
# On Windows
.\.venv\Scripts\Activate.ps1
# On Linux/Mac
source .venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

### Running the Application

**Start the server:**
```bash
python src/api/app.py
```

Then open your browser to: **http://localhost:8000**

### First Search
1. Click **"EXPLORE"** button
2. Type a query (e.g., "BRCA1 mutations", "COVID-19 vaccine", "Alzheimer")
3. Select number of results (5, 10, 15, or 20)
4. Click **"SEARCH"**
5. View real PubMed articles with PMIDs and abstracts!

**Note**: First search takes 3-5 seconds (fetching from PubMed API). Subsequent searches are faster due to caching.

## 📖 Usage

### Web Interface

1. **Home Page**: Welcome screen with EXPLORE and INFO buttons
2. **Search Page**: 
   - Enter custom query or use quick search buttons
   - Adjust result count (5, 10, 15, or 20)
   - View ranked results with PMIDs and abstracts
3. **Info Page**: Learn about BioMine+ features and methodology

### API Endpoints

#### Search Articles
```bash
POST http://localhost:8000/search
Content-Type: application/json

{
  "query": "BRCA1 mutations",
  "k": 5
}
```

**Response:**
```json
{
  "query": "BRCA1 mutations",
  "results": [
    {
      "pmid": "12345678",
      "title": "BRCA1 Mutations and Breast Cancer Risk",
      "text": "BRCA1 gene mutations significantly increase...",
      "score": 0.95
    }
  ],
  "total_results": 5
}
```

## 📁 Project Structure

```
BioMine+/
├── src/
│   ├── __init__.py
│   ├── api/
│   │   ├── app.py              # FastAPI application & search endpoint
│   │   └── static/
│   │       └── index_retro.html # Frontend UI (174 lines)
│   ├── indexing/
│   │   ├── faiss_index.py      # (Not currently used)
│   │   └── es_index.py         # (Not currently used)
│   ├── ingest/
│   │   └── entrez_fetch.py     # NCBI Entrez helper functions
│   ├── ner/
│   │   └── scispacy_ner.py     # (Not currently used)
│   └── retrieval/
│       └── retriever.py        # (Not currently used)
├── scripts/
│   └── run_demo.py             # Demo script (not currently used)
├── notebooks/
│   └── 15_min_demo.ipynb       # Tutorial notebook
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## 🔧 Configuration

### Environment Variables (Optional)
```bash
# NCBI API Key for higher rate limits (10 req/sec instead of 3 req/sec)
NCBI_API_KEY=your_api_key_here
```

To get an API key, register at: https://www.ncbi.nlm.nih.gov/account/

### Customization

#### Adjust Result Count
Modify the dropdown options in `index_retro.html`:
```html
<select id="resultCount">
    <option value="5">5 Results</option>
    <option value="10" selected>10 Results</option>
    <option value="15">15 Results</option>
    <option value="20">20 Results</option>
</select>
```

#### Add Quick Search Buttons
Edit the quick search section in `index_retro.html`:
```html
<button class="quick-btn" onclick="quickSearch('Your Topic')">Your Topic</button>
```

#### Modify Search Strategies
Edit `src/api/app.py` to customize related topic mappings:
```python
related_topics = []
if any(keyword in query_lower for keyword in ['gene', 'mutation', 'dna']):
    related_topics.extend(['genetics', 'genomics'])
# Add your own mappings...
```

## 📝 Notes

- **Rate Limits**: NCBI Entrez API has rate limits (3 requests/sec without API key, 10/sec with key)
- **Terms of Use**: Follow PubMed/PMC terms of service for data usage
- **Internet Required**: Application requires internet connection to query PubMed API
- **Caching**: Results are cached in memory only (not persistent across server restarts)

## 🤝 Contributing

Contributions are welcome! Please follow these steps:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **PubMed/NCBI** for providing free access to biomedical literature
- **FastAPI** for the excellent web framework
- **Three.js** for 3D graphics capabilities
- **NCBI Entrez E-utilities** for the powerful API

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

**Built with ❤️ for the biomedical research community**
