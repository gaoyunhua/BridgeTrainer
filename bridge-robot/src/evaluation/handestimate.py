from util.deal import *
from endplay import *
from endplay.dds.solve import *
from endplay.types import *
from endplay.utils.play import *
from endplay.evaluate import *
from typing import Optional, Union
import math
from evaluation.bid_util import *

class Hand_estimate():
    def __init__(self,
        hand_hcp: Optional[int] = None,
        suit_len: Optional [dict] = None,
        hand: Optional[Hand] = None,
        role: Optional[Player] = None
        ):
        if hand_hcp!=None: self.hand_hcp = hand_hcp
        else: self.hand_hcp = 0
        if suit_len !=None: self.suit_len = suit_len
        else: self.suit_len = {suit:0 for suit in Denom.bidorder()}
        if role!=None: self.role = role 
        else:  self.role =Player.north
        if hand!=None: self.set_hand(hand)
    
    def set_hand(self,hand:Hand):
        self.suit_len = {suit:0 for suit in Denom.bidorder()}
        self.hand_hcp = hcp(hand)
        suit_excact = exact_shape(hand)
        for suit in Denom.bidorder():
            if suit== Denom.nt: self.suit_len[suit.value] = 0
            else:self.suit_len[suit] = suit_excact[suit.value]

    def reduce_average(self):
        self.hand_hcp -= 40.0/4.0
        for suit in Denom.bidorder():
            if suit== Denom.nt: self.suit_len[suit.value] = 0
            else:self.suit_len[suit] -= 13.0/4.0
        return self

    def add_average(self):
        self.hand_hcp += 40.0/4.0
        for suit in Denom.bidorder():
            if suit== Denom.nt: self.suit_len[suit.value] = 0
            else:self.suit_len[suit] += 13.0/4.0
        return self



    def len_adjust(self,rate:float=3):
        new_suit_len ={suit:0 for suit in Denom.bidorder()}
        for suit in Denom.bidorder(): new_suit_len[suit] = 0
        for new_suit in Denom.bidorder():
            for suit in Denom.bidorder(): 
                len_change = self.suit_len[suit]
                if new_suit != suit:
                    new_suit_len[new_suit] += -len_change/rate 
                else:
                    new_suit_len[new_suit] += len_change
        self.suit_len = new_suit_len 
        return self         

    def __add__(self,other):
        new_suit_len = {suit:0 for suit in Denom.bidorder()}
        for suit in Denom.bidorder():
            new_suit_len[suit]=other.suit_len[suit]+self.suit_len[suit]
        new_hcp =  self.hand_hcp + other.hand_hcp 
        return Hand_estimate(new_hcp,new_suit_len)

    def __sub__(self,other):
        new_suit_len = {suit:0 for suit in Denom.bidorder()}
        for suit in Denom.bidorder():
            new_suit_len[suit]=self.suit_len[suit]-other.suit_len[suit]
        new_hcp = self.hand_hcp - other.hand_hcp 
        return Hand_estimate(new_hcp,new_suit_len)


    def distribute(self,estimating_role:Player, rho_rate=2.9,lho_rate = 3.2): 
        new_suit_len ={suit:0 for suit in Denom.bidorder()}
        new_hcp = 0
        for suit in Denom.bidorder():
            new_suit_len[suit] = 0
            if suit not in self.suit_len:
                self.suit_len[suit] = 0
        if self.role != estimating_role:            
            if self.role == estimating_role.partner: return Hand_estimate(hand_hcp = self.hand_hcp,suit_len = self.suit_len,role=self.role)
            if self.role == estimating_role.lho: 
                new_hcp = -self.hand_hcp/lho_rate
                new_suit_len[Denom.nt] = -self.suit_len[Denom.nt] /lho_rate
                new_suit_len[Denom.hearts] = -self.suit_len[Denom.hearts]/lho_rate
                new_suit_len[Denom.spades] = -self.suit_len[Denom.spades]/lho_rate
                new_suit_len[Denom.diamonds] = -self.suit_len[Denom.diamonds]/lho_rate
                new_suit_len[Denom.clubs] = -self.suit_len[Denom.clubs]/lho_rate        
            if self.role == estimating_role.rho:
                new_hcp = -self.hand_hcp/rho_rate
                new_suit_len[Denom.nt] = -self.suit_len[Denom.nt] /rho_rate
                new_suit_len[Denom.hearts] = -self.suit_len[Denom.hearts]/rho_rate
                new_suit_len[Denom.spades] = -self.suit_len[Denom.spades]/rho_rate
                new_suit_len[Denom.diamonds] = -self.suit_len[Denom.diamonds]/rho_rate
                new_suit_len[Denom.clubs] = -self.suit_len[Denom.clubs]/rho_rate  
        return Hand_estimate(hand_hcp =new_hcp,suit_len =new_suit_len,role=self.role)

    def strength(self, bid):
        if isinstance(bid,ContractBid): 
            suit = bid.denom
        else: 
            if  isinstance(bid,Denom): 
                suit = bid
            else: 
                return self.hand_hcp
            
        if suit == Denom.nt: return self.hand_hcp
        return self.hand_hcp + self.suit_len[suit]*TRUMP_LEN_TO_HCP_RATE

 
    def bid_over_rank_level(self,hand,GoStrain): 
        _hand_estimate = Hand_estimate(hand=hand).reduce_average()
        return hcp_to_trick(_hand_estimate.strength(GoStrain)-self.strength(GoStrain))




