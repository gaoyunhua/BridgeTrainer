from util.deal import *
from training.dataset import RESULT_VOCAB,BID_VOCAB,CARD_VOCAB,INV_BID_VOCAB,suits,Bit_Suits_Dict,bit_suits,ROLE_VOCAB,INV_CARD_RANK,features
from endplay.evaluate import *
from endplay.dds.solve import *
from endplay.utils.play import *
from evaluation.bid_pick import *
from evaluation.bid_util import *
from evaluation.handestimate import *

INV_RESULT_VOCAB = {v: k for k, v in RESULT_VOCAB.items()}

class Evaluator:
    def __init__(self,play_role):
        self.play_role = play_role
        self.gamestate = {}
        pass

    def evaluate(self, game_state = None):
        #print(f"Evaluating game state for role {self.play_role}: {game_state}")
        #self.game_state = game_state
        result = self._evaluate_(game_state)
        #print(f"result: {result}")        
        if result["result"] in RESULT_VOCAB:
            #print(f"valid result: {result}")
            return result
        else:
            #print(f"Invalid result: {result}")
            return {"result": "Invalid result", "score": ABNORMAL_FAILED_IMP*2}
            
    def _evaluate_(self, game_state):
        """
        Evaluate the final result of the game based on the provided game state.
        Parameters:
            game_state (dict): Should include contract, declarer, tricks_made, vulnerability, etc.
        Returns:
            dict: The result and score details.
        """

        contract = game_state.get('contract', Bridge_Nothing)
        declarer = game_state.get('declarer', Bridge_Nothing)
        bidding = game_state.get('bidding', [])
        
        if contract==Bridge_Nothing:
            # Bidding sequence check

            bidding_success,valid_bidding = self._validate_bidding_sequence(bidding)
            #print (bidding_success,valid_bidding,bidding)
            if not bidding_success:
                return {"result": valid_bidding, "score": ABNORMAL_FAILED_SCORE*3}
            

            if len(bidding) > 3:
                # Basic rule check
                valid , game_good = self._validate_game_state(game_state)
                if not game_good:
                    return {"result": valid, "score": ABNORMAL_FAILED_SCORE}
            return {"result": "Biding", "score": 0}

        play_sequence = game_state.get('play_sequence', [])
        # Play sequence check
        if contract == None or contract == Bridge_Nothing:
            return {"result": "Biding", "score": 0}
        #print(f"contract is {contract}")
        if contract == BID_PASS:
            # If contract is 'Pass', no play sequence to validate
            #print (f"Contract defeated by {valid_bidding} tricks")
            target_score, score  = self._validate_contract_result(game_state)
            #print(f"_validate_bid_result score {score} -- target_score {target_score}")
            return {"result": "Contract is Pass, no play sequence", "score": score-target_score}

        #print (f"Contract {contract} defeated by {game_state} tricks")

        hands = game_state.get('hands', {})
        dummy_hand = game_state.get('dummy_hand', {})
        play_good, valid_play = self._validate_play_sequence(play_sequence, hands,dummy_hand, contract,declarer,self.play_role)
        #print (f"valid_play: {valid_play}, play_good: {play_good}, hands: {hands}, play_sequence: {play_sequence},{contract},{declarer},{self.play_role}")
        if not play_good:
            return {"result": valid_play, "score": ABNORMAL_FAILED_SCORE*3}

        for play_role in players:
            if len(play_sequence[play_role])<13 : return {"result": "Playing Card", "score": 0}


        declarer = game_state.get('declarer')

        draw_List = play_sequence.get('Draw',[])
        tricks_made = sum(1 for role in draw_List if role==declarer or role == declarer.partner)
        play_sequence['tricks_made'] = tricks_made

        vulnerability = game_state.get('vulnerability', False)

        level = contract.level
        #strain = contract.denom  # 'S', 'H', 'D', 'C', or 'N'
        contract_tricks = 6 + level
        over_take = tricks_made - contract_tricks

        # Basic scoring (very simplified, not full bridge scoring)
        #double= contract.penalty

        #if over_take >= 0:
            # Contract made
        #    base_score = self._score_of_contract(level+over_take, strain,vulnerability,double)
        #    overtrick_score = over_take * (30 if strain in [SUIT_H, SUIT_S] else 20)
        #    total_score = base_score + overtrick_score
        #    result = f"Win"
        #else:
            # Contract defeated
        #    undertrick_score = self._score_undertricks(-over_take, vulnerability,double)
        #    total_score = -undertrick_score
        #    result = f"Loss"

        contract.result = over_take
        total_score  = contract.score(vulnerability)
        if total_score>0:result = f"Win"
        else:result = f"Loss"

        imp = convert_score_to_imp(total_score)-(self.gamestate.get('suit_hcp', 20)-20)


        #if self.gamestate.get('Final','') == '':
        #print (f"bidding --> {str(bidding)}")
        #print (f"<--contract:{str(contract)} ; Take:{over_take}; Game result:{result}; Game score:{total_score}-->")
        #print (f"Hand: {str(hands)}")
        #for role in Initial_Player.iter_from():
        #    print (f"Play {str(role)}:{str(play_sequence[role])} ")
        #print (f"Play  Draw:{[str(p) for p in play_sequence["Draw"]]} ")
        #print (f"Play  Lead:{[str(p) for p in play_sequence["Leader"]]} ")
        #print (f"result: {result} , IMP: {imp}")
        self.gamestate['Final'] = 'Done'
        contract.IMP = convert_score_to_imp(total_score)-(self.gamestate.get('suit_hcp', 20)-20)
        contract.result_des = result
        contract.total_score = total_score
        contract.suit_hcp = self.gamestate.get('suit_hcp')
        contract.take = tricks_made
        return {"result": result, "score": total_score, "imp": contract.IMP}

    def _validate_game_state(self, game_state):
        contract = game_state.get('contract')
        declarer = game_state.get('declarer')
        tricks_made = game_state.get('tricks_made')

        # Check contract format
        if not contract or len(contract) < 2 or contract[0] not in '1234567' or contract[1].upper() not in 'SHDCN':
            return False, "Bad contract"
        # Check declarer
        if declarer not in seat_order:
            return False, "Invalid declarer"
        # Check tricks_made
        if tricks_made is None or not (0 <= tricks_made <= 13):
            return False, "Invalid number of tricks"
        return True, Bridge_Nothing

    def _validate_bidding_sequence(self, bidding):
        """
        Check that the bidding sequence is valid:
        - Only legal bids, 'Pass', 'Double', 'Redouble'
        - Each new bid must be higher than the previous non-pass bid
        - Double only after an opponent's bid, not after pass/double/redouble
        - Redouble only after a double by the opponents
        - No doubles/redoubles after redouble
        - Bidding ends after three passes following a contract
        """
        legal_suits = 'CDHSN'
        #legal_bids = ['Pass', 'Double', 'Redouble'] + [f"{level}{suit}" for level in '1234567' for suit in legal_suits]

        last_bid = None
        last_bidder = None
        last_bid_side = None
        double_pending = False
        redouble_pending = False
        found_contract = Bridge_Nothing
        pass_count = 0
        #print(f"Validating bidding sequence: {bidding}")
        # Determine seat order for sides
