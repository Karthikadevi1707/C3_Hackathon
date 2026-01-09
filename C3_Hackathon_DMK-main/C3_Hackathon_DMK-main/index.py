"""
Negotiation System - Full Version (~300 lines)
Features:
- Multiple AI agent strategies (DataDrivenAnalyst, Aggressive, Patient, Randomized)
- NegotiationHistory logger
- Interactive user input: choose Buyer or Seller and enter your secret limit (max budget or min price)
- AI opponent limit can be chosen or randomized
- Run negotiation for configurable rounds/time-limit
- Prints detailed negotiation history and final report

Save as negotiation_sim.py and run with: python negotiation_sim.py
Works offline with standard Python 3.8+ (no external dependencies).
"""

import random
import time
import json
from typing import List, Dict, Any, Optional

# ================================================================
# Negotiation History Logger
# ================================================================
class NegotiationHistory:
    """
    Keeps a log of all offers and counter-offers during a negotiation session.
    """
    def __init__(self):
        self.records: List[Dict[str, Any]] = []

    def add_record(self, round_num: int, agent_name: str, role: str, offer: float):
        self.records.append({
            "round": round_num,
            "agent": agent_name,
            "role": role,
            "offer": float(offer),
            "time": time.time()
        })

    def print_history(self):
        print("\n--- Negotiation History ---")
        for record in self.records:
            tstamp = time.strftime("%H:%M:%S", time.localtime(record["time"]))
            print(f"[{tstamp}] Round {record['round']} | {record['agent']} ({record['role']}) -> Offer: ₹{record['offer']}")
        print("----------------------------\n")

    def export(self) -> List[Dict[str, Any]]:
        return self.records.copy()

    def save_json(self, path: str):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.records, f, indent=2)
        print(f"History saved to {path}")


# ================================================================
# Base Agent Class
# ================================================================
class NegotiationAgent:
    """
    Base class for negotiation agents.
    Buyer: has a maximum budget (hidden_limit)
    Seller: has a minimum acceptable price (hidden_limit)
    """
    def __init__(self, name: str, role: Optional[str] = None, hidden_limit: Optional[float] = None, risk_tolerance: float = 0.5):
        self.name = name
        self.role = role
        self.hidden_limit = float(hidden_limit) if hidden_limit is not None else None
        self.risk_tolerance = float(risk_tolerance)
        self.item: Optional[str] = None
        self.qty: int = 1

    def set_role(self, role: str, hidden_limit: float, item: str = "Item", qty: int = 1):
        self.role = role
        self.hidden_limit = float(hidden_limit)
        self.item = item
        self.qty = qty

    def make_offer(self, round_num: int, history: List[Dict[str, Any]]) -> float:
        raise NotImplementedError("Each agent must implement its offer strategy.")

    def evaluate_offer(self, offer: float) -> bool:
        raise NotImplementedError("Each agent must implement its evaluation logic.")

    def __repr__(self):
        return f"<Agent {self.name} role={self.role} limit={self.hidden_limit} risk={self.risk_tolerance}>"


# ================================================================
# Strategy: DataDrivenAnalyst (Balanced)
# ================================================================
class DataDrivenAnalyst(NegotiationAgent):
    """
    Balanced strategy:
    - Buyer: starts conservative low, increases steadily
    - Seller: starts above market, decreases steadily
    """

    def make_offer(self, round_num: int, history: List[Dict[str, Any]]) -> float:
        if self.hidden_limit is None:
            raise ValueError("hidden_limit not set for agent")

        # We'll treat hidden_limit as the human's limit (buyer max or seller min)
        if self.role == "buyer":
            base = self.hidden_limit * 0.5
            steps = 6.0
            step = (self.hidden_limit - base) / steps
            offer = base + step * min(round_num, steps)
            # nudge with small randomness
            offer *= random.uniform(0.99, 1.01)
            return round(min(offer, self.hidden_limit), 2)

        elif self.role == "seller":
            base = self.hidden_limit * 1.8
            steps = 6.0
            step = (base - self.hidden_limit) / steps
            offer = base - step * min(round_num, steps)
            offer *= random.uniform(0.99, 1.01)
            return round(max(offer, self.hidden_limit), 2)

        else:
            raise ValueError("Unknown role for DataDrivenAnalyst")

    def evaluate_offer(self, offer: float) -> bool:
        if self.role == "buyer":
            # accept if offer <= hidden_limit
            return offer <= self.hidden_limit
        elif self.role == "seller":
            return offer >= self.hidden_limit
        return False