def role_estimate(be_estimated_role, estimating_role, biding_history,open_contract):
    ilen = len(biding_history)
    if estimating_role==be_estimated_role: 
        iorder = ilen-2
    if estimating_role==be_estimated_role.lho: 
        iorder = ilen-3
    if estimating_role==be_estimated_role.partner: 
        iorder = ilen    
    if estimating_role==be_estimated_role.rho: 
        iorder = ilen-1
    if ilen<=0:return Hand_estimate()
    return bid_estimate(estimating_role, biding_history ,open_contract,iorder)


def new_bid_estimate(biding_history,open_contract,new_bid):
    bids = biding_history.copy()
    bids.append(new_bid)
    new_role = new_bid.get('player','')
    return bid_estimate(new_role.partner,bids,open_contract)

def pass_partner_HCP_estimate_impact(repeated=True):
    """
    Estimate the impact of a pass bid on the partner's hand.
    Returns:
        tuple: (hcp, suit_len) where hcp is the estimated HCP and suit_len is a dict of suit lengths.
    """
    hcp = -0.5
    if repeated: hcp = -0.1

    suit_len = {suit:0 for suit in Denom.bidorder()}
    return Hand_estimate(hcp, suit_len)

def normal_biding_history(biding_history):
    for bid in biding_history:
        return biding_history


def suit_bid_over_estimate_impact(self,bids,bid,last_bid):
    if not isinstance(bid, list) or not isinstance(last_bid, list) : return Hand_estimate()
    bidding = bid.get('bid','')
    last_bidding = last_bid.get('bid','')        
    if not isinstance(bid, list) or not isinstance(last_bid, list) : return Hand_estimate()
    last_play_role = last_bid.get('player')
    estimating_role = bid.get('player').partner
    bids_index = len(bids)

    repeated = CountReapeatedBid(bids,bid,bids_index)
    if is_support_bid(bids,bid,bids_index):
        partner_estimate =  suit_bid_support_partner_estimate_impact(bidding,last_bidding,repeated)
    else:
        partner_estimate = self.suit_bid_partner_estimate_impact(bidding,last_bidding,last_play_role,repeated,estimating_role)
    return partner_estimate






