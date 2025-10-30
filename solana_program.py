"""
Solana Program Manager for DeFi Lending Platform
Handles all blockchain interactions and smart contract calls
"""

import json
import base58
import struct
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
import hashlib

from solana.rpc.api import Client
from solana.keypair import Keypair
from solana.publickey import PublicKey
from solana.transaction import Transaction
from solana.system_program import TransferParams, transfer
from solana.rpc.commitment import Confirmed
from solders.compute_budget import set_compute_unit_price, set_compute_unit_limit
from solders.instruction import Instruction, AccountMeta
from solders.message import Message
from solders.transaction import VersionedTransaction

# Program IDs (these would be your deployed program addresses)
LENDING_PROGRAM_ID = "11111111111111111111111111111111"  # Replace with actual program ID
TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
ASSOCIATED_TOKEN_PROGRAM_ID = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"

# Constants
LAMPORTS_PER_SOL = 1_000_000_000
SEED_POOL = b"lending_pool"
SEED_USER = b"user_account"
SEED_LOAN = b"loan_account"
SEED_COLLATERAL = b"collateral_vault"


@dataclass
class LendingPool:
    """Represents the on-chain lending pool state"""
    authority: PublicKey
    total_deposits: int  # in lamports
    total_borrowed: int  # in lamports
    total_reserves: int  # in lamports
    utilization_rate: float
    base_rate: float
    slope1: float
    slope2: float
    optimal_utilization: float
    reserve_factor: float
    last_update: int  # Unix timestamp


@dataclass
class UserAccount:
    """Represents a user's account in the lending protocol"""
    owner: PublicKey
    deposited_amount: int  # in lamports
    borrowed_amount: int  # in lamports
    collateral_amount: int  # in lamports
    last_update: int  # Unix timestamp
    health_factor: float
    rewards_earned: int  # in lamports


@dataclass
class LoanAccount:
    """Represents an individual loan"""
    borrower: PublicKey
    amount: int  # in lamports
    collateral: int  # in lamports
    interest_rate: float
    start_timestamp: int
    duration: int  # in seconds
    status: int  # 0: active, 1: repaid, 2: liquidated
    accumulated_interest: int  # in lamports


class InstructionType:
    """Instruction types for the lending program"""
    INITIALIZE_POOL = 0
    DEPOSIT = 1
    WITHDRAW = 2
    BORROW = 3
    REPAY = 4
    LIQUIDATE = 5
    UPDATE_INTEREST = 6
    CLAIM_REWARDS = 7
    UPDATE_COLLATERAL = 8
    EMERGENCY_WITHDRAW = 9


