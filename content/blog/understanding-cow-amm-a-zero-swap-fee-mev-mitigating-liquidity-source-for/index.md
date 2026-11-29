+++
title = "Understanding CoW AMM: A Zero-Swap-Fee, MEV-Mitigating Liquidity Source for CowSwap"
date = 2024-12-09T11:16:00Z
description = "Surplus replaces fees, turning MEV into LP returns."

[taxonomies]
tags = ["Ethereum", "Defi", "Cowswap", "Amm", "Mev"]

[extra]
medium_id = "25f8cb1e8b78"
medium_url = "https://medium.com/@tienshaoku/understanding-cow-amm-a-zero-swap-fee-mev-mitigating-liquidity-source-for-cowswap-25f8cb1e8b78"
+++
### Surplus replaces fees, turning MEV into LP returns.

![](01-1_R4Jw5X8ZCbzG7kDekg0pSw.jpeg)

*CoW AMM + Lying Cow, Vincent van Gogh. Image source: <https://en.wikipedia.org/wiki/Lying_Cow>*

## Outline

```markdown
0. TL;DR
1. Intro
2. CowSwap Recap
3. CoW AMM Design
   - Batching
   - Curve Shift
4. Implementation Shallow Dive
   - Walking Through a Trade
5. Observations
   - Batching
   - Zero swap fee!
   - Curve Shift = Surplus
   - Seamless Integration
   - AMM-as-Liquidity-Source
6. Performance
7. Conclusion
```

---

## 0. TL;DR

- CoW AMM mitigates MEV by leveraging CowSwap’s **trade** **batching** and **surplus mechanism**.
- Trading on CoW AMM has **zero swap fee**; instead, surplus serves as LP returns.
- The integration of CoW AMM with Balancer’s existing AMM, or any post-swap fee-added AMMs, is minimal.
- CoW AMM is essentially an additional liquidity source to CowSwap, providing MEV-mitigating price offers for traders.
- 🐮 🧀 🚧 🐭 🟰 🤖

---

## 1. Intro

CowSwap is widely known in the DeFi space for its mesmerising *Mooooo* sound after successful transactions. 🎶🐮🎶

Now, in this era of intent-based trading, CowSwap is dominating the intent aggregation market with its early mover advantage.

![](02-1_WRl_bPwtos9XvhsxKK-6Sw.png)

*Source: <https://dune.com/queries/3058985/5097190/>*

