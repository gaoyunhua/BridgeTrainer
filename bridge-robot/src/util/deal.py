import random
from endplay.types import *
import endplay.config as config
from endplay import *
from typing import Optional, Union

config.use_unicode=False

TRAINING_MODE='' # bid_training open_training
ABNORMAL_FAILED_SCORE=4000

TAKE_OVER_SCORE = -1
TRAIN_ON_ROUND_INFO = False
SAVE_PLAY_RESULT = True
TRAIN_MODULE_ENABLE = True
DEFAULT_EPOCHS = 1


Bridge_Nothing = '  '
END_PLAY = Bridge_Nothing

CARD_DEFAULT = None
BID_DEFAULT = None

Initial_Player = Player(Player.north)

suits = [Denom(Denom.clubs).abbr, Denom(Denom.diamonds).abbr, Denom(Denom.hearts).abbr, Denom(Denom.spades).abbr]

SUIT_C = suits[Denom.clubs]
SUIT_D = suits[Denom.diamonds]
SUIT_H = suits[Denom.hearts]
SUIT_S = suits[Denom.spades]

SUIT_DICT = {rank:idx+1 for idx,rank in enumerate(suits)}
INV_SUIT_DICT = {v: k for k, v in SUIT_DICT .items()}
MAX_SUIT_VALUE = max(k for k in INV_SUIT_DICT)
MIN_SUIT_VALUE = min(k for k in INV_SUIT_DICT)


ranks_range = []
for rank in range(2,14): ranks_range.append(AlternateRank(rank).abbr)

RANK_DICT = {rank:idx+2 for idx,rank in enumerate(ranks_range)}
INV_RANK_DICT = {v: k for k, v in RANK_DICT .items()}
MAX_RANK_VALUE = max(k for k in INV_RANK_DICT)
MIN_RANK_VALUE = min(k for k in INV_RANK_DICT)

CARDS_TOTAL_NUM = len(suits)*len(ranks_range)

TRUMP_BID_SUIT_STR = Denom(Denom.nt).abbr

BID_PASS_STR = Penalty(1).abbr
BID_DOUBLE_STR = Penalty(2).abbr
BID_REDOUBLE_STR = Penalty(4).abbr

BID_PASS = PenaltyBid(Penalty(1))
BID_DOUBLE = PenaltyBid(Penalty(2))
BID_REDOUBLE = PenaltyBid(Penalty(4))


Double_Value = {}
Double_Value[BID_PASS_STR] = 1
Double_Value[BID_DOUBLE_STR] = 2
Double_Value[BID_REDOUBLE_STR] = 4
INV_Double_Value = {v: k for k, v in Double_Value.items()}
Special_Bits = [BID_PASS_STR,BID_DOUBLE_STR,BID_REDOUBLE_STR]


bit_range = range(1,8)
bit_suits = suits.copy()
bit_suits.append(TRUMP_BID_SUIT_STR)
Bit_Suits_Dict = {value:index+1 for index,value in enumerate(bit_suits)}
INV_Bit_Suits_Dict = {v: k for k, v in Bit_Suits_Dict.items()}


seat_order = [Player(Player.north).abbr, Player(Player.east).abbr, Player(Player.south).abbr, Player(Player.west).abbr]
North_ID = Player.north
East_ID = Player.east
South_ID = Player.south
West_ID = Player.west
first_dealer = seat_order[Player.north]

players = [seat for seat in Player.north.iter_from()]

VUL_TABLE = [
        Vul(0).to_lin,
        Vul(1).to_lin,
        Vul(2).to_lin,
        Vul(3).to_lin]


