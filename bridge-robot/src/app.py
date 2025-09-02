from flask import Flask, render_template, request, redirect, url_for, session
from ui.menu import Menu
from gameplay.robot import Robot
from datetime import datetime
from util.deal import *
import threading
import time
from evaluation.bid_rule import *

app = Flask(__name__)
app.config['AUTO_PLAY_ONLY'] = False  # Set to True to disable render whenqc all players are robots
menu = Menu()

app.secret_key = 'your_secret_key'  # Needed for session

Running = True
Serveringing = True

# Initialize robots with the transformer as their AI module

robots = { seat: Robot(seat) for seat in Initial_Player.iter_from() }

@app.route('/')
def home():
    return render_template('menu.html', options=menu.options)

@app.route('/start')
def start_game():
    hands = deal_hands()
    session['hands'] = hands
    session['bids'] = []
    session['current_player'] = first_dealer

    # Initialize or increment round and table info
    session['total_table_num'] = int(request.args.get('total_table_num', session.get('total_table_num', 1)))
    session['player_table_num'] = int(request.args.get('player_table_num', session.get('player_table_num', 1)))
    session['round'] = int(session.get('round', 0)) + 1  # Increment round each time /start is called

    # Vulnerable: 0=None, 1=NS, 2=EW, 3=Both (example logic, adjust as needed)
    session['vulnerable'] = int(request.args.get('vulnerable', (session.get('vulnerable', 0) + 1) % 4))

    for seat, robot in robots.items():
        robot.set_hand(hands[seat])

    return redirect(url_for('bidding'))

@app.route('/bidding', methods=['GET', 'POST'])
def bidding():
    hands = session.get('hands')
    bids = session.get('bids', [])
    current_player = session.get('current_player', first_dealer)
    players = seat_order

    # Example: North is manual, others are robots
    is_robot = session.get('player_' + current_player, 'robot') == 'robot'

    # If bidding is over, redirect to play
    if len(bids) >= 4 and all(b['bid'] == BID_PASS for b in bids[-4:]):
        session['game_status'] = 'Playing'
        return redirect(url_for('play'))

    if is_robot or request.method == 'POST':
        if is_robot:
            bid = robots[current_player].bid(hands[current_player], bids)
        else:
            bid = request.form.get('bid')
            if not bid:
                return render_template(
                    'bidding.html',
                    hands=hands,
                    bids=bids,
                    current_player=current_player,
                    players=players,
                    is_robot=is_robot
                )
        bids.append({'player': current_player, 'bid': bid})
        session['bids'] = bids
        idx = players.index(current_player)
        current_player = players[(idx + 1) % 4]
        session['current_player'] = current_player
        # Before each bid/play:
        for robot in robots.values():
            robot.update_bidding(bids)
        return redirect(url_for('bidding'))

    return render_template(
        'bidding.html',
        hands=hands,
        bids=bids,
        current_player=current_player,
        players=players,
        is_robot=is_robot
    )

@app.route('/load')
def load_game():
    # Placeholder for loading a saved game
    return render_template('game.html', message="Loading a saved game...")

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        auto_play = request.form.get('auto_play_only') == 'on'
        app.config['AUTO_PLAY_ONLY'] = auto_play
    return render_template('settings.html', auto_play_only=app.config['AUTO_PLAY_ONLY'])

@app.route('/exit')
def exit_game():
    # Save the model state before exiting
    try:
        # If you have a global or accessible model instance, call hibernate here
        # For example, if you use train_model to get the model, you may want to keep a reference
        # If not, you may need to load the latest model or create a new one to save
 #       from training.model import BridgeModel
        import os

#        model_path = "bridge_model.pt"
#        if os.path.exists(model_path):
            # If a model file exists, load and save again (refresh)
#            model = BridgeModel(
#                num_layers=5,           # example value, adjust as needed
#                d_model=128,            # example value, adjust as needed
#                num_heads=4,            # example value, adjust as needed
#                dff=256,                # example value, adjust as needed
#                input_vocab_size=100,   # set according to your encoding
#                target_vocab_size=100,   # set according to your output
#                rate=0.1
#            )
#            model.awaken(model_path)
#            model.hibernate(model_path)
        # If you have a global model instance, just call model.hibernate()

    except Exception as e:
        print(f"Error saving model on exit: {e}")

    session.clear()
    return render_template('exit.html')

