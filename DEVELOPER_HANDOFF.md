# TeloxLife System Documentation

## Overview
TeloxLife is a Multi-Level Distribution Network application built with a FastAPI backend and a vanilla JavaScript SPA frontend.

## Core Features Implemented

### 1. Authentication & Session Management
- **Security**: Password hashing with `bcrypt`.
- **Session**: JWT-based authentication with 7-day persistence.
- **Verification**: Email verification for Sign Up and Password Reset.
- **Persistence**: Automatic user session recovery on page load.

### 2. Member & Network Management
- **Registration**: Auto-placement in binary structure.
- **Unique ID**: 6-character, non-vowel/numeric `telox_id` (e.g., NHJLMZ).
- **Invitation System**: Members can invite new users via email; registration links pre-fill the sponsor code.
- **Tree Visualization**: Dynamic display of direct parent, member ID, achievements (sales/income), and binary legs (Left/Right) with invite buttons for vacancies.

### 3. Business Logic (MLM)
- **Rank Qualifications**: Automated rank progression based on accumulated sales:
    - `General`: < $50,000
    - `1 Star`: >= $50,000
    - `2 Star`: >= $100,000
    - `3 Star`: >= $250,000
    - `Director` (이사): >= $500,000
    - `Master` (상임이사): >= $25,000,000
    - `Globalist` (글로벌이사): >= $100,000,000
- **No House Fee Deduction**: Full purchase amount is used as volume (no 9.09% deduction).
- **Sponsoring Commission**: 10% of purchase amount. Paid from the company's House Account directly to the sponsor. Not distributed if no sponsor.
- **Daily Bonus (30%)**: 30% of purchase amount is pooled and distributed to all OTHER existing members (excluding the purchaser). Distribution is proportional by $500-unit calculation: each member's units = floor(accumulated_sales / 500). Members with < $500 accumulated sales (0 units) are excluded. Purchaser is always excluded from their own purchase pool.
- **Incentive Bonus (Rank Bonus)**: Extra % based on the upline member's OWN rank. Paid from House Account ONLY to qualified existing high rankers in the upline structure. Not distributed if no applicable high ranker exists.
    - 1 Star: 7% | 2 Star: 5% | 3 Star: 4%
    - Director: 7% | Master: 4% | Globalist: 3%
- **Center/Branch Bonus**: 3% to Center Head, 2% to Branch Head (from purchase amount).
- **TeloX Coin Airdrop**: Tiered based on purchase amount ($500+):
    - $500–$2,999: 10% | $3,000–$29,999: 20% | $30,000–$49,999: 25% | $50,000–$99,999: 30% | $100k+: 35%
- **Income Caps**:
    - General: 170% of highest purchase
    - Stars (1-3): 200% (if highest purchase >= $3,000)
    - Director+: 300% (if highest purchase >= $10,000)
- **Payout Flow**: All earnings go to Cash Wallet (100%), 5% fee deducted only at cash-out time.

### 4. Admin & Analytics
- **Admin Management**: Full control over members, transactions, and products.
- **Cascading Updates**: Manual admin sales adjustments automatically trigger rank recalculations.
- **Audit Logs**: Every admin action (edits, deletions, corrections) is logged for transparency.
- **Today Total Dividend**: Admin dashboard card showing today's total distributions with per-type breakdown.

## Wallet System
- **Cash Wallet**: Stores all earnings (commission + incentive bonus) - direct from DB
- **Cash Accumulated**: Total lifetime earnings (accumulated_income)
- **USDT Wallet**: Members provide USDT address for cash-out withdrawals
- **Cash Out**: Admin processes manually; 5% fee deducted from requested amount
- **Today's Dividend Cards**: 3 interactive cards at top of wallet showing Today's Dividend, Daily Bonus [date], and Ranker's Dividend (if applicable). Each card expands to show filtered transaction details.

## UI/UX
- **Navigation**: "Products" (replaces Store), "Network", "Wallet", and "Dashboard" navigation.
- **Guide**: Integrated PDF download for business logic details in the Network view.