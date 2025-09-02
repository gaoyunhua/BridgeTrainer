from util.deal import *
from endplay import *
from endplay.dds.solve import *
from endplay.types import *
from endplay.utils.play import *
from endplay.evaluate import *
from evaluation.handestimate import *

 
class BidRule:
    def __init__(self,HCP_low_limit=None, HCP_high_limit=None, suit_length_low=None, suit_length_high=None,hand_valid=None,suitList=None):
        self.HCP_low_limit = HCP_low_limit
        self.HCP_high_limit = HCP_high_limit
        self.denom_list = suitList
        self.suit_length_low= suit_length_low
        self.suit_length_high= suit_length_high
        self.hand_valid= hand_valid 

    def is_valid_bid(self, contractbid:ContractBid,hand:Hand):
        """
        Check if the bid is valid based on the defined rules.
        :param bid: A dictionary containing 'level' and 'suit'.
        :return: True if the bid is valid, False otherwise.
        """
        return self.is_valid_level(contractbid.level) and \
               self.is_valid_suit(contractbid.denom) and \
               self.is_valid_suit_length(hand(contractbid.denom)) and \
               self.is_valid_hand(hand)
    

    def is_valid_hand(self, hand:Hand):
        """
        Check if the hand is valid based on the defined rules.
        :param hand: A Hand object representing the player's hand.
        :return: True if the hand is valid, False otherwise.
        """
        if self.hand_valid is None:
            return True
        return self.hand_valid(hand)

    def is_valid_level(self, level):
        """
        Check if the bid level is within the defined limits.
        :param level: The level of the bid.
        :return: True if the level is valid, False otherwise.
        """
        if self.HCP_low_limit is None and self.HCP_high_limit is None: return True
        if self.HCP_low_limit is None: return level <= self.HCP_high_limit
        if self.HCP_high_limit is None: return level >= self.HCP_low_limit
        return self.HCP_low_limit <= level <= self.HCP_high_limit
    
    def is_valid_suit(self, suit):
        """ 
        Check if the suit is in the allowed suit list.
        :param suit: The suit of the bid.
        :return: True if the suit is valid, False otherwise.
        """
        if self.denom_list is None:
            return True
        return suit in self.denom_list
    

    def is_valid_suit_length(self, suit:SuitHolding):
        """
        Check if the suit length is within the defined limits.
        :param suit: The suit of the bid.
        :return: True if the suit length is valid, False otherwise.
        """
        if self.suit_length_low is None or self.suit_length_high is None:
            return True
        suit_length = len(suit)
        if self.suit_length_low is None: return suit_length <= self.suit_length_high
        if self.suit_length_high is None: return suit_length >= self.suit_length_low        
        return self.suit_length_low <= suit_length <= self.suit_length_high
    


    def __add__(self, other):
        """ Combine two BidRule objects by merging their attributes.
        :param other: Another BidRule object to combine with.
        :return: A new BidRule object with combined attributes.
        """
        if not isinstance(other, BidRule):
            raise TypeError("Can only combine with another BidRule object.")
        return BidRule(
            HCP_low_limit=self.HCP_low_limit if self.HCP_low_limit is not None else other.HCP_low_limit,
            level_high_limit=self.HCP_high_limit if self.HCP_high_limit is not None else other.HCP_high_limit,
            suit_length_low=self.suit_length_low if self.suit_length_low is not None else other.suit_length_low,
            suit_length_high=self.suit_length_high if self.suit_length_high is not None else other.suit_length_high,
            hand_valid=self.hand_valid if self.hand_valid is not None else other.hand_valid,
            suitList=self.denom_list if self.denom_list is not None else other.denom_list
        )   



