+++
title = "How Block-based Funding Payments are Implemented On Perp v2"
date = 2022-04-27T10:22:23Z
description = "Design mechanisms, math and code all in one!"

[taxonomies]
tags = ["Ethereum", "Defi", "Perpetual Contracts", "Uniswap V3", "Perpetual Dev"]

[extra]
medium_id = "20cfd5057384"
medium_url = "https://medium.com/@tienshaoku/how-block-based-funding-payment-is-implemented-on-perp-v2-20cfd5057384"
+++
*Design mechanisms, math and code all in one!*

![](01-0_HcywANyijfYwGJHQ.png)

## Outline

```
0. Intro
1. Cumulative Funding Payments for Takers
   - Spec
2. Funding Payment for Maker
   - How Perp v2 is built on Uniswap v3?
   - Spec
3. Implementation
4. Conclusion
```

---

## 0. Intro

This is the sequel to [**Block-based Funding Payment On Perp v2**](https://blog.perp.fi/block-based-funding-payment-on-perp-v2-35527094635e). If you haven’t checked out that one yet, make sure you do so that this article doesn’t sound like total nonsense to you!

In the previous article, we recap the basic funding mechanism and introduce the concept of block-based funding of [Perp v2](https://app.perp.com/?utm_source=perp_medium&utm_medium=blog_post).

In this one, we will dig into the implementation of block-based funding, which means… **prepare yourself for some math and code**! Hopefully, this will be an inspiring journey for you to grasp this complicated piece of Perp v2 and get familiar with our smart contract codebase!

The background music shall also be a sequel to the previous one ;)

<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden"><iframe src="https://www.youtube-nocookie.com/embed/p8AZTqrk9nA" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0" allowfullscreen loading="lazy" title="YouTube video"></iframe></div>

---

## 1. Cumulative Funding Payments for Takers

Recall that last time, we demonstrated an example of funding payments as the following copypasta:

![](02-1_sRvjiEazYtEF2oYFau-bKg.png)

*Copypasta from the [previous article](https://blog.perp.fi/block-based-funding-payment-on-perp-v2-35527094635e)*

Now, as the last line suggests, let’s explore how to simplify the above calculation with **cumulative values**.

First, we organise numbers in mathematical form:

```
Time, Funding Rate, Index Price
```

```
1. (t0, f0, i0)
2. (t1, f1, i1)
3. (t2, f2, i2)
4. (t3, f3, i3)
```

If a taker opens a position of size `S` at `t0`, the funding payment will be:

```
S * ( (t1 - t0) * f1 * i1)   // funding payment for (t0, t1)
    + (t2 - t1) * f2 * i2)   // funding payment for (t1, t2)
    + (t3 - t2) * f3 * i3) ) // funding payment for (t2, t3)
```

In this example, the taker doesn’t change the position size `S` during the three periods. What if the position size is changed from `S` to `S’` at `t1`? The calculation then becomes:

```
S  * (t1 - t0) * f1 * i1 +    // (t0, t1) with size S
S' * ( (t2 - t1) * f2 * i2)   // (t1, t2) with size S'
     + (t3 - t2) * f3 * i3) ) // (t2, t3) with size S'
```

Since the position size is updated at `t1`, funding payments for the following period `(t1, t3)` should also be calculated using the new `S’`.

---

From the above demonstration, we can conclude:

The funding payment of a period is the **multiplication** of **position size** `S` and **the accumulation of** `δtime * Index price * Funding Rate`, as long as the position size remains unchanged.

Or in the mathematical form:

![](03-1_uN2wNizcOFUBsfia9t_rHQ.png)

- S: position size
- I: index price
- F: funding rate
- δ(t): timestamp of `t`; `δ(t)- δ(t — 1)` is the time difference

---

### Spec

Given these, the implementation spec becomes clear:

- Whenever the position is changed, funding payment accrued since the last trade should be **settled** and position size updated
- Store a **global cumulative value** `G` as the accumulation of `δtime * Index Price * Funding Rate)`. This value should be updated on **every action** in the system. Also, since `Index Price * Funding Rate = Premium`, the global cumulative value can also be expressed as `Σtime (δtime * Premium)`
- To know **when** a taker has to start paying/receiving funding, record the global cumulative value `G` at the time when the position is initiated or modified **as the personal entry value** `E = G`
- The funding payment of a taker is the multiplication of position size `S` and the difference between the latest global cumulative value `G’` and the user’s entry value `E`: `S * (G’ — E)`

Funding payments for takers turn out to be quite easy, right? Well, that’s unlikely in the makers’ case…

---

## 2. Funding Payments for Makers

As introduced in the last article, makers are a new role on Perp v2: they are the **counterparty** of takers. Makers provide liquidity, which we call **orders**, to facilitate the trades of takers.

The problem with calculating makers’ funding payments is that if their orders are active/currently being utilised by takers, their **position sizes constantly change** **until the price exits the range of their orders.**

But how is the price related to a maker’s position size? To answer this, we’ll have to first understand…

### How Perp v2 Builds on Uniswap v3

For each market on Perp v2, we generate two tokens and initiate a new Uniswap v3 pool. Let’s call the two tokens **v-tokens**, where **v** stands for virtual if you’ve ever heard of the term virtual AMM (vAMM) from Perp v1.

For example, for a new ETH market, we’d generate v-ETH + v-USDC and supply them into a new Uniswap v3 pool as a v-ETH — v-USDC pair. Oh yes, this basically says that **a perpetual contract market on** [**Perp v2**](https://app.perp.com/?utm_source=perp_medium&utm_medium=blog_post) **is essentially a Uniswap v3 pool with add-on features** 🤯

Thus,

- the price of v-ETH — v-USDC pool on Uniswap v3 is the **Mark** price of the market on [Perp v2](https://app.perp.com/?utm_source=perp_medium&utm_medium=blog_post).
- for anyone going long or short on [Perp v2](https://app.perp.com/?utm_source=perp_medium&utm_medium=blog_post), what the underlying does is in fact swapping one token for the other in a Uniswap v3 pool.
- for anyone providing liquidity to a [Perp v2](https://app.perp.com/?utm_source=perp_medium&utm_medium=blog_post) market, what the underlying does is still: supplying tokens/liquidity to a Uniswap v3 pool. There is a special name for liquidity provision on Uniswap v3: range order.

See? **This is the magic power of DeFi Lego**. By plugging our logic into a Uniswap v3 pool, we don’t need to write a single line of the underlying AMM code and can enjoy [the many benefits of Uniswap v3: concentrated liquidity, range orders, etc](https://medium.com/taipei-ethereum-meetup/uniswap-v3-features-explained-in-depth-178cfe45f223).

What’s more, we can even see the liquidity depth of our markets on Uniswap’s website (thx Uni team a lot 🥰):

![](04-1_FI0VR507ulA_P6-92CCTBg.png)

*The liquidity depth of PERP market on Perp v2. Source: <https://info.uniswap.org/#/optimism/pools/0x86f03c6e26b0488b6e39b34d7f10d843ae8e3d1b>*

Before getting back to the main track, we still have two more things to clarify.

First, for simplification, let’s call v-ETH, v-BTC or v-whatever as **base** tokens and v-USDC, the denomination token, as the **quote** token.

Secondly, what does going long or short on Perp v2 mean exactly?

For those who own a **positive** amount of **base** tokens (e.g., v-ETH), they have **long** positions; likewise, for those who own a **negative** amount of base tokens, they have **short** positions … But wait, how does one own a negative amount of something? It’s **borrowing from the system** and the borrowed amount has to be paid back, which creates the effect of **shorting**!

---

Now we can answer the question: how is the price related to makers’ position sizes? As providing liquidity on Perp v2 is creating a range order on Uniswap v3, **the composition of two tokens (base & quote) in an order** of a maker depends on the **current price** of a Uniswap v3 pool, also known as the **mark** price on the Perp v2 market.

Thus, as the mark price stays in the range of a maker’s order, the amount of **base** tokens a maker owns **fluctuates accordingly**. That amount **allows us to deduce the position size, although they are not directly equal (as I explain later on)**.

For example, a maker provided 1 v-ETH and 4000 v-USDC in a range (3000, 5000) when the mark price of v-ETH was 4000.

- If the price goes ≥ 5000, the maker is left with 0 v-ETH and approximately (4000 + 4472) v-USDC
- If the price goes ≤ 4000, the maker is left with approximately (1 + 1.15) v-ETH and 0 v-USDC

Whenever a taker trades on Perp v2, the base token amount (position size) of a maker with an **active/in-range order** changes. The challenge here is obvious: can we somehow **record all makers’ position sizes by each trade**, so that funding payments can be derived?

Of course, the answer is yes (or why do we bother reading this lol) but with one condition: **transaction fees can only be charged in quote tokens, not in base tokens.** The reason is quite intuitive: if fees can be charged in base tokens, there have to be corresponding funding payments for those fees as the amount of base token can be deduced into position size.

Sadly, there is no easy way\* we can record each maker’s fees earned in base token gas-efficiently. Thus, we do some mathematical tricks to transfer fees in base tokens to fees in quote tokens, but that’s the story for another day!

Right now, there are only fees in quote token, and **the mission is to somehow keep a record of all makers’ constantly changing position sizes.**

*\*Unless we clone the entire Uniswap v3 codebase and modify it. This is the restriction of DeFi Lego though: dependency* 🥲

---

Remember how we determine the funding payment of a taker? By storing a global cumulative value of `Σtime (δtime * premium)` and referencing it whenever a taker’s position size is changed.

Is this technique applicable to makers as well, even though we do mention that a maker’s position size changes all the time? If it IS possible, then there must be **other global cumulative values** that can be **transformed into a maker’s position size**…

Since Perp v2 builds on Uniswap v3, the **base token amount** of a maker can be expressed with a function from Uniswap v3’s codebase `LiquidityAmounts.getAmount0ForLiquidity()` since **base** tokens on Perp v2 are **always deployed as** **token0** in a Uniswap v3 pool:

```
Base token amount = LiquidityAmounts.getAmount0ForLiquidity()
                  = liquidity * (1 / sqrt(lower) - 1 / sqrt(upper))
```

- `Liquidity` is the unit describing how many funds are provided in the given range by a maker
- `lower` and `upper` bounds together define the price range of an order a maker provides
- `sqrt`: square root

Now, let’s consider how the base token amount changes according to the mark price:

- Mark ≤ lower: `liquidity * (1 / sqrt(lower) — 1 / sqrt(upper))`
- lower &lt; Mark &lt; upper: `liquidity * (1 / sqrt(Mark) — 1 / sqrt(upper))`
- Mark ≥ upper: `liquidity * (1 / sqrt(upper) — 1 / sqrt(upper)) = 0`; **all base tokens are swapped into quote tokens**

When the mark price is below the lower bound of the order, the order isn’t active/utilised yet. On the contrary, if the mark price goes beyond the upper bound, all base tokens in the range are swapped into quote tokens. In other words, a maker’s base tokens will be depleted once the price reaches the upper bound.

Therefore, we can express **how many base tokens are still left in the order at a certain mark price** as `liquidity * (1 / sqrt(Mark) — 1 / sqrt(upper))`, when Mark price is in the order’s range.

Notice that only the **mark** price can change in the above equation as **liquidity** and **upper** bound won’t change once an order is placed. **Constant values**… hmm… aren’t they the same as position size in the taker’s funding payment calculation, i.e., they are only updated upon modifications of the position/order?

Recall that we store `Σtime (δtime * premium)` as a global state and `position size` as personal info. Together, they describe a taker’s funding payment over time.

Perhaps similarly, by storing the information of funding rate (or **premium**) along with the **mark** price globally (which can derive the base token amount by `liquidity * (1 / sqrt(Mark) — 1 / sqrt(upper))`) and **the liquidity** and **range** by person, we can find out each maker’s funding payment!

---

Let’s dive in!

Say a maker Alice opens an order with a price range (lower, upper) = `(L, U)` at time `t0` while the mark price is still below the lower bound `m0 < L`.

Assume the price goes up:

- `t1`: Mark price arrives at `L = m1`; premium `p1`
- `t2`: Mark price `L < m2 < U`; premium `p2`
- `t3`: Mark price `m3 = U`; premium `p3`

In total, we can imagine her funding payment should be something similar to:

```
(t0, t1): liquidity * (1 / sqrt(m1 = L) — 1 / sqrt(U)) * p1 * (t1 — t0)
```

```
(t1, t2): liquidity * (1 / sqrt(m2) — 1 / sqrt(U)) * p2 * (t2 - t1)
```

```
(t2, t3): liquidity * (1 / sqrt(m3 = U) — 1 / sqrt(U)) * p3 * (t3 - t2) = 0
```

Notice any common elements here?

- Mark price `(m0, m1, m2)`, Premium `(p1, p2, p3)` and time difference `(t1 - t0, t2 - t1, t3 — t2)`. They are all **global values at different moments**
- Two constants: `liquidity` and `sqrt(U)`

We can generalise the above equations as `Σtime (δtime * (1 / sqrt(Mark price) * premium * liquidity) — Σtime (δtime * (1 / sqrt(U)) * premium * liquidity)`.

Since the upper bound `U` and `liquidity` don’t change over time, they can be moved out of the summation as `Σtime (δtime * premium / sqrt(Mark price)) * liquidity — Σtime (δtime * premium) * liquidity / sqrt(U)`.

Remember that for the calculation of a taker’s funding payment, we already store `Σtime (δtime * premium)` as the global cumulative value `G`! What a coincidence!

Therefore, all we’re missing now is **another global cumulative value** `G’` as `Σtime (δtime * premium / sqrt(Mark price))`. With these two cumulative values, perhaps we can get a maker’s funding payment as `liquidity * (G' — G / sqrt(U))`!

---

Great! Are we done? Nope.

Some might notice that I say **the base token amount** **can be deduced into position size**, while in the above calculation I am using the base token amount instead of position size for the whole time.

Is it a typo? Bad English? No, I just don’t feel like introducing the position size of a maker so early, cuz it’s AGAIN quite complicated.

We know that makers are the counterparty of takers, it follows that a maker will start to take on a position after the order is used by any taker, which is when the **mark price goes into the maker’s range** `(lower, upper)`.

If we look back at the example above when the **mark** price just arrives at the lower bound `L` of the liquidity range of Alice at `t1`, her position size at this moment is **0** and she shouldn’t have any funding payments yet!

Then why on earth were we spending time figuring out `liquidity * (1 / sqrt(m1 = L) — 1 / sqrt(U))` during `(t0, t1)`? Bear with me; the reason is about to unfold if we proceed to `t2`.

When the price reaches `L < m2 < U` at `t2` with premium `p2`, what is the expected position size of Alice?

The implication of makers being the counterparty of takers is that positions of makers and takers are always of the **same size, but in different directions**.

Therefore, the definition of the position size of a maker is **how many opposite positions a maker is forced to take against takers**.

At `t1`, Alice has a base token amount of `liquidity * (1 / sqrt(L) — 1 / sqrt(U))`. As the price goes up to `m2` at `t2`, there are only `liquidity * (1 / sqrt(m2) — 1 / sqrt(U))` of base tokens **left** in her order, which suggests the **difference** **of base tokens** in the order is:

```
liquidity * (1 / sqrt(m2) — 1 / sqrt(U)) — liquidity * (1 / sqrt(L) — 1 / sqrt(U))
```

```
= liquidity * (1 / sqrt(m2) - 1 / sqrt(L))
```

This is the position size of Alice at `t2`. **The difference in the inventory of base tokens in an order is a maker’s position size.**

As the price gets driven up to `m2` by **takers going long**, this forces the maker Alice to take on a **short** position.

Proceeding to `t3`, Alice has `liquidity * (1 / sqrt(m3 = U) — 1 / sqrt(upper)) = 0` base token in her order, meaning that she has a short position of size:

```
0 — liquidity * (1 / sqrt(L) — 1 / sqrt(U))
```

```
= -liquidity * (1 / sqrt(L) — 1 / sqrt(U))
```

Again, does anyone notice the common part among the two calculations of Alice’s position sizes? They are both in the form of `base token left — original base token amount`.

Thus, if we know the funding payments for these two parts, their difference is our final product: a maker’s funding payment.

```
A maker's funding payment
```

```
= funding payment for how many base tokens left (equation A) - funding payment for the original base token amount (equation B)
```

```
= funding payment for a maker's position size
```

For `equation A`, by attaching `premium` and `liquidity` to `base token left`, they become the funding payment `liquidity * (G' — G / sqrt(U))` we mentioned in the previous section.

For `equation B`, we can first fetch the value `original base token amount` by `LiquidityAmounts.getAmount0ForLiquidity()` and then attach `premium` and `liquidity` to it.

Together, they construct a maker’s funding payment! Voila!

---

The last thing before we get into the spec is that the above explanation only covers the scenario when the`Mark` **price stays in the range** `(L, U)` of a maker’s order. However, the **mark** price can go **below** the lower bound `L` or **above** the upper bound `U` of a maker’s order.

Need not worry! Remember the concentrated liquidity feature of Uniswap v3? An order is composed entirely of one of the two tokens when the price exits the range.

Likewise, in our case, once the mark price goes beyond the range, the position size is fixed: either an order is filled with base tokens or there are no base tokens left at all.

Therefore, as long as we know **for how long the mark price stays inside and outside the range**, we can figure out the funding payment of a maker!

### Spec

- Whenever the order is changed (liquidity, upper and lower bounds), funding payment accrued since the last trade should be **settled** and params updated,
- Store another **global cumulative value** `G2` as `Σtime (δtime * premium / sqrt(Mark price))`. This value should also be updated on **every action** in the system,
- Using the same technique as to how fees are registered on each **tick** of Uniswap v3 (another huge topic though), we record those two global cumulative values `G` and `G2` whenever the mark price **enters or leaves** a tick,
- To know **when** a maker has to start paying/receiving funding, record two global cumulative values `G` and `G2` at the time when an order is initiated or modified **as personal entry values** `(E, E2)`,
- As mentioned above, the funding payment of a maker is `funding payment for how many base tokens left (equation A) — funding payment for the original base tokens amount (equation B)`. Let’s divide it into two parts and start with the latter one `equation B`,

```
funding payment for the original base token amount (equation B)
```

As `the original base token amount` is essentially `LiquidityAmounts.getAmount0ForLiquidity()`, the funding payment for this part is merely the **multiplication** of `the original base token amount`, and the difference between the latest global cumulative value `G’`and the user’s entry value `E`: `LiquidityAmounts.getAmount0ForLiquidity() * (G’ — E)`.

Hmm… doesn’t this equation seem familiar? It’s exactly the same as the funding payment of a taker! Why? Because both `the original base token amount` and a taker’s position size are constant!

```
funding payment for how many base tokens left (equation A)
```

This scenario can be further divided into three, depending on the mark price and the range:

1. `Mark >= U`: 0, no funding payment, for the base token inventory is depleted already,
2. `Mark <= L`: as the order isn’t active yet, the base token amount remains `LiquidityAmounts.getAmount0ForLiquidity()` and the funding payment is thus identical to `equation B`,
3. `L < Mark < U`: as explained before, the funding payment is `liquidity * ((G' — E') — (G — E) / sqrt(U))`,

There’s one out-of-scope but important detail here: for the above points 2 and 3, the more complete version is to take the **tick crossing logic** (of Uniswap v3's tick updating technique) into consideration and modify the user’s entry values `E` and `E’` accordingly.

```
funding payment for a maker's position size
```

```
= funding payment for how many base tokens left (equation A) - funding payment for the original base token amount (equation B)
```

The last piece of the puzzle for constructing the entire funding payment for a maker is **one subtraction**!

---

## 3. Implementation

We’re finally going to look at some code 😵 (a big round of 👏 for getting here!)

All code below can be accessed in our open-source GitHub repository: <https://github.com/perpetual-protocol/perp-curie-contract>

I will not get into too many details as this paragraph is intended to guide people through the existence of the code rather than making it a Solidity workshop!

- Global Cumulative Values: in [Funding.sol](https://github.com/perpetual-protocol/perp-curie-contract/blob/main/contracts/lib/Funding.sol), we can see the struct `Growth` that contains two values: `twPremiumX96` & `twPremiumDivBySqrtPriceX96`.
- They are exactly `Σtime (δtime * Premium)` and `Σtime (δtime * premium / sqrt(Mark price))`

![](05-1_9TpUnbYpiFxouOjNQV--pw.png)

*<https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/lib/Funding.sol#L26>*

- `funding payment for how many base tokens left (equation A)`: `calcLiquidityCoefficientInFundingPaymentByOrder()` in [Funding.sol](https://github.com/perpetual-protocol/perp-curie-contract/blob/main/contracts/lib/Funding.sol).
- We can see there are fundings of two kinds: `fundingBelowX96` and `fundingInsideX96`. `fundingBelowX96` is derived from the base token amount`baseAmountBelow` and `fundingInsideX96` from the equation `liquidity * ((G' — E') — (G — E) / sqrt(U))` as the comment suggests: `liquidity * (ΔtwPremiumDivBySqrtPriceGrowthInsideX96 — ΔtwPremiumGrowthInsideX96 / sqrtPriceAtUpperTick)`

![](06-1_mVjt59c2rt6yloCaLk8eOg.png)

*<https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/lib/Funding.sol#L63>*

- `OrderBook.getLiquidityCoefficientInFundingPayment()` is the function for querying `equation A` for all orders of a maker in a market

![](07-1_WTNoqNldXI67N4irq9Zl8g.png)

*<https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/OrderBook.sol#L451>*

- `funding payment for the original base tokens amount (equation B)`: the variable `balanceCoefficientInFundingPayment` in `calcPendingFundingPaymentWithLiquidityCoefficient()` in [Funding.sol](https://github.com/perpetual-protocol/perp-curie-contract/blob/main/contracts/lib/Funding.sol). It’s merely the multiplication of the base token amount `baseBalance` and the delta (difference) of `twPremiumX96`

![](08-1_B61mjgUjPPwDtamqxUl8rQ.png)

*<https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/lib/Funding.sol#L48>*

- `Exchange.getPendingFundingPayment()` is the function for querying any trader’s (taker or maker or both) funding payment. First, get the latest global info with `_getFundingGrowthGlobalAndTwaps` and personal info with `IAccountBalance.getBase()` and `IAccountBalance.getAccountInfo()`; secondly, get `equation A`; lastly, insert `equation A` into `Funding.calcPendingFundingPaymentWithLiquidityCoefficient()` to get `equation A + equation B`, which is the total funding payment

![](09-1_esgdYmfuaHND30985I0bPQ.png)

*<https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/Exchange.sol#L349>*

Note that in `Funding.calcPendingFundingPaymentWithLiquidityCoefficient()`, a **taker** has only `balanceCoefficientInFundingPayment` but no `liquidityCoefficientInFundingPayment` for [`orderIds`](https://github.com/perpetual-protocol/perp-curie-contract/blob/e06b4f29ac6078be6489002535cfaf503efe4fa0/contracts/OrderBook.sol#L456) in `IOrderBook.getLiquidityCoefficientInFundingPayment()` is an empty array.

---

## 4. Conclusion

You might recall that I missed out the entire tick updating mechanism employed by Uniswap v3. However, as it is the most complicated and delicate algorithm/mechanism I’ve seen in smart contracts so far, it’s impossible for me to include it in this post. *(If you happen to know Mandarin,* [*this is an amazing one*](https://liaoph.com/uniswap-v3-4/) *by Paco on our team!)*

Apart from the missing Uniswap v3 technique, this article is no doubt by far the longest and craziest article I’ve ever written. Believe me, our v2 funding mechanism not only complicates you and me but also all our **professional auditors**!

So, don’t feel discouraged if you gain little from all the ramblings. Looking back from now, our v2 funding is pretty much a miracle and is only made possible by amazing teamwork 😉

As usual, please don’t hesitate in pointing out any errors you find or offering composition suggestions to help me improve my English writing skills ;)

Leave any comments down below or hit me up on our [Discord channel](https://discord.com/invite/Dq9mTmCaBb)! Until the next one!
