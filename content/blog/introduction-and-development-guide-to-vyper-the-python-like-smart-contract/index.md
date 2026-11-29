+++
title = "類 Python 的合約語言 Vyper 開發入門：與 Solidity 差異、用 Truffle 部署、ERC20 賣幣合約實做"
date = 2020-03-24T12:34:32Z
description = "有鑒於個人近期關注的 Uniswap 及 Curve 皆用 Vyper 實作，索性瀏覽了官方文件並嘗試一些開發工具，希望此文能減少一些讀者初嘗 Vyper 會遇到的麻煩!"

[taxonomies]
tags = ["Ethereum", "Vyper", "Smart Contracts", "Truffle", "Blockchain"]

[extra]
medium_id = "9d7a94fba22c"
medium_url = "https://medium.com/@tienshaoku/introduction-and-development-guide-to-vyper-the-python-like-smart-contract-language-9d7a94fba22c"
+++
有鑒於個人近期關注的 Uniswap 及 Curve 皆用 Vyper 實作，索性瀏覽了官方文件並嘗試一些開發工具，希望此文能減少一些讀者初嘗 Vyper 會遇到的麻煩!

![](01-1_6ks7a0qsFARc805WJKRPzQ.png)

*Vyper and Solidity*

## Outline

```
一. Vyper 極簡介
二. 與 Solidity 語法差異
三. 開發、開發環境設置
    1. 語法高亮
    2. 本地 Vyper compiler 安裝
    3. 使用 Truffle 操作 ERC20
       - 安裝 Truffle
       - 發幣
       - 寫個簡易賣幣合約
四. 已知 Remix 問題 
五. 結語
```

---

## 一. Vyper 極簡介

Vyper 是除 Solidity 外，以太坊上的另一智能合約 (Smart contract) 語言。其語法和 Python 相近，但畢竟也是寫合約的語言，邏輯差異不大，所以若熟悉 Solidity 應該不難理解用 Vyper 寫出的合約!

Vyper 主要被設計和 Solidity 的區別是**安全性**及**可讀性**，這部分會在下一段落及後方的實作中舉例說明。

---

## 二. 與 Solidity 語法差異

Vyper 與 Solidity 的差異有許多，在本段只就個人認為感受較深的三點進行說明，其他差異只進行翻譯，有興趣的讀者可以到官方文件詳細了解：<https://vyper.readthedocs.io/en/latest/index.html>

### 1. 沒有 modifier

![](02-1_rKHrvCyT3-na3emHTeHm6w.png)

*Solidity 常見的 onlyOwner() modifier; 由於 gist 沒有 Solidity 的語法高亮，故截圖*

在 Vyper 中單純用 *assert* 及 *assert\_modifiable* 來進行條件檢查，兩者差別為若要**檢查函數執行後的返還值**，要用後者，如下圖：

![](03-1_ddLSRVuMtdZCFz0WzK-lmA.png)

*Vyper 寫法*

### 2. 沒有 Class inheritance 繼承

繼承是物件導向程式設計 (OOP) 的核心概念，但各種繼承關係有時候確實很複雜。Vyper 沒有繼承，這無疑大幅地增加了程式可讀性及安全性，以及降低審計程式碼的難度。在此提供一個例子供不熟悉 OOP 複雜之處的讀者有個概念：

![](04-1_-AGnTbuOTNKTTaX1docdNA.png)

*source: <https://consensys.github.io/smart-contract-best-practices/recommendations/#multiple-inheritance-caution>*

在上例中，contract A 的 fee 值 (因繼承自 contract B 和 C，故有 fee 一值) 是 5、a 值也是 5 (因繼承自 contract Final，故有 a 一值)。原因是 A 先繼承 B 再繼承 C，因此 contract A 中的 setFee() 是使用了 contract C 的 setFee()，而 a 值是由於 C(5)，這代表 contract C 的 constructor (舊版本中即 function C()，函式名稱同 contract 名稱) 被傳入的值為 5。

稍微延伸一下以上概念，將 contract A 改成：contract A is C, B。如此一來，a 值還有 fee 值都會是 3，因為這次 A 先繼承 C 再繼承 B，因此最終吃到的值是 contract B 的。

以上就是 OOP 繼承的複雜之處的簡單範例說明，應該能稍微感受到爲什麼除去繼承後會大幅提高可讀性及安全性，畢竟即使是熟悉 OOP 的人有時頭腦一混亂也會開始懷疑自己寫的程式碼繼承結構是否正確 …

### **3. 沒有 dynamic array 動態陣列**

這應該是目前 Vyper 設計中爭議最大的部分。沒有動態陣列代表在宣告陣列時需要宣告其長度，也就是說 Solidity 中的寫法 uint[], bool[] 等等，這些是不會出現在 Vyper 的。在 Vyper 中只能出現諸如：