def bid_estimate(estimating_role, biding_history,open_contract,iorder = -1):
    total_estimate = Hand_estimate()
    suit = None 
    last_contractbid = None
    last_play_role = None
    if iorder == -1 : iorder = len(biding_history)
    i=0

    if len(biding_history)<1: return Hand_estimate()
    for bid in biding_history:
        bid_role = bid.get('player')
        bidding = bid.get('bid')
        partner_estimate = Hand_estimate()
        if i>=iorder: break            
        i+=1
        repeated = CountReapeatedBid(biding_history,bid,i)
        if not isinstance(bidding, ContractBid):
            if isinstance(bidding, PenaltyBid):
                if bidding == BID_DOUBLE or bidding == BID_REDOUBLE:
                    if last_contractbid.level>2 :
                        partner_estimate = suit_double_partner_estimate_impact(bidding.penalty,suit,isTechnical=True,repeated=repeated)
                    else:
                        partner_estimate = suit_double_partner_estimate_impact(bidding.penalty,suit,isTechnical=False,repeated=repeated)
            if bidding == BID_PASS:
                partner_estimate = pass_partner_HCP_estimate_impact(repeated)

        if isinstance(bidding, ContractBid):
            suit = bidding.denom
            if ContractBid(open_contract.level,open_contract.denom)==bidding:
                partner_estimate = open_impact(suit,bidding.level)
            elif is_support_bid(biding_history,bid,i):
                partner_estimate = suit_bid_support_partner_estimate_impact(bidding,last_contractbid,repeated)
            else:
                partner_estimate = suit_bid_partner_estimate_impact(bidding,last_contractbid,last_play_role,repeated,estimating_role)
            last_contractbid = bidding
            last_play_role = bid_role
    
        #n_hcp,n_suit_len = self._impact_distrube(bid_role,hcp,suit_len,estimating_role)


        partner_estimate.role = bid_role
        partner_estimate = partner_estimate.distribute(estimating_role)

        total_estimate = total_estimate + partner_estimate

    return total_estimate



def suit_double_partner_estimate_impact(panelty,suit,isTechnical=False,repeated=False):
    suit_len ={}
    for suit in Denom.bidorder():  
        suit_len[suit] = 0
    hcp = 0
    if suit != None:
        if isTechnical and panelty==BID_DOUBLE:
            len_change = -2.3
            hcp = 2
            for other_suit in Denom.bidorder():  
                if other_suit != suit:
                    suit_len[other_suit] = -len_change/3 
                else:
                    suit_len[other_suit]=len_change                                
        else:
            len_change = 1.1
            for other_suit in Denom.bidorder():  
                if other_suit != suit:
                    suit_len[other_suit] = -len_change/3 
                else:
                    suit_len[other_suit]=len_change                
            if suit == Denom.nt: hcp = 3
            else: hcp = 2
    return Hand_estimate(hcp,suit_len)


def match_hand(hand,partner_expected):
    _hand_estimate = Hand_estimate(hand = hand).reduce_average()
    diff_hand = _hand_estimate - partner_expected
    return diff_hand


def  suit_bid_support_partner_estimate_impact( new_contract_bid,last_contract_bid=None,repeated=0):
    hand_estimate = Hand_estimate()    
    if not isinstance(new_contract_bid, ContractBid):return hand_estimate
    if not isinstance(last_contract_bid, ContractBid):return hand_estimate

    total_distance = bid_distance(new_contract_bid,last_contract_bid)
    jump_level = int(total_distance/5)
    distance = total_distance-jump_level*5        
    new_suit = new_contract_bid.denom
    last_suit = last_contract_bid.denom

    suit_level_hcp_encorage = SUPPORT_SUIT_LEVEL_HCP_ENCORAGE
    if new_suit==Denom.nt:
        suit_level_hcp_encorage = SUPPORT_NT_LEVEL_HCP_ENCORAGE

    suit_level_len_encorage = SUPPORT_SUIT_LEVEL_LEN_ENCORAGE

    hcp_suit_adjust = 0
    len_suit_adjust = 0

    if new_suit!=last_suit:
        suit_level_hcp_encorage = suit_level_hcp_encorage*0.8

    hand_estimate.hand_hcp = 0.4+ suit_level_hcp_encorage*jump_level-0.06*distance*HCP_TO_DISTANCE+hcp_suit_adjust
    hand_estimate.suit_len[new_suit] = 0.9+suit_level_len_encorage*jump_level-0.06*distance*HCP_TO_DISTANCE/TRUMP_LEN_TO_HCP_RATE+len_suit_adjust

    if repeated>0: 
        decay = math.exp2(repeated+0.5)            
        for new_suit in Denom.bidorder(): hand_estimate.hand_hcp/=decay
        for new_suit in Denom.bidorder(): hand_estimate.suit_len[new_suit] /= repeated+1  
    
    hand_estimate.suit_len[Denom.nt] = 0
    hand_estimate.len_adjust()
    return hand_estimate        