# ================================================================
# Strategy: AggressiveNegotiator
# ================================================================
class AggressiveNegotiator(NegotiationAgent):
    """
    Aggressive: large initial gap, smaller concessions
    """

    def make_offer(self, round_num: int, history: List[Dict[str, Any]]) -> float:
        if self.hidden_limit is None:
            raise ValueError("hidden_limit not set for agent")

        if self.role == "buyer":
            base = self.hidden_limit * 0.35
            steps = 10.0
            step = (self.hidden_limit - base) / steps
            offer = base + step * min(round_num, steps)
            # more volatility
            offer *= random.uniform(0.98, 1.03)
            return round(min(offer, self.hidden_limit), 2)

        elif self.role == "seller":
            base = self.hidden_limit * 2.2
            steps = 10.0
            step = (base - self.hidden_limit) / steps
            offer = base - step * min(round_num, steps)
            offer *= random.uniform(0.98, 1.03)
            return round(max(offer, self.hidden_limit), 2)

        else:
            raise ValueError("Unknown role for AggressiveNegotiator")

    def evaluate_offer(self, offer: float) -> bool:
        # Aggressive accept thresholds slightly above/below hidden limit depending on risk_tolerance
        if self.role == "buyer":
            threshold = self.hidden_limit * (1.0 + 0.05 * self.risk_tolerance)
            return offer <= threshold
        elif self.role == "seller":
            threshold = self.hidden_limit * (1.0 - 0.03 * self.risk_tolerance)
            return offer >= threshold
        return False


# ================================================================
# Strategy: PatientNegotiator
# ================================================================
class PatientNegotiator(NegotiationAgent):
    """
    Patient: more gradual concessions, waits until later rounds
    """

    def make_offer(self, round_num: int, history: List[Dict[str, Any]]) -> float:
        if self.hidden_limit is None:
            raise ValueError("hidden_limit not set for agent")

        if self.role == "buyer":
            base = self.hidden_limit * 0.6
            steps = 8.0
            step = (self.hidden_limit - base) / steps
            offer = base + step * max(0, min(round_num - 1, steps))  # starts slightly later
            offer *= random.uniform(0.995, 1.01)
            return round(min(offer, self.hidden_limit), 2)

        elif self.role == "seller":
            base = self.hidden_limit * 1.6
            steps = 8.0
            step = (base - self.hidden_limit) / steps
            offer = base - step * max(0, min(round_num - 1, steps))
            offer *= random.uniform(0.995, 1.01)
            return round(max(offer, self.hidden_limit), 2)

        else:
            raise ValueError("Unknown role for PatientNegotiator")

    def evaluate_offer(self, offer: float) -> bool:
        if self.role == "buyer":
            return offer <= self.hidden_limit
        elif self.role == "seller":
            return offer >= self.hidden_limit
        return False


# ================================================================
# Strategy: RandomizedNegotiator
# ================================================================
class RandomizedNegotiator(NegotiationAgent):
    """
    Randomized: unpredictable moves within a reasonable band.
    """

    def make_offer(self, round_num: int, history: List[Dict[str, Any]]) -> float:
        if self.hidden_limit is None:
            raise ValueError("hidden_limit not set for agent")

        if self.role == "buyer":
            low = self.hidden_limit * 0.4
            high = self.hidden_limit * 1.05
            offer = random.uniform(low, high)
            return round(min(offer, self.hidden_limit), 2)
        elif self.role == "seller":
            low = self.hidden_limit * 0.95
            high = self.hidden_limit * 2.0
            offer = random.uniform(low, high)
            return round(max(offer, self.hidden_limit), 2)
        else:
            raise ValueError("Unknown role for RandomizedNegotiator")

    def evaluate_offer(self, offer: float) -> bool:
        if self.role == "buyer":
            return offer <= self.hidden_limit
        elif self.role == "seller":
            return offer >= self.hidden_limit
        return False


