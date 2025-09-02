import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import numpy as np
import random
from collections import deque
import matplotlib.pyplot as plt
import math
 
# 1. Transformer Model Architecture
class BridgeBidTransformer(nn.Module):
    def __init__(self, num_bids, d_model=128, nhead=4, num_layers=3, dropout=0.1):
        super().__init__()
        self.d_model = d_model
                
                # Embedding layers
        self.bid_embedding = nn.Embedding(num_bids, d_model)
        self.card_embedding = nn.Embedding(52, d_model // 4)
        self.suit_embedding = nn.Embedding(4, d_model // 4)
        self.rank_embedding = nn.Embedding(13, d_model // 4)
                
                # Positional encoding
        self.pos_encoder = PositionalEncoding(d_model, dropout)
                
                # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
                    d_model, nhead, d_model*4, dropout, batch_first=True
                )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers)
                
                # Output heads
        self.policy_head = nn.Sequential(
        nn.Linear(d_model, d_model),
        nn.ReLU(),
        nn.LayerNorm(d_model),
        nn.Linear(d_model, num_bids)
                )
                
        self.value_head = nn.Sequential(
        nn.Linear(d_model, d_model),
        nn.ReLU(),
        nn.LayerNorm(d_model),
        nn.Linear(d_model, 1),
        nn.Tanh()
                )
        
        self.init_weights()
 
    def init_weights(self):
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)
        
    def forward(self, bid_history, hand, mask=None):
                # Embed bids
        bid_emb = self.bid_embedding(bid_history) * math.sqrt(self.d_model)
                
                # Create hand representation
        card_indices = torch.arange(52).repeat(hand.size(0), 1).to(hand.device)
        card_emb = self.card_embedding(card_indices)
        suit_emb = self.suit_embedding(card_indices // 13)
        rank_emb = self.rank_embedding(card_indices % 13)
        hand_emb = torch.cat([card_emb, suit_emb, rank_emb], dim=-1)
        hand_mask = hand.unsqueeze(-1)
        hand_emb = (hand_emb * hand_mask).sum(dim=1).unsqueeze(1)
            
                # Combine inputs
        transformer_input = torch.cat([bid_emb, hand_emb], dim=1)
        transformer_input = self.pos_encoder(transformer_input)
                
                # Transformer processing
        if mask is not None:
            src_mask = self.generate_square_subsequent_mask(transformer_input.size(1))
            output = self.transformer(
                            transformer_input,
            mask=src_mask.to(transformer_input.device),
                            src_key_padding_mask=mask
                        )
        else:
            output = self.transformer(transformer_input)
                    
            # Output heads
            policy_logits = self.policy_head(output[:, -1, :])
            value = self.value_head(output[:, -1, :])
            return policy_logits, value
        
    def generate_square_subsequent_mask(self, sz):
        return torch.triu(torch.ones(sz, sz) * float('-inf'))
 
# Positional Encoding
class PositionalEncoding(nn.Module):
    def __init__(self, d_model, dropout=0.1, max_len=100):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)
        self.register_buffer('pe', pe)
        
        def forward(self, x):
            x = x + self.pe[:, :x.size(1), :]
            return self.dropout(x)
 
# 2. Synthetic Data Generation
class SyntheticBridgeDataset(Dataset):
    def __init__(self, num_samples=100000, max_bids=20):
        self.num_samples = num_samples
        self.max_bids = max_bids
        self.num_bids = 38  # 35 bids + PASS + DBL + RD
        self.data = self.generate_data()
    
    def generate_hand(self):
        hand = torch.zeros(52)
        indices = random.sample(range(52), 13)
        hand[indices] = 1
        return hand
    
    def calculate_hcp(self, hand):
        # High Card Points calculation
        hcp = 0
        card_values = {0:4, 12:3, 11:2, 10:1}  # Ace, King, Queen, Jack
        for card_idx in torch.where(hand == 1)[0]:
                rank = card_idx % 13
                if rank in card_values:
                    hcp += card_values[rank]
        return hcp
    
    def rule_based_bid(self, hand, bidding_history):
        hcp = self.calculate_hcp(hand)
        suit_counts = [hand[i*13:(i+1)*13].sum() for i in range(4)]
        longest_suit = torch.argmax(torch.tensor(suit_counts))
        
        # Simplified bidding rules
        if len(bidding_history) == 0:  # Opening bid
            if hcp >= 15:
                return 1 + longest_suit  # 1C, 1D, 1H, 1S
            elif hcp >= 10:
                return 5  # 1NT
            else:
                return 0  # PASS
        else:
            # Very simplified response system
            last_bid = bidding_history[-1]
            if last_bid in [0, 37]:  # PASS or RD
                return 0  # PASS
            elif last_bid < 5:  # Major/minor suit bid
                if random.random() < 0.7:  # 70% chance to support
                    return last_bid + 1  # Raise
                else:
                    return 0  # PASS
            else:  # NT bid
                return 0 if random.random() < 0.5 else 36  # PASS or DBL
    
    def generate_data(self):
        data = []
        for _ in range(self.num_samples):
            # Generate random hands for all players
            hands = [self.generate_hand() for _ in range(4)]
            
            # Simulate bidding
            bidding_history = []
            current_player = 0
            
            for _ in range(self.max_bids):
                hand = hands[current_player]
                bid = self.rule_based_bid(hand, bidding_history)
                bidding_history.append(bid)
                
                # Store state and target
                bid_history = bidding_history.copy()
                # Pad sequence to max length
                if len(bid_history) < self.max_bids:
                    bid_history += [0] * (self.max_bids - len(bid_history))
                
                data.append({
                    'hand': hand,
'bid_history': torch.tensor(bid_history),
                    'target_bid': bid
                })
                
                # Rotate player
                current_player = (current_player + 1) % 4
                
                # End bidding if 3 passes after non-pass bid
                if len(bidding_history) >= 4 and bidding_history[-1] == 0:
                    if all(b == 0 for b in bidding_history[-3:]):
                        break
        return data
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        return self.data[idx]['hand'], self.data[idx]['bid_history'], self.data[idx]['target_bid']
 