@app.route('/play', methods=['GET', 'POST'])
def play():
    hands = session.get('hands')
    played_cards = session.get('played_cards', {seat:[] for seat in seat_order})
    bids = session.get('bids', [])
    current_player = session.get('current_player', first_dealer)
    players = seat_order
    game_status = session.get('game_status', 'Playing')
    start_time = session.get('start_time')
    if not start_time:
        start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        session['start_time'] = start_time

    is_robot = current_player != first_dealer

    # Check if all players are robots and AUTO_PLAY_ONLY is enabled
    all_robot = all(isinstance(robots[seat], Robot) and robots[seat].ai_module for seat in players)
    if app.config.get('AUTO_PLAY_ONLY') and all_robot:
        while any(len(hands[seat]) > 0 for seat in players):
            card = robots[current_player].play_card(hands[current_player], played_cards, None)
            if card:
                played_cards[current_player].append(card)
                hands[current_player].remove(card)
                session['played_cards'] = played_cards
                session['hands'] = hands

                # --- Expose all played cards to all robots ---
                for robot in robots.values():
                    robot.set_visible_opponent_hands(played_cards)
            idx = players.index(current_player)
            current_player = players[(idx + 1) % 4]
            session['current_player'] = current_player
            for robot in robots.values():
                robot.update_play(played_cards)
        session['game_status'] = 'Finished'
        return redirect(url_for('final'))

    if all(len(hands[seat]) == 0 for seat in players):
        for robot in robots.values():
            robot.update_play(played_cards)
            robot.set_visible_opponent_hands(played_cards)
        session['game_status'] = 'Finished'
        return redirect(url_for('final'))

    if is_robot or request.method == 'POST':
        if is_robot:
            card = robots[current_player].play_card(hands[current_player], played_cards, None)
            remove_card_from_hand(card, current_player, hands)
        else:
            card = request.form.get('card')
            if not card or card not in hands[current_player]:
                return render_template(
                    'play.html',
                    hands=hands,
                    played_cards=played_cards,
                    bids=bids,
                    current_player=current_player,
                    players=players,
                    game_status=game_status,
                    start_time=start_time,
                    is_robot=is_robot,
                    vulnerable=session.get('vulnerable', 0)
                )
        if card:
            played_cards[current_player].append(card)
            remove_card_from_hand(card, current_player, hands)
            session['played_cards'] = played_cards
            session['hands'] = hands

            # --- Expose all played cards to all robots ---
            for robot in robots.values():
                robot.set_visible_opponent_hands(played_cards)

            idx = players.index(current_player)
            current_player = players[(idx + 1) % 4]
            session['current_player'] = current_player
        for robot in robots.values():
            robot.update_play(played_cards)
        return redirect(url_for('play'))

    return render_template(
        'play.html',
        hands=hands,
        played_cards=played_cards,
        bids=bids,
        current_player=current_player,
        players=players,
        game_status=game_status,
        start_time=start_time,
        is_robot=is_robot,
        vulnerable=session.get('vulnerable', 0)
    )