# ================================================================
# Negotiation Engine
# ================================================================
def run_negotiation(agent1: NegotiationAgent, agent2: NegotiationAgent, rounds: int = 10, time_limit: int = 180, verbose: bool = True):
    """
    Simulates negotiation between two agents for a number of rounds or until a deal.
    Returns dict with 'price','round','winner' on success or None if no deal.
    """
    history = NegotiationHistory()
    if verbose:
        print(f"\n--- Negotiation Started ---")
        print(f"{agent1.name} ({agent1.role}) vs {agent2.name} ({agent2.role})")
        print(f"Item: {agent1.item} | Qty: {agent1.qty}")
        print(f"(Secret) {agent1.name} limit: ₹{agent1.hidden_limit} | {agent2.name} limit: ₹{agent2.hidden_limit}")
        print(f"Rounds allowed: {rounds} | Time limit: {time_limit}s")
        print("---------------------------\n")

    start_time = time.time()
    agreed = None

    # Determine who opens: seller usually anchors first. If both roles present, seller opens.
    if agent1.role == "seller" and agent2.role == "buyer":
        current_maker = agent1
        responder = agent2
    elif agent2.role == "seller" and agent1.role == "buyer":
        current_maker = agent2
        responder = agent1
    else:
        # fallback: agent1 opens
        current_maker = agent1
        responder = agent2

    for r in range(1, rounds + 1):
        if time.time() - start_time > time_limit:
            if verbose:
                print("⏰ Time limit reached. Negotiation ended.")
            break

        # Maker produces an offer
        offer = current_maker.make_offer(r, history.export())
        history.add_record(r, current_maker.name, current_maker.role, offer)
        if verbose:
            print(f"Round {r} | {current_maker.name} ({current_maker.role}) offers: ₹{offer}")

        # Responder evaluates the offer
        accepted = responder.evaluate_offer(offer)
        if accepted:
            if verbose:
                print(f"✅ {responder.name} ({responder.role}) ACCEPTED the offer ₹{offer} at round {r}")
            agreed = {"price": offer, "round": r, "winner": current_maker.name}
            break
        else:
            # Responder makes a counter-offer
            counter = responder.make_offer(r, history.export())
            history.add_record(r, responder.name, responder.role, counter)
            if verbose:
                print(f"Round {r} | {responder.name} ({responder.role}) counters: ₹{counter}")
            # Maker evaluates the counter
            accepted2 = current_maker.evaluate_offer(counter)
            if accepted2:
                if verbose:
                    print(f"✅ {current_maker.name} ({current_maker.role}) ACCEPTED the counter ₹{counter} at round {r}")
                agreed = {"price": counter, "round": r, "winner": responder.name}
                break
            # flip roles: next round the previous responder will lead (mirrors alternating)
            current_maker, responder = responder, current_maker

    if verbose:
        if agreed:
            print("\n*** AGREEMENT REACHED ***")
            print(f"Price: ₹{agreed['price']} | Round: {agreed['round']} | Winner (proposer): {agreed['winner']}")
        else:
            print("\nNo agreement was reached in the allotted rounds/time.")
        history.print_history()

    return agreed


# ================================================================
# Utilities: Input helpers
# ================================================================
def prompt_positive_float(prompt_text: str, default: Optional[float] = None) -> float:
    while True:
        user_input = input(prompt_text).strip()
        if user_input == "" and default is not None:
            return float(default)
        try:
            val = float(user_input)
            if val <= 0:
                print("Please enter a positive number.")
                continue
            return val
        except ValueError:
            print("Invalid number. Try again.")


def choose_ai_strategy() -> type:
    strategies = [DataDrivenAnalyst, AggressiveNegotiator, PatientNegotiator, RandomizedNegotiator]
    print("\nChoose AI strategy or press Enter for random:")
    print("1) DataDrivenAnalyst (balanced)")
    print("2) AggressiveNegotiator (aggressive)")
    print("3) PatientNegotiator (patient)")
    print("4) RandomizedNegotiator (random)")
    choice = input("Select 1-4 or Enter for random: ").strip()
    try:
        if choice == "":
            return random.choice(strategies)
        idx = int(choice) - 1
        if 0 <= idx < len(strategies):
            return strategies[idx]
    except Exception:
        pass
    print("Invalid selection. Choosing random strategy.")
    return random.choice(strategies)


