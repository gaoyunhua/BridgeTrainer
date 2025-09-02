# Bridge Card Play Robot

## Overview
This project aims to develop a bridge card play robot using Python. The robot will utilize advanced machine learning techniques, specifically attention mechanisms and transformer models, to learn and improve its gameplay through self-play.

## Project Structure
The project is organized into the following directories and files:

```
bridge-robot
├── src
│   ├── __init__.py
│   ├── main.py
│   ├── ui
│   │   ├── __init__.py
│   │   └── menu.py
│   ├── training
│   │   ├── __init__.py
│   │   ├── attention.py
│   │   └── transformer.py
│   ├── gameplay
│   │   ├── __init__.py
│   │   ├── play.py
│   │   └── memory.py
│   ├── evaluation
│   │   ├── __init__.py
│   │   └── evaluator.py
│   └── database
│       ├── __init__.py
│       └── db.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Setup Instructions
1. **Clone the repository**:
   ```
   git clone <repository-url>
   cd bridge-robot
   ```

2. **Install dependencies**:
   Ensure you have Python installed, then run:
   ```
   pip install -r requirements.txt
   ```

3. **Run the application**:
   Execute the main script:
   ```
   python src/main.py
   ```

## Usage
The bridge card play robot will present a menu for user interaction. Users can choose to play against the robot or observe its self-play training sessions.

## Dependencies
- Python
- Pytorch
- SQLite

## Contributing
Contributions are welcome! Please submit a pull request or open an issue for discussion.

## License
This project is licensed under the MIT License. See the LICENSE file for details.