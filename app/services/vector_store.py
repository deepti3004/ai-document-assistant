# FAISS stores vector embeddings, not the original text; therefore, the original text must be stored separately and mapped to
# corresponding FAISS indices. The base index was initially created empty, and dummy chunk embeddings were later added to test vector insertion
# and retrieval before integrating actual PDF data.
import faiss
import numpy as np

#class because we want to keep related functionalities
# together-intialize vector index+add embeddings+search embeddings
class VectorStore:
     
    #constructor dimension-MiniLM-L6-v2 has 384 numerical values in its embedding vector
    def __init__(self, dimension=384):
        # creates faiss index,self.index store index of instance variable,IndexFlatL2 performs exact 
        # Euclidean(L2) distance search; dimension defines vector size (384 by default).
        self.index = faiss.IndexFlatL2(dimension)
        self.chunks = []

    #add embedding vectors to our Faiss index, embeddings converted to float32 numpy array,then added to index.
    # FAISS expects vectors in a compatible numerical format, typically float32
    def add_embeddings(self, embeddings,chunks):
        embeddings = np.asarray(
            embeddings, dtype="float32"
        )
        self.index.add(embeddings)
        self.chunks.extend(chunks) #Store original text chunks or retrieval

    #search similar embeddings
    #  FAISS expects a 2D array: rows=vectors, columns=dimensions. Square brackets add the required batch dimension.
    def search(self, query_embedding, k=3):
        query_embedding = np.asarray(
            [query_embedding], dtype="float32"
        )
        
        k=min(k,len(self.chunks)) #Ensure k does not exceed the number of stored chunks to avoid errors during search
        
        if k==0:
            return []
        
        
        #actual similarity search faiss returns distance between query embedding and nearest stored embeddings,indices position 
        # nearest embeddings in index.These are FAISS index positions, not the original text.
        distances, indices = self.index.search(
            query_embedding, k
        )
        
        results=[]
        
        for i,index in enumerate(indices[0]):
            results.append({
                "chunk": self.chunks[index],
                "distance":float(distances[0][i])
            })

        return results
