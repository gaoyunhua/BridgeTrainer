
from util.deal import *
from endplay import *
from endplay.dds.solve import *
from endplay.types import *
from endplay.utils.play import *
from endplay.evaluate import *


def VitualContractBid(bid,follow_bid):
    if bid==None and follow_bid.level==2 and follow_bid.denom == Denom.clubs: return follow_bid
    if bid==None or follow_bid==None : return None
    if bid.level==2 and bid.denom == Denom.clubs and follow_bid.level==2 and follow_bid.denom == Denom.diamonds: 
        return follow_bid
    return None


def hand_strength(hand, strain):
    if strain ==Denom.nt: return 0
    suit_hand = hand[strain]
    suit_hcp = cccc(suit_hand)
    suitlen = len(suit_hand)
    return suit_hcp+suitlen*TRUMP_LEN_TO_HCP_RATE

def support_ex_len(hand, strain):
    strength = hand_strength(hand, strain)
    return strength/TRUMP_LEN_TO_HCP_RATE-3

def hand_to_ex_hcp(hand, strain):
    """
    Convert a hand to HCP (High Card Points).
    Args:
        hand (list): List of cards in the hand.
        strain (str): Strain of the contract ('S', 'H', 'D', 'C', 'N').
    Returns:
        int: The HCP value.
    """

    _cards_in_hand = len(hand[strain])
    suit_hcp = 0
    if _cards_in_hand>4: suit_hcp= suit_hcp + _cards_in_hand-4

    for suit in Denom.suits():
        if suit == strain:
            continue
        # if has no strain, return SUIT_HCP directly
        cards=len(hand[suit])
        if cards == 0:
            suit_hcp += 5
        if cards == 1:
            suit_hcp += 3
        if cards == 2:
            suit_hcp += 1
    return suit_hcp



def CountReapeatedBid(biding_history,bid,iorder):
    if iorder<2: return 0
    if not biding_history or len(biding_history) < 2:
        return 0
    if not isinstance(bid, dict) : return 0
    player_be_counted = bid.get('player')
    bid_be_counted = bid.get('bid')
    i=0
    repeat_times = 0
    for bidding in biding_history:
        i+=1
        if isinstance(bidding, dict) :
            last_bid = bidding.get('bid')
            player_role =  bidding.get('player') 
            if player_role !=  player_be_counted: continue
            if i>=iorder: break
            if  isinstance(bid_be_counted, ContractBid) and isinstance(last_bid, ContractBid):
                last_contract_bid = last_bid                    
                if VitualContractBid(last_bid,bid_be_counted): continue
                if  last_contract_bid.denom !=  bid_be_counted.denom: continue
            if  isinstance(last_bid, PenaltyBid ) and  isinstance(bid_be_counted, PenaltyBid ):               
                if  last_bid !=  bid_be_counted: continue
        repeat_times+=1
    return repeat_times 
    


def is_support_bid(biding_history,bid,iorder):
    """ Check if the bid is a support bid based on the bidding history.
    A support bid is defined as a bid that supports the partner's suit.
    in whole bidding history, the last bid must be a contract bid with 
    the same suit as the current bid.
    """

    if not biding_history or len(biding_history) < 1:
        return False
    if not isinstance(bid, dict) : return False

    player = bid.get('player')
    new_bid = bid.get('bid')
    partner = player.partner
    last_contract_bid = None
    last_bid = None
    i=0
    for bidding in biding_history:
        i+=1
        if isinstance(bidding, dict) :
            last_bid = bidding.get('bid')
            if not isinstance(last_bid, ContractBid) : continue
            if VitualContractBid(last_contract_bid,last_bid): continue
            last_contract_bid = last_bid
            if i>=iorder: break
            if  last_bid ==  new_bid: break  
            player_role =  bidding.get('player')  
            if player_role == partner:
                if  last_bid.denom == new_bid.denom:
                    return True
    return False 




def get_contract_information(bidding_history,search_start_at_first=True):
    if len(bidding_history)==0: return Contract()
    leader = bidding_history[0].get("player")
    bidding_squence = [bid.get("bid") for bid in bidding_history]
    return Contract.from_auction(leader,bidding_squence)


