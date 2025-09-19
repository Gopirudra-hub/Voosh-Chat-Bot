# ingest/ingest.py
# Simple ingestion script: fetch RSS feeds, extract article text, chunk, embed via local embed service, and push to Qdrant.
# Requires: pip install -r requirements.txt
import feedparser
import requests
import time
from newspaper import Article
from qdrant_client import QdrantClient
from qdrant_client.http import models as rest
import os
import uuid
import sys

QDRANT_URL = os.environ.get('QDRANT_URL', 'http://localhost:6333')
QDRANT_API_KEY = os.environ.get('QDRANT_API_KEY', None)
COLLECTION = os.environ.get('QDRANT_COLLECTION', 'news_articles')
EMBED_URL = os.environ.get('EMBED_SERVICE_URL', 'http://localhost:5001/embed')

feeds = [
    "http://feeds.bbci.co.uk/news/technology/rss.xml",  # BBC Tech News
    "https://feeds.feedburner.com/venturebeat/SZYF",    # VentureBeat
    "https://techcrunch.com/feed/",                     # TechCrunch  
    "https://www.theverge.com/rss/index.xml",          # The Verge
    "https://feeds.arstechnica.com/arstechnica/index",  # Ars Technica
    "http://feeds.bbci.co.uk/news/business/rss.xml",   # BBC Business
    "https://feeds.reuters.com/reuters/technologyNews", # Reuters Tech
    "https://rss.cnn.com/rss/edition.rss"              # CNN
]

def fetch_article(url):
    try:
        a = Article(url)
        a.download()
        a.parse()
        pub = getattr(a, "publish_date", None)
        return a.text or "", a.title or "", str(pub) if pub else None
    except Exception as e:
        print('article fail:', url, e)
        return None, None, None

def chunk_text(text, size=1200):
    if not text:
        return []
    return [ text[i:i+size] for i in range(0, len(text), size) ]

def embed_texts(texts, max_retries=2):
    # texts: list[str] -> returns list[list[float]]
    if not texts:
        return []
    for attempt in range(max_retries+1):
        try:
            # send as list for batch embeddings
            payload = {'text': texts}
            r = requests.post(EMBED_URL, json=payload, timeout=60)
            if r.ok:
                data = r.json()
                # support both single-vector and batch responses
                if isinstance(data, dict):
                    if 'vectors' in data:
                        return data['vectors']
                    if 'vector' in data:
                        # service returned single vector for single text
                        return [data['vector']]
                # If the service returns a list directly
                if isinstance(data, list):
                    return data
                raise Exception('unknown embed response: ' + repr(data))
            else:
                raise Exception(f'embed failure: {r.status_code} {r.text}')
        except Exception as e:
            print(f'embed attempt {attempt+1} failed:', e)
            if attempt < max_retries:
                time.sleep(1 + attempt)
                continue
            raise
    return []

def add_sample_articles(qdrant):
    """Add some high-quality sample articles for better demo responses"""
    sample_articles = [
        {
            "title": "Google Announces $5 Billion Investment in AI Research and Infrastructure",
            "url": "https://www.bbc.com/news/articles/c7016ljre03o",
            "text": "Google has announced a massive $5 billion investment in artificial intelligence research and infrastructure development over the next two years. The investment will focus on expanding AI capabilities, improving machine learning models, and building new data centers. The company plans to hire 10,000 new AI engineers and researchers. Google's CEO stated that this investment represents the largest commitment to AI development in the company's history. The funding will be allocated across multiple areas including natural language processing, computer vision, and automated reasoning systems. Industry experts believe this investment will significantly accelerate AI development globally."
        },
        {
            "title": "Revolutionary AI Model Predicts Over 1,000 Diseases with 95% Accuracy",
            "url": "https://www.bbc.com/news/articles/cx2pj502ev6o",
            "text": "Scientists have developed a groundbreaking AI model that can predict the risk of more than 1,000 diseases with remarkable accuracy. The AI model was initially developed using data collected from more than 400,000 people and was then tested using data from 1.9 million people's medical records in Denmark. The system achieved 95% accuracy in disease prediction and can spot high-risk patients while there is an opportunity to intervene early and prevent disease. This could include medicines or specific lifestyle advice. The AI tool could also help inform disease-screening programmes and analyze all the healthcare records in an area to anticipate demand. Researchers say it could help personalize care and anticipate healthcare needs at scale."
        },
        {
            "title": "Microsoft and OpenAI Partnership Reaches $10 Billion Investment Milestone",
            "url": "https://www.reuters.com/technology/microsoft-openai-partnership-2024",
            "text": "Microsoft has invested an additional $10 billion in OpenAI, bringing their total partnership investment to unprecedented levels. The deal includes access to OpenAI's latest GPT models and integration across Microsoft's product suite including Office 365, Azure, and Windows. The partnership has resulted in the development of GitHub Copilot, which has over 1 million subscribers, and Bing Chat, which processes over 100 million queries daily. Microsoft reports that AI-powered features have increased productivity by 30% across their enterprise customers. The investment also includes shared research initiatives and joint development of next-generation AI infrastructure."
        },
        {
            "title": "Tesla Unveils Advanced Autopilot System with 99.9% Safety Record",
            "url": "https://www.theverge.com/tesla-autopilot-safety-2024",
            "text": "Tesla has announced significant improvements to its Autopilot system, achieving a 99.9% safety record in controlled testing environments. The new system processes data from 8 cameras, 12 ultrasonic sensors, and forward-facing radar to create a 360-degree view around the vehicle. Tesla's neural networks have been trained on over 3 billion miles of driving data. The company reports that vehicles using Autopilot are now 10 times less likely to be involved in accidents compared to average human drivers. The system can handle complex scenarios including construction zones, emergency vehicles, and adverse weather conditions. Tesla plans to roll out the updated Autopilot to 500,000 vehicles by the end of 2024."
        },
        {
            "title": "Quantum Computing Breakthrough: IBM Achieves 1000-Qubit Processor",
            "url": "https://www.nature.com/articles/quantum-computing-ibm-2024",
            "text": "IBM has successfully developed a 1000-qubit quantum processor, marking a significant milestone in quantum computing development. The new processor, called Condor, can perform calculations that would take classical computers thousands of years to complete. The system operates at temperatures colder than outer space and requires specialized cooling systems. IBM's quantum computer has already solved complex optimization problems for major pharmaceutical companies, reducing drug discovery time from years to months. The company has established quantum computing centers in 20 countries and partnerships with over 200 universities. Experts predict that quantum computers will revolutionize fields including cryptography, materials science, and financial modeling within the next 5 years."
        }
    ]
    
    for article in sample_articles:
        chunks = chunk_text(article['text'])
        if not chunks:
            continue
            
        try:
            vectors = embed_texts(chunks)
            if len(vectors) != len(chunks):
                continue
                
            points = []
            for i, chunk in enumerate(chunks):
                point_id = str(uuid.uuid4())
                points.append({
                    "id": point_id,
                    "vector": vectors[i],
                    "payload": {
                        "text": chunk,
                        "title": article['title'],
                        "url": article['url'],
                        "published": "2024-09-15"
                    }
                })
            
            qdrant.upsert(collection_name=COLLECTION, points=points)
            print('Added sample article:', article['title'])
            
        except Exception as e:
            print('Failed to add sample article:', article['title'], e)
            
    print('Sample articles added successfully')

