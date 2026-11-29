+++
title = "Web3 Java 開發：用 Geth、Ganache 及 Infura 測試和 Smart Contract 互動"
date = 2019-08-18T05:08:36Z
description = "本篇文章主要目的是分享熟悉 Java 語法就能進行的區塊鏈開發，串起以上提到的測試工具，並記錄開發時遇到的各種問題。本文大致流程：contract 撰寫 → 產生 contract 的 Java 檔 → Coding → 三種環境測試 → 討論與結語。"

[taxonomies]
tags = ["Blockchain", "Smart Contracts", "區塊鏈", "Web3", "智能合約"]

[extra]
medium_id = "b3740b4328a3"
medium_url = "https://medium.com/@tienshaoku/web3-java-%E9%96%8B%E7%99%BC-%E7%94%A8-geth-ganache-%E5%8F%8A-infura-%E6%B8%AC%E8%A9%A6%E5%92%8C-smart-contract-%E4%BA%92%E5%8B%95-b3740b4328a3"
+++
*本篇文章主要目的是分享熟悉 Java 語法就能進行的區塊鏈開發，串起以上提到的測試工具，並記錄開發時遇到的各種問題。本文大致流程：contract 撰寫 → 產生 contract 的 Java 檔 → Coding → 三種環境測試 → 討論與結語。*

![](01-1_u9FHjy_JSuqTPiAmcraufQ.png)

*<https://web3j.io/>*

### 本文架構

```
1.   撰寫簡易 Smart Contract
2.   生成 .abi 及 .bin 檔
3.   將 .abi 及 .bin 餵給 Web3j 產生 Java 檔
4.   用 Java 和 Smart Contract 互動 + Ganache 測試
     - 4–1.   匯入 Web3j
     - 4–2.   取得 Credentials
     - 4–3.   部署、呼叫並使用 contract
     - 4–3.5. debug time
     - 4–4.   從 Ganache 檢視
     - 4–5.   實作 filter
     - 4–6.   聽 Solidity event 的 filter
5–1. Ganache
5-2. 用 Infura 測試
5-3. 用 Geth 測試
6.   三種測試環境比較
7.   Web3j 產生的 bug？還是 Remix 惹的禍？
8.   結語
```

---

### 1. 撰寫簡易 Smart Contract

Contract 在本文中不需要過多的功能，只需實作 *set* 和 *get functio*n 各一、一個 mapping 來做存取值、一個 *event* ，那行註解是為了埋伏筆 :)

![](02-1_Fl9uzWYTM25wCvsY2nTNNA.png)

*Example.sol*

### 2. 生成 .abi 及 .bin 檔

Web3j 需要 .abi 及 .bin 兩個檔案來產生 Java 檔。本文的 .sol 在 Remix 編寫，compile 後右方就可以直接複製取得 .abi 及 .bin。但是！**我個人建議使用 Solc 而非 Remix，詳見 7. Web3j 產生的 bug？還是 Remix 惹的禍？**

![](03-1_aoNPFZTzKBnP5Ah20mDWiA.jpeg)

*不建議使用 Remix；右方紅框處可複製*

在本地開發，可以下載 [Solc](https://github.com/ethereum/solidity/releases) 後用 Solc 來產生兩個檔案，參考以下指令

```
solc Example.sol --bin --abi --optimize -o <output-directory>
```

### 3. 將 .abi 及 .bin 餵給 Web3j 產生 Java 檔

我這邊使用的 Web3j 為 3.5.0 版。以下指令可產生 Java 檔 …有點問題?

```
web3j solidity generate ExampleContract.bin ExampleContrac
t.abi -p <package-name> -o <output-directory>
```

![](04-1_GIOji2JHeiJq_8_13XFh5Q.png)

contract 中的 *event* 若不給變數名稱，用 Web3j 編譯就會遇到 bug。這也是為什麼我一開始多寫了一行有變數名稱的註解 ;)

因此，把註解打開、將沒有變數名稱的那行 *event* 註解，並重新編譯 .abi 和 .bin 後 bug 就消失了。得到了 .java 就可以開始 coding 了！

![](05-1_IVmYRWgQ4yw_aaUNJXdMfw.png)

---

## 4. 用 Java 和 Smart Contract 互動 + Ganache 測試