def get_open_contract_information(bidding_history,search_start_at_first=True):
    if len(bidding_history)==0: return Contract(BID_PASS)
    for bid in bidding_history:
        open_bid = bid.get("bid")
        leader = bid.get("player")
        if isinstance(open_bid,ContractBid):
            contract=Contract()
            contract.denom = open_bid.denom
            contract.level = open_bid.level
            contract.declarer = leader
            return contract
    return Contract()



def bid_denom_over(denom_a,denom_b):
    if denom_a==denom_b: return False
    if denom_b==Denom.nt: return False
    if denom_a==Denom.nt: return True
    if denom_a<denom_b: return True
    return False



def is_technical_double(contract:Contract):
    if contract.level>2: return False
    if contract.denom==Denom.nt: return False
    if contract.penalty != BID_DOUBLE: return False
    return True




def Check_Tech_Double_Good(play_role,hand,last_contract):
    GoStrain = last_contract.denom
    if GoStrain == Denom.nt: return BID_PASS
    if last_contract.level > 2 : return BID_PASS
    role = last_contract.declarer
    penalty = last_contract.penalty
    if penalty == BID_DOUBLE: return BID_PASS
    if penalty == BID_REDOUBLE: return BID_PASS

    if role == play_role.partner: return BID_PASS
    if role == play_role: return BID_PASS
    if len(hand[GoStrain])>2: return BID_PASS
    if cccc(hand) < 12: return BID_PASS
    if not is_three_suited(hand): return BID_PASS
    return BID_DOUBLE


def Check_Double_Good(play_role,hand,last_contract,partner_estimate):
    
    role = last_contract.declarer                    
    if role == play_role.partner: return BID_PASS
    if role == play_role: return BID_PASS

    GoStrain = last_contract.denom
    response_level = last_contract.denom
    shcp = support_ex_len(hand, GoStrain)
    shcp = shcp + partner_estimate.suit_len[GoStrain]-3

    if GoStrain!= Denom.nt:
        if len(hand[GoStrain])+partner_estimate.suit_len[GoStrain]<5: return BID_PASS 
    
    make = hcp_to_trick(cccc(hand)+shcp+partner_estimate.hand_hcp)-(13-(response_level+6))

    if make<0.8: return BID_PASS
    penalty = last_contract.penalty           
    if penalty == BID_REDOUBLE: return BID_PASS   
    if penalty == BID_DOUBLE: return BID_REDOUBLE          
    return BID_PASS




def hcp_open_bid(hand_hcp,strain,suit_len,suit_hcp):

    if hand_hcp <7  : return BID_PASS
    if hand_hcp < 11:
        if  suit_len>6 and suit_hcp>2 : return ContractBid(suit_len-4,strain)    
        if  suit_len>5 and suit_hcp>2 and strain!=Denom.clubs: return ContractBid(suit_len-4,strain)
        return BID_PASS
        
    if strain==Denom.nt and suit_len>1:     
        if hand_hcp > 19 and hand_hcp < 23: return ContractBid(2,strain)
        if hand_hcp > 24 and hand_hcp < 27: return ContractBid(3,strain)   
    if hand_hcp >20 : return ContractBid(2,Denom.clubs)
    if strain==Denom.nt and suit_len>1:
        if hand_hcp > 15 and hand_hcp < 20: return ContractBid(1,strain)          
        if hand_hcp > 19 and hand_hcp < 23: return ContractBid(2,strain)

    def suit_strength(suit_len,suit_hcp): return suit_len*4+suit_hcp

    if suit_len > 3 and suit_strength(suit_len,suit_hcp)>19:
        if strain==Denom.hearts or strain==Denom.spades : return ContractBid(1,strain)

    if suit_len > 3 and suit_strength(suit_len,suit_hcp)>15:
        if strain==Denom.diamonds : return BID_PASS
    
    if strain==Denom.clubs : return ContractBid(1,Denom.clubs)
    return BID_PASS


