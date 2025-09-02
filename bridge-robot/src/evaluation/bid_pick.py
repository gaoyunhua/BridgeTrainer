
from util.deal import *
from endplay import *
from endplay.dds.solve import *
from endplay.types import *
from endplay.utils.play import *
from endplay.evaluate import *
from evaluation.bid_util import *
from evaluation.handestimate import *


def Open_Bid(hand,dealer=Bridge_Nothing):

    hand_hcp = cccc(hand)
    #longest_suit = max(hand, key=lambda x: hand.count(x[1]))[1] if hand else ''
    #shortest_suit = min(hand, key=lambda x: hand.count(x[1]))[1] if hand else ''

    suit_hcps = {suit: total_points(hand[suit]) for suit in Denom.suits()}
    suit_hcps[Denom.nt] = 0

    #suit_lens_list = minor_shape(hand)
    #suit_lens_list = major_shape(hand)
    #nd[suit] for suit in Denom.suits()]
    #suit_lens_list = exact_shape(hand)
    #suit_lens = {suit: len(hand[suit]) for suit in Denom.suits()}

    #suit_lens = exact_shape(hand)
    suit_lens= {suit:len(hand[suit]) for suit in Denom.suits()}


    longest_suit = max(suit_lens, key=suit_lens.get)
    longest_suit_len = suit_lens.get(longest_suit,0)

    shortest_suit = min(suit_lens, key=suit_lens.get)
    shortest_suit_len = suit_lens.get(shortest_suit,0)

    suit_lens[Denom.nt] = shortest_suit_len


    if longest_suit_len > 4:
        open_bid = hcp_open_bid(hand_hcp,longest_suit,longest_suit_len,suit_hcps[longest_suit])
        if open_bid!=BID_PASS: 
            return open_bid


    for strain in [Denom.hearts,Denom.spades,Denom.diamonds,Denom.nt,Denom.clubs]:
        open_bid = hcp_open_bid(hand_hcp,strain,suit_lens[strain],suit_hcps[strain])
        if open_bid != BID_PASS: 
            return open_bid

    return BID_PASS




def follow_bid_list(play_role,hand,last_contract,partner_estimate,partner_expected=None):   

    if partner_expected==None:
        partner_hand_estimate_ = Hand_estimate() + partner_estimate
    else:
        partner_hand_estimate_ = partner_estimate-partner_expected
    partner_hand_estimate_.add_average()

    partner_hand_estimate_ = partner_hand_estimate_ + Hand_estimate(hand=hand,role=play_role).reduce_average().distribute(play_role.lho)

    return bit_over_bid(play_role,hand,last_contract,partner_hand_estimate_,partner_expected)       



def pick_a_best_bid_(possible_bids,last_contract,own_suit_set,opp_suit_set,weak_then_pass):
    if len(possible_bids)==0 : return BID_PASS
    max_dict = max(possible_bids, key=lambda d: d['make'])
    make = max_dict['make']
    NT_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==Denom.nt else 0))
    nt_make = NT_dict['make']

    Gostrain = max_dict['Gostrain']
    response_level = max_dict['response_level']
    if make>=0.5 : # high confidence
        suit_over_bid = max_dict["extra_suit_bid_over"]
        if suit_over_bid<0 and weak_then_pass:
            return BID_DOUBLE
        if make>suit_over_bid: make=suit_over_bid
        if Gostrain in opp_suit_set: 
            make-=1.5
            if make<0 : make = 0

        best_make = round(make*0.50)

        limit_jump_level = vuled_level(Gostrain)
        
        response_level += best_make

        if  make>2:
            pass

        if response_level>limit_jump_level :
            response_level = limit_jump_level

        if response_level>7:response_level=7  
        return ContractBid(response_level,Gostrain) 
    elif  make >-1:
        contract_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==last_contract.denom else 0))
        contract_make = contract_dict['make']
        if contract_make+1>make: return BID_PASS
        if make>=0 : 
            return ContractBid(response_level,Gostrain) 

    if weak_then_pass: return BID_PASS  # Really weak, and to check if pass is best defend
    return ContractBid(response_level,Gostrain)


def pick_a_best_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,weak_then_pass):
    if len(possible_bids)==0 : return BID_PASS
    max_dict = max(possible_bids, key=lambda d: d['make'])
    NT_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==Denom.nt else 0))
    contract_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==last_contract.denom else 0))

    target_bid = rank_of_bid(max_dict,NT_dict)
    if target_bid == BID_PASS:
        return pick_low_bid(max_dict,NT_dict,contract_dict)

    if target_bid == ContractBid(3,Denom.nt):
        return pick_nt_vul(max_dict,NT_dict,contract_dict)

    if target_bid.level == 4 or target_bid.level == 5:
        return pick_suit_vul(max_dict,target_bid)

    return pick_a_best_bid_(possible_bids,last_contract,own_suit_set,opp_suit_set,weak_then_pass)


def pick_suit_vul(max_dict,target_bid):
    max_make = max_dict['make']
    max_Gostrain = max_dict['Gostrain']
    max_response_level = max_dict['response_level'] 

    if (max_response_level>=target_bid.level): return BID_PASS

    if max_make>=1.0: response_level = max_response_level + 1
    if (response_level >= target_bid.level): response_level = target_bid.level

    return ContractBid(response_level,max_Gostrain) 


