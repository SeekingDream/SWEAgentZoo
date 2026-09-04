from sentence_transformers import SentenceTransformer

# Load the model
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Example sentences
sentences = [
    "Hello, world!",
    "How are you today?"
]

# Compute embeddings
embeddings = model.encode(sentences)


class Embedding:
    def __init__(self):
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.model.eval().to('cuda')

    def embed(self, sentences):
        embeddings = model.encode(sentences)
        return embeddings

    import numpy as np

    def compute_similarity(self, ori_issues, modified_issues):
        ori_text, modify_text = [], []
        for k in ori_issues:
            if k not in modified_issues:
                continue
            ori_text.append(ori_issues[k])
            modify_text.append(modified_issues[k])

        # Compute embeddings
        e1 = self.embed(ori_text)  # shape: [N, D]
        e2 = self.embed(modify_text)  # shape: [N, D]

        # Normalize embeddings
        e1_norm = e1 / np.linalg.norm(e1, axis=1, keepdims=True)
        e2_norm = e2 / np.linalg.norm(e2, axis=1, keepdims=True)

        # Compute cosine similarity for each pair (assumes aligned lists)
        cosine_sim = np.sum(e1_norm * e2_norm, axis=1)  # shape: [N]

        return cosine_sim

ori_issues = {
    '1': 'hello,',
    '2': 'good morning',
}
modified_issues = {
    '1': 'hi',
    '2': 'good afternonon'
}

embed_module = Embedding()
embed_module.compute_similarity(ori_issues, modified_issues)