class SolanaProgramManager:
    """Manages all Solana program interactions"""

    def __init__(self, client: Client, program_id: str = LENDING_PROGRAM_ID):
        self.client = client
        self.program_id = PublicKey(program_id)

    def get_pool_address(self) -> Tuple[PublicKey, int]:
        """Derive the lending pool PDA"""
        return PublicKey.find_program_address(
            [SEED_POOL],
            self.program_id
        )

    def get_user_account_address(self, user_pubkey: PublicKey) -> Tuple[PublicKey, int]:
        """Derive a user's account PDA"""
        return PublicKey.find_program_address(
            [SEED_USER, bytes(user_pubkey)],
            self.program_id
        )

    def get_loan_account_address(self, user_pubkey: PublicKey, loan_id: int) -> Tuple[PublicKey, int]:
        """Derive a loan account PDA"""
        loan_id_bytes = struct.pack('<Q', loan_id)
        return PublicKey.find_program_address(
            [SEED_LOAN, bytes(user_pubkey), loan_id_bytes],
            self.program_id
        )

    def get_collateral_vault_address(self) -> Tuple[PublicKey, int]:
        """Derive the collateral vault PDA"""
        return PublicKey.find_program_address(
            [SEED_COLLATERAL],
            self.program_id
        )

    def create_initialize_pool_instruction(
            self,
            authority: Keypair,
            base_rate: float,
            optimal_utilization: float,
            reserve_factor: float
    ) -> Instruction:
        """Create instruction to initialize the lending pool"""
        pool_address, _ = self.get_pool_address()
        collateral_vault, _ = self.get_collateral_vault_address()

        # Serialize instruction data
        data = struct.pack(
            '<Bfff',
            InstructionType.INITIALIZE_POOL,
            base_rate,
            optimal_utilization,
            reserve_factor
        )

        accounts = [
            AccountMeta(pubkey=authority.pubkey(), is_signer=True, is_writable=True),
            AccountMeta(pubkey=pool_address, is_signer=False, is_writable=True),
            AccountMeta(pubkey=collateral_vault, is_signer=False, is_writable=True),
            AccountMeta(pubkey=PublicKey("11111111111111111111111111111111"), is_signer=False, is_writable=False),
            # System program
        ]

        return Instruction(
            program_id=self.program_id,
            accounts=accounts,
            data=data
        )

    def create_deposit_instruction(
            self,
            depositor: Keypair,
            amount: int  # in lamports
    ) -> Instruction:
        """Create instruction to deposit SOL into the lending pool"""
        pool_address, _ = self.get_pool_address()
        user_account, _ = self.get_user_account_address(depositor.pubkey())

        # Serialize instruction data
        data = struct.pack(
            '<BQ',
            InstructionType.DEPOSIT,
            amount
        )

        accounts = [
            AccountMeta(pubkey=depositor.pubkey(), is_signer=True, is_writable=True),
            AccountMeta(pubkey=user_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=pool_address, is_signer=False, is_writable=True),
            AccountMeta(pubkey=PublicKey("11111111111111111111111111111111"), is_signer=False, is_writable=False),
            # System program
        ]

        return Instruction(
            program_id=self.program_id,
            accounts=accounts,
            data=data
        )

    def create_borrow_instruction(
            self,
            borrower: Keypair,
            amount: int,  # in lamports
            collateral: int,  # in lamports
            duration: int  # in seconds
    ) -> Instruction:
        """Create instruction to borrow from the lending pool"""
        pool_address, _ = self.get_pool_address()
        user_account, _ = self.get_user_account_address(borrower.pubkey())
        collateral_vault, _ = self.get_collateral_vault_address()

        # Get loan ID (simplified - would need proper tracking)
        loan_id = int(datetime.now().timestamp())
        loan_account, _ = self.get_loan_account_address(borrower.pubkey(), loan_id)

        # Serialize instruction data
        data = struct.pack(
            '<BQQI',
            InstructionType.BORROW,
            amount,
            collateral,
            duration
        )

        accounts = [
            AccountMeta(pubkey=borrower.pubkey(), is_signer=True, is_writable=True),
            AccountMeta(pubkey=user_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=loan_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=pool_address, is_signer=False, is_writable=True),
            AccountMeta(pubkey=collateral_vault, is_signer=False, is_writable=True),
            AccountMeta(pubkey=PublicKey("11111111111111111111111111111111"), is_signer=False, is_writable=False),
            # System program
        ]

        return Instruction(
            program_id=self.program_id,
            accounts=accounts,
            data=data
        )

    def create_repay_instruction(
            self,
            borrower: Keypair,
            loan_id: int,
            amount: int  # in lamports
    ) -> Instruction:
        """Create instruction to repay a loan"""
        pool_address, _ = self.get_pool_address()
        user_account, _ = self.get_user_account_address(borrower.pubkey())
        loan_account, _ = self.get_loan_account_address(borrower.pubkey(), loan_id)
        collateral_vault, _ = self.get_collateral_vault_address()

        # Serialize instruction data
        data = struct.pack(
            '<BQQ',
            InstructionType.REPAY,
            loan_id,
            amount
        )

        accounts = [
            AccountMeta(pubkey=borrower.pubkey(), is_signer=True, is_writable=True),
            AccountMeta(pubkey=user_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=loan_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=pool_address, is_signer=False, is_writable=True),
            AccountMeta(pubkey=collateral_vault, is_signer=False, is_writable=True),
            AccountMeta(pubkey=PublicKey("11111111111111111111111111111111"), is_signer=False, is_writable=False),
            # System program
        ]

        return Instruction(
            program_id=self.program_id,
            accounts=accounts,
            data=data
        )

    def create_liquidate_instruction(
            self,
            liquidator: Keypair,
            borrower_pubkey: PublicKey,
            loan_id: int
    ) -> Instruction:
        """Create instruction to liquidate an undercollateralized loan"""
        pool_address, _ = self.get_pool_address()
        borrower_account, _ = self.get_user_account_address(borrower_pubkey)
        liquidator_account, _ = self.get_user_account_address(liquidator.pubkey())
        loan_account, _ = self.get_loan_account_address(borrower_pubkey, loan_id)
        collateral_vault, _ = self.get_collateral_vault_address()

        # Serialize instruction data
        data = struct.pack(
            '<BQ',
            InstructionType.LIQUIDATE,
            loan_id
        )

        accounts = [
            AccountMeta(pubkey=liquidator.pubkey(), is_signer=True, is_writable=True),
            AccountMeta(pubkey=liquidator_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=borrower_pubkey, is_signer=False, is_writable=True),
            AccountMeta(pubkey=borrower_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=loan_account, is_signer=False, is_writable=True),
            AccountMeta(pubkey=pool_address, is_signer=False, is_writable=True),
            AccountMeta(pubkey=collateral_vault, is_signer=False, is_writable=True),
            AccountMeta(pubkey=PublicKey("11111111111111111111111111111111"), is_signer=False, is_writable=False),
            # System program
        ]

        return Instruction(
            program_id=self.program_id,
            accounts=accounts,
            data=data
        )

    def get_pool_state(self) -> Optional[LendingPool]:
        """Fetch the current state of the lending pool"""
        pool_address, _ = self.get_pool_address()

        try:
            account_info = self.client.get_account_info(pool_address)
            if account_info and account_info.value:
                data = account_info.value.data
                # Parse the account data (this would need proper deserialization)
                # For now, returning mock data
                return LendingPool(
                    authority=PublicKey("11111111111111111111111111111111"),
                    total_deposits=1000 * LAMPORTS_PER_SOL,
                    total_borrowed=450 * LAMPORTS_PER_SOL,
                    total_reserves=50 * LAMPORTS_PER_SOL,
                    utilization_rate=45.0,
                    base_rate=5.0,
                    slope1=0.1,
                    slope2=0.5,
                    optimal_utilization=80.0,
                    reserve_factor=5.0,
                    last_update=int(datetime.now().timestamp())
                )
        except Exception as e:
            print(f"Error fetching pool state: {e}")

        return None

    def get_user_account(self, user_pubkey: PublicKey) -> Optional[UserAccount]:
        """Fetch a user's account data"""
        user_account_address, _ = self.get_user_account_address(user_pubkey)

        try:
            account_info = self.client.get_account_info(user_account_address)
            if account_info and account_info.value:
                data = account_info.value.data
                # Parse the account data (this would need proper deserialization)
                # For now, returning mock data
                return UserAccount(
                    owner=user_pubkey,
                    deposited_amount=10 * LAMPORTS_PER_SOL,
                    borrowed_amount=5 * LAMPORTS_PER_SOL,
                    collateral_amount=7.5 * LAMPORTS_PER_SOL,
                    last_update=int(datetime.now().timestamp()),
                    health_factor=1.5,
                    rewards_earned=int(0.1 * LAMPORTS_PER_SOL)
                )
        except Exception as e:
            print(f"Error fetching user account: {e}")

        return None

    def calculate_interest_rate(self, utilization: float, base_rate: float,
                                slope1: float, slope2: float,
                                optimal_utilization: float) -> float:
        """Calculate the current interest rate based on utilization"""
        if utilization <= optimal_utilization:
            return base_rate + (utilization / optimal_utilization) * slope1
        else:
            excess_utilization = utilization - optimal_utilization
            return base_rate + slope1 + (excess_utilization / (100 - optimal_utilization)) * slope2

    def calculate_health_factor(self, collateral_value: int,
                                borrowed_value: int,
                                liquidation_threshold: float = 0.8) -> float:
        """Calculate the health factor of a loan position"""
        if borrowed_value == 0:
            return float('inf')
        return (collateral_value * liquidation_threshold) / borrowed_value

    def send_transaction(self, transaction: Transaction, signers: List[Keypair]) -> str:
        """Send a transaction to the Solana network"""
        try:
            # Add compute budget instructions
            transaction.add(set_compute_unit_price(1000))
            transaction.add(set_compute_unit_limit(200000))

            # Get recent blockhash
            recent_blockhash = self.client.get_latest_blockhash()
            transaction.recent_blockhash = recent_blockhash.value.blockhash

            # Sign transaction
            transaction.sign(*signers)

            # Send transaction
            response = self.client.send_transaction(transaction, *signers)

            # Wait for confirmation
            self.client.confirm_transaction(response.value, commitment=Confirmed)

            return response.value

        except Exception as e:
            print(f"Transaction failed: {e}")
            raise

    def simulate_transaction(self, transaction: Transaction, signers: List[Keypair]) -> Dict:
        """Simulate a transaction without sending it"""
        try:
            # Get recent blockhash
            recent_blockhash = self.client.get_latest_blockhash()
            transaction.recent_blockhash = recent_blockhash.value.blockhash

            # Sign transaction
            transaction.sign(*signers)

            # Simulate
            response = self.client.simulate_transaction(transaction)

            return {
                'success': response.value.err is None,
                'logs': response.value.logs,
                'units_consumed': response.value.units_consumed
            }

        except Exception as e:
            print(f"Simulation failed: {e}")
            return {'success': False, 'error': str(e)}