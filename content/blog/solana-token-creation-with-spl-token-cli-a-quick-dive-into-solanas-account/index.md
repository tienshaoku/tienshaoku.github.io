+++
title = "Solana Token Creation with spl-token-cli: A Quick Dive into Solana’s Account Model and Gotchas"
date = 2025-10-12T11:24:15Z
description = "And get to the “aha” moment — how Solana’s Account Model enables parallel computation, from the eyes of an Eth buidler!"

[taxonomies]
tags = ["Solana Blockchain", "Solana Network", "Spl Token", "Command Line", "Token"]

[extra]
medium_id = "68e4888aabe5"
medium_url = "https://medium.com/@tienshaoku/solana-token-creation-with-spl-token-cli-a-quick-dive-into-solanas-account-model-and-gotchas-68e4888aabe5"
+++
*And get to the “aha” moment — how Solana’s Account Model enables parallel computation, from the eyes of an Eth buidler!*

![](01-0_pMWIHhpR4IqXpoNj.jpg)

*Two Crabs, Vincent van Gogh. Image source: <https://en.wikipedia.org/wiki/Two_Crabs>*

## Outline

```markdown
0. tl;dr
1. Intro
2. Creating a token with spl-token-cli
3. Gotchas
```

---

## 0. tl;dr

- Everything on Solana is an account. States and code live in different ones.
- Creating a token is creating a **Mint** account, which stores the token’s metadata.
- Each user needs a separate **token** account for each Mint. It might seem redundant, but that’s what enables parallel execution: only txs touching the same token and the same user conflict; others can run in parallel.
- Solana’s network design is far more complex to understand than the EVM’s. It took me three tries to finally wrap my head around it.
- Terminology and version mismatch are common early headaches.

---

## 1. Intro

Solana is an entirely different development environment from EVM.

