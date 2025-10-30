"""
Utility functions for SolFi Lending Platform
"""

import hashlib
import hmac
import base58
import json
from typing import Optional, Dict, Any, List, Tuple
from decimal import Decimal
from datetime import datetime, timedelta
import requests
from functools import lru_cache
import streamlit as st

from solders.pubkey import Pubkey
from solders.keypair import Keypair

# Constants
LAMPORTS_PER_SOL = 1_000_000_000
SECONDS_PER_DAY = 86400

# Price Oracle URLs (for mainnet - would use Pyth/Switchboard in production)
PRICE_FEEDS = {
    'SOL/USD': 'https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd',
    'USDC/USD': 'https://api.coingecko.com/api/v3/simple/price?ids=usd-coin&vs_currencies=usd',
}


class PriceOracle:
    """Price oracle for getting token prices"""

    @staticmethod
    @lru_cache(maxsize=10)
    def get_price(token: str = 'SOL') -> float:
        """Get current price of a token in USD"""
        try:
            if token == 'SOL':
                response = requests.get(PRICE_FEEDS['SOL/USD'], timeout=5)
                data = response.json()
                return float(data['solana']['usd'])
            elif token == 'USDC':
                return 1.0  # Stablecoin
            else:
                return 0.0
        except:
            # Fallback price
            return 30.0 if token == 'SOL' else 1.0

    @staticmethod
    def get_price_with_confidence(token: str = 'SOL') -> Tuple[float, float]:
        """Get price with confidence interval"""
        price = PriceOracle.get_price(token)
        confidence = 0.01  # 1% confidence interval
        return price, price * confidence


class InterestRateModel:
    """Interest rate calculation models"""

    @staticmethod
    def calculate_utilization_rate(total_borrowed: float, total_supplied: float) -> float:
        """Calculate pool utilization rate"""
        if total_supplied == 0:
            return 0
        return (total_borrowed / total_supplied) * 100

    @staticmethod
    def jump_rate_model(utilization: float,
                        base_rate: float = 2.0,
                        multiplier: float = 0.1,
                        jump_multiplier: float = 0.5,
                        kink: float = 80.0) -> float:
        """
        Jump rate model (used by Compound/Aave)
        - Below kink: base_rate + utilization * multiplier
        - Above kink: sharp increase with jump_multiplier
        """
        if utilization <= kink:
            return base_rate + (utilization * multiplier)
        else:
            normal_rate = base_rate + (kink * multiplier)
            excess_utilization = utilization - kink
            return normal_rate + (excess_utilization * jump_multiplier)

    @staticmethod
    def linear_rate_model(utilization: float,
                          base_rate: float = 2.0,
                          slope: float = 0.15) -> float:
        """Simple linear interest rate model"""
        return base_rate + (utilization * slope)

    @staticmethod
    def calculate_apy(apr: float, compounding_periods: int = 365) -> float:
        """Convert APR to APY"""
        return ((1 + apr / 100 / compounding_periods) ** compounding_periods - 1) * 100


class RiskManager:
    """Risk management calculations"""

    @staticmethod
    def calculate_ltv(loan_amount: float, collateral_value: float) -> float:
        """Calculate Loan-to-Value ratio"""
        if collateral_value == 0:
            return float('inf')
        return (loan_amount / collateral_value) * 100

    @staticmethod
    def calculate_health_factor(collateral_value: float,
                                borrowed_value: float,
                                liquidation_threshold: float = 0.8) -> float:
        """
        Calculate health factor
        > 1: Safe
        < 1: Can be liquidated
        """
        if borrowed_value == 0:
            return float('inf')
        return (collateral_value * liquidation_threshold) / borrowed_value

    @staticmethod
    def calculate_liquidation_price(borrowed_amount: float,
                                    collateral_amount: float,
                                    liquidation_threshold: float = 0.8) -> float:
        """Calculate the price at which position gets liquidated"""
        if collateral_amount == 0:
            return float('inf')
        return borrowed_amount / (collateral_amount * liquidation_threshold)

    @staticmethod
    def calculate_borrow_limit(collateral_value: float,
                               collateral_factor: float = 0.75) -> float:
        """Calculate maximum borrow amount based on collateral"""
        return collateral_value * collateral_factor


