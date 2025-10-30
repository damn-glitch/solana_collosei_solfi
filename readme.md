# 🌟 SolFi - Decentralized Lending Platform on Solana
# Author: Alisher Beisembekov

A comprehensive DeFi lending and borrowing platform built on Solana blockchain with Python/Streamlit interface.

## 🏆 Prize Track Categories

This project targets the following tracks:
- **🏦 DeFi**: Core lending/borrowing protocol with dynamic interest rates
- **📱 Consumer Apps**: User-friendly Streamlit interface for mass adoption
- **🏗️ Infrastructure**: Modular architecture for easy integration

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip (Python package manager)

### Installation

1. **Create a new directory for your project:**
```bash
mkdir solana_lending_platform
cd solana_lending_platform
```

2. **Copy all the provided files into this directory**

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Run the application:**
```bash
streamlit run app.py
```

5. **Open your browser to:**
```
http://localhost:8501
```

## 🎮 How to Use

### 1. Connect Wallet
- Click on the sidebar
- Choose "Generate New" to create a new wallet
- Or "Import Private Key" to use existing wallet
- Save your private key securely!

### 2. Borrow SOL
- Go to "💸 Borrow" tab
- Set your loan amount (0.1 - 100 SOL)
- Choose loan duration (7-90 days)
- View dynamic interest rate
- Click "🚀 Borrow" to create loan

### 3. Lend SOL
- Go to "💰 Lend" tab
- Enter deposit amount
- View expected APY returns
- Click "💰 Deposit" to earn yield

### 4. Monitor Positions
- Check "📜 My Positions" tab
- View active loans and health factors
- Repay loans before liquidation
- Track lending earnings

## 💻 Features

### Core DeFi Features
- **Dynamic Interest Rates**: Jump rate model based on utilization
- **Over-collateralized Loans**: 150% collateral requirement
- **Health Factor Monitoring**: Real-time position tracking
- **Liquidation Engine**: Automatic liquidation of risky positions
- **APY Calculations**: Dynamic yield for lenders

### User Interface
- **Beautiful Dashboard**: Real-time metrics and charts
- **Interactive Charts**: Plotly visualizations
- **Wallet Management**: Generate/import wallets
- **Transaction History**: Track all activities
- **Mobile Responsive**: Works on all devices

## 📊 Key Metrics

- **Total Value Locked (TVL)**: Pool liquidity tracking
- **Utilization Rate**: Borrowing vs deposits ratio
- **Interest Rates**: Dynamic APR/APY
- **Health Factor**: Position safety indicator
- **Protocol Revenue**: Fee tracking

## 🏗️ Architecture

The platform consists of:

1. **`app.py`**: Main Streamlit application
2. **`solana_program.py`**: Blockchain interactions
3. **`utils.py`**: Utility functions and helpers
4. **`config.py`**: Configuration management

## ⚙️ Configuration

Edit `.env` file for custom settings:
```bash
# Network
ENVIRONMENT=development
MAINNET_RPC_URL=https://api.mainnet-beta.solana.com

# Program IDs
DEVNET_PROGRAM_ID=YourProgramID
```

## 🔒 Security Features

- Over-collateralization protection
- Health factor monitoring
- Liquidation thresholds
- Slippage protection
- Transaction simulation

## 📈 Interest Rate Model

The platform uses a **Jump Rate Model**:
- Base Rate: 5% APR
- Utilization < 80%: Linear increase
- Utilization > 80%: Sharp rate jump
- Max Rate: ~20% APR

## 🚀 Deployment

### Development Mode
```bash
streamlit run app.py
```

### Production Mode
```bash
chmod +x deploy.sh
./deploy.sh
# Choose option 2 for production
```

## 🧪 Testing on Devnet

1. Switch to Devnet in sidebar
2. Generate new wallet
3. Get devnet SOL from [faucet](https://faucet.solana.com)
4. Test all features safely

## ⚠️ Risk Disclosure

This is a demo application. In production:
- Smart contracts need auditing
- Use proper oracle integration
- Implement emergency pause
- Add insurance fund
- Never test with real funds on devnet

## 🤝 Contributing

Feel free to:
- Report bugs
- Suggest features
- Submit pull requests
- Improve documentation


## 🙏 Acknowledgments

- Solana Foundation
- Streamlit Team
- Pyth Network (for oracles)
- Community contributors

## 📞 Support

- Documentation: This README
- Issues: Create GitHub issue
- Discord: Join Solana Discord

---

**Built with ❤️ for the Solana Hackathon**