I personally tried and failed several times. In 2022, I dove right into [the official docs](https://solana.com/docs) and got frustrated by the numerous alien terms and concepts compared to EVM. In hindsight, I didn’t know much beyond Solidity and smart contract, so it wasn’t a surprise that I couldn’t quite grasp the ideas behind distributed systems. And understanding how to develop on Solana is highly entangled with that sort of knowledge.

Several months ago, in July 2025, I found [Rareskills’ Solana 60-Day tutorial](https://rareskills.io/solana-tutorial#brxe-rpeqzc). It’s an amazing tutorial. Now that I’ve been able to write some simple programs (Solana’s smart contract) from scratch myself, I just need to fill in some knowledge gaps here and there. But at that time, I didn’t retain much, even after running through all 33 articles line by line.

In the end, what worked for me was the simplest task of all — creating a token on Solana with the command line. Perhaps it’s the lack of details in the process that made it suitable for my novice level; or perhaps I had subconsciously familiarised myself enough through all the previous attempts that this one task finally broke through the escape velocity.

Either way, this is my intention for writing this article. Whether it serves as a thorough guide for someone’s first step into Solana development, or it lingers in some and only becomes useful later, I hope it helps bridge the gap that once stopped me. 😉

---

## 2. Creating a token with spl-token-cli

### Step 0: Setup

Without further ado, let’s start developing on Solana by creating some trash tokens on devnet, Solana’s testnet.

1. Install Solana CLI: [**Solana Installation Guide**](https://solana.com/docs/intro/installation)
2. Install `spl-token-cli`: `cargo install spl-token-cli`
3. Generate a default keypair to serve as the token authority (owner): `solana-keygen new`. By default, the keypair is stored at `~/.config/solana/id.json`, which you can find with `solana config get`.
4. Set the default cluster (network) to devnet for testing: `solana config set --url devnet`

### Step 1: Create a `Mint` account with metadata

```bash
spl-token create-token \
    --program-id TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb \
    --enable-metadata \
    --decimals <DECIMALS, e.g. 6>
```

There’re a few things to know here:

1. Unlike ERC20 on Ethereum, where metadata of a token, user balances, and the contract code/logic are all stored within the same address, Solana separates states and code. Every address on Solana is an **Account**, which can hold either date (states) or executable code.
2. Under the hood, this command calls an existing program (Solana’s smart contract) at `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`, and initialises a new account (an address) according to that program’s specification.
3. This account created, `4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU`, is known as the **Mint** account. It holds the token’s metadata, such as its decimals.

Other notes about this command:

1. As previously mentioned, the default wallet from `solana address` is set as the **Mint** authority, which will later be used to mint tokens.
2. `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb` is the Token-2022 (Extensions) Program, which adds ERC20-like metadata fields such as `TOKEN_NAME` and `TOKEN_SYMBOL`.
3. The original SPL Token Program is located at the `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`.
4. The default decimals are 9.

```
Example Output:

Creating token 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU under program TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb
To initialize metadata inside the mint, please run `spl-token initialize-metadata 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU <YOUR_TOKEN_NAME> <YOUR_TOKEN_SYMBOL> <YOUR_TOKEN_URI>`, and sign with the mint authority.

Address: 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU
Decimals: 6

Signature: 37VN9thKz9DQ57CarNAfoC52o8boehg4eq7zH1xVVYUcDHUzXg96Ryt1Gt9R2CoQnESXTayZyp9qskTf8vy541aG
```

### Step 2: Initialise metadata

```bash
spl-token initialize-metadata <TOKEN_MINT_ADDRESS> \
    <YOUR_TOKEN_NAME> <YOUR_TOKEN_SYMBOL> <YOUR_TOKEN_URI>
```

```
Example Input:
spl-token initialize-metadata 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU \
    Test TEST hello_world.com

Example Output:

Signature: 4QARRSh12P4FCetGp3f6rPfbNXwrTSrA8LwG5AYC4xXXCSXvjhkSwv7cbncTn8tFY8Y7GpC8neQVf2XY5kAV1T21
```

### Step 3: Create an Associated Token Account (ATA)

```bash
spl-token create-account <TOKEN_MINT_ADDRESS>
```

Earlier, in **Step 1: Create a Mint account with metadata**, we created an account that only stores the token’s metadata. To hold balances of that Mint (token), we need another account (ATA in this case) for our wallet.

This is likely the biggest cultural shock for anyone coming from the EVM world: on Solana, we need to create **one account per Mint per user.**

At first glance, this seems stupid:

> If everything about a token fits into one address on Ethereum, why bother splitting them?

I believe most engineers would soon come to realise: if txs updating different users’ balances are **not all touching the same address**, they can be processed **in parallel**. Only txs that modify the same user balance will conflict and need sequential scheduling, while all others can be executed simultaneously. 🤯🤯🤯

This was my aha moment — congestions can still happen, e.g. during some rabid NFT mints, but most of the time, the network is highly performant!

It’s like a highway: traffic jams arise during rush hours, but the multi-lane design keeps traffic flowing smoothly most of the time. 🛣️

Back to the article, an Associated Token Account is a Program Derived Account (PDA), meaning its address is generated according to deterministic rules defined by a program.

We won’t be going deep into PDA yet, but what’s important here is that ATAs derived using the same token program, such as the Token-2022 `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`, follow a standard address derivation format. This makes it much easier for client implementation, especially wallet providers, to always derive and identify all of a user’s token accounts based on known program rules, and thus the balances.

In my case, the ATA created for my wallet was `Cjj3yrKitX6qmfqsVW6dBCPbGzxqND37JMEWisDB8La`, corresponding to the Mint `4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU`.

```
Example Output:

Creating account Cjj3yrKitX6qmfqsVW6dBCPbGzxqND37JMEWisDB8La

Signature: 4qexEBd9HHiz5iMdL9jCYrxfumx7fo4cQme8xfQnhFYbLxE8hiA3KYQYrV8Ve1nRSpHLEBJwmwse5AcpoutRhLbG
```

### Step 4: Mint tokens

```bash
spl-token mint <TOKEN_MINT_ADDRESS> <AMOUNT> -- <optional: RECIPIENT>
```

Remember to scale up `AMOUNT` by decimals.

```
Example Output:

Minting 100 tokens
  Token: 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU
  Recipient: Cjj3yrKitX6qmfqsVW6dBCPbGzxqND37JMEWisDB8La

Signature: cQz27HS5L9m8Jm7ecoKz8NW8ZGuDNd731XwfSFz1DMEdajch3AR4PVSKb6X41G9nP7PBgWcnAeXRMfVcEDUjgqr
```

### Step 5: Other useful commands

- Transfer tokens: `spl-token transfer <TOKEN_MINT_ADDRESS> <AMOUNT> <RECIPIENT>`
- List all tokens owned: `spl-token accounts`

```
Example Output:

Token                                         Balance
-----------------------------------------------------
4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU  100
```

- Inspect token (Mint) details: `spl-token display <TOKEN_MINT_ADDRESS>`

```
Example Output:

SPL Token Mint
  Address: 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU
  Program: TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb
  Supply: 100000000
  Decimals: 6
  Mint authority: 8uet1L5rY8p7ThKRLM6PoqzJhYaTg8nT8hPZVEzizKaz
  Freeze authority: (not set)
Extensions
  Metadata Pointer:
    Authority: 8uet1L5rY8p7ThKRLM6PoqzJhYaTg8nT8hPZVEzizKaz
    Metadata address: 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU
  Metadata:
    Update Authority: 8uet1L5rY8p7ThKRLM6PoqzJhYaTg8nT8hPZVEzizKaz
    Mint: 4thQMAdXBX7zPA7LmKBEdW4JG6MujnTkeTvdJcB5MBqU
    Name: Test
    Symbol: TEST
    URI: hello_world.com
```

---

## 3. Gotchas

Two quick notes for Solana beginners:

- Package version matters A LOT. If you’re following other tutorials or exploring codebases, don’t doubt the README author. Make sure your versions of `rustc`, `solana` and `anchor` match exactly as specified. I’ve spent hours chasing mysterious errors, only to discover that the real fix was simply using the correct package versions.
- Prepare to be confused by Solana’s terminology. For example, I assume many would have the same thought from the above tutorial: why call it a **Mint**, which apparently overlaps with the action of minting a token? Wouldn’t Metadata make a much better name? There’re more awaiting you down the road, trust me 🫠

![](02-0_m8YIpqgwqES3BEg2.gif)

*Solana, or any development :) Source: <https://media2.giphy.com/media/v1.Y2lkPTc5MGI3NjExMXlrZXIybWs3aGZueWpncXV3anpxOTc2d20yeXgxZm54eWxpNWh5YSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/40Z4EtasDsfMVEyX8H/giphy.gif>*