class WalletManager:
    """Wallet management utilities"""

    @staticmethod
    def generate_keypair() -> Tuple[str, str]:
        """Generate a new Solana keypair"""
        keypair = Keypair()
        pubkey = str(keypair.pubkey())
        privkey = base58.b58encode(keypair.secret()).decode('utf-8')
        return pubkey, privkey

    @staticmethod
    def import_keypair(private_key: str) -> Optional[Keypair]:
        """Import a keypair from private key"""
        try:
            secret = base58.b58decode(private_key)
            return Keypair.from_bytes(secret)
        except:
            return None

    @staticmethod
    def validate_address(address: str) -> bool:
        """Validate a Solana address"""
        try:
            Pubkey(address)
            return True
        except:
            return False

    @staticmethod
    def shorten_address(address: str, length: int = 4) -> str:
        """Shorten address for display"""
        if len(address) <= length * 2:
            return address
        return f"{address[:length]}...{address[-length:]}"


class TransactionHelper:
    """Transaction building helpers"""

    @staticmethod
    def lamports_to_sol(lamports: int) -> float:
        """Convert lamports to SOL"""
        return lamports / LAMPORTS_PER_SOL

    @staticmethod
    def sol_to_lamports(sol: float) -> int:
        """Convert SOL to lamports"""
        return int(sol * LAMPORTS_PER_SOL)

    @staticmethod
    def calculate_fee(priority: str = 'normal') -> int:
        """Calculate transaction fee in lamports"""
        fees = {
            'low': 5000,
            'normal': 10000,
            'high': 25000,
            'turbo': 50000
        }
        return fees.get(priority, 10000)

    @staticmethod
    def format_transaction_url(tx_hash: str, network: str = 'devnet') -> str:
        """Format Solana explorer URL"""
        base_url = "https://explorer.solana.com/tx/"
        cluster = f"?cluster={network}" if network != 'mainnet-beta' else ""
        return f"{base_url}{tx_hash}{cluster}"


class DataValidator:
    """Data validation utilities"""

    @staticmethod
    def validate_amount(amount: float, min_amount: float, max_amount: float) -> Tuple[bool, str]:
        """Validate amount within bounds"""
        if amount < min_amount:
            return False, f"Amount must be at least {min_amount}"
        if amount > max_amount:
            return False, f"Amount must not exceed {max_amount}"
        return True, "Valid"

    @staticmethod
    def validate_duration(duration: int, min_days: int = 1, max_days: int = 365) -> Tuple[bool, str]:
        """Validate loan duration"""
        if duration < min_days:
            return False, f"Duration must be at least {min_days} days"
        if duration > max_days:
            return False, f"Duration must not exceed {max_days} days"
        return True, "Valid"

    @staticmethod
    def validate_health_factor(health_factor: float, min_health: float = 1.0) -> Tuple[bool, str]:
        """Validate health factor"""
        if health_factor < min_health:
            return False, f"Health factor too low: {health_factor:.2f} (minimum: {min_health})"
        return True, "Healthy position"


