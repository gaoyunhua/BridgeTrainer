import torch
import torch.nn as nn  # Import nn module for neural network components
import torch.nn.functional as F
from util.deal import *

# Define role vocab as a module-level constant, including table numbers if needed
from training.feature import *



def sample_to_tensor(sample):
    #print(f"sample data: {sample}")  # Debugging line to check sample structure
    if not isinstance(sample, dict):
        #raise ValueError("Sample must be a dictionary containing 'input' key with game data.")
        return None 
    input= sample['input']
    #print(f"input data: {input}")  # Debugging line to check input structure    
    return input_to_tensor(input)



def input_setting_to_feature(input):
    """
    Convert a sample dict to tensors for model input (excluding output/target).
    """
    #print(f"Input data: {input}")  # Debugging line to check input structure    
    if not isinstance(input, dict):
        #raise ValueError("Input must be a dictionary containing 'input' key with game data.")
        return None
    
    input_feature = features()
    input_feature.setting = input

    return input_feature



def input_to_tensor(input):
    """
    Convert a sample dict to tensors for model input (excluding output/target).
    """
    #print(f"Input data: {input}")  # Debugging line to check input structure    
    if not isinstance(input, dict):
        #raise ValueError("Input must be a dictionary containing 'input' key with game data.")
        return None

    bidding_history = input['bidding_sequence']
    play_history = input['playing_sequence']
    hand = input.get('hand', [])
    dummy_hand = input.get('dummy_hand', [])

    return_tensor = []

    if len(hand)>0: return_tensor.append(bridge_squence_hand_to_vectors(hand, input,input.get('play_role', Bridge_Nothing)))
    if len(dummy_hand)>0: 
        return_tensor.append(bridge_squence_hand_to_vectors(dummy_hand, input,input.get('dummy_role', Bridge_Nothing)))
    if len(bidding_history)>0: return_tensor.append(bridge_squence_bids_to_vector(bidding_history, input))
    play_squence = merge_play_squence(play_history)
    if len(play_squence)>0: return_tensor.append(bridge_squence_plays_to_vector(play_squence, input))

    return_tensor = torch.cat(return_tensor,dim=0)
    #print(f"return_tensor: {return_tensor}")
    return return_tensor.float()

def bridge_squence_hand_to_vectors(hand,input,player=Bridge_Nothing):
    """
    Convert a sequence of bids to a tensor representation.
    """
    if not isinstance(hand, Hand) :
        raise ValueError("Sequence must be a list of bids.")
    # Convert each bid in the sequence to its vector representation
    input_feature = features()
    input_feature.setting = input
    input_feature.player=player

    return_tensors = []
    for card in hand:
        input_feature.play_card = card
        return_tensors.append(input_feature.tensor)
    # Stack the vectors into a single tensor
    return torch.stack(return_tensors, dim=0)


def bridge_squence_bids_to_vector(sequence,input):
    """
    Convert a sequence of bids to a tensor representation.
    """
    if not isinstance(sequence, list):
        raise ValueError("Sequence must be a list of bids.")
    if len(sequence)<=0 : 
        raise ValueError("Sequence len need.")
    # Convert each bid in the sequence to its vector representation
    input_feature = features()
    input_feature.setting = input

    vectors = [new_bid_feature(bid,input_feature) for bid in sequence]
    
    # Stack the vectors into a single tensor
    return torch.stack(vectors, dim=0)

def new_bid_feature(bid,base_setting):
    if isinstance(bid, dict):
        base_setting.Bidding = bid
    return base_setting.tensor


def new_play_vector(play,base_setting):
    if isinstance(play, dict):
        base_setting.Playing = play
    return base_setting.tensor

def merge_play_squence(sequence):
    round = 0
    card_leaders = sequence.get('Leader', None)
    play_squence = []
    if card_leaders ==None: return play_squence

    total_round = len(card_leaders)

    while round<total_round:
        player = card_leaders[round]
        for play_role  in player.iter_from():
            cardlist = sequence.get(play_role, None)
            if len(cardlist)<round+1: break
            card = cardlist[round]
            play = {'player': player, 'play': card}
            play_squence.append(play)
            player = player.next()
            # If we have looped back to the declarer, increment the round
            # to avoid infinite loop in case of incomplete data
        round = round + 1
    return play_squence


