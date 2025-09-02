import torch
import ast
from util.deal import *

BASE_ROLE_IDX = North_ID

ROLE_VOCAB = {seat:idx+North_ID for idx,seat in enumerate(seat_order)}

BASE_VUL_IDX = BASE_ROLE_IDX+len(ROLE_VOCAB)

VUL_VOCAB = {vul:idx+1 for idx,vul in enumerate(VUL_TABLE)}

BASE_BID_IDX = BASE_VUL_IDX+len(VUL_VOCAB)
# Define bid_vocab as a module-level constant
BID_VOCAB = {special_bit: BASE_BID_IDX+idx for idx,special_bit in enumerate(Special_Bits)}

idx = BASE_BID_IDX+3
for level in bit_range:
    for suit in bit_suits:
        BID_VOCAB[f'{level}{suit}'] = idx
        idx += 1
        BID_VOCAB[f'{level}{suit}X'] = idx  # e.g., 1CX for double
        idx += 1
        BID_VOCAB[f'{level}{suit}XX'] = idx  # e.g., 1CXX for redouble
        idx += 1

BASE_CARD_IDX = BASE_BID_IDX+len(bit_range)*len(bit_suits)*len(Special_Bits)+len(Special_Bits)

idx = BASE_CARD_IDX
CARD_VOCAB = {}

for suit in suits:
    for rank in ranks_range:
        CARD_VOCAB[f'{rank}{suit}'] = idx
        idx += 1


BASE_RESULT_IDX = BASE_CARD_IDX+CARDS_TOTAL_NUM+10
idx = BASE_RESULT_IDX


RESULT_VOCAB = {RESULT_VOCAB_STRINGS[i_item]:i_item+BASE_RESULT_IDX for i_item in range(0,len(RESULT_VOCAB_STRINGS)-1)}


#[round,table,vul,play_role,bid_level,suit_level,suit,pass,deboule_redouble,score,result]


#Bit_Suits_Dict = {"C": 1, "D": 2, "H": 3, "S": 4, "N": 5}

BridgeWordVector = {}

PassValue = {}
PassValue['bit_level']=0
PassValue['double']=Double_Value[BID_PASS_STR] 
PassValue['Name'] = 'bit'   

BridgeWordVector[BID_PASS_STR]= PassValue

NothingValue = {}
BridgeWordVector[Bridge_Nothing]=NothingValue


for level in bit_range:
    for suit in Bit_Suits_Dict:
        i_suit = Bit_Suits_Dict[suit]
        for debouble_name in Double_Value:
            default_vector_value = {}
            default_vector_value['bit_level'] = level
            default_vector_value['suit'] = i_suit
            default_vector_value['double'] = Double_Value[debouble_name]
            default_vector_value['Name'] = 'bit'             
            BridgeWordVector[f'{level}{suit}{debouble_name}']=default_vector_value


for key in RESULT_VOCAB:
    default_vector_value = {}
    default_vector_value['result'] = RESULT_VOCAB[key] 
    default_vector_value['Name'] = 'result'       
    BridgeWordVector[key] = default_vector_value


for suit in SUIT_DICT:
    for rank in RANK_DICT:
        default_vector_value = {}
        default_vector_value['card'] = RANK_DICT[rank] 
        default_vector_value['suit'] = SUIT_DICT[suit]
        default_vector_value['Name'] = 'play'           
        BridgeWordVector[f'{rank}{suit}P'] = default_vector_value    

for key in VUL_VOCAB:
    default_vector_value = {}
    default_vector_value['vul'] = VUL_VOCAB[key]
    default_vector_value['Name'] = 'vul'     
    BridgeWordVector[key] = default_vector_value



for word in ROLE_VOCAB:
    default_vector_value = {}
    default_vector_value['role'] = ROLE_VOCAB[word] 
    default_vector_value['Name'] = 'role' 
    BridgeWordVector[word] = default_vector_value


INV_CARD_VOCAB = {v: k for k, v in CARD_VOCAB.items()}
INV_CARD_RANK = {v: k for k, v in enumerate(ranks_range, start=1)}
INV_BID_VOCAB = {v: k for k, v in BID_VOCAB.items()}
INV_ROLE_VOCAB = {v: k for k, v in ROLE_VOCAB.items()}
INV_RESULT_VOCAB = {v: k for k, v in RESULT_VOCAB .items()}


feature_names_pos_dict = {
'table': 0,
'round': 1,
'role': 2,
'vul': 3,
'bit_level': 4,
'card': 5,
'suit': 6,
'double': 7,
'result': 8,
'imp': 9
}
feature_names_dict = {v: k for k, v in feature_names_pos_dict.items()}

#print (BridgeWordVector)