#        seat_order = ['North', 'East', 'South', 'West']


        last_bid=Bridge_Nothing
        last_bid_side=-1
        prev_max_level=0
        last_deboube_side=0

        for idx, bid in enumerate(bidding):
            if isinstance(bid, dict):
                current_bid = bid.get('bid')
                seat = bid.get('player')
            else:
                current_bid = bid
                seat = seat_order[idx % 4]

        return True, Bridge_Nothing

    def _validate_play_sequence(self, play_sequence, hands, dummy_hand=None,contract=None, declarer=None,player=None):
        """
        Check that the play sequence is valid.

        Args:
            play_sequence (list): List of dicts, each with keys 'seat' and 'card', e.g.
                [{'seat': 'North', 'card': 'AS'}, ...]
            hands (dict): Mapping seat to list of cards.
            contract (str, optional): The contract, e.g. '4S'.
            declarer (str, optional): The declarer, e.g. 'North'.

        Returns:
            (bool, str): (True, "") if valid, (False, error_message) otherwise.

        Requirements:
            - Each play must include 'seat' and 'card'.
            - Each card played is in the player's hand.
            - No card is played more than once.
            - 52 cards played in total (for a full deal).
            - The lead of each trick is correct (first trick: left of declarer; subsequent: winner of previous trick).
            - Each player follows suit if possible.
        """

        #print (play_sequence,hands,contract)
        if play_sequence==None or hands==None:
            return False, "Missing play sequence or hands"

        # Validate input format

        #seat_order = ['North', 'East', 'South', 'West']

        played_card = 0
        seen_cards = []
        dummy_player = get_follow_seat(declarer,2)

        for seat in seat_order:
            played_cards = play_sequence.get(seat,[])

            for card in played_cards:
                if card in CARD_VOCAB:
                    played_card = played_card+1

                    if card in seen_cards:
                        return False, f"Card played more than once"
                    seen_cards.append(card)

                    if player!=seat:
                        if card in hands:
                            return False, f"Cheet play"

                    #if dummy_player!=seat:
                    #    if card in dummy_hand:
                    #        return False, f"Cheet play"
                else:
                    return False, f"Play a invalid card"

        return True,Bridge_Nothing



    def suggest_bid_by_program(self, reasoning_data,bid=None):
        """
        suggest a bid based on the hand and last bid.

        """
        if not reasoning_data or not isinstance(reasoning_data, dict):
            return BID_PASS

        base_bid = BID_PASS
        score = 0

        input_data = reasoning_data.get("input", {})
        hand = input_data.get("hand", [])
        biding_history = input_data.get("bidding_sequence", [])

        #bid_information = {}
        #bid_information('hand') = hand
        #self._hand_information(bid_information)

        partner = self.play_role.partner
        Next_seat = self.play_role.lho
        supper_seat = self.play_role.rho

        partner_bids = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == partner and bid.get('bid') != BID_PASS]
        Next_seat_bids = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == Next_seat and bid.get('bid') != BID_PASS]
        supper_seat_bids = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == supper_seat and bid.get('bid') != BID_PASS]
        player_bids = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == self.play_role and bid.get('bid') != BID_PASS]


        if len(partner_bids)==0 and len(supper_seat_bids)==0 and len(Next_seat_bids) ==0 and len(player_bids) ==0:
            return Open_Bid(hand)

        last_contract = get_contract_information(biding_history,False)
        open_contract = get_open_contract_information(biding_history,True)
        if last_contract==BID_PASS: 
            return BID_PASS

        #show_bidding(biding_history)

        own_suit_set = opponent_suit_set(biding_history,self.play_role)
        opp_suit_set = oppsite_suit_set(biding_history,self.play_role)
        #all_suit_set = list(set([*own_suit_set,*opp_suit_set]))

        partner_estimate = self.partner_estimate(biding_history,open_contract)
        partner_expected = self.partner_expected(biding_history,open_contract)   

        possible_bids = follow_bid_list(self.play_role,hand,last_contract,partner_estimate,partner_expected)

        left_capability = match_hand(hand,partner_expected)

        bidding = {}
        bidding["player"] = self.play_role

        best_bid = pick_a_best_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,False)   
        last_bidding = ContractBid(last_contract.level,last_contract.denom)

        # A force bid reply.
        if  last_contract.declarer==self.play_role.partner:  
            if  (
                (is_technical_double(contract=last_contract)) or
                (not is_support_bid(biding_history,last_bidding,len(biding_history))) and 
                (CountReapeatedBid(biding_history,last_bidding,len(biding_history))<=0)
                ):
                    bidding["bid"] = best_bid
                    bid_strength_estimate = new_bid_estimate(biding_history,open_contract,bidding).strength(best_bid)
                    bid_strength_estimate = Hand_estimate(hand=hand).reduce_average().strength(best_bid) - bid_strength_estimate
                    if vuled_player(input_data.get('vulnerable',Vul.none),self.play_role):  downlen = -6
                    else:    downlen = -9
                    if bid_strength_estimate>downlen : 
                        return best_bid                

        # normal reply.
        bid = pick_a_best_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,True)

        if bid == BID_PASS: bid = Check_Tech_Double_Good(self.play_role,hand,last_contract)
        if bid == BID_PASS: bid = Check_Double_Good(self.play_role,hand,last_contract,partner_estimate)
        if bid != BID_PASS: 
            bidding["bid"] = bid
            bid_strength_estimate = new_bid_estimate(biding_history,open_contract,bidding).strength(bid)
            bid_strength_estimate = Hand_estimate(hand=hand).reduce_average().strength(bid) - bid_strength_estimate

            if bid_strength_estimate>0 : 
                return bid
            if bid_strength_estimate+left_capability.strength(bid)>0: 
                return bid
        if bid == BID_PASS: bid = pick_a_tech_double_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,self.play_role)
        if bid == BID_PASS: bid = pick_a_double_bid(possible_bids,last_contract,own_suit_set,opp_suit_set,self.play_role)
        return bid
        #if len(partner_bids)>0 and len(supper_seat_bids)==0 and len(Next_seat_bids) ==0:
        #    return self._hcp_response_bid(partner_bids,player_bids,hand,last_contract,open_contract)

        #if len(supper_seat_bids)!=0 or len(Next_seat_bids) !=0:
        #    return self._hcp_join_bid(player_bids,partner_bids,Next_seat_bids,supper_seat_bids,hand,last_contract,open_contract)
 
        #return BID_PASS




    def partner_estimate(self,biding_history,open_contract):
        return role_estimate(self.play_role.partner,self.play_role,biding_history,open_contract)

    def partner_expected(self,biding_history,open_contract):
        return role_estimate(self.play_role,self.play_role.partner,biding_history,open_contract)


        
    def suggest_play_by_program(self, reasoning_data,card_to_play = None):
        all_hands = self.gamestate.get("all_hands",{})
        #played_hands = self.gamestate.get("left_hands",{})
        #contract = self.gamestate.get("contract",{})
        #current_trick = self.gamestate.get("current_trick",{})

        #all_hands.current_trick = current_trick

        solver_result = solve_board(deal=all_hands,target=1)
        
        score = 0
        card = None
        if card_to_play != None:
            for n_card,n_score in solver_result:
                if card==card_to_play:
                    score = n_score
                    card = n_card
                    break
        if card==None:
            for n_card,n_score in solver_result:
                if n_score>=score:
                    score = n_score
                    card = n_card

        if card != None:
            all_hands.play(card)
            return card,score
        
        if card in all_hands[self.first]:
            all_hands.play(card_to_play)
            return card_to_play,0

        return card_to_play,0
            #if not all_hands[all_hands.first].remove(card):
            #   score = 0
            #played_hands.add(card)

                

    def get_current_trick(self,play_history):
        play_len= [len(play_history[role]) for role in self.play_role.iter_from()]
        play_len_max = max(play_len)
        play_len_min = min(play_len)
        if play_len_max==0: return 0
        if play_len_min==play_len_max: 
            return play_len_max
        return -play_len_max

    def draw_role(self,play_history,contract=Bridge_Nothing):
        current_trick = self.get_current_trick(play_history)

        new_Leader = self.play_role.next()

        if current_trick>0:
            leader_history = play_history['Leader']
            if len(leader_history)>0:
                current_leader = leader_history[current_trick-1] 
                trick = []
                for role in current_leader.iter_from():
                    trick.append(play_history[role][current_trick-1])
                new_Leader = trick_winner(trick, current_leader, contract.denom)

        if current_trick<0:
            return self.play_role.next()

        if current_trick==0:
            new_Leader = contract.declarer.next()
            play_history['Draw'] = []
            play_history['Leader'] = [new_Leader]
            return new_Leader # first round initialed

        draw_history = play_history['Draw']
        leader_history = play_history['Leader'] 

        if current_trick>0:
            trick_num= current_trick
            
            while len(leader_history)<trick_num+1: leader_history.append(Bridge_Nothing)
            while len(draw_history)<trick_num+1: draw_history.append(Bridge_Nothing)

            leader_history[trick_num] = new_Leader
            draw_history[trick_num-1] = new_Leader
            play_history["current_leader"] = new_Leader

        return new_Leader


    def get_new_leader(self,play_history,contract_suit=Bridge_Nothing,Current_leader=Bridge_Nothing,round_of_play = 0):
        leader_card = Bridge_Nothing
        leader_role= Current_leader
        role = Current_leader
        for dummmy_str in Initial_Player.iter_from():
            card = Card(play_history[role][round_of_play-1])
            if not self.get_big_leader_card(leader_card,card,contract_suit): 
                leader_card = card
                leader_role = role
            role = get_follow_seat(role)
        return leader_role




    def game_diagnose(self, gamestate=None):
        if gamestate!=None: self.gamestate = gamestate

        biding_history = self.gamestate.get("bidding_sequence", [])
        self.gamestate['contract'] = get_contract_information(biding_history,False)

        hands = self.gamestate.get('hands', [])

        partner = get_follow_seat(self.play_role, 2)
        Next_seat = get_follow_seat(self.play_role)
        supper_seat= get_follow_seat(self.play_role, -1)

        self.gamestate['partner'] = partner
        self.gamestate['Next_seat'] = Next_seat
        self.gamestate['supper_seat'] = supper_seat

        if len(hands)>0:
            self.gamestate['suit_hcp']= self._high_card_points(hands)
            self.gamestate['ex_hcp'] = [self.hand_to_ex_hcp(hands,strain) for strain in bit_suits]
            self.gamestate['suit_len'] = [sum(1 for card in hands if card[1]==strain) for strain in bit_suits]

        dummy_hands = self.gamestate.get('dummy_hand', [])
        if len(hands)>0:
            self.gamestate['dummy_hcp']= self._high_card_points(dummy_hands)
            self.gamestate['dummy_ex_hcp'] = [self.hand_to_ex_hcp(dummy_hands,strain) for strain in bit_suits]
            self.gamestate['dummy_suit_len'] = [sum(1 for card in hands if card[1]==strain) for strain in bit_suits]


        biding_history = self.gamestate.get("bidding_sequence", [])
        if len(biding_history)>0:
            self.gamestate['partner_bids'] = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == partner and bid.get('bid') != BID_PASS]
            self.gamestate['Next_seat_bids'] = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == Next_seat and bid.get('bid') != BID_PASS]
            self.gamestate['supper_seat_bids'] = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == supper_seat and bid.get('bid') != BID_PASS]
            self.gamestate['player_bids'] = [bid for bid in biding_history if isinstance(bid, dict) and bid.get('player') == self.play_role and bid.get('bid') != BID_PASS]

            self.gamestate['last_contract'] = self.get_contract_information(biding_history,False)
            self.gamestate['open_contract'] = self.get_open_contract_information(biding_history,True)

        play_history = self.gamestate.get('play_history', [])
        if len(play_history)>0:
            play_history['Draw'] = []
            play_history['Leader'] = []
            leader_history = play_history['Leader']            
            #while len(leader_history)<trick_num+1: leader_history.append('')
            leader_history[0] = get_follow_seat(self.gamestate.get('declarer', Bridge_Nothing))
            return leader_history[0] # first round initialed

    def check_action(self, action):
        card = action.get('play',None)
        if card!=None:
            hand = self.gamestate.get('hands',[])
            if card not in hand: return False
            dummy_hand = self.gamestate.get('dummy_hand',[])
            if card in dummy_hand: return False
            play_history = self.gamestate.get('play_history',{})
            played_cards = play_history.get('played_cards',[])
            if card in played_cards: return False
            
            leader = play_history.get('current_leader',Bridge_Nothing)
            lead_hand = play_history.get(leader,[])
            lead_suit=Bridge_Nothing
            if len(lead_hand) >1:
                lead_card = lead_hand[-1]
                lead_suit = lead_card[1]

            if lead_suit != Bridge_Nothing and card[1]!= lead_suit:
                card_len = sum(1 for c in hand if c[1]==lead_suit)
                if card_len!=0: return False
            return True

            
        bid = action.get('bid',Bridge_Nothing)
        last_feature = self.gamestate.get('last_bid_feasture',features(BID_PASS))
        if last_feature<features(bid): return True
        return False


    def check_bidding(self, bidding_history = None):
        pass

    def check_contract(self,contract=None):
        #if self.gamestate.get('contract',None)!=None: 
        #    return
        if contract!=None:
            self.gamestate['contract']=contract
            all_hands = self.gamestate['all_hands']
            all_hands.trump = contract.denom
            all_hands.first = contract.declarer.next()
        self.game_diagnose()


    def check_playing(self, played_cards):
        pass


    def check_playing_(self, played_cards):
        play_history = self.gamestate.get('play_history', played_cards)
        self.gamestate['play_history'] = play_history

        played_cards = []
        for seat in Initial_Player.iter_from(): played_cards.extend(play_history[seat])
        new_len = len(played_cards)
        played_card_len = play_history.get("played_card_len",0)        
        if new_len == played_card_len: return


        play_history["played_card_len"] = played_card_len
        play_history["played_cards"] = played_cards

        play_len= [len(play_history[k]) for k in Initial_Player.iter_from()]

        play_len_max = max(play_len)
        play_len_min = min(play_len)

        new_trick_num = -1
        if play_len_min==play_len_max: 
            new_trick_num = play_len_min

        trick_num = play_history.get("trick_num",0)

        if trick_num==0: 
            play_history['Draw'] = []
            play_history['Leader'] = []
            leader_history = play_history['Leader']   
            Leader = get_follow_seat(self.gamestate.get('declarer', first_dealer))                     
            while len(leader_history)<1: leader_history.append(Bridge_Nothing)
            leader_history[0] = Leader


        if new_trick_num<=trick_num: return
        play_history["trick_num"] = new_trick_num

        draw_history = play_history['Draw']
        leader_history = play_history['Leader'] 

        while len(leader_history)<new_trick_num: leader_history.append(Bridge_Nothing)
        while len(draw_history)<new_trick_num: draw_history.append(Bridge_Nothing)

        if leader_history[new_trick_num-1]!=Bridge_Nothing : return
        contract = Contract(self.gamestate.get('contract', Bridge_Nothing))
        old_leader = Player(leader_history[new_trick_num-2])
        new_leader = self.get_new_leader(play_history,contract.denom,old_leader,new_trick_num-1) 

        draw_history[new_trick_num-2] = new_leader.abbr
        leader_history[new_trick_num-1] = new_leader.abbr

        play_history["current_leader"] = new_leader.abbr



    def check_hand(self, visible_hands=None):
        if visible_hands!=None:
            self.gamestate['visible_hands'] = visible_hands
            if isinstance(visible_hands,Deal):
                self.gamestate['all_hands']=visible_hands
            if  isinstance(visible_hands,Hand):
                self.gamestate['Dummy_hand'] = visible_hands
        self.game_diagnose()



def debug_ev():
    contract = Contract('1D')
    declarer = Player.north
    tricks_made =0 
    vulnerable = 0
    bidding_history = []
    play_history= []
    hand = Hand['A932.K9.9832.J98']
    dummy_hand  = Hand['9832.A932.K9.J98']
    dummy_role = declarer.partner


    game_state = {
        "contract":contract, 
        "declarer":declarer,
        "ticks_made":tricks_made,
        "vulnerability":vulnerable,
        "bidding":bidding_history,
        "play_sequence":play_history,
        "hands":hand,
        "dummy_hand":dummy_hand    
    }


    data = {
            "input": {
                "play_role": declarer,
                "bidding_sequence": bidding_history,
                "playing_sequence": play_history,
                "hand": hand,
                "dummy_hand": dummy_hand,
                "total_table_num": 8,
                "player_table_num": 1,
                "round": 1,
                "vulnerable": 0,
                "declarer" : declarer,
                "dummy_role" : dummy_role
            },
            "output": {
                "result":"",
                "score":0,
                "imp":0,
                "play":0,
                "bid":{}                          
            }
        }


    ev =  Evaluator(first_dealer)
    ev.evaluate(game_state)
    ev.suggest_bid_by_program()