```
# Vyper 的變數宣告方式為 
變數名稱: 存取範圍(變數型態(若為陣列給長度))
```

```
values: uint256[10]
participants: public(address[20])
```

可以看到上方的 uint256 及 address 兩陣列皆需要宣告長度，不能不宣告而使其動態地配置空間。

沒有動態陣列固然可以確保執行運算的範圍、次數，但一來動態陣列真的很方便、二來在 Solidity 有此功能而 Vyper 卻沒有的情況下可能會造成麻煩，詳見此一討論串：[點我](https://ethereum.stackexchange.com/questions/74041/transaction-always-failing-vyper)。

### 4. 沒有 inline assembly，程式碼中不會有組合語言

### 5. 沒有 function overloading，函式不會因傳入的參數數目不同而結果不同

### 6. 沒有 operator overloading，運算符號不會有不同於預設的自定義功能

### 7. 沒有無限迴圈，可免於 gas limit attack

### 8. 十進位定點數 decimal fixed point 而非二進位 (binary) 定點數，詳見：[點我](https://zh.wikipedia.org/wiki/%E5%AE%9A%E7%82%B9%E6%95%B0)

---

## 三. 開發、開發環境設置

### 結論先講

開發 Vyper 的最佳姿勢目前個人認為是在本地裝上 Vyper compiler、用 Truffle 部署，並在撰寫時將檔名後加上 .py 就能有 Python 的語法高亮👌

### 1. 語法高亮 (syntax highlighting)

有語法高亮絕對是舒服地寫程式的第一步。

[Remix](https://remix.ethereum.org/) 有 Vyper 的語法高亮，但一來個人目前不推薦使用 Remix 來撰寫 Vyper，原因詳見下方 **4. 已知 Remix 問題**；二來 Remix 的語法高亮其實也沒有很清楚，因此個人推薦：在本地開發，將檔名後加上 .py 就會有 Python 的語法高亮。

### 2. 本地 Vyper compiler 安裝

照官方說明使用 Python 的虛擬環境 virtualenv：

![](05-1_JhjZpdGBcA_S-hbrW73QkA.png)

*source: <https://vyper.readthedocs.io/en/latest/installing-vyper.html#installing-vyper>*

簡單兩點提醒：

1. 如果中間那行報錯但確實已經有 Python，則可能是版本問題。依照自己電腦上的版本改成相應的即可，ex: python3.6 改成 python3
2. 進入虛擬環境後(檔案路徑前方應有 vyper-venv 的提示)，使用此指令： *vyper {檔案名稱}.vy*，即可編譯 .vy 檔；使用完畢後輸入 *deactivate* 即可退出

### 3. 使用 Truffle 操作 ERC20

- **安裝 Truffle**

[Truffle](https://www.trufflesuite.com/docs/truffle/overview) 雖有冗餘的 migration 但也別無他法，畢竟 Remix 目前仍不完善 :(

下載流程可以照官方文件，使用 vyper-example：

![](06-1_WiivrtMxesOoYaufE2D5gg.png)

*source: <https://github.com/truffle-box/vyper-example-box>*

由於我們會接上測試網 Ropsten，因此還要下載 truffle-hdwallet-provider：

![](07-1_LKNoGH83oJ33SV2JxAI-8g.png)

*source: <https://github.com/trufflesuite/truffle-hdwallet-provider>*

接者就可以開始使用 Vyper 寫合約了！

- **發幣**

由於 Vyper 的官方文件中已經有許多優質範例，因此本文希望來點不一樣但大家卻又很熟悉的…以 ERC20 為例(這千篇一律的主題xD)：

1. 用 Curve 的 ERC20 程式碼為範本，發一個幣(又要發…)
2. 寫一個簡易賣幣合約

選擇這個主題一方面畢竟 ERC20 是以太坊的最大宗應用之一，二來有興趣的讀者可以透過讀 ERC20 的程式碼來熟悉 Vyper，並在看過本文的流程後對於用 Vyper+Truffle 來操作 ERC20 有完整的概念！

好的，首先複製一份 Curve 的 ERC20 程式碼(看到就順手拿來用)，並複製到 Truffle 所在路徑的 contracts 資料夾中：<https://github.com/curvefi/curve-contract/blob/pool_compound/vyper/ERC20.vy>

由於第一點希望著重在跑一次流程，因此不改動合約的程式碼。

將 ERC20.vy 複製到 contracts 資料夾中後，到 migrations 資料夾開啟 2\_deploy\_contracts.js，首先將 require() 中的參數改為 ERC20.vy 的檔名 ERC20，再來依照自己喜好決定幣的名稱、代號、小數點位數及發行總量，輸入於 deployer.deploy() 中。

```javascript
var ERC20 = artifacts.require("ERC20");
module.exports = function(deployer) {
  deployer.deploy(ERC20, "Winnie the coin", "WTC", 2, 1000000);
};
```

接著，為了和測試網 Ropsten 互動，需要將以下程式碼寫入 truffle-config.js。

```javascript
var HDWalletProvider = require("truffle-hdwallet-provider");
var privateKeys = ["First Private Key", "Second Private Key"];

module.exports = {
  networks: {
    development: {
      host: "127.0.0.1",
      port: 7545,
      network_id: "*"
    },
    ropsten: {
      provider: function() {
        return new HDWalletProvider(privateKeys, "Your Infura Link", 0, 2)
      },
      network_id: 3,
      gas: 4000000
    }
  }
};
```

第二行的 privateKeys 是帳號的私鑰。以下實作需要兩個帳號來操作，因此請從錢包匯入兩組私鑰(並非助憶詞)。

在第 13 行中 HDWalletProvider 此函式的第三個參數代表要用第幾個帳號最為預設帳號(部署合約等)，第四個函數代表總共匯入幾組帳號。而第二個參數則是需要至 Infura 申請一個 project 來得到串接 Ropsten 的連結。這兩步驟並非本文重點，因此不詳細解說步驟，Google 搜尋關鍵字應該就會找到方法!

接著，就可以輸入以下指令來將代幣發佈到 Ropsten：

```
truffle deploy --network ropsten
```

有進入虛擬環境才可以編譯 .vy 檔，若忘記就會收到如下的錯誤訊息：

![](08-1_TKwEornaCcMl2Yt-7F4B8g.png)

*記得打開虛擬環境才能編譯 .vy 檔*

成功後就可以在 **contract address** 中看到代幣發佈的位置，加入到 Metamask 中就可以看到。本文的例子是維尼代幣 Winnie the Coin, WTC ;)

![](09-1_1m26LFdJxJDRvASvIzzDvA.png)

*contract address 便是 ERC20 的所在*

![](10-1_vBPl0rZ5JfGPRCXs0VQ5QA.png)

*Winnie the Coin, WTC*

好了，到此測試網上又多了一個測試用的垃圾廢幣。

- **寫個簡易賣幣合約**

賣幣合約中我想要簡單有兩個功能就好：付錢買幣 、結束銷售，以下就是程式碼。買幣的部分就不寫太詳細，固定價格為 0.01 Ether 可以買 5 代幣，因為有小數點兩位。

```python
import ERC20 as ERC20

owner: public(address)
tokenAddress: public(address)
erc20: ERC20

@public
def __init__(_tokenAddress: address):
    self.owner = msg.sender
    self.tokenAddress = _tokenAddress
    self.erc20 = ERC20(self.tokenAddress)

@payable
@public
def buyToken():
    assert msg.value == 10 ** 16
    assert_modifiable(self.erc20.transfer(msg.sender, 500))

@public
def endSale():
    assert msg.sender == self.owner
    selfdestruct(self.owner)
```

簡單說明幾點：

1. Solidity 的 *constructor()* 在 Vyper 中為 Python 風的 *\_\_init\_\_():*
2. 函式的屬性(public, private, payable 等等)放在函式上方，與 Python 的修飾器位置相同
3. 總之寫法跟 Python 很像，次方也一樣是用兩次乘法代表：\*\*
4. 變數前加上 self 代表是當前合約的變數/全域變數，因此非常容易與函式中的變數/區域變數做區隔
5. 由於已經在第一行匯入了 ERC20 那份合約，因此透過將地址傳入合約當參數，就可以呼叫在該地址的合約：*ERC20(self.tokenAddress)* 。並且，可以將部署的合約存成一個變數 *erc20* 較方便

寫完合約後一樣要更改 migrations 資料夾中的 2\_deploy\_contracts.js 如下，將代幣所在的地址作為參數輸入。

```javascript
var SellToken = artifacts.require("SellToken");

module.exports = function(deployer) {
  deployer.deploy(SellToken, "0x7CC3C57cf280961b85920533A49cd62f176ef0E1");
};
```

由於先前已經部署過一次了，因此要重置才能再部署第二次，輸入以下指令：

```
truffle deploy --reset --network ropsten
```

部署成功之後就要來試著買幣啦！輸入以下來進入 console：

```
truffle console --network ropsten
```

成功進入後應該會看到 truffle(ropsten)> 的字樣。接著，首先取得部署的兩合約，並查看是否有返回合約資訊：

```
# ERC20 及 SellToken 是先前在 2_deploy_contracts.js 中的變數名稱，代表被部署的合約
```

```
let instance1 = await ERC20.deployed()
instance1 # 印出 instance1 的資訊
```

```
let instance2 = await SellToken.deployed()
instance2 # 印出 instance2 的資訊
```

再來，為了讓 SellToken 可以賣幣，要先用 ERC20 的合約匯幣到 SellToken 的合約。因此，輸入以下指令：

```
instance1.transfer(instance2.address, 10000)
```

```
# 這裡數字只要設為 > 500 就可以
```

接著，我們要利用第二個帳號去買幣(第一個帳號為預設帳號，因此就是代幣擁有者)。將帳號的資訊存入變數 accounts 中，再指定送出交易的帳號是第二個帳號。由於我個人匯入私鑰的順序是將第一個帳號存在 truffle-config.js 的 privateKeys[0]、第二個帳號存在 privateKeys[1]，因此第二個帳號的地址就會在 accounts[1] 的位置：

```
let accounts = await web3.eth.getAccounts()
```

```
instance2.buyToken({from: accounts[1], value: 10000000000000000})
```

```
# value 為 10^16 是因為在 SellToken 的 buyToken 函式中買一次要 0.01 Ether, 即為 10^16 wei
```

然後應該就會在自己的第二個帳號中看到匯入的幣了～

![](11-1_RMlqD3-HgrSUq1t1YqCE-w.png)

最後，由於合約中結束銷售就是一個自殺 selfdestruct 函式，因此可以呼叫看看，第一個帳戶錢包中的錢應該會增加，因為第二個帳戶有付款買幣；並且，可以到 [Ropsten](http://ropsten.etherscan.io) 上瀏覽，應該能看到相關提示：

![](12-1_GD_wlsHfliCUYuRXTw5vQA.png)

*中間 contract 的右上角有 Self Destruct 的樣式*

---

## 四. 已知 Remix 問題

Remix 目前有兩個版本，只有[新版](https://remix.ethereum.org/)有 Vyper 的編譯器。在此整理目前遇到的問題，如果有人也遇到可以對照一下本處，可以省去很多自我懷疑xD

- **不會報錯**
- **Remix 的編譯結果有時會是錯的、和本地端編譯出來的結果不同**

舉上方的 SellToken 合約為例，將其複製到 Remix 中使用左邊的 Remote Compiler 有錯，但又不報錯 q\_q (ERC20 的合約有在同檔案目錄)

![](13-1_B0DIVV4W3v5WhDwoF1OK2w.png)

*左方有紅色三角形，代表編譯失敗，但沒有報錯訊息可以看…*

- **getter function 竟然要花錢**

用 Solidity 寫的合約，查詢 public 變數的值應該是不用消耗 gas 的，但不知何故查詢 Vyper 寫的合約的 public 變數卻要消耗 gas，如下圖…

![](14-1_pIj_TYplVvv0L_itf2eyhQ.png)

*可以看到中下方有 22026 gas 的消耗*

- **Local compiler 無法使用**

![](15-1_R6l4inqcFO0xrAlLYdi_aQ.png)

圖中的 Local Compiler 此選項，個人雖照官方文件執行 *vyper-serve* 但卻失敗，因此若有讀者成功希望能留個言不吝分享!

---

## 五. 結語

Vyper 作為一個比 Solidity 更新的合約語言，在寫程式碼的方面沒什麼問題，但相關的開發工具、學習資源等都遠不及 Solidity。

Vyper 主打的兩個特色：可讀性的部分相信看完上面的讀者應該已經有些感覺；安全性…小白如作者我倒是沒有感受到顯著的不同。況且 Solidity 已經發展許久，很多錯誤的寫法、知名的安全漏洞大家應該也很熟悉了，還有 Openzeppelin 提供安全合約寫法的範本，因此有待以後高人解說安全性是否真的是 Vyper 較好。

有興趣者可以查看 Vyper 的安全報告：[點我](https://diligence.consensys.net/audits/2019/10/vyper/)，大意是目前 Vyper 的編譯器仍有許多問題待改進! (感謝 [Chih-Cheng Liang](https://medium.com/u/5c031577a87d) 的提供)

本文對 Vyper 的介紹及其與 Solidity 的差異只講了個大概，欲知更詳細的介紹還是要麻煩讀者前往官方文件了：<https://vyper.readthedocs.io/en/latest/index.html>

最後，如果本文有任何錯誤，請不吝提出，我會盡快做修正；而如果我的文章有幫助到你，可以看看我的其他文章，歡迎一起交流 :)

> **[田少谷 Shao — Medium](https://medium.com/@tienshaoku)**\
> *Read writing from 田少谷 Shao on Medium. Master of Computer Science@ NCKU, Taiwan | https://github.com/tienshaoku |…*\
> medium.com