RESULT_VOCAB_STRINGS = [
                "Win",
                "Loss",
                "Draw",
                "Bad contract",
                "Bad bid",
                "Bad play",
                "Bad hand",
                "Bad dummy hand",
                "Bad bidding history",
                "Bad play history",
                "Biding",
                "Contract is Pass, no play sequence",
                "Playing Card",
                "Invalid declarer",
                "Invalid number of tricks",
                "Double not allowed",
                "Redouble not allowed",
                "Cannot double own side", 
                "Double not allowed after double and redouble",
                "Redouble only allowed after a double",
                "Redouble not allowed after redouble",
                "Bidding continued after three passes",
                "Unknown seat",
                "Card not in hand",
                "Card played more than once",
                "Wrong leader for trick expected",
                "did not follow suit in trick",
                "Expected 52 cards played",
                "Invalid result",
                "Illegal bid",
                "Play a invalid card",
                "Play start",
                "Discard",
                "Low level or suit bit",                
                "Double must be higher than previous non-pass bid",
                "Double not allowed as first bid",
                "ReDouble not allowed at first bid",
                ]



TRUMP_LEN_TO_HCP_RATE = 3.2 #Trump len to trick
TRICK_TO_HCP_RATE = (40.0/13)
LEN_TO_TRICK_RATE = (TRUMP_LEN_TO_HCP_RATE/TRICK_TO_HCP_RATE)
LEVEL_TO_HCP_RATE = 20/7.0 # 20hcp 1C and 40hcp 7NT
LEVEL_TO_DISTANCE = 5.0
HCP_TO_DISTANCE = LEVEL_TO_HCP_RATE/LEVEL_TO_DISTANCE


NEW_NT_HCP_ENCORAGE = 0.8*TRICK_TO_HCP_RATE
NEW_SUIT_HCP_ENCORAGE = 0.4*TRICK_TO_HCP_RATE
NEW_SUIT_LEN_ENCORAGE = 0.6*LEN_TO_TRICK_RATE
SUPPORT_NT_LEVEL_HCP_ENCORAGE = 0.5*TRICK_TO_HCP_RATE
SUPPORT_SUIT_LEVEL_HCP_ENCORAGE = 0.2*TRICK_TO_HCP_RATE
SUPPORT_SUIT_LEVEL_LEN_ENCORAGE = 0.3*LEN_TO_TRICK_RATE
OPEN_HCP_ESTIMATE  = 12.5

#LEVEL_ENCORAGE = 1.0
#DOUBLE_ENCORAGE = 2.0
#OPSITE_SUIT_ENCORAGE = -1.0


def deal_hands():
    return generate_deal()



def extend_list_to_fixed_length(lst, target_len, default_value):
    #print(f"Extending list {lst} to length {target_len} with default value '{default_value}'")

    if not isinstance(lst, list):
        raise ValueError("Expected lst to be a list")
    return lst[:target_len] + [default_value] * (target_len - len(lst))


def get_side(seat):
    return 0 if seat in ['North', 'South'] else 1

def get_follow_seat(seat, index=1):
    if seat in seat_order:
        follow_index = index + seat_order.index(seat)
        return seat_order[follow_index % 4]
    else: 
        return seat_order[North_ID]


def double_level(bid):
    if not isinstance(bid, str): return 1
    bid_lower=bid.lower()
    if bid_lower==BID_DOUBLE_STR: return 2
    if bid_lower==BID_REDOUBLE_STR: return 4
    bit_len = len(bid_lower)
    if bit_len<3: return 1
    if bid[2]!='x':  return 1
    if bit_len<4: return 2
    if bid[3]=='x': return 4
    return 1  

def bid_string(level,suit,double):
    bit_str = Bridge_Nothing
    if double == 2 : bit_str = "X"
    if double == 4 : bit_str = "XX"
    return f"{level}{suit}{bit_str}"

def bid_level(bit_str):
    if not isinstance(bit_str, str): return 0
    if len(bit_str)<2 : return 0
    bitc = bit_str[0]
    if bitc<'0' or bitc >'9': return 0
    return int(bitc)


def bid_double_level(bid,last_bid_level):
    double = double_level(bid)
    if double == 2: return last_bid_level+1
    return 0

def bid_re_double_level(bid,last_bid_level):
    double = double_level(bid)
    if double == 4: return last_bid_level+1
    return 0


def bid_distance(new_bid,last_bid):
    level_distance = new_bid.level - last_bid.level
    Denom_distance = last_bid.denom.value - new_bid.denom.value 
    if Denom_distance<0: 
        level_distance-=1
        Denom_distance+=5

    return level_distance * 5 + Denom_distance

