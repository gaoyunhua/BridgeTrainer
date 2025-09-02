from reasoning.reasoning import Reasoning  # <-- Import your reasoning class
from training.train import train_bridge_model,training_dataset
from evaluation.evaluator import Evaluator
from training.model import BridgeModel
from util.deal import *
import torch



# Define your transformer AI module
train_engine = BridgeModel(
    num_layers=64,           # example value, adjust as needed
    d_model=128,            # example value, adjust as needed
    num_heads=16,            # example value, adjust as needed
    dff=64,                # example value, adjust as needed
    input_feature_dim=10,   # set according to your encoding
    output_feature_dim=10,   # set according to your output
    MaximumSquenceLen = 100,
    rate=0.1
)

train_engine.to(torch.device('cuda' if torch.cuda.is_available() else 'cpu'))
# Instantiate the reasoning engine with the same AI module as the robot
reasoning_engine = Reasoning(ai_module=train_engine)


class Robot:
    def __init__(self, name, train_ai_module=train_engine, reasoning=reasoning_engine):
        self.name = name
        self.hand = []
        self.bidding_history = []
        self.play_history = []
        self.dummy_hand = []
        self.visible_opponent_hands = {}  # e.g., {'West': [...], 'East': [...]}
        self.reasoning = reasoning
        train_ai_module.awaken
        self.ai_module = train_ai_module  # Reference to new trained AI   
        #self.gamestate={}
        self.game_evaluator = Evaluator(play_role = self.name)     
        self.evaluate_result =Bridge_Nothing
        self.tricks_made = 0
        self.total_table_num = 8
        self.player_table_num = 1
        self.round_num = 1
        self.total_round_num = 1
        self.vulnerable = 0
        self.contract=Bridge_Nothing
        self.declarer=Bridge_Nothing
        self.play_result=Bridge_Nothing
        self.bid_result=Bridge_Nothing
        self.dummy_role=Bridge_Nothing


    def set_hand(self, hand):
        """Set the robot's hand at the start of the game."""
        self.hand = hand[self.name].copy()  # Ensure the robot has its own copy of the hand
        #self.hand.sort()
        self.bidding_history = []
        self.play_history = []
        self.dummy_hand = []
        self.visible_opponent_hands = {}  # e.g., {'West': [...], 'East': [...]}        
        self.evaluate_result =Bridge_Nothing
        self.tricks_made = 0
        self.contract=Bridge_Nothing
        self.declarer=Initial_Player 
        #self.game_evaluator.gamestate['all_hands'] = hand
        self.game_evaluator = Evaluator(play_role = self.name)  
        self.game_evaluator.check_hand(hand)

    def set_contract(self, contract):
        self.contract = contract
        self.declarer = contract.declarer
        self.game_evaluator.check_bidding(self.bidding_history)
        self.game_evaluator.check_contract(contract)

    def set_dummy_hand(self, dummy_role,hand):
        self.dummy_hand = hand.copy()  # Ensure the robot has its own copy of the dummy hand
        self.dummy_role = dummy_role
        self.game_evaluator.check_hand({'player': dummy_role, 'hand': hand})

    def update_bidding(self, bids):
        """Update the robot's view of the bidding history."""
        self.bidding_history = bids
        self.game_evaluator.check_bidding(self.bidding_history)

    def update_play(self, played_cards):
        """Update the robot's view of the play history."""
        self.play_history = played_cards
        self.game_evaluator.check_playing(self.play_history)

    def set_visible_opponent_hands(self, visible_hands):
        """Set hands that are visible to the robot (e.g., dummy hand)."""
        self.visible_opponent_hands = visible_hands.copy()
        self.game_evaluator.check_hand(self.visible_opponent_hands)

    def bid(self, hand=[], bidding_history=[]):
        self.evualate()
        good_to_go = self.have_no_score()
        #print(self.evaluate_result)
        #self.play_result=''
        #good_to_go = self.check_and_train()

        #print (good_to_go,bidding_history)

        reasoning_data=self.collect_train_data()         
        bid_result = self._bid(reasoning_data)
        #print (bid_result)
        #print(self.name, self.evaluate_result, self.play_result,self.hand )
        #self.evaluate_result = {'result':self.play_result,'score':0}
        
        if not good_to_go: 
            print(self.name, self.evaluate_result, self.play_result,self.bidding_history )
            self.bid_result = Bridge_Nothing

            score = self.evaluate_result["score"]
            if score >=ABNORMAL_FAILED_SCORE:
                self.evaluate_result["score"]=ABNORMAL_FAILED_SCORE
            training_dataset.append(self.collect_train_data())
            self.evaluate_result["score"]=score

            self.go_train()            
            return END_PLAY #end game

        self.bid_result = bid_result
        self.play_result = CARD_DEFAULT
        training_dataset.append(self.collect_train_data())
        self.check_and_train()  

        if self.bid_result==Bridge_Nothing: return END_PLAY
        return self.bid_result



    def _bid(self, train_data):
        if self.reasoning and hasattr(self.reasoning, "suggest_bid"):
            #print(f"collect_train_data: {data}")  
            bid_result = self.reasoning.suggest_bid(train_data)
            #print(f"Robot {self.name} suggests bid: {bid_result}")
            if bid_result != Bridge_Nothing:
                if self.game_evaluator.check_action({"bid": bid_result}): 
                    return self.game_evaluator.suggest_bid_by_program(train_data,bid_result) 

        return self.game_evaluator.suggest_bid_by_program(train_data)        


    def play_card(self, hand=[], played_cards=[], trick=None):
        self.evualate()

        #print(self.evaluate_result)
        good_to_go = self.have_no_score()
        #print(self.play_history)
        reasoning_data=self.collect_train_data()         
        play_result,score = self._play(reasoning_data)
        #print('reason play check:',self.evaluate_result, self.play_result,good_to_go)  
        # 
        if not good_to_go: 
            #print(self.name, self.evaluate_result, self.play_result,self.play_history )
            self.play_result = Bridge_Nothing

            score = self.evaluate_result["score"]
            if score >=ABNORMAL_FAILED_SCORE:
                self.evaluate_result["score"]=ABNORMAL_FAILED_SCORE
            training_dataset.append(self.collect_train_data())
            self.evaluate_result["score"]=score   

            self.go_train()    
                                
            return END_PLAY #end game
                    
        self.play_result = play_result
        self.bid_result = Bridge_Nothing
        training_dataset.append(self.collect_train_data())
        self.check_and_train()  

        if self.play_result==None: 
            return END_PLAY
        return self.play_result
        






    def check_next_player(self):
        self.evualate()
        self.game_evaluator.check_playing(self.play_history)
        return self.game_evaluator.draw_role(self.play_history,self.contract)

    def check_next_bid(self):
        return self.name.next()

    def _play(self, train_data):
        # Use reasoning engine if available
        if self.reasoning and hasattr(self.reasoning, "suggest_play"):
            card = self.reasoning.suggest_play(train_data)
            if card != Bridge_Nothing:
                # print(f"Robot {self.name} suggests play: {card}")
                if  self.game_evaluator.check_action({"play": card}):
                    return self.game_evaluator.suggest_play_by_program(train_data,card)        
        return self.game_evaluator.suggest_play_by_program(train_data)            


    def collect_train_data(self):

        #if len(self.bidding_history)< 3:
            #print(f"Robot {self.name} has insufficient bidding history for evaluation.")
        #    return []   
        #contract = self.bidding_history[-3]['bid'] if self.bidding_history else "None"
        #declarer = self.bidding_history[-3]['player'] if self.bidding_history else "None"

        #dummy_seat = {'North': 'South', 'South': 'North', 'East': 'West', 'West': 'East'}[self.name]
        #dummy_hand = self.visible_opponent_hands.get(dummy_seat, [])      


        #print (f"self.bidding_history {self.bidding_history}")        
        #print (f"self.play_history {self.play_history}")
        #extended_playing_sequence = {"North": extend_list_to_fixed_length(self.play_history.get("North", []),13,''),
        #                    "East": extend_list_to_fixed_length(self.play_history.get("East", []),13,''),
        #                    "South": extend_list_to_fixed_length(self.play_history.get("South", []),13,''),
        #                    "West": extend_list_to_fixed_length(self.play_history.get("West", []),13,'')}
        

        return {
            "input": {
                "play_role": self.name,
                "bidding_sequence": self.bidding_history,
                "playing_sequence": self.play_history,
                "hand": self.hand,
                "dummy_hand": self.dummy_hand,
                "total_table_num": self.total_table_num,
                "player_table_num": self.player_table_num,
                "round": self.round_num,
                "vulnerable": self.vulnerable,
                "declarer" : self.declarer,
                "dummy_role" : self.dummy_role
            },
            "output": {
                "result":self.evaluate_result.get('result',Bridge_Nothing),
                "score":self.evaluate_result.get('score',0),
                "imp":self.evaluate_result.get('imp',0),
                "play":{'player':self.name,'play':self.play_result},
                "bid":{'player':self.name,'bid':self.bid_result}                           
            }
        }

    def train_robot_on_game(self, epochs=1):
        """
        Prepare training data from this robot's current game state and train the model.
        """
        # Prepare expose_hands: should be a list of 4 hands (lists of card strings)
        # train_data = self.collect_train_data()
        if len(training_dataset) == 0:
            #print(f"Robot {self.name} has no training data to train on.")
            return
        train_bridge_model(self.ai_module, epochs=epochs)

    def save_or_refresh_model(self, model_path="bridge_model.pt"):
        """
        Load the model from disk if it exists, then save (refresh) it.
        """
        #self.ai_module.awaken(model_path)
        self.ai_module.hibernate()


    def have_no_score(self):
        if isinstance(self.evaluate_result, dict):
            score = self.evaluate_result.get('score',0)
            if score == 0:
                return True
        return False        

    def check_and_train(self, epochs=1,score = 0, start_right_now=False,Save_model=False):
        """
        Check if the model exists, train it if it does not, and save it.
        """
        if not self.have_no_score():
            self.go_train( epochs,start_right_now,Save_model)
            return True
        return False
        

    def go_train(self, epochs=1,start_right_now=False,Save_model=False):

        """
        Check if the model exists, train it if it does not, and save it.
        """
        IMP = self.evaluate_result.get('imp',0)
        if IMP==0 : IMP  = convert_score_to_imp(self.evaluate_result.get('score',0))

        if start_right_now:
            #training_dataset.append(self.collect_train_data())
            training_dataset.backward_data_score(IMP,self.round_num,self.name)
            self.train_robot_on_game(epochs)
            if Save_model:
                self.save_or_refresh_model()
        else:
            data = self.collect_train_data()
            if data:
                #print(f"Robot {self.name} collected training data: {training_dataset.data}")
                
                if (IMP-ABNORMAL_FAILED_IMP)>=0 or (IMP+ABNORMAL_FAILED_IMP)<=0: # not others when critical happen, critical_score = 10000
                    #print('----->\n',training_dataset.data)
                    training_dataset.backward_data_score(IMP,self.round_num,self.name,2,True,False)
                    #print(training_dataset.data,'<----\n')
                    #print(self.evaluate_result,'<----\n')
                else:
                    #print('----->\n',training_dataset.data)
                    training_dataset.backward_data_score(IMP,self.round_num,self.name,0,True,True)
                    #print(training_dataset.data,'<----\n')
                    #print(self.evaluate_result,'<----\n')
                #training_dataset.append(data)
                #print(f"contract is {self.name} : {self.contract}")
                if self.check_train_start():
                    #print(f"Robot {self.name} is ready to train on collected data.bidding_history : {self.bidding_history} {self.hand} {score}",)
                    self.train_robot_on_game(epochs)
                    if Save_model:
                        self.save_or_refresh_model()                        
        return False
    #print(f"Robot {self.name} evaluation result: {data} result_detail: {self.evaluate_result}")

    def save_game_to_file(self):
        training_dataset.append(self.collect_train_data(),save_to_file=True)

    def check_train_start(self):
        """
        Check if the training should start based on the collected data.
        This method can be called periodically or at specific game events.
        """
        #print(f"Robot {self.name} at round : {self.round_num} in total round : {self.total_round_num} in table :{self.player_table_num}  in total table : {self.total_table_num} checking if training should start.")
        if round(self.round_num) == self.total_round_num:
            #print(f"Robot {self.name} is at the start of a new round. Checking training data.")
            if len(training_dataset) > 0:
                if len(self.play_history) == CARDS_TOTAL_NUM:
                    #print(f"Robot {self.name} has played all cards in this round. Training will start.")
                    return True
                #print(f"Robot {self.contract} has not played all cards yet. Training will not start.")
                #print(f"contract is {self.name} : {self.contract}")
                #print(f"Robot {self.name} has played {(self.play_history[self.name])} cards in this round.")

                if self.contract == BID_PASS  and len(self.play_history[self.name]) == 0:
                    #print(f"Robot {self.name} has passed and has no played cards. Training will start.")
                    #print(f"Robot {self.name} has collected training data: {len(training_dataset.data)} entries.")
                    #print(f"contract is {self.name} : {self.contract}")
                    return True
                score = self.evaluate_result.get('imp',0)
                if score != 0:
                    #print(f"Robot {self.name} at round : {self.round_num} in total round : {self.total_round_num} in table :{self.player_table_num}  in total table : {self.total_table_num} checking if training should start.")
                    return True     
        return False

    def evualate_and_train(self, epochs=1,start_right_now=False,Save_model=False):
        if not TRAIN_MODULE_ENABLE: return
        self.evualate()
        #print(self.evaluate_result)
        self.check_and_train(epochs,start_right_now,Save_model)

    def evualate(self):
        """
        Evaluate the current game state using the Evaluator.
        Returns the evaluation result.
        """
        #print(f"Robot {self.name} evaluation.")
        if hasattr(self.game_evaluator, "evaluate"):

            result=self.game_evaluator.evaluate({
                "contract":self.contract, 
                "declarer":self.declarer,
                "ticks_made":self.tricks_made,
                "vulnerability":self.vulnerable,
                "bidding":self.bidding_history,
                "play_sequence":self.play_history,
                "hands":self.hand,
                "dummy_hand":self.dummy_hand,
                "visible_hand":self.visible_opponent_hands
            })            

            if result is not None:
                self.evaluate_result = result
                return True
            #print(f"Robot {self.name} evaluation failed or no evaluation method available.")
            self.evaluate_result = "Evaluation failed or no evaluation method available."
        else:
            #print(f"Robot {self.name} has no evaluation method available.")
            self.evaluate_result = "No evaluation method available."
            return False
        #print(f"Robot {self.name} evaluation failed.")
        self.evaluate_result = "Evaluation failed."
        return False