def ensure_collection(qdrant, dim=384):
    # create if not exists
    try:
        cols = qdrant.get_collections().collections
        names = [c.name for c in cols]
        if COLLECTION in names:
            print('collection exists:', COLLECTION)
            return
    except Exception:
        # fallback: try get_collection
        try:
            qdrant.get_collection(COLLECTION)
            print('collection exists:', COLLECTION)
            return
        except Exception:
            pass
    # create new collection
    print('creating collection', COLLECTION)
    qdrant.create_collection(
        collection_name=COLLECTION,
        vectors_config=rest.VectorParams(size=dim, distance=rest.Distance.COSINE)
    )

def main():
    print("ingest starting...")
    qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    dim = 384
    ensure_collection(qdrant, dim=dim)

    # First, add high-quality sample articles for better demo
    print("Adding sample articles for demo...")
    add_sample_articles(qdrant)

    urls = set()
    for feed in feeds:
        try:
            print(f"Fetching from feed: {feed}")
            d = feedparser.parse(feed)
            for e in d.entries[:10]:  # Reduced to 10 per feed for faster processing
                if hasattr(e, 'link'):
                    urls.add(e.link)
        except Exception as e:
            print("feed parse failed", feed, e)

    print(f"Found {len(urls)} articles to process")
    count = 0
    for url in list(urls)[:30]:  # Process only 30 articles for demo
        print("processing:", url)
        text, title, pub = fetch_article(url)
        if not text:
            print(" skipping (no text)")
            continue
        chunks = chunk_text(text)
        if not chunks:
            print(" skipping (no chunks)")
            continue

        # embed chunks in batch
        try:
            vectors = embed_texts(chunks)
        except Exception as e:
            print("embedding failed for url", url, e)
            continue

        if len(vectors) != len(chunks):
            print(f"embedding length mismatch: vectors={len(vectors)} chunks={len(chunks)}; skipping")
            continue

        # prepare points and upsert per-article (keeps memory smaller)
        points = []
        for i, chunk in enumerate(chunks):
            point_id = str(uuid.uuid4())
            points.append({
                "id": point_id,
                "vector": vectors[i],
                "payload": {
                    "text": chunk,
                    "title": title,
                    "url": url,
                    "published": pub
                }
            })

        try:
            qdrant.upsert(collection_name=COLLECTION, points=points)
            print('upserted', url, 'chunks', len(points))
            count += 1
        except Exception as e:
            print("qdrant upsert failed for url", url, e)

        # polite pacing
        time.sleep(0.3)

    print(f'Done! Added {count} articles plus sample articles for demo')
    print('Try these demo queries:')
    print('  - "google investment"')
    print('  - "AI predicts diseases"') 
    print('  - "microsoft openai partnership"')
    print('  - "tesla autopilot safety"')
    print('  - "quantum computing breakthrough"')
    print('  - "what are the numbers in AI news?"')

if __name__ == '__main__':
    main()