def vuled(level, denom):
    if denom==Denom.nt: return level>2
    if denom==Denom.hearts and denom==Denom.spades: return level>3
    if denom==Denom.clubs and denom==Denom.diamonds: return level>3
    return False

def vuled_level(denom):
    if denom==Denom.nt: return 3
    if denom==Denom.hearts or denom==Denom.spades: return 4
    if denom==Denom.clubs or denom==Denom.diamonds: return 5
    return 0

def vuled_player(vul,player):
    if vul==Vul.none: return False    
    if vul==Vul.both: return True
    if player==Player.north or player==Player.south:
        if vul==Vul.ns: return True
    return False



def hcp_to_trick(suit_hcp,strain=TRUMP_BID_SUIT_STR):
    return (suit_hcp/TRICK_TO_HCP_RATE)


def bidding_of_contract(contract):
    return {'player':contract.declarer,'bid':Bid(contract.level,contract.denom)}


def show_bidding(bidding):
    show_text=""
    for bid in bidding:
        show_text = show_text +" " + bid["player"].abbr +"_" + str(bid["bid"])
    print(show_text)

def show_playing(playing):
    show_text=""
    for player in Initial_Player.iter_from():
        played_cards = playing[player]
        show_text = show_text + "\n " + player.abbr + ":"
        for card in played_cards:
            show_text = show_text + "_" + str(card)
    print(show_text)     

def show_contract_result(contract):
    print (f"\n<--contract:{str(contract)} ; Take:{contract.take}; Game result:{contract.result}; Game score:{contract.total_score}-->\n")
    


def convert_score_to_imp(score_diff):
    imp_table = [
        (20, 1), (50, 2), (90, 3), (130, 4), (170, 5), (220, 6), (270, 7),
        (320, 8), (370, 9), (430, 10), (500, 11), (600, 12), (750, 13),
        (900, 14), (1100, 15), (1300, 16), (1500, 17), (1750, 18),
        (2000, 19), (2250, 20), (2500, 21), (3000, 22), (3500, 23), (float('inf'), 24)
    ]

    abs_diff = abs(score_diff)
    for threshold, imp in imp_table:
        if abs_diff < threshold:
            return imp if score_diff >= 0 else -imp


ABNORMAL_FAILED_IMP=convert_score_to_imp(ABNORMAL_FAILED_SCORE)


if __name__ == '__main__':
    deal_hand = generate_deal()
    deal_hands = generate_deals(["","",""])    

    cur_hand1 = deal_hand.curhand.to_lin()
    cur_hand2 = deal_hand.curhand.to_pbn()
    cur_hand = deal_hand.to_json()
    cur_hand3 = deal_hand.to_LaTeX()
    cur_hand4 = deal_hand.to_hand()

    cur_hand5 = deal_hand.legal_moves()


    for i, card in enumerate(cur_hand5):
        print(i,card) 
    #cur_hand6 = deal_hand.curtrick()

#    for c_hand in deal_hands:
#        solver = analyse_all_starts(c_hand)

    #solver = analyse_all_starts(deal_hands)

    #solver1 = analyse_play(deal_hand,["S2"])
    deal_hand.trump = 2
    deal_hand.first = 2
    #for move in deal_hand.legal_moves:
    solver = deal_hand.legal_moves()
    print(solver)

    solver2 = solve_board(deal_hand)


    for solver in solver2:
        print(solver)


    for i in range(1,53):
        solver2 = solve_board(deal=deal_hand,target=1)
        score = 0
        card = None
        for n_card,n_score in solver2:
            if n_score>=score:
                score = n_score
                card = n_card
        deal_hand.play(card)
        print(str(card))
    #deal_hand.legal_moves

    solver2 = par(deal_hand,vul = 0, dealer= 1)
    for solver in solver2:
        print(solver)  

    #solver3 = analyse_start(deal_hand)

    #for i, card in enumerate(solver3):
    #print(solver3)     
    #solver = analyse_all_starts(deal_hands)
    #deal_hand = generate_deal()


