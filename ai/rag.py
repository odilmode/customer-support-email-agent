import chromadb
from sentence_transformers import SentenceTransformer
import openai
import os
from typing import List, Optional

class RAGSystem:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.client = chromadb.PersistentClient(path=os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db"))
        self.collection = self.client.get_or_create_collection(
            name="knowledge_base",
            metadata={"hnsw:space": "cosine"}
        )
        openai.api_key = os.getenv("OPENAI_API_KEY")
        
        # Initialize with some sample knowledge base
        self._initialize_knowledge_base()
    
    def _initialize_knowledge_base(self):
        """Initialize with sample FAQ data"""
        sample_docs = [
            {
                "id": "faq_1",
                "content": "To track your order, log into your account and go to Order History. You can also use the tracking link sent to your email.",
                "metadata": {"topic": "order_tracking"}
            },
            {
                "id": "faq_2", 
                "content": "We accept all major credit cards, PayPal, and Apple Pay. Payment is processed securely at checkout.",
                "metadata": {"topic": "payment_methods"}
            },
            {
                "id": "faq_3",
                "content": "Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days. Free shipping on orders over $50.",
                "metadata": {"topic": "shipping"}
            },
            {
                "id": "faq_4",
                "content": "You can return items within 30 days of purchase. Items must be unused and in original packaging.",
                "metadata": {"topic": "returns"}
            }
        ]
        
        # Check if collection is empty
        if self.collection.count() == 0:
            documents = [doc["content"] for doc in sample_docs]
            ids = [doc["id"] for doc in sample_docs]
            metadatas = [doc["metadata"] for doc in sample_docs]
            
            self.collection.add(
                documents=documents,
                ids=ids,
                metadatas=metadatas
            )
    
    def add_document(self, doc_id: str, content: str, metadata: dict = None):
        """Add a new document to the knowledge base"""
        self.collection.add(
            documents=[content],
            ids=[doc_id],
            metadatas=[metadata or {}]
        )
    
    def search_knowledge_base(self, query: str, n_results: int = 3) -> List[dict]:
        """Search for relevant documents"""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        return [
            {
                "content": doc,
                "metadata": meta,
                "id": doc_id
            }
            for doc, meta, doc_id in zip(
                results["documents"][0],
                results["metadatas"][0], 
                results["ids"][0]
            )
        ]
    
    def generate_answer(self, question: str) -> Optional[str]:
        """Generate answer using RAG approach"""
        # Search for relevant documents
        relevant_docs = self.search_knowledge_base(question)
        
        if not relevant_docs:
            return None
        
        # Create context from relevant documents
        context = "\n".join([doc["content"] for doc in relevant_docs])
        
        prompt = f"""
        Based on the following knowledge base information, answer the customer's question.
        If the information is not sufficient to answer the question, respond with "I don't have enough information to answer that question."
        
        Knowledge Base:
        {context}
        
        Customer Question: {question}
        
        Answer:
        """
        
        try:
            response = openai.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful customer support assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.3
            )
            
            answer = response.choices[0].message.content.strip()
            
            # Check if the AI couldn't answer
            if "don't have enough information" in answer.lower():
                return None
                
            return answer
            
        except Exception as e:
            print(f"Error generating answer: {e}")
            return None