class Analytics:
    """Analytics and metrics calculations"""

    @staticmethod
    def calculate_protocol_revenue(total_interest: float, fee_percentage: float = 0.1) -> float:
        """Calculate protocol revenue from fees"""
        return total_interest * fee_percentage

    @staticmethod
    def calculate_tvl(deposits: float, collateral: float, price_sol: float = 30.0) -> float:
        """Calculate Total Value Locked in USD"""
        return (deposits + collateral) * price_sol

    @staticmethod
    def calculate_yield_metrics(principal: float, interest_earned: float, days: int) -> Dict[str, float]:
        """Calculate various yield metrics"""
        if principal == 0 or days == 0:
            return {'apy': 0, 'apr': 0, 'daily_rate': 0}

        # Calculate returns
        total_return = interest_earned / principal
        daily_rate = total_return / days
        apr = daily_rate * 365 * 100
        apy = ((1 + daily_rate) ** 365 - 1) * 100

        return {
            'apy': apy,
            'apr': apr,
            'daily_rate': daily_rate * 100,
            'total_return': total_return * 100
        }

    @staticmethod
    def calculate_impermanent_loss(initial_price: float, current_price: float) -> float:
        """Calculate impermanent loss for liquidity providers"""
        price_ratio = current_price / initial_price
        il = 2 * (price_ratio ** 0.5) / (1 + price_ratio) - 1
        return il * 100  # Return as percentage


class NotificationManager:
    """Handle notifications and alerts"""

    @staticmethod
    def check_liquidation_risk(health_factor: float) -> Optional[str]:
        """Check if position is at risk of liquidation"""
        if health_factor < 1.0:
            return "⚠️ CRITICAL: Position can be liquidated!"
        elif health_factor < 1.2:
            return "⚠️ WARNING: High liquidation risk"
        elif health_factor < 1.5:
            return "⚠️ CAUTION: Monitor your position"
        return None

    @staticmethod
    def format_success_message(action: str, amount: float, tx_hash: Optional[str] = None) -> str:
        """Format success notification"""
        message = f"✅ {action} successful: {amount:.4f} SOL"
        if tx_hash:
            message += f"\nTransaction: {tx_hash[:8]}..."
        return message

    @staticmethod
    def format_error_message(action: str, error: str) -> str:
        """Format error notification"""
        return f"❌ {action} failed: {error}"


class SessionManager:
    """Manage Streamlit session state"""

    @staticmethod
    def init_session():
        """Initialize session state variables"""
        defaults = {
            'network': 'devnet',
            'loans': [],
            'liquidity_pool': {
                'total_deposits': 1000.0,
                'total_borrowed': 450.0,
                'reserves': 50.0,
                'depositors': []
            },
            'transaction_history': [],
            'user_positions': {},
            'price_cache': {},
            'last_refresh': datetime.now()
        }

        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    @staticmethod
    def clear_session():
        """Clear session state"""
        for key in st.session_state.keys():
            del st.session_state[key]

    @staticmethod
    def save_transaction(tx_type: str, amount: float, tx_hash: str, status: str = 'success'):
        """Save transaction to history"""
        transaction = {
            'timestamp': datetime.now().isoformat(),
            'type': tx_type,
            'amount': amount,
            'tx_hash': tx_hash,
            'status': status
        }

        if 'transaction_history' not in st.session_state:
            st.session_state.transaction_history = []

        st.session_state.transaction_history.append(transaction)

        # Keep only last 100 transactions
        if len(st.session_state.transaction_history) > 100:
            st.session_state.transaction_history = st.session_state.transaction_history[-100:]


class ChartHelper:
    """Helper functions for creating charts"""

    @staticmethod
    def get_color_palette() -> List[str]:
        """Get consistent color palette"""
        return ['#667eea', '#764ba2', '#f67280', '#4ecdc4', '#fed766', '#2d3561']

    @staticmethod
    def format_chart_value(value: float, prefix: str = '', suffix: str = '') -> str:
        """Format values for chart display"""
        if value >= 1_000_000:
            return f"{prefix}{value / 1_000_000:.1f}M{suffix}"
        elif value >= 1_000:
            return f"{prefix}{value / 1_000:.1f}K{suffix}"
        else:
            return f"{prefix}{value:.2f}{suffix}"


# Export all utility classes
__all__ = [
    'PriceOracle',
    'InterestRateModel',
    'RiskManager',
    'WalletManager',
    'TransactionHelper',
    'DataValidator',
    'Analytics',
    'NotificationManager',
    'SessionManager',
    'ChartHelper',
    'LAMPORTS_PER_SOL',
    'SECONDS_PER_DAY'
]