[CoW AMM](https://cow.fi/cow-amm), however, hasn’t got as much attention as I thought it would, even though I see it as a unique attempt to leverage AMMs to solve MEV — Maximum Extractable Value.

This article aims to briefly walk through CoW AMM’s features, the implementation, and its current status to see what it brings to the table! 🥩

Before we start officially, let’s play some *moooosic* 🐄 🤣

<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden"><iframe src="https://www.youtube-nocookie.com/embed/yfvNM_opeJc" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0" allowfullscreen loading="lazy" title="YouTube video"></iframe></div>

*the longest Moo I can find*

---

## 2. CowSwap Recap

Let’s start with a quick recap of CowSwap to ease into CoW AMM.

CowSwap is a DEX where you can trade tokens. But don’t be fooled by its Uniswap-like and cute appearance — it’s not an AMM like Uniswap, where trades are matched against AMM pools’ liquidity.

![](03-1_JZdWdtC3K8qZPxuJLnzAhA.png)

*<https://swap.cow.fi/> in Halloween theme!*

Instead, CowSwap is a **liquidity aggregator**, matching users’ tokens with liquidity sources from everywhere: CoWs, on-chain AMMs, off-chain centralised exchanges, and more.

The name “CowSwap” actually comes from ***C****oincidence* ***o****f* ***W****ants* — various users’ trade requests can be settled with each other simply by transferring tokens between them. This avoids extra on-chain costs, like AMM calculations.

Since liquidity isn’t limited to on-chain AMMs (where trades must happen on-chain), liquidity aggregators like CowSwap usually batch multiple trades from various liquidity sources into a single transaction\*. This reduces the gas cost per trade.

But CowSwap’s biggest edge is its network of **“solvers.”** These are bots that listen for trade requests on CowSwap and compete to figure out the best batch of requests to yield the most milk —i.e. surplus! 🥛

Surplus is the extra value achieved compared to the minimum execution price. For example, if Alice wants to sell 1 ETH for 2,700 USDC but ends up getting 2,705 USDC, the surplus is 5 USDC. CowSwap always chooses batch solutions with the maximum surplus.

Now that we’ve covered the basics, let’s dive into CoW AMM!

*\*Thanks to* [*Andrea*](https://andreacanidio.com/)*, he pointed out that batching mechanisms can vary between liquidity aggregators. “CowSwap runs a single auction for multiple trades in the batch, whereas 1inch fusion or UniswapX runs separate auctions for each trade received.”*

---

## 3. CoW AMM Design

The innovation behind CoW AMM comes from a research paper titled [*Arbitrageurs’ profits, LVR, and sandwich attacks: batch trading as an AMM design response*](https://arxiv.org/abs/2307.02074).

As the title suggests, LVR (Loss-versus-Rebalancing) — a type of MEV — is what this new design aims to fix.

In short, LVR happens due to the inherent design of AMM curves, which always incur slippage during trades. When AMM prices fall behind more informed, price-sensitive venues like centralised exchanges (CEXs), arbitrageurs can step in and profit from the price mismatch.

While LVR and other types of MEV are big topics worthy of separate discussion, this article focuses on the solution. The research paper outlines two key conditions for creating an **MEV-mitigating\*** AMM (or *FM-AMM*):

1. Multiple trades must be batched and settled together on the AMM curve.
2. The AMM curve must move upward/rightward after each batch trade.

If you’re curious about the maths behind these assumptions, I’ve already fallen down that rabbit hole for you. Check out the first episode of this cow series: [*ELI5: What Is FM-AMM, The Theory Behind CoW AMM, and How Is It MEV-Resistant?*](https://medium.com/taipei-ethereum-meetup/eli5-what-is-fm-amm-the-theory-behind-cow-amm-and-how-is-it-mev-resistant-53d1960324c0)

*\*or MEV-resistant, though “resistance” might imply completely solving MEV, which isn’t necessarily true for CoW AMM’s current implementation.*

### - Batching

Batching has always been CowSwap’s second biggest feature (🎶 🐮 🎶🥇). So, who is better than CowSwap to implement an AMM that requires batching? What a **C(**oincidence) **o(**f) **W(**ants)! 😎

Tacky joke and apology aside, many of you may already be familiar with some of the benefits of CowSwap’s batching technique:

- **Reduced gas costs** for trades, as highlighted earlier.
- **Reduced MEV risk**: MEV bots are less likely to front-run trades if they’re settled together as CoWs.
- **Uniform clearing prices** for all trades in a batch.

But the additional benefit of further mitigating MEV might seem too good to be true!

Here’s the TL;DR: In an FM-AMM, the product of the reserves — i.e., the constant — changes after each trade. However, this change isn’t proportional to trade size — the larger the trade, the more *non-linearly* the curve shifts. This non-linearity creates the necessity for batching.

### - Curve Shift

The paper explains curve shifting in two ways:

- A pricing function, whose post-trade constant is: `(Y * ((X - x’) / (X − 2 * x’))) * (X − x’)`, with `X` and `Y` the pre-trade reserves and `x’` the size of a trade. This method can **completely eliminate MEV**, leaving arbitrageurs with zero profits.
- A maximisation problem. The goal is to maximise the pool’s liquidity, i.e. the product of the reserves. While this approach cannot eliminate MEV completely, it minimises it, leaving arbitrageurs with only limited profits.

CoW AMM adopts the **maximisation approach**, and we’ll explore the rationale behind this decision soon!

If you’re still hungry for details about these two conditions, you have two options: the [paper](https://arxiv.org/abs/2307.02074) or [my article](https://medium.com/taipei-ethereum-meetup/eli5-what-is-fm-amm-the-theory-behind-cow-amm-and-how-is-it-mev-resistant-53d1960324c0) 😁.

---

## 4. Implementation Shallow Dive

Now that we’ve uncovered the two requirements for making AMMs MEV-mitigating, let’s explore the implementation!

Although CoW AMM is launched on Balancer, its [implementation](https://github.com/balancer/cow-amm) was actually crafted by [Wonderland](https://defi.sucks), a mysterious group of crypto developers. Rumour has it they just attended Devcon 😍 🤫.

![](04-1_qChi-aAe_mLgwxNel-aXbw.png)

*[https://balancer.fi/pools/cow](https://balancer.fi/pools/cow?skip=0&orderBy=totalLiquidity&orderDirection=desc)*

There’s also [another implementation by CoW Dao](https://github.com/cowprotocol/cow-amm). According to a member, it is an experimental version that didn’t make it to production. The CoW team has since [shifted its focus to supporting the Balancer implementation](https://discord.com/channels/869166959739170836/1207617790966628414/1302131029900922961).

### - Walking Through a Trade

There’re two contracts involved in this section:

- [BCoWPool.sol](https://github.com/balancer/cow-amm/blob/main/src/contracts/BCoWPool.sol): the contract of CoW AMM. The prefix B stands for Balancer, so other contracts such as [BMath.sol](https://github.com/balancer/cow-amm/blob/main/src/contracts/BMath.sol) are also from Balancer and meant for CoW AMM’s logic.
- [GPv2Settlement.sol](https://github.com/cowprotocol/contracts/blob/main/src/contracts/GPv2Settlement.sol): the settlement contract of CowSwap and any CoW AMMs.

The main contract we’ll examine is [**BCoWPool.sol**](https://github.com/balancer/cow-amm/blob/main/src/contracts/BCoWPool.sol). If you’re unfamiliar with CowSwap, this contract might seem puzzling: it has only three main functions — `commit()`, `verify()`, and `isValidSignature()`. How can a trade even possibly be made?

![](05-1_RqLC6XHVFZTWJcQNMvlyYg.png)

*<https://github.com/balancer/cow-amm/blob/main/src/contracts/BCoWPool.sol>*

![](06-1_lxrXsvNPPJXeizGUvBuJMQ.png)

*<https://github.com/balancer/cow-amm/blob/main/src/contracts/BCoWPool.sol>*

Here’s how a trade works, focusing on CoW AMM-specific logic:

1. Solvers get trades info from CowSwap’s APIs and propose their solutions. The winning bid is the one that maximises total surplus for all trades in the batch.
2. The winning solver calls the settlement function of CowSwap `GPv2Settlement.settle()` with the batch trade details.
3. Settlement begins with `BCoWPool.commit()`, which locks in the order hash for the proposed trade. This ensures only one trade is executed on the CoW AMM per block.
4. Next, `BCoWPool.isValidSignature()` ([an ERC-1271 function](https://medium.com/taipei-ethereum-meetup/clarifications-on-erc-1271-smart-contract-signature-verification-and-signing-cd5c2fb7ac1b)) and `BCoWPool.verify()` are called to validate the trade against its requirements.
5. In `BCoWPool.verify()`, `BMath.calcOutGivenIn()` calculates the swap output amount `tokenAmountOut` based on the AMM curve with `swapFee = 0`. This result is compared with the order’s designated amount `order.sellAmount` to ensure the AMM offers at least the expected output.
6. Finally, both the CoW AMM and the user transfer tokens to the `GPv2Settlement` contract, which then redistributes the exchanged tokens to the respective parties.

Why don’t we solidify this understanding with a real transaction on a CoW AMM on Gnosis Chain? `0xbbcb88fac67954e381443608e46fc5182abf5ef55ac2bcf12fa2007588aeb607`

![](07-1_1YkJsx3W7b8P6NqwcGdC9A.png)

*Source: <https://www.tdly.co/tx/gnosis-chain/0xbbcb88fac67954e381443608e46fc5182abf5ef55ac2bcf12fa2007588aeb607>*

As shown, in `GPv2Settlement.executeInteractions()`\*, `commit()` is followed by `_setLock()`.

![](08-1_lTh6o7Scaxid_nY5H_ImfA.png)

*All the calculations are done in `isValidSignature() verification.` Source: <https://www.tdly.co/tx/gnosis-chain/0xbbcb88fac67954e381443608e46fc5182abf5ef55ac2bcf12fa2007588aeb607>*

We can also observe that `verify()` and `isValidSignature()` perform all the complicated calculations within `BCoWPool` to validate the trade.

*\*Note: Sometimes input data aren’t displayed correctly on Tenderly due to a bug. You can view the complete details on* [*blockchain explorers*](https://gnosisscan.io/tx/0xbbcb88fac67954e381443608e46fc5182abf5ef55ac2bcf12fa2007588aeb607)*.*

---

## 5. Observations

There are several key observations we can make from the implementation details above:

### - Batching

The “one trade per block” limitation effectively introduces the batching requirement that makes CoW AMM MEV-mitigating.

Since time on blockchains is typically defined in blocks, limiting trades to one per block is a rather intuitive choice.

### - Zero swap fee!

As I specifically mentioned when calculating `tokenAmountOut`, the swap fee is **0**. Yes, there’s no swap fee on CoW AMM!

While this is great news for traders, it raises the question: how does CoW AMM incentivise liquidity providers? Clearly, this is where the surplus mechanism comes in.

### - Curve Shift = Surplus

Instead of fixing a `swapFee`, CoW AMM leverages CowSwap’s existing surplus mechanism, which is to accept the **max possible surplus** proposed by solvers. Thus, surplus becomes LP’s returns, which replaces the need for a traditional swap fee!

Some might notice an uncommon pattern previously: the final step of the trade transfers tokens directly between users, liquidity sources, and `GPv2Settlement`. Why aren’t these transfers handled by a swap function within the AMM contract?

This is due to CowSwap’s original design: tokens, including surplus, are always transferred to `GPv2Settlement`, which then redistributes them. In CoW AMM, the exchanged tokens, along with surplus — i.e. LP earnings — are transferred directly from `GPv2Settlement` to the CoW AMM.

In many DeFi AMMs, swap fees are added to the AMM pool post-swap, which causes the AMM curve to shift upward/rightward. By sending the surplus directly to CoW AMMs, we achieve a similar curve shift, as long as the surplus is positive.

Since CowSwap always selects batches with the maximum surplus, it’s clear that the second requirement for FM-AMMs (curve shift, in its maximised form) can be achieved by simply attaching CoW AMM to CowSwap’s batch selection criteria. Maximising surplus equals minimising MEV!

In other words: 🐮 🧀 🚧 🐭 🟰 🤖

### - Seamless Integration

You may have noticed that I didn’t dive into `GPv2Settlement` or other Balancer’s contracts, which is why I refer to the previous section as a “shallow dive.”

This isn’t just because our focus here is on CoW AMM, but also because CoW AMM’s core logic is simply to integrate CowSwap with an existing AMM design — in this case, Balancer.

![](09-1_sfQUySeN9urt2joj-z5ijQ.png)

*Changes on Balancer’s pool contract `BPool`; there’s nothing about AMM design. Source: <https://github.com/balancer/cow-amm?tab=readme-ov-file>*

Looking at the changes to Balancer’s pool contract `BPool`, the biggest adjustment is using `ERC20.balanceOf(address(this))` to track token balances, instead of maintaining an internal record. That’s it.

When you think about it, this integration is udderly simple: by implementing CowSwap-related functions in an existing AMM contract, batching AMM trades, and tracking token balances with `ERC20.balanceOf()`, we’ve created an MEV-mitigating AMM!

This approach works for CFAMMs like Uniswap V1 and V2. However, it’s not applicable to Uniswap V3-like AMMs, because [V3’s range fragmentation prevents adding fees back to the pool](https://medium.com/taipei-ethereum-meetup/eli5-what-is-fm-amm-the-theory-behind-cow-amm-and-how-is-it-mev-resistant-53d1960324c0#44c7), meaning it cannot fulfil the curve-shifting requirement of FM-AMM.

### - AMM-as-Liquidity-Source

Both requirements for making CoW AMM MEV-mitigating have always been part of CowSwap’s original design. Creating a CoW AMM is essentially just aligning the trading process with CowSwap’s `GPv2Settlement` contract.

So, what benefits does CoW AMM bring? CoW AMM is effectively **AMM-as-liquidity-source** for CowSwap!

Beyond the obvious fact that CoW AMM mitigates MEV, the more CoW AMMs there are, the more liquidity sources CowSwap can integrate with, ultimately offering better prices for traders on CowSwap!

The last observation is: CoW AMM is an (almost) effortless additional liquidity source to the grand CowSwap moo🐮oniverse!

---

## 6. Performance

If you’re still with me, you must be thinking: everything about this brand-new, cool stuff sounds great so far — tell us the hard truth!

![](10-1_gku8IfDG3I6fZOWxzlH0IA.png)

*Source: <https://dune.com/cowprotocol/cow-amms-v2>*

Well, here it is: LP returns on CoW AMM are slightly underperforming compared to Uni V2 at the moment. 🙊

There are many potential reasons for this: trading volume, liquidity depth, CowSwap’s solver integration with CoW AMMs, and so on.

However, uncovering the true cause requires some professional SQL skills, and I’ll humbly leave this task to the Dune masters out there. If you happen to be one, feel free to share your elaborately crafted Dune boards below!

For now, we’ll continue observing and let time and devs do justice for CoW AMM. 🤞

---

## 7. Conclusion

In this exploration of CoW AMM, we’ve discussed its innovative approach to mitigating MEV through batching and curve shifting. By leveraging CowSwap’s existing infrastructure, CoW AMM offers reduced gas costs, zero swap fees, minimised MEV risks, and bovine… performance? 🤣 😉

The integration is seamless, with CoW AMMs tapping into CowSwap as additional liquidity sources, enabling better MEV-mitigating prices for users.

This is all for my second dive into CoW AMM. I sincerely hope it becomes a true 💰 🐄 for CowSwap and that CowSwap can someday compete with the 🦄 !

As always, feel free to leave comments, share your thoughts, or point out any errors you spot. Until next time!

Thanks to [Ping Chen](https://medium.com/u/1f76e2783ed6) and [Anton Cheng](https://medium.com/u/f40f1dbe5b2f) for reviewing!
