"""
Configuration settings for SolFi Lending Platform
"""

import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Network Configuration
NETWORK_CONFIG = {
    'devnet': {
        'rpc_url': 'https://api.devnet.solana.com',
        'ws_url': 'wss://api.devnet.solana.com',
        'explorer_url': 'https://explorer.solana.com',
        'cluster': 'devnet'
    },
    'mainnet': {
        'rpc_url': os.getenv('MAINNET_RPC_URL', 'https://api.mainnet-beta.solana.com'),
        'ws_url': os.getenv('MAINNET_WS_URL', 'wss://api.mainnet-beta.solana.com'),
        'explorer_url': 'https://explorer.solana.com',
        'cluster': 'mainnet-beta'
    },
    'testnet': {
        'rpc_url': 'https://api.testnet.solana.com',
        'ws_url': 'wss://api.testnet.solana.com',
        'explorer_url': 'https://explorer.solana.com',
        'cluster': 'testnet'
    }
}

# Program IDs
PROGRAM_IDS = {
    'devnet': {
        'lending_program': os.getenv('DEVNET_PROGRAM_ID', '11111111111111111111111111111111'),
        'oracle_program': 'HEvSKofvBgfaexv23kMabbYqxasxU3mQ4ibBMEmJWHny',  # Pyth devnet
        'token_program': 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA',
    },
    'mainnet': {
        'lending_program': os.getenv('MAINNET_PROGRAM_ID', ''),
        'oracle_program': 'FsJ3A3u2vn5cTVofAjvy6y5kwABJAqYWpe4975bi2epH',  # Pyth mainnet
        'token_program': 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA',
    }
}

# Lending Protocol Parameters
PROTOCOL_PARAMS = {
    # Interest Rate Model
    'base_interest_rate': 5.0,  # Base annual percentage
    'kink_utilization': 80.0,  # Utilization kink point (%)
    'multiplier_per_block': 0.1,  # Interest rate multiplier
    'jump_multiplier': 0.5,  # Multiplier after kink

    # Collateral Parameters
    'collateral_ratio': 1.5,  # 150% collateralization required
    'liquidation_threshold': 1.2,  # 120% liquidation trigger
    'liquidation_penalty': 0.1,  # 10% liquidation penalty
    'max_ltv': 0.75,  # Maximum loan-to-value ratio

    # Loan Parameters
    'min_loan_amount': 0.1,  # Minimum loan in SOL
    'max_loan_amount': 100.0,  # Maximum loan in SOL
    'min_duration_days': 1,  # Minimum loan duration
    'max_duration_days': 365,  # Maximum loan duration

    # Pool Parameters
    'reserve_factor': 0.05,  # 5% of interest goes to reserves
    'protocol_fee': 0.001,  # 0.1% protocol fee
    'flash_loan_fee': 0.0009,  # 0.09% flash loan fee

    # Risk Parameters
    'min_health_factor': 1.0,  # Minimum health factor
    'warning_health_factor': 1.5,  # Warning threshold
    'safe_health_factor': 2.0,  # Safe zone threshold
}

# Oracle Configuration
ORACLE_CONFIG = {
    'price_feeds': {
        'SOL/USD': {
            'devnet': 'J83w4HKfqxwcq3BEMMkPFSppX3gqekLyLJBexebFVkix',
            'mainnet': 'H6ARHf6YXhGYeQfUzQNGk6rDNnLBQKrenN712K4AQJEG'
        },
        'USDC/USD': {
            'devnet': '5SSkXsEKQepHHAewytPVwdej4epN1nxgLVM84L4KXgy7',
            'mainnet': 'Gnt27xtC473ZT2Mw5u8wZ68Z3gULkSTn41mpLEjpbKfu'
        }
    },
    'confidence_threshold': 0.02,  # 2% confidence threshold
    'staleness_threshold': 60,  # 60 seconds staleness threshold
}

# Security Configuration
SECURITY_CONFIG = {
    'max_slippage': 0.01,  # 1% max slippage
    'min_transaction_confirmations': 1,
    'rate_limit_per_minute': 60,
    'max_concurrent_transactions': 5,
    'emergency_pause_enabled': True,
    'multi_sig_threshold': 2,  # Number of signatures for admin functions
}

# UI Configuration
UI_CONFIG = {
    'refresh_interval': 5,  # Seconds between data refresh
    'chart_history_days': 30,  # Days of history to show in charts
    'transaction_history_limit': 100,
    'decimal_places': {
        'sol': 4,
        'usd': 2,
        'percentage': 2
    },
    'theme': {
        'primary_color': '#667eea',
        'secondary_color': '#764ba2',
        'success_color': '#4ecdc4',
        'warning_color': '#fed766',
        'danger_color': '#f67280',
        'background_gradient': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
    }
}