def bridge_squence_plays_to_vector(sequence,input):
    """
    Convert a sequence of bids to a tensor representation.
    """
    if not isinstance(sequence, list):
        raise ValueError("Sequence must be a list of bids.")
    input_feature = features()
    input_feature.setting = input
    
    #play_squence.reverse()  # Reverse to maintain the order of play
    # Convert each bid in the sequence to its vector representation
    vectors = [new_play_vector(play,input_feature) for play in sequence]
    
    # Stack the vectors into a single tensor
    return torch.stack(vectors, dim=0)


def output_to_tensor(target,input):
    target_features = input_setting_to_feature(input)
    target_features.target = target
    return target_features.tensor.float()



class BridgeDataset(torch.utils.data.Dataset):
    def __init__(self, data=None):
        if data is None:
            self.data = []
        else:
            if not isinstance(data, list):
                raise ValueError("Data must be a list of (input, output) tuples.")
            for sample in data:
                if not isinstance(sample, dict) or 'input' not in sample or 'output' not in sample:
                    raise ValueError("Each sample must be a dictionary with 'input' and 'output' keys.")
            self.data = self.append(data)  # list of (input, output) tuples
        
        self.filename = "training_data.txt"
        self.fwr = open(self.filename, 'a')


    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        sample = self.data[idx]
        return sample
    
    def clear(self):   
        self.data = []
    
    def append(self, sample,save_to_file = False):
        """
        Append a new sample to the dataset.
        """

        #print(f"Appending sample: {sample}")
        if not isinstance(sample, dict):
            raise ValueError("Data must be a dict.")

        input_data = sample.get('input')
        target_data = sample.get('output')


        # Convert input and output to tensors
        input_tensor = input_to_tensor(input_data)  # Ensure input is a 2D tensor
        target_tensor = output_to_tensor(target_data,input_data)
        #print("\n",input_tensor.shape,"\n", input_tensor)
        #print("\n",target_tensor.shape,"\n", target_tensor)
        #print(target_data)   
        #      
        if not save_to_file:  
            iDict = {'input': input_tensor, 'output': target_tensor}
            #print(f"Appending item: {iDict}")
            self.data.append(iDict)

        else:  
            str_lines = [features(target_tensor).title_text]
            str_lines.append("\n")
            #self.fwr.writelines(features(target_tensor).title_text)
            for i_tensor in input_tensor:
                str_lines.append(features(i_tensor).text)
                str_lines.append("\n")

            self.fwr.writelines(str_lines)


    def show_tensor(self, train_tensor):
        """ Display the tensor in a readable format.
        """
        target_tesnor = train_tensor.get('output', None)
        Input_tensor = train_tensor.get('input', None)

        if target_tesnor is not None:
            print(f"Target Tensor: {features(target_tesnor).title_text}")
        if Input_tensor is not None:
            for i_tensor in Input_tensor:
                print(features(i_tensor).title_text)

    def backward_data_score(self,score=0,round_num=1,play_side=Bridge_Nothing,level=1,opposite_side=False,partner=False):
        #play_side : declarer side 1, defender side 0
        if score==0:
            return
        play_id=0
        if play_side in ROLE_VOCAB:
            play_id=ROLE_VOCAB[play_side]


        if play_id == North_ID or play_id == South_ID:
            play1 = North_ID
            play2 = South_ID   
            play3 = West_ID
            play4 = East_ID
        else:
            play1 = West_ID
            play2 = East_ID
            play3 = North_ID
            play4 = South_ID      
        #print(self.data)
        level_backward = 0

        for odata in self.data[::-1]:
            if level_backward>=level and level>0: break
            
            if 'input' in odata:
                input = odata['input']
                features_input = features(input[0])
                iround = features_input.round
                #print(input)       
                if round_num==0 or iround == round_num:
                        level_backward += 1
                        play = features_input.role

                        #print(f"{iround},{play},{play_side},{input[19].item()}")
                        #print(odata['output'])
                        output = odata['output']
                        #print (output)
                        if (play == play1 or play == play2) and partner:
                            #print(odata,score)
                            output[feature_names_pos_dict['imp']] = 1.0*score/level_backward
                        if (play == play3 or play == play4) and  opposite_side :   
                            output[feature_names_pos_dict['imp']] = -1.0*score/level_backward           
                        #print (output)
            #self.show_tensor(odata)
        #print(self.data)







    