def bit_over_bid(play_role,hand,last_contract,partner_estimate,partner_expected=None):

    last_strain = last_contract.denom
    last_level = last_contract.level
    last_declarer = last_contract.declarer

    hand_hcp = cccc(hand)

    possible_bids = []
    response_level = last_level+1
    for GoStrain in  [Denom.hearts,Denom.spades,Denom.diamonds,Denom.nt,Denom.clubs]:
        possible_bid = {}
        possible_bid["Gostrain"] = GoStrain
        possible_bid["strain"] = last_strain

        response_level = last_level+1
        if bid_denom_over(GoStrain,last_strain):
            response_level = last_level
        if response_level>7: 
            continue


        possible_bid["response_level"] = response_level
        possible_bid["support"] = 0
        shcp =  0 
        hand_len = 0

        if GoStrain == Denom.nt :
                shcp = 0
                possible_bid["support"] = 0
                possible_bid["fit_len"] = 0                    
        else:
            if last_strain!=Denom.nt and GoStrain!=Denom.nt:
                hand_extra_len = support_ex_len(hand, GoStrain)
                hand_len = len(hand[GoStrain])
                partner_extra_len = partner_estimate.suit_len[GoStrain]-3
                fit_len =  hand_extra_len+partner_extra_len+6
                possible_bid["extra_len"] = hand_extra_len+partner_extra_len
                if fit_len>8.5:
                    possible_bid["support"] = 1

                possible_bid["fit_len"] = fit_len
                shcp = total_points(obj=hand,trump=GoStrain)
                shcp = shcp-hand_hcp+(fit_len-7.9)*TRUMP_LEN_TO_HCP_RATE

        possible_bid["extra_suit_bid_over"] = partner_expected.bid_over_rank_level(hand,GoStrain)-response_level+0.5
        possible_bid["hand_len"] = hand_len
        possible_bid["play_role"] = play_role
        possible_bid["last_declarer"] = last_declarer
        possible_bid["shcp"] = shcp
        possible_bid["hand_hcp"] = hand_hcp
        total_hcp = hand_hcp + shcp + partner_estimate.hand_hcp
        possible_bid["total_hcp"] = total_hcp

        possible_bid["make"] = hcp_to_trick(total_hcp)-response_level-6


        if last_declarer== play_role.partner: #Unless slam reached not support bid
            if response_level == 5 and (GoStrain == Denom.hearts or GoStrain == Denom.spades):
                possible_bid["make"]-=1
            if response_level == 4 and GoStrain == Denom.nt:
                possible_bid["make"]-=1
            if response_level == 5 and GoStrain == Denom.nt:
                possible_bid["make"]-=2

        possible_bids.append(possible_bid)

    return possible_bids



def new_remove_vitual_bid(biding_history,palyer,remove_penalty=True,remvoe_virtual_bid = True):
    new_bids=[]
    last_contract_bid = None
    for bid in biding_history:
        bidding = bid['bid']
        if isinstance(bidding,ContractBid):
            if remvoe_virtual_bid and (VitualContractBid(bidding,last_contract_bid) != None) : 
                last_contract_bid = bidding
                continue        
            last_contract_bid = bidding
        else:
            if remove_penalty: continue
        if palyer!=None and (palyer != bid['player']) : continue            
        new_bids.append(bid)
    return new_bids


def new_bid_collection(biding_history, iwhere: Union[Player,Contract]=None,remove_penalty=True,remvoe_virtual_bid = True):
    if isinstance(iwhere,Contract):
        role = Contract.declarer    
    elif isinstance(iwhere,Player):
        role = iwhere
    else: return biding_history.copy()       
    return new_remove_vitual_bid(biding_history,role,remove_penalty,remvoe_virtual_bid)

def player_suit_set(biding_history, player):
    bids=new_bid_collection(biding_history,player,remove_penalty=True,remvoe_virtual_bid=True)
    return list(set([bid['bid'].denom for bid in bids]))

def opponent_suit_set(biding_history, player):
    own_suit_set = player_suit_set(biding_history,player)
    partner_suit_set = player_suit_set(biding_history,player.partner)
    return list(set([*own_suit_set,*partner_suit_set]))

def oppsite_suit_set(biding_history, player):
    own_suit_set = player_suit_set(biding_history,player.lho)
    partner_suit_set = player_suit_set(biding_history,player.rho)
    return list(set([*own_suit_set,*partner_suit_set]))