@app.route('/final')
def final():
    hands = session.get('hands', {})
    bids = session.get('bids', [])
    played_cards = session.get('played_cards', {seat:[] for seat in seat_order})
    start_time = session.get('start_time')
    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    tricks_made = sum(len(played_cards[seat]) for seat in played_cards) // 4
    contract = bids[-1]['bid'] if bids else Bridge_Nothing
    declarer = bids[-1]['player'] if bids else Bridge_Nothing

    # Use Robot method for training instead of direct train_model
    if declarer in robots:
        robots[declarer].bidding_history = bids
        robots[declarer].play_history = played_cards
        robots[declarer].tricks_made = tricks_made
        robots[declarer].total_table_num = session.get('total_table_num', 1)
        robots[declarer].player_table_num = session.get('player_table_num', 1)
        robots[declarer].round_num = session.get('round', 1)
        robots[declarer].vulnerable = session.get('vulnerable', 0)
        robots[declarer].hand = hands.get(declarer, [])
        # Set dummy hand if available (e.g., for declarer, dummy is next player after declarer)
        dummy_seat = get_follow_seat(declarer,2)
        robots[declarer].dummy_hand = hands.get(dummy_seat, [])
        robots[declarer].train_robot_on_game(epochs=1)

    # Increment round number for the next game
    session['round'] = int(session.get('round', 1)) + 1

    result = {
        "contract": contract,
        "declarer": declarer,
        "tricks_made": tricks_made,
        "start_time": start_time,
        "end_time": end_time,
        "bids": bids,
        "played_cards": played_cards,
        "hands": hands
    }
    return render_template('final.html', result=result)

@app.route('/set_players', methods=['POST'])
def set_players():
    for seat in seat_order:
        session['player_' + seat] = request.form.get('player_' + seat, 'robot')
    return redirect(url_for('home'))

def remove_card_from_hand(card, current_player, hands):
    """
    Ask the robot to remove the card from its hand.
    """
    # Use the Robot's set_hand to update its hand after removal
    if card in hands[current_player]:
        hands[current_player].remove(card)
        robots[current_player].set_hand(hands[current_player])
    else:
        print(f"ERROR: Card {card} not in {current_player}'s hand: {hands[current_player]}")

# Create a stop event for the background training thread
background_training_stop_event = threading.Event()

def background_training_loop():
    """Background loop for continuous robot self-play and training."""

    total_round_num = 8
    round_num = 1    
    Auto_Board = Board(board_num=round_num)  
    Auto_Board.info['total_round_num'] = total_round_num
    Current_dealer = Auto_Board.dealer


    while not background_training_stop_event.is_set()  :
        # Simulate a full game with four robots
        if not Running: break

        hands = deal_hands()

        print(f'Hand : {hands}')
        bids = []
        played_cards = {seat:[] for seat in Current_dealer.iter_from()}


        if round_num >= total_round_num: 
            round_num = 1
        else:
            round_num = round_num + 1


        for seat, robot in robots.items():
            robot.set_hand(hands)
            robot.update_bidding(bids)
            robot.total_table_num = 8  # or set as needed
            robot.total_round_num = total_round_num
            robot.player_table_num = 1  # or set as needed
            robot.round_num = round_num       # or increment as needed
            robot.contract = Bridge_Nothing 
            robot.tricks_made = None
            robot.vulnerable = Vul.from_board(round_num)        # or set as needed
            robot.dummy_hand =  []
            # expose play to all  robot
            robot.update_play(played_cards)
            #print(f'played_cards-->{played_cards}')

        # Bidding phase
        current_player = Current_dealer
        pass_count = 0
        bids_len = 0
        contract = Bridge_Nothing
        declarer = Bridge_Nothing
        tricks_made = 0
        evualator = current_player

        end_mode= END_PLAY

        while bids_len <200 :
            current_robot = robots[current_player]
            bid = current_robot.bid(hands[current_player], bids)

            if TRAINING_MODE=='open_training':
                end_mode=TRAINING_MODE
                bid = END_PLAY
                break

            if bid==END_PLAY: 
                end_mode='bad_bid'
                break #quit bid when error out

            if not bid:
                #print(f"Robot {current_player} did not provide a valid bid, passing.")
                bid = BID_PASS
            if bid == BID_PASS: pass_count += 1
            else: pass_count = 0

            bids.append({'player': current_player, 'bid': bid})
            bids_len = len(bids) 
            #expose bid to all  robot
            for robot in robots.values():
                robot.update_bidding(bids) 
            #next play

            current_player = current_robot.check_next_bid()

            if (bids_len>3 and pass_count>=3) :
                #print("All players passed, ending bidding phase.",bids_len)
                contract = get_contract_information(bids)
                declarer = contract.declarer
                end_mode='pass_play'          
                break   