def suit_bid_partner_estimate_impact(new_contract_bid,last_contract_bid=None,last_role = None,repeated=0,new_role = None,):
    hand_estimate = Hand_estimate()    
    if not isinstance(new_contract_bid, ContractBid):return hand_estimate
    if not isinstance(last_contract_bid, ContractBid):return hand_estimate

    total_distance = bid_distance(new_contract_bid,last_contract_bid)
    jump_level = int(total_distance/5)
    distance = total_distance-jump_level*5        
    new_suit = new_contract_bid.denom
    last_suit = last_contract_bid.denom

    suit_level_hcp_encorage = NEW_SUIT_HCP_ENCORAGE
    if new_suit==Denom.nt:
        suit_level_hcp_encorage = NEW_NT_HCP_ENCORAGE   
    suit_level_len_encorage = NEW_SUIT_LEN_ENCORAGE

    hcp_suit_adjust = 0
    len_suit_adjust = 0

    if last_role == new_role.partner: 
        if new_suit==Denom.nt:
            hcp_suit_adjust = -0.3
            hand_estimate.suit_len[last_suit] = -0.9
        if new_suit!=last_suit:
            len_suit_adjust = 0.5*TRICK_TO_HCP_RATE
            hcp_suit_adjust = 0.4*LEN_TO_TRICK_RATE

    hand_estimate.hand_hcp = 2.0+ suit_level_hcp_encorage*jump_level-0.06*distance*HCP_TO_DISTANCE+hcp_suit_adjust
    hand_estimate.suit_len[new_suit] = 1.0+suit_level_len_encorage*jump_level-0.06*distance*HCP_TO_DISTANCE/TRUMP_LEN_TO_HCP_RATE+len_suit_adjust

    if repeated>0: 
        decay = math.exp2(repeated+0.5)            
        for new_suit in Denom.bidorder(): hand_estimate.hand_hcp/=decay
        for new_suit in Denom.bidorder(): hand_estimate.suit_len[new_suit] /= repeated+1  
    
    hand_estimate.suit_len[Denom.nt] = 0
    hand_estimate.len_adjust()
    return hand_estimate

     
def open_impact(open_strain,open_level):    
        partner_hcp_estimate = 0
        partner_suit_len_estimate = 0
        partner_suits_len_estimate = {}
        if open_strain==Denom.nt:
            if open_level==1:
                partner_hcp_estimate = 4.5
            if open_level==2:
                partner_hcp_estimate =  7.5
            if open_level==3:
                partner_hcp_estimate = 10.5
        else:
            if open_strain==Denom.clubs and open_level==2: 
                partner_hcp_estimate =  9                
            elif open_level>1 and open_level<6 :
                partner_hcp_estimate = -3.3
                partner_suit_len_estimate=(open_level-1)*(LEN_TO_TRICK_RATE)+1.5 #one trick one level
            elif open_level==1:
                if open_strain==Denom.hearts or open_strain==Denom.spades: 
                    partner_suit_len_estimate=1.6
                if open_strain==Denom.diamonds:
                    partner_suit_len_estimate=1

        partner_hcp_estimate = partner_hcp_estimate + OPEN_HCP_ESTIMATE - 10

        for suit in Denom.bidorder():
            if suit == open_strain:
                partner_suits_len_estimate[suit] = partner_suit_len_estimate
            else:
                partner_suits_len_estimate[suit] = -partner_suit_len_estimate/3

        return Hand_estimate(partner_hcp_estimate,partner_suits_len_estimate)
