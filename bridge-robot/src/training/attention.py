import numpy as np
import torch

class Attention:
    def __init__(self, input_dim, output_dim):
        self.input_dim = input_dim
        self.output_dim = output_dim

    def calculate_attention_scores(self, query, keys):
        """
        Calculate attention scores based on the query and keys.
        """
        scores = torch.matmul(query, keys.transpose(-2, -1))
        return scores

    def apply_attention(self, scores, values):
        """
        Apply the attention scores to the values to get the context vector.
        """
        attention_weights = self.softmax(scores)
        context_vector = attention_weights @ values
        return context_vector

    def softmax(self, x):
        """
        Compute softmax values for each set of scores in x using PyTorch.
        """
        return torch.softmax(x, dim=-1)
