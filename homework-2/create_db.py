import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "news.db")

conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS documents (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    title   TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT
)
""")

documents = [
    ("OpenAI launches GPT-5",
     "OpenAI, based in San Francisco, announced the release of GPT-5. CEO Sam Altman presented the model at a press conference in New York. Microsoft, a major investor, confirmed further collaboration.",
     "technology"),
    ("EU meets in Brussels",
     "European Commission president Ursula von der Leyen held talks in Brussels with French president Emmanuel Macron and German chancellor Olaf Scholz about the new AI regulation act.",
     "politics"),
    ("Tesla opens factory in Berlin",
     "Elon Musk visited the new Tesla Gigafactory in Berlin, Germany. He met with Brandenburg minister-president Dietmar Woidke and announced 5000 new jobs.",
     "business"),
    ("Apple acquires startup",
     "Apple Inc. acquired a London-based startup called DeepMind Vision for 500 million dollars. Apple CEO Tim Cook confirmed the deal in Cupertino, California.",
     "technology"),
    ("WHO warns about new virus",
     "The World Health Organization, headquartered in Geneva, issued a warning about a new respiratory virus detected in Beijing, China. WHO director Tedros Adhanom Ghebreyesus urged global preparedness.",
     "health"),
    ("Amazon expands in Prague",
     "Amazon Web Services opened a new data center in Prague, Czech Republic. Country manager Jana Novakova signed the agreement with Prague mayor Bohuslav Svoboda.",
     "business"),
    ("Spotify acquires podcast network",
     "Spotify, headquartered in Stockholm, Sweden, acquired the podcast network Wondery from Amazon. CEO Daniel Ek announced the deal would expand Spotify's presence in the US market.",
     "entertainment"),
    ("NASA launches Mars mission",
     "NASA launched the Artemis IV mission from Cape Canaveral, Florida. Administrator Bill Nelson and scientist Jennifer Eigenbrode attended the launch. The mission targets the Jezero Crater on Mars.",
     "science"),
]

cur.executemany(
    "INSERT INTO documents (title, content, category) VALUES (?, ?, ?)",
    documents
)

conn.commit()
conn.close()

print(f"Database created at: {db_path}")
print(f"Inserted {len(documents)} documents.")
