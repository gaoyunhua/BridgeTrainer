import torch
from training.dataset import BridgeDataset,ROLE_VOCAB,sample_to_tensor
from util.deal import *

#from training.dataset import BID_VOCAB
#INV_BID_VOCAB = {v: k for k, v in BID_VOCAB.items()}

import random


class Reasoning:
    def __init__(self, ai_module=None):
        self.ai_module = ai_module

    def encode_role(self, role):
        return torch.tensor([ROLE_VOCAB.get(role, 0)], dtype=torch.long)

    def encode_sequence(self, seq, vocab):
        return torch.tensor([vocab.get(item, 0) for item in seq], dtype=torch.long)

    def suggest_bid(self, reasoning_data):
        """
        Encode the input, call the model, and decode the output to a bid string.
        """
        #print(reasoning_data)
        if len(reasoning_data) == 0:
            #print("No reasoning data provided for suggest_play.")
            return None        
        #print(f'reasoning_data : {reasoning_data}')
        reasoning_tensor = sample_to_tensor(reasoning_data)
        #print(f'reasoning_tensor : {reasoning_tensor}')
        #print(f'reasoning_data : {reasoning_data}')
        if self.ai_module is not None:
            with torch.no_grad():
                output=self.ai_module(reasoning_tensor)
                #print(f'output : {output}')
                #print(f'reasoning_data : {reasoning_data}')
                #if output.dim() > 1:
                #    pred_idx = output.argmax(dim=-1)
                #else:
                #pred_idx = output.argmax()  
            if hasattr(self.ai_module, "decode_bid"):
                result = self.ai_module.decode_bid(output)
                #print(f'pred_idx : {pred_idx}')   
                #print(f'output : {output}')
                #print(f'reasoning_data : {reasoning_data}')
                #print(f'pred_idx : {pred_idx}')    
                #print(f'result : {result}')
                base_bid = Bridge_Nothing
                if isinstance(result, list) and len(result) > 1:
                    score = result[1]
                    base_bid = result[0]
                    #print (base_bid)
                    if score>TAKE_OVER_SCORE:
                        return base_bid['bid']
        return Bridge_Nothing                   






    def suggest_play(self, reasoning_data):
        """
        Encode the input, call the model, and decode the output to a bid string.
        """
        #print(reasoning_data)
        if len(reasoning_data) == 0:
            #print("No reasoning data provided for suggest_play.")
            return None        
        #print(f'reasoning_data : {reasoning_data}')
        reasoning_tensor = sample_to_tensor(reasoning_data)
        #print(f'reasoning_tensor : {reasoning_tensor}')
        #print(f'reasoning_data : {reasoning_data}')
        if self.ai_module is not None:
            with torch.no_grad():
                output=self.ai_module(reasoning_tensor)
                #print(f'output : {output}')
                #print(f'reasoning_data : {reasoning_data}')
                #if output.dim() > 1:
                #    pred_idx = output.argmax(dim=-1)
                #else:
                #pred_idx = output.argmax()  

            if hasattr(self.ai_module, "decode_play"):
                result = self.ai_module.decode_play(output)
                base_play = Bridge_Nothing
                if isinstance(result, list) and len(result) > 1:
                    score = result[1]
                    base_play = result[0]
                    if base_play!=Bridge_Nothing:
                        #print (base_play)
                        if score>TAKE_OVER_SCORE:
                            return base_play
        return Bridge_Nothing

    