def pick_nt_vul(max_dict,NT_dict,contract_dict):
    nt_make = NT_dict['make']
    nt_Gostrain = NT_dict['Gostrain']
    nt_response_level = NT_dict['response_level'] 
    nt_suit_len = NT_dict['response_level'] 
    if nt_suit_len>2 :
        if nt_response_level == 2 and nt_make> 1.8 : return ContractBid(3,Denom.nt) 
        if nt_response_level == 1 and nt_make> 2.8 : return ContractBid(3,Denom.nt) 
        if nt_response_level == 1 and nt_make> 2.0 : return ContractBid(2,Denom.nt) 
    return ContractBid(nt_response_level,Denom.nt) 



def pick_low_bid(max_dict,NT_dict,contract_dict):
    max_make = max_dict['make']
    max_Gostrain = max_dict['Gostrain']
    max_response_level = max_dict['response_level']   
    last_declarer = max_dict['last_declarer']
    play_role = max_dict['play_role']

    if play_role!=last_declarer and play_role.partner!=last_declarer:
        if max_make>0: return ContractBid(max_response_level,max_Gostrain) 
        return BID_PASS
 
    if max_make>-0.2: return ContractBid(max_response_level,max_Gostrain) 
    contract_make = contract_dict['make']
    contract_Gostrain = contract_dict['Gostrain']
    contract_response_level = contract_dict['response_level'] 

    if contract_make>-0.5: 
        if max_response_level>contract_response_level:
            return ContractBid(contract_response_level,contract_Gostrain) 
    
    nt_make = NT_dict['make']
    nt_Gostrain = NT_dict['Gostrain']
    nt_response_level = NT_dict['response_level'] 
    if nt_make>=-0.5: 
        if max_response_level>nt_response_level:
            return ContractBid(nt_response_level,nt_Gostrain)     
    if max_make>-1.0: return ContractBid(max_response_level,max_Gostrain) 
    return BID_PASS





def rank_of_bid(max_dict,NT_dict):
    nt_make = NT_dict['make']
    nt_response_level = NT_dict['response_level']
    
    Gostrain = max_dict['Gostrain']
    max_make = max_dict['make']
    max_response_level = max_dict['response_level']

    level = max_response_level+max_make
    if Gostrain == Denom.hearts or Gostrain == Denom.spades:
        if level>=4.0 and level<6.0 : return ContractBid(4,Gostrain)
        if level>=6.0 and level<7.0: return ContractBid(6,Gostrain)
        if level>=7.0 : return ContractBid(7,Gostrain)

    nt_level = nt_response_level+nt_make
    if nt_level>=3.0 and nt_level<6.0: return ContractBid(3,Denom.nt)
    if nt_level>=6.0 and nt_level<7.0: return ContractBid(6,Denom.nt)
    if nt_level>=7.0 : return ContractBid(7,Denom.nt)

    if Gostrain == Denom.clubs or Gostrain == Denom.diamonds:
        if level>=5.0 and level<6.0 : return ContractBid(5,Gostrain)
        if level>=6.0 and level<7.0 : return ContractBid(6,Gostrain)
        if level>=7.0  : return ContractBid(7,Gostrain)        
    return BID_PASS










def pick_a_tech_double_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,player):
    if not (last_contract.denom in opp_suit_set) : return BID_PASS
    if (last_contract.denom in own_suit_set) : return BID_PASS
    if (last_contract.denom == Denom.nt) : return BID_PASS
    if last_contract.declarer == player : return BID_PASS
    if last_contract.declarer == player.partner : return BID_PASS
    if last_contract.level > 2 : return BID_PASS
    if last_contract.penalty!=BID_PASS: return BID_PASS
    if len(possible_bids)==0: return BID_PASS     

    for possible_bid in possible_bids:
        opposite_bidded = (possible_bid['Gostrain'] in opp_suit_set) and (possible_bid['Gostrain'] != Denom.nt)
        weak_strength = ((possible_bid['make']<-1.0) or  (possible_bid['extra_suit_bid_over']<-1.0))

        if not opposite_bidded and weak_strength : return BID_PASS
        if opposite_bidded and not weak_strength : return BID_PASS

    return BID_DOUBLE


def pick_a_double_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,player):
    if not (last_contract.denom in opp_suit_set) : return BID_PASS
    if (last_contract.denom in own_suit_set) : return BID_PASS
    if last_contract.penalty == BID_REDOUBLE : return BID_PASS
    if len(possible_bids)==0: return BID_PASS 
    if last_contract.penalty==BID_PASS:
        if last_contract.declarer == player : return BID_PASS
        if last_contract.declarer == player.partner : return BID_PASS
        return_double = BID_DOUBLE
    if last_contract.penalty==BID_DOUBLE:
        if last_contract.declarer == player.lho : return BID_PASS
        if last_contract.declarer == player.rho : return BID_PASS  
        return_double = BID_REDOUBLE  
 

    NT_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==Denom.nt else 0))
    nt_make = NT_dict['make']
    nt_response_level = NT_dict['response_level']
    nt_trick = nt_make+nt_response_level

    contract_dict = max(possible_bids, key=lambda d: (1 if d['Gostrain']==last_contract.denom else 0))
    contract_make = contract_dict['make']
    contract_response_level = contract_dict['response_level']
    contract_trick = contract_make+contract_response_level

    if 13-contract_trick > last_contract.level+1.5: return BID_PASS
    if 13-nt_trick > last_contract.level+1.0: return BID_PASS
    return return_double