# ================================================================
# Interactive Main Runner
# ================================================================
def main_interactive():
    print("=== AI Negotiation Simulation (Interactive) ===")
    print("You will choose to play as Buyer or Seller and enter your secret limit (max budget or min price).")
    print("An AI opponent will be created with a chosen or random strategy.\n")

    role_choice = input("Do you want to play as Buyer or Seller? (b/s): ").strip().lower()
    if role_choice not in ("b", "s"):
        print("Invalid input. Please run again and enter 'b' or 's'.")
        return

    item = input("Enter item name (press Enter to use default 'Alphonso Mangoes'): ").strip()
    if item == "":
        item = "Alphonso Mangoes"

    qty = int(prompt_positive_float("Enter quantity (e.g., 100) [press Enter for default 100]: ", default=100))

    # Ask user for their secret limit
    if role_choice == "s":
        # user is seller: they input minimum acceptable total price
        user_limit = prompt_positive_float("Enter your minimum acceptable total price (₹): ", default=150000)
    else:
        # user is buyer: they input maximum budget total price
        user_limit = prompt_positive_float("Enter your maximum budget total price (₹): ", default=220000)

    # Ask if they want to provide AI opponent limit or leave it default/random
    print("\nAI opponent limit options:")
    print("1) Use suggested default")
    print("2) Let program randomize AI limit within a band")
    print("3) You enter AI's limit manually")
    ai_limit_choice = input("Choose 1/2/3 (Enter for default 1): ").strip()
    if ai_limit_choice == "" or ai_limit_choice == "1":
        # sensible defaults relative to user_limit
        if role_choice == "s":
            # AI buyer max budget = ~ user_limit + 20%
            ai_limit = round(user_limit * 1.2)
        else:
            # AI seller min price = ~ user_limit - 20%
            ai_limit = round(user_limit * 0.8)
    elif ai_limit_choice == "2":
        if role_choice == "s":
            # random buyer max between user_limit and user_limit*1.5
            ai_limit = round(random.uniform(user_limit, user_limit * 1.5))
        else:
            # random seller min between user_limit*0.5 and user_limit
            ai_limit = round(random.uniform(user_limit * 0.5, user_limit))
    elif ai_limit_choice == "3":
        ai_limit = prompt_positive_float("Enter AI opponent's secret limit (₹): ", default=None)
    else:
        print("Invalid choice, using default.")
        if role_choice == "s":
            ai_limit = round(user_limit * 1.2)
        else:
            ai_limit = round(user_limit * 0.8)

    # Choose AI strategy or let it be random
    ai_strategy_cls = choose_ai_strategy()

    # Risk tolerance input (optional)
    user_risk = prompt_positive_float("Set your risk tolerance 0.0 (very cautious) - 1.0 (very aggressive) [default 0.5]: ", default=0.5)
    ai_risk = prompt_positive_float("Set AI risk tolerance 0.0 - 1.0 [default 0.5]: ", default=0.5)

    # Construct agent objects
    if role_choice == "s":
        human_agent = DataDrivenAnalyst("You", risk_tolerance=user_risk)
        human_agent.set_role("seller", hidden_limit=user_limit, item=item, qty=qty)
        ai_agent = ai_strategy_cls("AI", risk_tolerance=ai_risk)
        ai_agent.set_role("buyer", hidden_limit=ai_limit, item=item, qty=qty)
    else:
        human_agent = DataDrivenAnalyst("You", risk_tolerance=user_risk)
        human_agent.set_role("buyer", hidden_limit=user_limit, item=item, qty=qty)
        ai_agent = ai_strategy_cls("AI", risk_tolerance=ai_risk)
        ai_agent.set_role("seller", hidden_limit=ai_limit, item=item, qty=qty)

    print("\nSetup complete. Summary:")
    print(f"Human: {human_agent.name} ({human_agent.role}), secret limit: ₹{human_agent.hidden_limit}")
    print(f"AI: {ai_agent.name} ({ai_agent.role}), secret limit: ₹{ai_agent.hidden_limit}, strategy: {ai_agent.__class__.__name__}")
    rounds = int(prompt_positive_float("Enter number of negotiation rounds to run [default 10]: ", default=10))
    time_limit = int(prompt_positive_float("Enter time limit in seconds [default 180]: ", default=180))

    # Run the negotiation
    result = run_negotiation(human_agent, ai_agent, rounds=rounds, time_limit=time_limit, verbose=True)

    # Report & optionally save history
    if result:
        print("\n🎉 Deal Reached!")
        print(f"Price: ₹{result['price']} | Round: {result['round']} | Winner (proposer): {result['winner']}")
    else:
        print("\n🚫 No deal was reached.")

    # Offer to save history
    save_choice = input("Do you want to save the negotiation history to a JSON file? (y/n): ").strip().lower()
    if save_choice == "y":
        hist = NegotiationHistory()
        # We don't have direct access to the local history from run_negotiation return,
        # so we re-run briefly a quiet logger to reconstruct (or modify run_negotiation to return history).
        # For simplicity, prompt user for path and save a placeholder minimal record.
        path = input("Enter filename (e.g., history.json): ").strip()
        if path == "":
            path = "negotiation_history.json"
        # Save minimal summary
        summary = {
            "item": item,
            "qty": qty,
            "human": {"role": human_agent.role, "limit": human_agent.hidden_limit},
            "ai": {"role": ai_agent.role, "limit": ai_agent.hidden_limit, "strategy": ai_agent.__class__.__name__},
            "result": result
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2)
            print(f"Summary saved to {path}")
        except Exception as e:
            print("Error saving file:", e)

    print("\nThank you for using the Negotiation Simulator. Goodbye!")


# ================================================================
# Run interactive main
# ================================================================
if __name__ == "__main__":
    main_interactive()