code 主要是參考官方規格書、[一超優質 Youtube Solidity 教學系列](https://www.youtube.com/watch?v=v_hU0jPtLto&list=PL16WqdAj66SCOdL6XIFbke-XQg2GW_Avg)，以及為了 debug 找了許多討論串寫出來的，本文最下方有我參考的連結。

為了解說方便，我先依照 **5.1 Ganache** 的測試環境來寫。不過，其實不同的測試環境需要更動的 code 並不多！

### 4–1. 匯入 Web3j

![](06-1_jtnqLvCLnmNYdzbUU-_jGg.png)

*照著官方規格書匯入：<https://docs.web3j.io/getting_started.html>*

### 4–2. 取得 Credentials

發起 Web3j ，使用 Ganache 不用傳入特定參數

```
Web3j web3j = Web3j.build(new HttpService());
```

要部署 contract、和 contract 互動需要身分憑證 Credentials，有兩種方式可以取得：

- 用 Credentials 所在位置及錢包密碼取得 Credentials。本處不使用此法，留到 **5–3. 用 Geth 測試**
- 用 private key 製造 Credentials。Ganache 預先提供的帳戶都可以直接拿私鑰，非常方便

```
Private Final Static String PRIVATE_KEY = <Your-Private-Key>;
Credentials credentials = getCredentialsFromPrivateKey();
```

```
# 上方呼叫 funtion，下方為 function 實作方法
```

```
private Credentials getCredentialsFromPrivateKey(){
    return Credentials.create(PRIVATE_KEY);
}
```

![](07-1_jJggrWLHVfL7sph5bHD-Bg.png)

*點擊鑰匙圖示*

![](08-1_k50h7XBYTOEkfioFFqRq-g.png)

*複製私鑰；這只是 Ganache 提供的帳戶的私鑰，沒有任何重要性xD*

### 4–3. 部署、呼叫並使用 contract

為了接下來的步驟，要先將 **3. 將 .abi 及 .bin 餵給 Web3j 產生 Java 檔** 的 .java 放到專案中。以我使用的 IntelliJ IDEA 來說，將 ExampleContract.java 放入 /src/main/java/&lt;project-name>/。

此外，要宣告 gas limit 和 gas price，此處我直接使用 **Ganache 的預設值**

```
# L 是 long
private final static BigInteger GAS_LIMIT = BigInteger.valueOf(6721975L);
```

```
private final static BigInteger GAS_PRICE = BigInteger.valueOf(20000000000L);
```

![](09-1_ggMqHujxvbOZjBiO_waO0Q.png)

*Ganache 預設的 gas price, gas limit*

接著部署 contract，成功後會回傳 contract 的地址為一 String，再用此地址取得 contract 的 instance。若不清楚 instance 是什麼，基本上可以想作是一個 **ExampleContract 的變數**

```
String deployedContract = deployContract(web3j, credentials);
ExampleContract exampleContract = loadContract(deployedContract, web3j, credentials);
```

```
# 上方呼叫 funtion，下方為 function 實作方法
```

```
private String deployContract(Web3j web3j, Credentials credentials) throws Exception{
    return ExampleContract.deploy(web3j, credentials, GAS_PRICE, GAS_LIMIT).send().getContractAddress();
}
```

```
private ExampleContract loadContract(String address, Web3j web3j, Credentials credentials){
    return ExampleContract.load(address, web3j, credentials, GAS_PRICE, GAS_LIMIT);
}
```

### 4–3.5. debug time

不巧的是，這邊便遇上了之前 **2. 生成 .abi 及 .bin 檔** 埋下的**預告犯罪 xD**

![](10-1_FQecZSUbdDQZgbrlV6RRZg.png)

簡單來說這個 bug 是**若使用 Remix 的 .abi 及 .bin ，Web3j 在生成 .java 時**，*private static final String BINARY* **這個字串會錯**，只能留下**數字**的部分。詳細情況請見 **7. Web3j 產生的 bug？還是 Remix 惹的禍？**

![](11-1_2Xnc1sI1foHouYfHnAx-yQ.png)

*原本的錯誤版*

![](12-1_FS_FsaRty4HMclKM7tUc9Q.png)

*正確版，只留下數字的部分*

改正後就可以直接呼叫 contract 中的 function，對 contract 進行溝通

```
# 印出前面部署的 contract 的地址
System.out.println("Deployed contract address; "+ deployedContract);
System.out.println("----------------------------------------");
```

```
# 呼叫 contract 中的 setBalance()
exampleContract.setBalance("Alice", BigInteger.valueOf(4)).send();
```

```
# 取得setBalance的值，從 contract 回傳的是 Object，若要印出需做型態轉換
Object ans = exampleContract.returnBalance("Alice").send();
System.out.println("user-defined message:   " + ans.toString());
```

```
# solidity mapping 的 uint 值預設為0；"Bob"對應的值沒有被動過，因此傳回0
ans = exampleContract.returnBalance("Bob").send();
System.out.println("user-defined message:   " + ans.toString());
```

![](13-1_73Rq1fbQmE75IP9_NJI2zA.png)

*成功了！！！*

### 4–4. 從 Ganache 檢視

打開 Ganache，我們可以看到下圖下面的那筆交易的 CREATED CONTRACT ADDRESS 正是上圖 deployed contract address 的位置 0x4fe9d2a0d1b4a45eaccfde7fa86af901655f5512；點擊下圖中的上面那筆交易則可以看到交易的對象是 contract，也就是上面所部署的那一份

![](14-1_G9xOYZQmwhIACJoD2_90vQ.png)

*本圖可以看到 1. (上方) 對合約 setBalance() 的交易 2. (下方) 合約部署*

![](15-1_pJmLIXllCd1Uq7HUCah-Ww.png)

*進入上面那筆交易後會看到交易的細節*

### 4–5. 實作 filter

另外，我們可以透過 filter 來聽鏈上這個**合約**所發生的交易。這部分是突然想到才寫的，因此聽到的 Transaction Hash 和上方不同

```
# 在部署合約之後啟動 filter
activateFilter(web3j, deployedContract);
```

```
# function 實作方法，這邊是將整個 log 印出
private void activateFilter(Web3j web3j, String contractAddress){
```

```
   EthFilter filter = new EthFilter(DefaultBlockParameterName.EARLIEST, DefaultBlockParameterName.LATEST, contractAddress);
```

```
   web3j.ethLogObservable(filter).subscribe(log ->      System.out.println(log.toString()));
}
```

![](16-1_dogdHfcQQ_jh20WWwXTQCg.png)

*可以看到此處 filter 聽到的 log 是正確的：上圖的 Transaction Hash 和下圖一致*

![](17-1_ffLYPc4wIP2J3_g46YHrQg.png)

### 4–6. 聽 Solidity event 的 filter

除了上面實作 filter 的方法，我在最後收尾時想到還有另一種做法，是將原本 *event* 中的參數前面都加上 *indexed*，如此一來當 *event* 被 *emit* 時就可以擷取到 event 中的值

```
# 更改 solidity contract 的內容
event setBalanceEvent(string indexed name, uint indexed balance);
```

改了 contract 之後，由於 event 的名稱、傳入的值是自己訂的，因此要打開 ExampleContract.java 來查看如何實作。

下圖可以看到，將 filter 傳入 setBalanceEventEventObservable() 之後就可以去 subscribe log 的三個值：log、name 及 balance，其中 name 和 balance 就是 event 傳出的值。

![](18-1_3G2yZuPuRJNytWwkibbgJw.png)

*ExampleContract.java*

因此，要修改 **4–5. 實作** **filter** 的 code

```
# 多傳入一個 ExampleContract 的 instance
activateFilter(web3j, deployedContract, exampleContract);
```

```
# 下方增加中間兩行來聽 log 和 balance
```

```
private void activateFilter(Web3j web3j, String contractAddress, ExampleContract exampleContract){
    EthFilter filter = new EthFilter(DefaultBlockParameterName.EARLIEST, DefaultBlockParameterName.LATEST, contractAddress);
```

```
    exampleContract.setBalanceEventEventObservable(filter).
subscribe(log-> System.out.println(log.toString()));
    exampleContract.setBalanceEventEventObservable(filter).
subscribe(log-> System.out.println(log.balance));
```

```
    web3j.ethLogObservable(filter).subscribe(log -> System.out.println(log.toString()));
}
```

執行後就可以發現多出了兩行聽到的內容：log.tostring() 及 log.balance；最下方那一行則是 **4–5.** 聽到的整個 log，而這整個 log 其實也可以用這邊 **4-6** 的做法印出 **log.log**，兩者會是一樣的，讀者可以自己試試看！

![](19-1_FuVMYARnx5J8y3kO9OmKWA.png)

### 5–1. Ganache

因為不想和 coding 的部分攪和，故把 Ganache 資訊放在此

![](20-1_KRpF-wJTE2kVVzD8C3sQ3Q.png)

Truffle 框架的 [Ganache](https://www.trufflesuite.com/ganache) 是本地端的私有鏈。從上方的許多截圖可能看不出 Ganache 的特點：**交易不用等**、不消耗 gas，因為沒有連到主網或測試網，因此在使用上非常方便快速

### 5–2. 用 Infura 測試

![](21-1_T2moYF2jvvFN0__wBBPU3g.png)

*<https://infura.io/>*

[Infura](https://infura.io/) 要註冊，但不用下載，創建完專案就可以直接使用。和 Ganache 不同的是：Infura 是連到主網或測試網，而非本地端的私有鏈環境，因此使用測時就要等待交易被處理、需要消耗 gas 來達成交易。在 Ropsten 測試前，記得先創一個帳號、到 [Ropsten水龍頭](https://faucet.ropsten.be/) 取水拿錢

![](22-1_8e5j_drzaLsnHOAyLXuCSQ.png)

上圖可以看到一個新創立的 Example Project。在 KEYS 中的 ENDPOINT，選擇 Ropsten 後把整串複製，拿來修改 Web3j 建立的方式，就可以成功接上 Infura 了

```
Web3j web3j = Web3j.build(new HttpService("https://ropsten.infura.io/<ropsten-endpoint-key>"));
```

如同上面所述，現在接的是 Ropsten 測試網，因此需要用 Ropsten 的地址進行操作。我這邊使用 Metamask 的帳號導出私鑰，然後就可以透過getCredentialsFromPrivateKey() 得到 Credentials

```
# 更改 PRIVATE_KEY 的預設值即可
Private Final Static String PRIVATE_KEY = <Ropsten-Private-Key>;
```

![](23-1_kTycMiOV20OnrNjFt_t87Q.png)

![](24-1_r5BgYks1GyA0igjHNPoR0g.png)

*輸入密碼後就可以看到私鑰了*

有一點需要注意：使用 Infura 時 **filter 無法使用**，因此將其註解

```
// activateFilter(web3j, deployedContract, exampleContract);
```

由於我們在 Ropsten，執行結果可以透過 [ropsten.etherscan](https://ropsten.etherscan.io/) 來查詢部署的 contract 的情況，發現確實可以依照其地址查詢到相關的交易資訊

![](25-1_Dz0WASVIL903LCtvHgUQ1Q.png)

*用部署的地址去 ropsten.etherscan 查詢*

![](26-1_moA7SbnAgk2bksrbm6411w.png)

*下方可以看到一個是對合約發起的交易，另一個是合約的部署*

### 5–3. 用 Geth 測試

![](27-1_JGWBtecQKbbfIw-lyHLFGQ.png)

*<https://geth.ethereum.org/>*

[Geth](https://github.com/ethereum/go-ethereum/wiki/Installing-Geth) 是 Go Ethereum 的縮寫，下載及建立私有鏈的過程此處不會談到，這裡只附上開啟 Geth 時加上的參數。

```
geth --datadir "<data-directory>" --networkid 123 --rpc --rpcaddr "0.0.0.0" --rpcport 8545 --rpcapi "personal,eth,web3,net" console
```

```
# networkid 不要用到主網或測試網的(<9)就可以
```

進入 console 後，創建帳號、解鎖帳號。此外，由於在私有鏈，因此要開始挖礦後交易才能夠被處理

```
personal.newAccount()                      # 創建
personal.unlockAccount(eth.accounts[0])    # 解鎖
miner.start(1)                             # 開始挖礦
```

可以確認一下 datadir 所標示的路徑中的 ./keystore 資料夾是否有生成 private key，檔名開頭為 UTC — &lt;date>…

Geth 準備完畢後，只要將剛剛為了接上 Infura 的部分改回來即可

```
# 將 HttpService() 中的參數拿掉
Web3j web3j = Web3j.build(new HttpService());
```

Credentials 的取得方法如同前面所提：我們換個方式，用其所在路徑及錢包的密碼取得

```
Credentials credentials = getCredentialsFromPrivateKeyAddress();
```

```
# 上方呼叫 funtion，下方為 function 實作方法
```

```
private Credentials getCredentialsFromPrivateKeyAddress() throws  Exception {
    Credentials credentials = WalletUtils.loadCredentials("<wallet-password>", "<credential-directory>");
    return credentials;
}
```

運行之後成功！

![](28-1_O3zGcVCzAdhaK6wmv-ZVlA.png)

附上跟挖礦有關的指令

```
eth.mining        # 檢查是否在挖礦
miner.stop()      # 停止挖礦
exit              # 離開 console
```

### 6. 三種測試環境比較

由於 Geth 要 mining 就會自動下載 .ethash/ 此資料夾來進行 PoW 而佔用大量空間，因此較為不方便，但只要架設過一次之後就輕鬆了

Infura 和 Ganache 則各有優缺點：Infura 不能使用 filter 、要等待交易被處理，但其實這個等待的時間讓人很有互動感，還可以上 [ropsten.etherscan](https://ropsten.etherscan.io/) 去查詢、確認發生的交易，甚至是更加清楚上鏈之後實際的情況；Ganache 則是完全不用等，但因為只是私有鏈而沒辦法感受到實際鏈上的等待時間、消耗的 gas。

另外，或許有人會和我最剛開始要測試時在想同一件事：**不能用 Metamask 錢包測試嗎？**我確實有將 Metamask 打開來測試，但會出現 *Failed to load* [*http://localhost:8545/*](http://localhost:8545/) 的錯誤訊息，不行:( 原因應該是Metamask 提供的是網頁端的服務，但目前 Web3 Java 還沒有提供網頁端這部分。

不過我也是因為「想用 Ropsten 測試，但不想用 Geth 去同步」，才想到了 Metamask 、開始思考這個問題，進而最終讓我找到 Infura，算是無心插柳柳成蔭了 :)

**7. Web3j 產生的 bug？還是 Remix 惹的禍？**

有堅持到這邊的讀者已經等答案等很久了，我的結論是：**用 Remix 提供的 .abi 及 .bin、3.5.0 版的 Web3j，就會造成得出的 .java 中的 String BINARY 出錯。**我測了兩次，證據是以下我使用 3.5.0 Web3j，分別對 Remix 及 Solc 的 .abi 和 .bin 產生 .java，造成清楚可見的巨大差異 xD

至於如果用更新版的 Web3j 會不會解決問題，就有待大家嘗試了 :)

![](29-1_LjjHCprw7ZCqxe8tEcktuw.png)

*Remix 的錯誤結果*

![](30-1_2ylnS6aTE7sbKJJrxNioFQ.png)

*Solc 的正確結果*

回到 Remix 造成的這個 bug，除了在 Ganache 會出問題，**Infura 和 Geth 也都會**，因此很明顯就是用 Solc 就對了 xD

不過有趣的是，Infura 和 Geth兩者的錯誤訊息皆是 Transaction has failed with status: 0x0. Gas used xxxxxxx. (not-enough gas?)，**不同於 Ganache 的錯誤訊息** Error processing transaction request: VM Exception while processing transaction: invalid opcode。而將 String BINARY 修改後就是上方 **5–2** 及 **5–3** 的內容了！

![](31-1_Id_J5_CDJEJsB2plXaRDvQ.png)

*Error message: Infura*

![](32-1_19gJLs2LTrS7J0sQeEOjpQ.png)

*Error message: Geth*

### 8. 結語

以上是我這個暑假人在中研院當暑期實習生，專案 coding 部分的簡化版。一個多月走過來，目前感覺和 contract 相關的 coding 不難，麻煩的是要去了解很多名詞、找英文教學或文章，然後試著多下載各種套件來跑跑看。

若對於我在中研院做的計畫有興趣，可以參考我們寫的 README.md(沒有code只有說明文件)：[傳送門](https://github.com/tienshaoku/trans_pub_doc)

附上我所參考的連結：

- [Will it Scale- Learning Solidity, Youtube playlist](https://www.youtube.com/watch?v=v_hU0jPtLto&list=PL16WqdAj66SCOdL6XIFbke-XQg2GW_Avg)
- [-optimize 參數對 gas 消耗的效益](https://github.com/ethereum/solidity/issues/3760)
- [solidity event 不給變數名稱造成的 bug](https://github.com/web3j/web3j/issues/16)
- [Web3j 產出 .java 中 String BINARY 的錯誤](https://github.com/web3j/web3j/issues/515)
- [Ethereum network id 列表](https://ethereum.stackexchange.com/questions/17051/how-to-select-a-network-id-or-is-there-a-list-of-network-ids)
- [Geth API 參數設定](https://github.com/ethereum/go-ethereum/wiki/Management-APIs#txpool)
- [為什麼不能用 Metamask?](https://github.com/web3j/web3j/issues/339)

最後，我將本文的 code 建了一個 repository 供大家參考：[傳送門](https://github.com/tienshaoku/Medium-Articles/tree/master/Academia_Sinica_Internship)

本文若有任何錯誤、疑慮，還請各位留言來信指正、交流，謝謝！！

特別感謝 Taipei Ethereum Meetup 的 [Chih-Cheng Liang](https://medium.com/@chihchengliang) 幫忙檢閱、耐心回答我的問題！