class features():
    def __init__(self, data=None):
        self.set_zero()
        if data!=None:
            if isinstance(data,torch.Tensor):
                self.tensor = data
            if isinstance(data,str):
                self.add_word(data)
            if isinstance(data,dict):
                self.player = data.get('player',Bridge_Nothing)
                self.play_str = data.get('play',Bridge_Nothing)
                self.bid_str = data.get('bid',Bridge_Nothing)
                self.IMP = data.get('imp',0)
                self.result_str = data.get('result',Bridge_Nothing)

    def set_zero(self):
            self.table = 0
            self.round = 0
            self.role = 0
            self.vul = 0
            self.bit_level = 0
            self.card = 0
            self.suit = 0
            self.double = 0
            self.result = 0
            self.IMP = 0        

    @property
    def setting(self):
        pass

    @setting.setter
    def setting(self,input):
        #print(f"Input data: {input}")  # Debugging line to check input structure    
        if not isinstance(input, dict):
            #raise ValueError("Input must be a dictionary containing 'input' key with game data.")
            return None

        #total_round_num = 8
        #  
        self.player = input.get('play_role', Bridge_Nothing)
        round_num = input.get('round', 0)
        table_num = input.get('player_table_num', 0)
        vulnerable = input.get('vulnerable', 0)
        
        self.round = round_num
        self.table = table_num
        self.vul = vulnerable        

    @property
    def target(self):
        return {'imp':self.IMP,'result':self.result_str,'play':self.Playing,'bid':self.Bidding}
    @target.setter
    def target(self,value):
        if isinstance(value,dict):
            imp = value.get('imp', None)
            if imp == None: 
                score  = value.get('imp', 0)
                imp = convert_score_to_imp(score)
            self.IMP = imp

            self.result_str = value.get('result', Bridge_Nothing)

            playing = value.get('play', None) 
            if playing is not None:
                play_card = playing.get('play', None)
                if play_card is not None:
                    self.Playing = playing 

            bidding = value.get('bid', None)
            if bidding is not None:
                bid  = bidding.get('bid', None)
                if bid is not None:
                    self.Bidding = bidding



    @property
    def denom(self):
        suit = round(self.suit)
        if suit < 0 or suit >= len(Denom):
            return Denom(0)
        return Denom(suit)

    @denom.setter
    def denom(self, value):
        if isinstance(value, Denom):
            self.suit = value.value
    
    @property
    def rank(self):
        rank = round(self.card)
        if rank < 2 or rank >= len(AlternateRank)+2:
            return AlternateRank(2)
        return AlternateRank(rank)
    @rank.setter
    def rank(self, value):
        if isinstance(value, AlternateRank):
            self.card = value.value
        if isinstance(value, Rank):
            self.card = value.to_alternate().value


    @property
    def player(self):
        if self.role < 0: return Player(0) 
        if self.role > 3: return Player(3) 
        return Player(round(self.role)) 
    @player.setter
    def player(self,value):
        self.role = value.value

    
    @property
    def level(self):
        level = round(self.bit_level)
        if level < 0 or level > 7:
            return 0
        return level


    @property
    def penalty_Bid(self):
        if self.double == 2:
            return PenaltyBid(Penalty.doubled)
        elif self.double == 4:
            return PenaltyBid(Penalty.redoubled)
        elif self.double == 1: 
            return PenaltyBid(Penalty.passed)
        return None
    @penalty_Bid.setter
    def penalty_Bid(self, bid_value):
        if isinstance(bid_value, PenaltyBid):
            self.double = bid_value.penalty.value
            self.bit_level = 0
            self.suit = 0
            self.card = 0

    @property
    def contract_bid(self):
        level = self.level
        if level==0: return None
        return ContractBid(self.level,self.denom)
    @contract_bid.setter
    def contract_bid(self,bid_value):
        if isinstance(bid_value, ContractBid):
            self.bit_level = bid_value.level
            self.suit = bid_value.denom.value
            self.double = 1


    @property
    def play_bid(self):
        bid = self.penalty_Bid
        if bid is not None:
            if bid.penalty == Penalty.passed:
                contract_bid = self.contract_bid
                if contract_bid is not None:
                    return contract_bid
        return bid
            

    @play_bid.setter
    def play_bid(self, bid_value):
        if isinstance(bid_value, PenaltyBid):
            self.penalty_Bid = bid_value
        elif isinstance(bid_value, ContractBid):
            self.contract_bid = bid_value

    @property
    def Bidding(self):
        return {'player':self.player,'bid':self.play_bid}
    @Bidding.setter
    def Bidding(self,bid_value):
        if not isinstance(bid_value, dict):
            raise ValueError("Bid must be a dictionary with 'bid' key.")
        self.player = bid_value.get('player', None)
        self.play_bid = bid_value.get('bid', None)


    @property
    def Playing(self):
        return {'player':self.player,'play':self.play_card}
    @Playing.setter
    def Playing(self,play):
        if not isinstance(play, dict):
            raise ValueError("Bid must be a dictionary with 'bid' key.")
        self.player = play.get('player', None)
        self.play_card = play.get('play', None)


    @property
    def result_str(self):
        return INV_RESULT_VOCAB.get(round(self.result),Bridge_Nothing)
    @result_str.setter
    def result_str(self,value):
        self.result = RESULT_VOCAB.get(value ,0)


    @property
    def bid_str(self):
        bid = self.play_bid
        if isinstance(bid, Bid):
            return str(bid)
    @bid_str.setter
    def bid_str(self,bid):
        if isinstance(bid,str):
            self.contract_bid = Bid(bid)

    @property
    def play_str(self):
        return str(self.play_card)       
    @play_str.setter
    def play_str(self,card):
        if card!=Bridge_Nothing:
            self.play_card = Card(card)

    @property
    def play_card(self):
        if self.bit_level>0: return None
        if self.double>0: return None
        rank  = self.rank
        denom = self.denom
        
        if isinstance(denom, Denom) and isinstance(rank, AlternateRank):
            # Create a new Card instance with the given rank and suit
            return Card(rank=rank.to_standard(), suit=denom)  
        return Bridge_Nothing
    @play_card.setter
    def play_card(self,card):
        if isinstance(card,Card):
            self.rank = card.rank
            self.denom = card.suit


    def get_feauture(self,word,feature):
        if isinstance(word, str) and isinstance(feature, str):
            word_dict = BridgeWordVector.get(word,{})
            return word_dict.get(feature,0)

    def __lt__(self,other):
        if not isinstance(other, features): return False
        if self.double > 0 and other.double>0: # bid compare
            if other.bit_level==0: return True # pass

            if (self.role % 2) != (other.role % 2): # only double redouble on dif side
                if other.double == 2 and self.double == 1: return True
                if other.double == 4 and self.double == 2: return True
            else:
                if other.double == 2: return False
                if other.double == 4: return False

            if self.bit_level==other.bit_level: return self.suit<other.suit
            return self.bit_level<other.bit_level
            
        if self.card>0 and other.card>0 and self.suit==other.suit: return self.card<other.card #card compare
        return False

    def add_word(self,value):
        if isinstance(value, str):
            word_dict = BridgeWordVector.get(value,{})
            self.add_list([word_dict.get(name,0) for name in feature_names_dict.values()])

    def add_list(self,list_value):
        self.table= self.table+list_value[0]
        self.round = self.round+list_value[1]
        self.role = self.role+list_value[2]
        self.vul = self.role+list_value[3]
        self.bit_level = self.bit_level+list_value[4]
        self.card = self.card+list_value[5]
        self.suit = self.suit+list_value[6]
        self.double = self.double+list_value[7]
        self.result = self.result+list_value[8]
        self.IMP  = self.IMP+list_value[9]
        
    @property
    def valuelist(self):
        return [
        self.table,
        self.round,
        self.role,
        self.vul,
        self.bit_level,
        self.card,
        self.suit,
        self.double,
        self.result,
        self.IMP]
    @valuelist.setter
    def valuelist(self,value):
        self.table = value[0]
        self.round= value[1]
        self.role= value[2]
        self.vul= value[3]
        self.bit_level= value[4]
        self.card= value[5]
        self.suit= value[6]
        self.double= value[7]
        self.result= value[8]
        self.IMP = value[9]        

    @property
    def text(self):
        if self.card>0: 
            if self.double > 0: 
                return str(["P",self.play_str,self.player.abbr])
            else:
                return str(["C",self.play_str,self.player.abbr])
        if self.double>0: 
            return str(["B",self.bid_str,self.player.abbr])
        return self.title_text    
    @text.setter
    def text(self,value):
        self.set_zero()
        value_list = ast.literal_eval(value)
        ilen = len(value_list)
        if ilen==2:
            if value_list[0]=="P": 
                self.play_str=value_list[1]
                self.player = value_list[2]
                self.double = 1
            if value_list[0]=="C": 
                self.play_str=value_list[1]
                self.player = value_list[2]
                self.double = 0
            if value_list[0]=="B": 
                self.bid_str=value_list[1]
                self.player = value_list[2]
        else:
            self.title_text = value_list
    
    @property
    def title_text(self):
        return repr([self.round,self.table,self.vul,self.player.abbr,self.play_str,self.bid_str,self.result_str,self.IMP])
    @title_text.setter
    def title_text(self,value):
        if isinstance(value,str):
            value_list = ast.literal_eval(value)
        else: value_list =value
        self.round=value_list[0]
        self.table=value_list[1]
        self.player=value_list[2]
        self.play_str=value_list[3]
        self.bid_str=value_list[4]
        self.result=value_list[5]
        self.IMP=value_list[6]



    @property
    def tensor(self):
        return torch.tensor(self.valuelist, dtype=torch.long)
    @tensor.setter
    def tensor(self,tensor_value):
        self.valuelist = tensor_value.tolist()

