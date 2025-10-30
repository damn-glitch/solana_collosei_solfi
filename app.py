import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from solana.rpc.api import Client
from solders.pubkey import Pubkey
from solders.keypair import Keypair
from solders.transaction import Transaction
from solders.system_program import TransferParams, transfer
from solders.compute_budget import set_compute_unit_price, set_compute_unit_limit
import base58
import json
from typing import Optional, Dict, List
import time
from dataclasses import dataclass
from decimal import Decimal

# Page configuration
st.set_page_config(
    page_title="SolFi Lending Platform",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: white;
        text-align: center;
        padding: 2rem 0;
        text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.3);
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin: 1rem 0;
    }
    .success-message {
        padding: 1rem;
        background-color: #d4edda;
        border-color: #c3e6cb;
        color: #155724;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .error-message {
        padding: 1rem;
        background-color: #f8d7da;
        border-color: #f5c6cb;
        color: #721c24;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Constants - Fixed to ensure consistent types
LAMPORTS_PER_SOL = 1_000_000_000
MIN_LOAN_AMOUNT = 0.1  # SOL (float)
MAX_LOAN_AMOUNT = 100.0  # SOL (changed to float)
BASE_INTEREST_RATE = 5.0  # Base annual percentage
COLLATERAL_RATIO = 1.5  # 150% collateralization required


@dataclass
class LoanPosition:
    """Represents a loan position"""
    borrower: str
    amount: float
    collateral: float
    interest_rate: float
    start_date: datetime
    duration_days: int
    status: str  # 'active', 'repaid', 'liquidated'

    def calculate_interest(self) -> float:
        """Calculate accrued interest"""
        days_elapsed = (datetime.now() - self.start_date).days
        daily_rate = self.interest_rate / 365 / 100
        return self.amount * daily_rate * min(days_elapsed, self.duration_days)

    def total_owed(self) -> float:
        """Calculate total amount owed"""
        return self.amount + self.calculate_interest()

    def health_factor(self, current_price: float = 1.0) -> float:
        """Calculate loan health factor"""
        return (self.collateral * current_price) / self.total_owed()


class SolanaLendingPlatform:
    """Main lending platform class"""

    def __init__(self):
        self.client = self.connect_to_solana()
        self.loans = self.load_loans()
        self.liquidity_pool = self.load_liquidity_pool()

    def connect_to_solana(self) -> Client:
        """Connect to Solana network"""
        network = st.session_state.get('network', 'devnet')
        if network == 'mainnet':
            return Client("https://api.mainnet-beta.solana.com")
        else:
            return Client("https://api.devnet.solana.com")

    def load_loans(self) -> List[LoanPosition]:
        """Load existing loans from session state"""
        if 'loans' not in st.session_state:
            st.session_state.loans = []
        return st.session_state.loans

    def load_liquidity_pool(self) -> Dict:
        """Load liquidity pool data"""
        if 'liquidity_pool' not in st.session_state:
            st.session_state.liquidity_pool = {
                'total_deposits': 1000.0,  # SOL
                'total_borrowed': 450.0,  # SOL
                'reserves': 50.0,  # SOL
                'depositors': []
            }
        return st.session_state.liquidity_pool

    def calculate_utilization_rate(self) -> float:
        """Calculate pool utilization rate"""
        total = self.liquidity_pool['total_deposits']
        if total == 0:
            return 0
        return (self.liquidity_pool['total_borrowed'] / total) * 100

    def calculate_dynamic_interest_rate(self, amount: float) -> float:
        """Calculate dynamic interest rate based on utilization"""
        utilization = self.calculate_utilization_rate()

        # Dynamic rate model
        if utilization < 80:
            rate = BASE_INTEREST_RATE + (utilization * 0.1)
        else:
            # Sharp increase after 80% utilization
            rate = BASE_INTEREST_RATE + 8 + ((utilization - 80) * 0.5)

        # Adjust based on loan amount
        if amount > 50:
            rate += 1.0
        elif amount > 20:
            rate += 0.5

        return round(rate, 2)

    def create_loan(self, borrower: str, amount: float, duration_days: int) -> Optional[LoanPosition]:
        """Create a new loan"""
        # Check available liquidity
        available = self.liquidity_pool['total_deposits'] - self.liquidity_pool['total_borrowed']
        if amount > available:
            return None

        # Calculate required collateral
        collateral = amount * COLLATERAL_RATIO

        # Calculate interest rate
        interest_rate = self.calculate_dynamic_interest_rate(amount)

        # Create loan position
        loan = LoanPosition(
            borrower=borrower,
            amount=amount,
            collateral=collateral,
            interest_rate=interest_rate,
            start_date=datetime.now(),
            duration_days=duration_days,
            status='active'
        )

        # Update pool
        self.liquidity_pool['total_borrowed'] += amount
        st.session_state.loans.append(loan)

        return loan

    def repay_loan(self, loan_index: int) -> bool:
        """Repay a loan"""
        if loan_index >= len(st.session_state.loans):
            return False

        loan = st.session_state.loans[loan_index]
        if loan.status != 'active':
            return False

        # Update loan status
        loan.status = 'repaid'

        # Return funds to pool
        self.liquidity_pool['total_borrowed'] -= loan.amount

        return True

    def get_wallet_balance(self, pubkey: str) -> float:
        """Get wallet balance in SOL"""
        try:
            public_key = Pubkey.from_string(pubkey)  # Updated for solders
            response = self.client.get_balance(public_key)
            return response.value / LAMPORTS_PER_SOL if response.value else 0.0
        except:
            return 0.0

    def calculate_apy_for_lenders(self) -> float:
        """Calculate APY for lenders"""
        utilization = self.calculate_utilization_rate()
        # Lenders get 80% of interest paid by borrowers
        avg_borrow_rate = BASE_INTEREST_RATE + (utilization * 0.1)
        return (avg_borrow_rate * 0.8 * utilization) / 100


def main():
    # Initialize platform
    platform = SolanaLendingPlatform()

    # Header
    st.markdown('<h1 class="main-header">🌟 SolFi Lending Platform</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p style="text-align: center; font-size: 1.2rem; color: #6c757d;">Decentralized Lending & Borrowing on Solana</p>',
        unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        st.title("⚙️ Settings")

        # Network selection
        network = st.selectbox(
            "Network",
            ["devnet", "mainnet"],
            index=0
        )
        st.session_state.network = network

        # Wallet connection
        st.markdown("### 👛 Wallet")
        wallet_option = st.radio(
            "Connection Method",
            ["Generate New", "Import Private Key", "View Only"]
        )

        if wallet_option == "Generate New":
            if st.button("Generate New Wallet"):
                keypair = Keypair()
                st.session_state.keypair = keypair
                st.session_state.pubkey = str(keypair.pubkey())
                # For solders, we need to handle the secret key differently
                st.session_state.privkey = base58.b58encode(bytes(keypair.secret())).decode('utf-8')
                st.success("New wallet generated!")
                st.code(f"Address: {st.session_state.pubkey}")
                st.warning("⚠️ Save your private key securely!")
                st.code(f"Private Key: {st.session_state.privkey}")

        elif wallet_option == "Import Private Key":
            privkey_input = st.text_input("Enter Private Key", type="password")
            if st.button("Import Wallet"):
                try:
                    secret = base58.b58decode(privkey_input)
                    keypair = Keypair.from_bytes(secret)
                    st.session_state.keypair = keypair
                    st.session_state.pubkey = str(keypair.pubkey())
                    st.success(f"Wallet imported: {st.session_state.pubkey[:8]}...")
                except Exception as e:
                    st.error(f"Invalid private key: {e}")

        else:  # View Only
            pubkey_input = st.text_input("Enter Public Address")
            if st.button("Connect"):
                st.session_state.pubkey = pubkey_input
                st.success(f"Connected: {pubkey_input[:8]}...")

        # Display balance
        if 'pubkey' in st.session_state:
            balance = platform.get_wallet_balance(st.session_state.pubkey)
            st.metric("Wallet Balance", f"{balance:.4f} SOL")

    # Main content tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Dashboard", "💸 Borrow", "💰 Lend", "📈 Analytics", "📜 My Positions"])

    with tab1:
        # Dashboard metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total Value Locked",
                f"${platform.liquidity_pool['total_deposits'] * 30:.2f}",  # Assuming SOL = $30
                f"+{np.random.randint(1, 10)}%"
            )

        with col2:
            st.metric(
                "Total Borrowed",
                f"{platform.liquidity_pool['total_borrowed']:.2f} SOL",
                f"{platform.calculate_utilization_rate():.1f}% utilized"
            )

        with col3:
            apy = platform.calculate_apy_for_lenders()
            st.metric(
                "Lender APY",
                f"{apy:.2f}%",
                f"+{np.random.uniform(0.1, 0.5):.2f}%"
            )

        with col4:
            active_loans = len([l for l in st.session_state.loans if l.status == 'active'])
            st.metric(
                "Active Loans",
                active_loans,
                f"{len(st.session_state.loans)} total"
            )

        # Utilization chart
        st.markdown("### 📊 Pool Utilization")
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=platform.calculate_utilization_rate(),
            title={'text': "Utilization Rate (%)"},
            delta={'reference': 80},
            gauge={
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 50], 'color': "lightgray"},
                    {'range': [50, 80], 'color': "gray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        fig_gauge.update_layout(height=400)
        st.plotly_chart(fig_gauge, use_container_width=True)

        # Recent transactions
        st.markdown("### 📝 Recent Transactions")
        transactions_df = pd.DataFrame({
            'Time': pd.date_range(start='now', periods=5, freq='-1H'),
            'Type': ['Borrow', 'Repay', 'Deposit', 'Borrow', 'Withdraw'],
            'Amount (SOL)': [10.5, 5.2, 25.0, 15.3, 10.0],
            'User': ['0xAbC...123', '0xDeF...456', '0xGhI...789', '0xJkL...012', '0xMnO...345'],
            'Status': ['✅ Success', '✅ Success', '✅ Success', '✅ Success', '✅ Success']
        })
        st.dataframe(transactions_df, use_container_width=True)

    with tab2:
        st.markdown("## 💸 Borrow SOL")

        if 'pubkey' not in st.session_state:
            st.warning("Please connect your wallet first!")
        else:
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### Loan Parameters")

                # Loan amount - Fixed type consistency issue
                amount = st.slider(
                    "Borrow Amount (SOL)",
                    min_value=MIN_LOAN_AMOUNT,
                    max_value=MAX_LOAN_AMOUNT,
                    value=1.0,
                    step=0.1
                )

                # Loan duration
                duration = st.selectbox(
                    "Loan Duration",
                    [7, 14, 30, 60, 90],
                    format_func=lambda x: f"{x} days"
                )

                # Calculate interest rate
                interest_rate = platform.calculate_dynamic_interest_rate(amount)

                # Required collateral
                collateral_required = amount * COLLATERAL_RATIO

                # Display loan details
                st.markdown("### 📋 Loan Details")
                st.info(f"""
                **Interest Rate:** {interest_rate}% APR  
                **Required Collateral:** {collateral_required:.2f} SOL  
                **Total Repayment:** {amount * (1 + interest_rate * duration / 365 / 100):.4f} SOL  
                **Daily Interest:** {amount * interest_rate / 365 / 100:.6f} SOL
                """)

                # Health factor warning
                if collateral_required > 0:
                    health_factor = COLLATERAL_RATIO
                    if health_factor < 1.2:
                        st.warning("⚠️ Low health factor! Risk of liquidation.")
                    else:
                        st.success(f"✅ Health Factor: {health_factor:.2f} (Safe)")

                # Borrow button
                if st.button("🚀 Borrow", type="primary", use_container_width=True):
                    with st.spinner("Processing transaction..."):
                        loan = platform.create_loan(
                            borrower=st.session_state.pubkey,
                            amount=amount,
                            duration_days=duration
                        )

                        if loan:
                            st.success(f"""
                            ✅ Loan Created Successfully!
                            - Amount: {loan.amount} SOL
                            - Interest Rate: {loan.interest_rate}%
                            - Duration: {loan.duration_days} days
                            - Collateral Locked: {loan.collateral} SOL
                            """)
                            st.balloons()
                        else:
                            st.error("❌ Insufficient liquidity in pool!")

            with col2:
                st.markdown("### 💡 Interest Rate Model")

                # Create interest rate curve
                utilization_range = np.linspace(0, 100, 100)
                interest_rates = []
                for util in utilization_range:
                    if util < 80:
                        rate = BASE_INTEREST_RATE + (util * 0.1)
                    else:
                        rate = BASE_INTEREST_RATE + 8 + ((util - 80) * 0.5)
                    interest_rates.append(rate)

                fig_interest = go.Figure()
                fig_interest.add_trace(go.Scatter(
                    x=utilization_range,
                    y=interest_rates,
                    mode='lines',
                    name='Borrow APR',
                    line=dict(color='#667eea', width=3)
                ))

                # Mark current utilization
                current_util = platform.calculate_utilization_rate()
                current_rate = platform.calculate_dynamic_interest_rate(amount)
                fig_interest.add_trace(go.Scatter(
                    x=[current_util],
                    y=[current_rate],
                    mode='markers',
                    name='Current Rate',
                    marker=dict(color='red', size=12)
                ))

                fig_interest.update_layout(
                    title="Dynamic Interest Rate Curve",
                    xaxis_title="Utilization Rate (%)",
                    yaxis_title="Interest Rate (%)",
                    height=400,
                    showlegend=True
                )
                st.plotly_chart(fig_interest, use_container_width=True)

                # Risk metrics
                st.markdown("### ⚠️ Risk Metrics")
                risk_df = pd.DataFrame({
                    'Metric': ['Liquidation Threshold', 'Max LTV', 'Liquidation Penalty', 'Oracle Deviation'],
                    'Value': ['120%', '75%', '10%', '±1%']
                })
                st.table(risk_df)

    with tab3:
        st.markdown("## 💰 Lend SOL")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Deposit Liquidity")

            if 'pubkey' in st.session_state:
                # Deposit amount
                deposit_amount = st.number_input(
                    "Deposit Amount (SOL)",
                    min_value=0.1,
                    max_value=1000.0,
                    value=10.0,
                    step=0.1
                )

                # Expected returns
                apy = platform.calculate_apy_for_lenders()
                daily_earnings = deposit_amount * apy / 365 / 100
                monthly_earnings = daily_earnings * 30
                yearly_earnings = deposit_amount * apy / 100

                st.markdown("### 💵 Expected Returns")
                returns_col1, returns_col2 = st.columns(2)
                with returns_col1:
                    st.metric("Current APY", f"{apy:.2f}%")
                    st.metric("Daily Earnings", f"{daily_earnings:.6f} SOL")

                with returns_col2:
                    st.metric("Monthly Earnings", f"{monthly_earnings:.4f} SOL")
                    st.metric("Yearly Earnings", f"{yearly_earnings:.2f} SOL")

                # Deposit button
                if st.button("💰 Deposit", type="primary", use_container_width=True):
                    with st.spinner("Processing deposit..."):
                        time.sleep(1)  # Simulate transaction
                        platform.liquidity_pool['total_deposits'] += deposit_amount
                        st.success(f"""
                        ✅ Deposited {deposit_amount} SOL successfully!
                        You are now earning {apy:.2f}% APY
                        """)
                        st.balloons()
            else:
                st.warning("Please connect your wallet to deposit!")

            # Withdrawal section
            st.markdown("### 💸 Withdraw Liquidity")
            if st.button("Withdraw All", use_container_width=True):
                st.info("Withdrawal feature coming soon!")

        with col2:
            st.markdown("### 📊 Pool Statistics")

            # Pool composition pie chart
            fig_pie = go.Figure(data=[go.Pie(
                labels=['Available', 'Borrowed', 'Reserves'],
                values=[
                    platform.liquidity_pool['total_deposits'] - platform.liquidity_pool['total_borrowed'],
                    platform.liquidity_pool['total_borrowed'],
                    platform.liquidity_pool['reserves']
                ],
                hole=0.3,
                marker_colors=['#667eea', '#764ba2', '#f67280']
            )])
            fig_pie.update_layout(
                title="Pool Composition",
                height=350
            )
            st.plotly_chart(fig_pie, use_container_width=True)

            # Pool metrics
            st.markdown("### 📈 Pool Performance")
            pool_metrics = pd.DataFrame({
                'Metric': [
                    'Total Deposits',
                    'Total Borrowed',
                    'Available Liquidity',
                    'Reserve Factor',
                    'Number of Lenders',
                    'Average Loan Size'
                ],
                'Value': [
                    f"{platform.liquidity_pool['total_deposits']:.2f} SOL",
                    f"{platform.liquidity_pool['total_borrowed']:.2f} SOL",
                    f"{platform.liquidity_pool['total_deposits'] - platform.liquidity_pool['total_borrowed']:.2f} SOL",
                    "5%",
                    "127",
                    "8.5 SOL"
                ]
            })
            st.table(pool_metrics)

    with tab4:
        st.markdown("## 📈 Analytics Dashboard")

        # Time series data
        dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
        tvl_data = 1000 + np.cumsum(np.random.randn(len(dates)) * 10)
        volume_data = np.abs(np.random.randn(len(dates)) * 50 + 100)

        # TVL Chart
        col1, col2 = st.columns(2)

        with col1:
            fig_tvl = go.Figure()
            fig_tvl.add_trace(go.Scatter(
                x=dates,
                y=tvl_data,
                mode='lines',
                name='TVL',
                fill='tozeroy',
                line=dict(color='#667eea', width=2)
            ))
            fig_tvl.update_layout(
                title="Total Value Locked (TVL)",
                xaxis_title="Date",
                yaxis_title="TVL (SOL)",
                height=400
            )
            st.plotly_chart(fig_tvl, use_container_width=True)

        with col2:
            fig_volume = go.Figure()
            fig_volume.add_trace(go.Bar(
                x=dates[-30:],
                y=volume_data[-30:],
                name='Daily Volume',
                marker_color='#764ba2'
            ))
            fig_volume.update_layout(
                title="Daily Borrow Volume (Last 30 Days)",
                xaxis_title="Date",
                yaxis_title="Volume (SOL)",
                height=400
            )
            st.plotly_chart(fig_volume, use_container_width=True)

        # Protocol statistics
        st.markdown("### 🏆 Protocol Statistics")

        stats_col1, stats_col2, stats_col3 = st.columns(3)

        with stats_col1:
            st.metric("Total Users", "1,234", "+12%")
            st.metric("Active Loans", "89", "+5")
            st.metric("Default Rate", "0.2%", "-0.1%")

        with stats_col2:
            st.metric("Average Loan Size", "12.5 SOL", "+1.2 SOL")
            st.metric("Average Duration", "28 days", "-2 days")
            st.metric("Total Interest Earned", "234.5 SOL", "+23.4 SOL")

        with stats_col3:
            st.metric("Protocol Revenue", "45.6 SOL", "+4.5 SOL")
            st.metric("Insurance Fund", "125 SOL", "+12 SOL")
            st.metric("Governance Token Price", "$2.34", "+8%")

        # Historical rates
        st.markdown("### 📊 Historical Interest Rates")

        rates_data = pd.DataFrame({
            'Date': dates[-90:],
            'Borrow APR': BASE_INTEREST_RATE + np.random.randn(90) * 2,
            'Supply APY': BASE_INTEREST_RATE * 0.8 + np.random.randn(90) * 1.5
        })

        fig_rates = go.Figure()
        fig_rates.add_trace(go.Scatter(
            x=rates_data['Date'],
            y=rates_data['Borrow APR'],
            mode='lines',
            name='Borrow APR',
            line=dict(color='#ff6b6b', width=2)
        ))
        fig_rates.add_trace(go.Scatter(
            x=rates_data['Date'],
            y=rates_data['Supply APY'],
            mode='lines',
            name='Supply APY',
            line=dict(color='#4ecdc4', width=2)
        ))
        fig_rates.update_layout(
            title="Interest Rates (Last 90 Days)",
            xaxis_title="Date",
            yaxis_title="Rate (%)",
            height=400,
            hovermode='x unified'
        )
        st.plotly_chart(fig_rates, use_container_width=True)

    with tab5:
        st.markdown("## 📜 My Positions")

        if 'pubkey' not in st.session_state:
            st.warning("Please connect your wallet to view positions!")
        else:
            # Filter user's loans
            user_loans = [loan for loan in st.session_state.loans
                          if loan.borrower == st.session_state.pubkey]

            if user_loans:
                st.markdown("### 🏦 Active Loans")

                for i, loan in enumerate(user_loans):
                    if loan.status == 'active':
                        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

                        with col1:
                            st.markdown(f"**Loan #{i + 1}**")
                            st.text(f"Amount: {loan.amount} SOL")
                            st.text(f"Interest: {loan.interest_rate}%")

                        with col2:
                            days_remaining = loan.duration_days - (datetime.now() - loan.start_date).days
                            st.metric("Days Remaining", max(0, days_remaining))

                        with col3:
                            st.metric("Total Owed", f"{loan.total_owed():.4f} SOL")

                        with col4:
                            health = loan.health_factor()
                            color = "🟢" if health > 1.5 else "🟡" if health > 1.2 else "🔴"
                            st.metric("Health", f"{color} {health:.2f}")

                        # Repay button
                        if st.button(f"Repay Loan #{i + 1}", key=f"repay_{i}"):
                            if platform.repay_loan(i):
                                st.success(f"✅ Loan #{i + 1} repaid successfully!")
                                st.rerun()
                            else:
                                st.error("❌ Failed to repay loan")

                        st.divider()
            else:
                st.info("You have no active loans")

            # Lending positions
            st.markdown("### 💰 Lending Positions")

            # Mock lending position (would be fetched from blockchain)
            if platform.liquidity_pool['total_deposits'] > 0:
                lending_df = pd.DataFrame({
                    'Pool': ['SOL Main Pool'],
                    'Deposited': ['25.5 SOL'],
                    'APY': [f"{platform.calculate_apy_for_lenders():.2f}%"],
                    'Earned': ['2.34 SOL'],
                    'Value (USD)': ['$765.00']
                })
                st.table(lending_df)
            else:
                st.info("You have no lending positions")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #6c757d;'>
        <p>Built on Solana | Smart Contract: <code>11111111111111111111111111111111</code></p>
        <p>⚠️ This is a demo application on devnet. Do not use real funds.</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()