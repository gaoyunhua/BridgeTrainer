import torch
import torch.nn as nn
import torch.nn.functional as F
from training.transformer import Transformer
from training.feature import features
import math

# Create inverse mappings for decoding


class InputProjection(nn.Module):
    def __init__(self, input_dim, model_dim):
        super(InputProjection, self).__init__()
        self.projection = nn.Linear(input_dim, model_dim)
        
    def forward(self, x):
        # x: [seq_len, feature_dim]

        return self.projection(x)  # Output: [seq_len, model_dim]


class OutputProjection(nn.Module):
    def __init__(self, output_dim, model_dim):
        super(OutputProjection, self).__init__()
        self.outputRule = nn.Linear(model_dim, output_dim)

    def forward(self, x):
        # x: [batch_size, seq_len, model_dim]
        #print (x,x.shape)
        x = self.outputRule(x)         # [batch_size, seq_len, output_dim]
        #print (x,x.shape)
        x = x.mean(dim=1)              # [batch_size, output_dim]
        #print (x,x.shape)
        return x


class BridgeModel(nn.Module):
    """
    BridgeModel uses a Transformer to process play role, bidding sequence, and playing sequence,
    and outputs either a score or a rule check result.
    """


    def __init__(self, num_layers=2, d_model=128, num_heads=4, dff=256,
                 input_feature_dim=10, output_feature_dim=2, MaximumSquenceLen = 100, rate=0.1):
        
        super(BridgeModel, self).__init__()
        # Store or use these parameters as needed
        # Example:
        # self.embedding = nn.Embedding(input_vocab_size, d_model)
        # self.lstm = nn.LSTM(d_model, dff, num_layers, batch_first=True)
        # self.fc = nn.Linear(dff, target_vocab_size)
        # self.dropout = nn.Dropout(rate)
        # etc.
        self.model_path="bridge_model.pt"

        self.Bridge_Model = Transformer(
            num_layers, d_model, num_heads, dff, rate
        )
        #self.output_score = nn.Linear(d_model, 1)  # For score output
        #self.output_rule = nn.Linear(d_model, output_feature_dim)   # For rule check: OK/Fail

        self.Input = InputProjection(input_dim=input_feature_dim, model_dim=d_model)
        self.Output = OutputProjection(output_dim=output_feature_dim, model_dim=d_model)
        #self.output_rule = nn.Linear(d_model, output_feature_dim)   # For rule check: OK/Fail

        self.awaken()


    def __del__(self):
        self.hibernate()


    def forward(self, x, training=False, mask=None):
        """
        Accepts a data dict, converts to tensors, and runs the model.
        """

        # Assume all tensors are already correctly shaped and padded
        # x = sample_to_tensor(data)
        #print ('x: {x}')
        if not isinstance(x, torch.Tensor):
            return {}  # or raise an error if you prefer
#        if x.dim() == 1:
#            x = x.unsqueeze(0)
        #x = float(x.item().item())
        #print (x,x.shape)
        x = self.Input(x)

        #print (x,x.shape)
        x = self.Bridge_Model.encode(x, training=True, mask=None)
        #print (x,x.shape)
        #x = x.mean(dim=1)  # Pooling, or use [CLS] token if you have one

        #print(f"Forward called with x: {x}")
        #print (x,x.shape)
        return self.Output(x)

    def encode(self, x_feat, x_vocab, training=True, mask=None):
        # x_feat: [batch_size, seq_len, feature_size]
        # x_vocab: [batch_size, seq_len]

        feat_proj = self.input_projection(x_feat)  # → [batch, seq, d_model]
        vocab_embed = self.embedding(x_vocab) * math.sqrt(self.d_model)  # → [batch, seq, d_model]

        x = feat_proj + vocab_embed  # or torch.cat([feat_proj, vocab_embed], dim=-1) with adjustment

        return x


    def decode(self, x, training=False, mask=None):
        """
        Decode the output of the model.
        Args:
            x: Output tensor from the model
            training: Whether the model is in training mode
            mask: Optional mask for attention
        Returns:
            Dictionary with 'score' and 'rule_check'
        """
        #print(f"BridgeModel decode called with x: {x}")
        #print (x,x.shape)
        #result_tensor = self.output_rule(x)
        #print (x,x.shape)

        #print(f" result_tensor: {result_tensor}")

        return self.Output(x)


    def hibernate(self, path="bridge_model.pt"):
        """
        Save the model state to disk.
        Default path is 'bridge_model.pt' in the current directory.
        """
        self.model_path=path
        torch.save(self.state_dict(), self.model_path)

    def awaken(self, path="bridge_model.pt", map_location=None):
        """
        Load the model state from disk.
        Returns True if successful, False otherwise.
        """
        self.model_path = path
        try:
            self.load_state_dict(torch.load(self.model_path, map_location=map_location))
            return True
        except Exception as e:
            print(f"[BridgeModel] Failed to load model from {self.model_path}: {e}")
            return False

    def decode_play(self, play_tensor):
        """
        Decode a tensor of card indices to a list of card strings.
        Args:
            play_tensor: torch.Tensor of shape (N,) or (batch, N)
        Returns:
            List of card strings or list of lists for batch
        """
        if play_tensor.dim() > 1:
            #squeeze if it's >2D
            if play_tensor.dim() != 2:
                raise ValueError("bid_tensor must be 1D or 2D (batch size, sequence length)")   
            if play_tensor.size(0) == 1:
                play_tensor = play_tensor.squeeze(0)

        elif play_tensor.dim() == 1:
            if play_tensor.size(0) != 3:
                raise ValueError("bid_tensor must have shape (N,) or (batch, 3) where 3 is for suit, level, and double") 
        feature = features(play_tensor)
        return [feature.play_card,feature.IMP]   




    def decode_bid(self, bid_tensor):

        if bid_tensor.dim() > 1:
            #squeeze if it's >2D
            if bid_tensor.dim() != 2:
                raise ValueError("bid_tensor must be 1D or 2D (batch size, sequence length)")   
            if bid_tensor.size(0) == 1:
                bid_tensor = bid_tensor.squeeze(0)

        elif bid_tensor.dim() == 1:
            if bid_tensor.size(0) != 3:
                raise ValueError("bid_tensor must have shape (N,) or (batch, 3) where 3 is for suit, level, and double")    
        # Extract suit, level, and double features from the tensor
        # Assuming bid_tensor is of shape (N, 3) or (batch, N)
        feature = features(bid_tensor)
        return [feature.Bidding,feature.IMP]  


        