#        if contract!="":
            #print(f"Training on bad bid game: Round {round_num}, Contract: {contract}, Declarer: {declarer}, Tricks Made: {tricks_made},bidding {bids}")            
#            evu_robot = robots[declarer]
#            dummy_seat = {'North': 'South', 'South': 'North', 'East': 'West', 'West': 'East'}[declarer]
#            evu_robot.dummy_hand = hands.get(dummy_seat, [])      
#            evu_robot.contract = contract   
#            evu_robot.declarer = declarer     
#            evu_robot.visible_opponent_hands = hands            
#            evu_robot.evualate_and_train(epochs=1,start_right_now=True)
#            evu_robot.visible_opponent_hands = {}     


        #print(current_player,declarer)
        #print(f"Robot {current_player} contract:{contract} bidding len:{bids_len}, bids: {bids},pass count {pass_count}")

        if TRAINING_MODE=='bid_training':
            evu_robot = robots[current_player]
            end_mode='train_anyway'
            bid = END_PLAY


        if bid == END_PLAY or  contract == BID_PASS or declarer == Bridge_Nothing or contract == Bridge_Nothing: 
            evualator = current_player
            pass
        else:
            # Play phase
            #print(f"Robot {current_player} contract:{contract} bidding len{bids_len}, {bids}, last bid: {bid}")
            for robot in robots.values():
                    robot.set_contract(contract)
                    #robot.declarer = declarer

            #First_leader_robot_player =  get_follow_seat(declarer,1)
            current_robot_player = robots[declarer]
            dummy_robot_player =  declarer.next(2)
            current_player = current_robot_player.check_next_player()
            First_leader_robot_player = current_player
            while any(len(hands[seat]) > 0 for seat in Initial_Player.iter_from()):

                #print(current_player,declarer,hands[current_player])
                current_robot_player = robots[current_player]

                #play a card
                card = current_robot_player.play_card()

                # dummy hand set
                if First_leader_robot_player!=Bridge_Nothing:
                    for seat in Current_dealer.iter_from():
                        if seat == dummy_robot_player:
                            robots[seat].set_dummy_hand(declarer,robots[declarer].hand)
                        else:
                            robots[seat].set_dummy_hand(dummy_robot_player,robots[dummy_robot_player].hand)
                    First_leader_robot_player=Bridge_Nothing

                #print (f"Play card--{card}")

                if card==END_PLAY: #bad play
                    end_mode='bad_play'
                    break
                else:
                    #print(played_cards)
                    played_cards[current_player].append(card)
                    #print(f'after append : {played_cards}')
                    #if card in hands[current_player] : hands[current_player].remove(card)

                #next player
                current_player = current_robot_player.check_next_player() #pick next player

                #print('next card')
            evualator == declarer

            # Prepare training data and let the robot train
            #tricks_made = sum(1 for seat in played_cards['Draw'] if seat==declarer)
            #tricks_made = tricks_made + sum(1 for seat in played_cards['Draw'] if seat==get_follow_seat(declarer,2))
            #played_cards['tricks_made'] = tricks_made
        #print (f'end_mode : {end_mode}')
        #print(f"Robot {current_player} contract:{contract} bidding len{bids_len}, {bids},{played_cards}, last bid: {bid}")
        

        if end_mode==END_PLAY:
            evu_robot = robots[evualator]
            #print(f"Training on game: Round {round_num}, Contract: {contract}, Declarer: {declarer}, Tricks Made: {tricks_made},played_cards{played_cards}")
            evu_robot.bidding_history = bids
            evu_robot.play_history = played_cards
            evu_robot.tricks_made = played_cards.get('tricks_made',0)
            evu_robot.vulnerable = 0        # or set as needed
            evu_robot.hand = hands.get(evualator, [])
            evu_robot.contract = contract 
            evu_robot.declarer = declarer
            evu_robot.evualate_and_train(epochs=1)
            #print(f"Training on game: Round {round_num}, Contract: {contract}, Declarer: {evualator}, Tricks Made: {tricks_made}")            
        #print (current_player,declarer,evualator)
        evu_robot = robots[current_player]
        if end_mode=='bad_bid':
            #print(f"Training on bad bid game: Round {round_num}, Contract: {contract}, Declarer: {declarer}, Tricks Made: {tricks_made},bidding {bids}")            
            evu_robot.bidding_history = bids         
            #print(robots[declarer].dummy_hand )
            #print(robots[declarer].hand )
            #print(robots[declarer]).declarer = declarer
            print(f"Bids :{evu_robot.bidding_history}")
            #print(f"Played Cards:{robots[declarer].Splay_history}")
            evu_robot.evualate_and_train(epochs=10,start_right_now=True)
            #robots[declarer].train_robot_on_game(epochs=1)

        if  end_mode=='train_anyway':
            evu_robot.evualate_and_train(epochs=1,start_right_now=True)
            evu_robot.go_train(epochs=1,start_right_now=True)
            evu_robot.save_game_to_file()


        if  end_mode=='pass_play':
            #print(f"Training on bad bid game: Round {round_num}, Contract: {contract}, Declarer: {declarer}, Tricks Made: {tricks_made},bidding {bids}")            
            show_bidding(bids)
            show_playing(played_cards)            
            evu_robot.bidding_history = bids 
            evu_robot.tricks_made = played_cards['tricks_made']
            evu_robot.contract = contract   
            evu_robot.declarer = declarer     
            evu_robot.visible_opponent_hands = hands         
            show_contract_result(evu_robot.contract)               
            evu_robot.evualate_and_train(epochs=DEFAULT_EPOCHS,start_right_now=True)


        if end_mode=='bad_play':
            print(f"Training on bad play game: Round {round_num}, Contract: {str(contract)}, Declarer: {str(declarer)}, Tricks Made: {tricks_made}")
            show_bidding(bids)
            show_playing(played_cards)
            evu_robot.bidding_history = bids
            evu_robot.play_history = played_cards
            evu_robot.declarer = declarer                         
            evu_robot.evualate_and_train(epochs=10)


        if SAVE_PLAY_RESULT:
            #evu_robot.evualate()
            evu_robot.save_game_to_file()
            pass
        # Increment round number for the next game
        # session['round'] = int(session.get('round', 1)) + 1
        # if session['round']>session['total_round_num']:
        #    session['round'] = 1

        #Next
        Current_dealer = Current_dealer.next()

        # Optional: sleep to reduce CPU usage

        time.sleep(0.01)



