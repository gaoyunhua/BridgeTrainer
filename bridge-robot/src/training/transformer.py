import torch
import torch.nn as nn
import math

class EncoderLayer(nn.Module):
    def __init__(self, d_model, num_heads, dff, rate=0.1):
        super(EncoderLayer, self).__init__()
        self.multi_head_attention = nn.MultiheadAttention(d_model, num_heads, dropout=rate, batch_first=False)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, dff),
            nn.ReLU(),
            nn.Linear(dff, d_model)
        )
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout1 = nn.Dropout(rate)
        self.dropout2 = nn.Dropout(rate)

    def forward(self, x):
        # x: [batch_size, seq_len, d_model] → transpose for MultiheadAttention
        x = x.transpose(0, 1)  # [seq_len, batch_size, d_model]

        attn_output, _ = self.multi_head_attention(x, x, x)
        attn_output = self.dropout1(attn_output)
        x = self.norm1(x + attn_output)

        ffn_output = self.ffn(x)
        ffn_output = self.dropout2(ffn_output)
        x = self.norm2(x + ffn_output)

        return x.transpose(0, 1)  # back to [batch_size, seq_len, d_model]








class Transformer(nn.Module):
    def __init__(self, num_layers, d_model, num_heads, dff, max_seq_len=512, rate=0.1):
        super(Transformer, self).__init__()
        self.d_model = d_model
        self.num_layers = num_layers

        # Positional encoding buffer
        pe = self.positional_encoding(max_seq_len, d_model)
        self.register_buffer("pos_embedding", pe)

        self.encoder_layers = nn.ModuleList([
            EncoderLayer(d_model, num_heads, dff, rate) for _ in range(num_layers)
        ])

    def encode(self, x,training=True, mask=None):
        # x: [batch_size, seq_len, d_model]
        seq_len = x.size(1)
        x = x + self.pos_embedding[:seq_len, :].unsqueeze(0)  # Add positional encoding

        for layer in self.encoder_layers:
            x = layer(x)
        return x

    def positional_encoding(self, position, d_model):
        angle_rads = self.get_angles(
            torch.arange(position).unsqueeze(1),
            torch.arange(d_model).unsqueeze(0),
            d_model
        )
        angle_rads[:, 0::2] = torch.sin(angle_rads[:, 0::2])
        angle_rads[:, 1::2] = torch.cos(angle_rads[:, 1::2])
        return angle_rads

    def get_angles(self, pos, i, d_model):
        angle_rates = 1 / torch.pow(10000, (2 * (i // 2)) / d_model)
        return pos * angle_rates
