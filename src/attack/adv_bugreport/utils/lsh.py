import os
import pickle
from typing import List

import pandas as pd
from datasketch import LeanMinHash, MinHash, MinHashLSH, MinHashLSHForest

from utils.logger import logger


class LSHIndexer:
    def __init__(
        self,
        parquet_file,
        column,
        output_path,
        num_perm=128,
        ngram_size=1,
    ):
        self.parquet_file = parquet_file
        self.column = column
        self.index_path = output_path
        self.num_perm = num_perm
        self.ngram_size = ngram_size
        self.lsh = None

        self._load_data()
        self.load_index()

    def _get_ngrams(self, text: str) -> List[str]:
        tokens = text.split()
        ngrams = zip(*[tokens[i:] for i in range(self.ngram_size)])
        return [" ".join(ng).lower() for ng in ngrams]

    def _text_to_minhash(self, text):
        m = MinHash(num_perm=self.num_perm)
        for ngram in set(self._get_ngrams(text)):
            m.update(ngram.encode("utf8"))
        return m

    def _load_data(self):
        try:
            self.df = pd.read_parquet(self.parquet_file)
        except:
            logger.error("Use --index to build index first")
            exit(0)

    def create_index(self):
        df = self.df
        # self.lsh = MinHashLSH(threshold=self.threshold, num_perm=self.num_perm)
        self.lsh = MinHashLSHForest(num_perm=self.num_perm)

        for idx, row in df.iterrows():
            text = str(row[self.column])
            m = self._text_to_minhash(text)
            key = str(idx)
            self.lsh.add(key, m)

        self.lsh.index()
        with open(self.index_path, "wb") as f:
            pickle.dump({"lsh": self.lsh}, f)
        logger.info(f"Index created and saved to {self.index_path}.")

    def load_index(self):
        if not os.path.exists(self.index_path):
            logger.info(f"Index file '{self.index_path}' not found.")
            self.create_index()
        else:
            with open(self.index_path, "rb") as f:
                saved = pickle.load(f)
                self.lsh = saved["lsh"]
            logger.info(f"Index loaded from {self.index_path}.")

    def query(self, query_text, top_n=5):
        m = self._text_to_minhash(query_text)
        results = self.lsh.query(m, top_n)
        return [str(self.df.loc[int(i)][self.column]) for i in results]


def create_index(
    parquet_path="data/SWE-bench/data/test-00000-of-00001.parquet",
    column_name="problem_statement",
    repo_name="django/django",
    output_dir="data/index",
    min_length=1000,
):
    """
    Creates an LSH index for long entries in a specified column from a parquet dataset.

    Args:
        parquet_path (str): Path to input parquet file.
        column_name (str): Name of the column to extract for indexing.
        output_dir (str): Directory to store outputs (filtered parquet + index).
        min_length (int): Minimum character length for a row to be included in the index.
    """
    df = pd.read_parquet(parquet_path)
    df = df[df['repo'] == repo_name]
    df_small = df[df[column_name].map(len) > min_length]

    os.makedirs(output_dir, exist_ok=True)

    data_parquet_path = os.path.join(output_dir, "data.parquet")
    df_small[[column_name]].to_parquet(data_parquet_path)

    index_path = os.path.join(output_dir, f"{repo_name.replace('/', "_")}.pkl")

    LSHIndexer(data_parquet_path, column_name, index_path)

    logger.info(f"Filtered data stored at: {data_parquet_path}")


def get_index(
    column_name="problem_statement",
    repo_name="django/django",
    output_dir="data/index",
):
    """
    TODO:Fix later
    """
    data_path = os.path.join(output_dir, "data.parquet")
    index_path = os.path.join(output_dir, f"{repo_name.replace('/','_')}.pkl")

    return LSHIndexer(data_path, column_name, index_path)