# Start the background training thread when the app startss
training_thread = threading.Thread(target=background_training_loop, daemon=True)
training_thread.start()

def start_background_training():
    """Start the background training thread if not already running."""
    global training_thread
    if not training_thread.is_alive():
        background_training_stop_event.clear()
        training_thread = threading.Thread(target=background_training_loop, daemon=True)
        training_thread.start()

@app.after_request
def restart_background_training(response):
    """Restart background training after each request ends."""
    start_background_training()
    return response

@app.before_request
def stop_background_training():
    """Stop background training when a page request is received."""
    background_training_stop_event.set()


from evaluation.evaluator import debug_ev
import keyboard  # For detecting key press


def run_app():
    app.run(debug=True, use_reloader=False)  # Disable reloader to avoid double threading
    

if __name__ == '__main__':
    # Start Flask app in a separate thread
    flask_thread = threading.Thread(target=run_app)
    flask_thread.start()

    print("Press 'q' to stop the server...")

    # Wait for 'q' key press to stop
    while True:
        if keyboard.is_pressed('q'):
            if Running:
                Running = False
                print("Stopping training server...")
            else: 
                Running = True
                print("Starting training server...")
            #training_thread.stop()k

        if keyboard.is_pressed('k'):
            Running = False
            print("Stop and abort training server...")
            break
        if keyboard.is_pressed('s'):
            print("Saving model...")
            robots[Initial_Player].save_or_refresh_model()  # or any robot instance    

        time.sleep(0.2)

    # Optional: join the thread or exit
    # Note: Flask doesn't provide a built-in way to stop the server programmatically
    # You may need to use a more advanced server like `waitress` or `gunicorn` for full control