# 3. Reinforcement Learning Environment
class BridgeBiddingEnv:
    def __init__(self, model=None):
        self.num_bids = 38
        self.max_bids = 20
        self.model = model
        self.reset()
    
    def reset(self):
        self.hands = [self.generate_hand() for _ in range(4)]
        self.bidding_history = []
        self.current_player = 0
        self.done = False
        return self.get_state()
    
    def generate_hand(self):
        hand = torch.zeros(52)
        indices = random.sample(range(52), 13)
        hand[indices] = 1
        return hand
    
    def step(self, bid):
        # Record bid    
        self.bidding_history.append(bid)
        
        # Check termination conditions
        if len(self.bidding_history) >= 4:
            last_four = self.bidding_history[-4:]
            if all(b == 0 for b in last_four[-3:]):  # Three passes
                self.done = True
        
        if len(self.bidding_history) >= self.max_bids:
            self.done = True
        
        # Rotate player
        self.current_player = (self.current_player + 1) % 4
        
        # Get next state
        next_state = self.get_state()
        
        # Calculate reward only at end of bidding
        reward = 0
        if self.done:
                reward = self.calculate_reward()
        
        return next_state, reward, self.done
    
    def get_state(self):
        # Pad bidding history
        bid_history = self.bidding_history.copy()
        if len(bid_history) < self.max_bids:
            bid_history += [0] * (self.max_bids - len(bid_history))
        return torch.tensor(bid_history), self.hands[self.current_player]
    
    def calculate_reward(self):
        # Simplified reward function - in practice, use double dummy solver
        # This calculates reward for the partnership (N-S vs E-W)
        declarer = self.determine_declarer()
        if declarer is None:  # All passed
            return 0
        
        # Partnership: 0=North, 1=East, 2=South, 3=West
        partnership = 0 if declarer in [0, 2] else 1  # NS=0, EW=1
        
        # Calculate HCP for both partnerships
        hcp_ns = self.calculate_hcp(self.hands[0]) + self.calculate_hcp(self.hands[2])
        hcp_ew = self.calculate_hcp(self.hands[1]) + self.calculate_hcp(self.hands[3])
        
        # Reward based on contract quality
        contract_bid = self.bidding_history[-4]  # Last non-pass bid
        level = (contract_bid - 1) // 5 + 1 if contract_bid > 0 else 0
        suit = (contract_bid - 1) % 5 if contract_bid > 0 else 4  # NT=4
        
        # Expected tricks based on HCP
        expected_tricks = 6 + (hcp_ns if partnership == 0 else hcp_ew) / 3
        
        # Reward = difference between contract level and expected tricks
        return level - expected_tricks
    
    def calculate_hcp(self, hand):
        # Same as in SyntheticDataset
        hcp = 0
        card_values = {0:4, 12:3, 11:2, 10:1}
        for card_idx in torch.where(hand == 1)[0]:
            rank = card_idx % 13
            if rank in card_values:
                hcp += card_values[rank]
        return hcp
    
    def determine_declarer(self):
        # Find last non-pass bid
        for i in range(len(self.bidding_history)-1, -1, -1):
            if self.bidding_history[i] != 0:
                # Declarer is the first player in the partnership who bid the suit
                suit = (self.bidding_history[i] - 1) % 5
                partnership = i % 2  # 0=NS, 1=EW
                for j in range(i % 4, i+1, 4):
                    if self.bidding_history[j] != 0 and (self.bidding_history[j] - 1) % 5 == suit:
                        return j % 4
        return None
 
# 4. Training Pipeline
def supervised_training():
    # Hyperparameters
    NUM_BIDS = 38
    BATCH_SIZE = 128
    EPOCHS = 10
    LR = 1e-4
    
    # Dataset and loader
    dataset = SyntheticBridgeDataset(num_samples=100000)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)