# Monitoring Configuration
MONITORING_CONFIG = {
    'metrics_enabled': True,
    'logging_level': os.getenv('LOG_LEVEL', 'INFO'),
    'alert_thresholds': {
        'high_utilization': 90,  # Alert when pool utilization > 90%
        'low_liquidity': 100,  # Alert when available < 100 SOL
        'large_loan': 50,  # Alert for loans > 50 SOL
        'liquidation_risk': 1.1,  # Alert when health factor < 1.1
    },
    'webhook_url': os.getenv('DISCORD_WEBHOOK_URL', ''),
}

# API Keys and External Services
EXTERNAL_SERVICES = {
    'coingecko_api_key': os.getenv('COINGECKO_API_KEY', ''),
    'alchemy_api_key': os.getenv('ALCHEMY_API_KEY', ''),
    'quicknode_endpoint': os.getenv('QUICKNODE_ENDPOINT', ''),
    'helius_api_key': os.getenv('HELIUS_API_KEY', ''),
}

# Feature Flags
FEATURE_FLAGS = {
    'flash_loans_enabled': False,
    'governance_enabled': False,
    'staking_enabled': False,
    'multi_asset_enabled': False,
    'cross_chain_enabled': False,
    'insurance_fund_enabled': True,
    'referral_program_enabled': False,
}

# Database Configuration (for analytics and caching)
DATABASE_CONFIG = {
    'redis_url': os.getenv('REDIS_URL', 'redis://localhost:6379'),
    'postgres_url': os.getenv('DATABASE_URL', 'postgresql://localhost/solfi'),
    'cache_ttl': 300,  # 5 minutes cache TTL
}

# Deployment Configuration
DEPLOYMENT_CONFIG = {
    'environment': os.getenv('ENVIRONMENT', 'development'),
    'debug_mode': os.getenv('DEBUG', 'True').lower() == 'true',
    'host': os.getenv('HOST', '0.0.0.0'),
    'port': int(os.getenv('PORT', 8501)),
    'workers': int(os.getenv('WORKERS', 1)),
}


def get_config(network: str = 'devnet') -> Dict[str, Any]:
    """Get configuration for specified network"""
    return {
        'network': NETWORK_CONFIG.get(network, NETWORK_CONFIG['devnet']),
        'programs': PROGRAM_IDS.get(network, PROGRAM_IDS['devnet']),
        'protocol': PROTOCOL_PARAMS,
        'oracle': ORACLE_CONFIG,
        'security': SECURITY_CONFIG,
        'ui': UI_CONFIG,
        'monitoring': MONITORING_CONFIG,
        'features': FEATURE_FLAGS,
        'deployment': DEPLOYMENT_CONFIG,
    }


def validate_config() -> bool:
    """Validate configuration settings"""
    try:
        # Check required environment variables for mainnet
        if DEPLOYMENT_CONFIG['environment'] == 'production':
            required_vars = ['MAINNET_RPC_URL', 'MAINNET_PROGRAM_ID']
            missing_vars = [var for var in required_vars if not os.getenv(var)]

            if missing_vars:
                print(f"Missing required environment variables: {missing_vars}")
                return False

        # Validate protocol parameters
        assert PROTOCOL_PARAMS['collateral_ratio'] > 1.0, "Collateral ratio must be > 100%"
        assert PROTOCOL_PARAMS['liquidation_threshold'] > 1.0, "Liquidation threshold must be > 100%"
        assert PROTOCOL_PARAMS['liquidation_threshold'] < PROTOCOL_PARAMS['collateral_ratio'], \
            "Liquidation threshold must be less than collateral ratio"

        # Validate interest rate parameters
        assert PROTOCOL_PARAMS['base_interest_rate'] >= 0, "Base interest rate must be non-negative"
        assert 0 <= PROTOCOL_PARAMS['kink_utilization'] <= 100, "Kink utilization must be between 0 and 100"

        return True

    except Exception as e:
        print(f"Configuration validation failed: {e}")
        return False


# Validate configuration on import
if not validate_config():
    print("Warning: Configuration validation failed. Using default settings.")

# Export configuration
__all__ = [
    'get_config',
    'validate_config',
    'NETWORK_CONFIG',
    'PROGRAM_IDS',
    'PROTOCOL_PARAMS',
    'ORACLE_CONFIG',
    'SECURITY_CONFIG',
    'UI_CONFIG',
    'MONITORING_CONFIG',
    'FEATURE_FLAGS',
    'DEPLOYMENT_CONFIG'
]