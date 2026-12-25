---
title: "Mobile Application Maintenance: Android and iOS"
subtitle: "Document 21. Understand, investigate and support the app that customers hold in their hand"
---

# How to use this guide

You do not need to become an app developer to maintain an app. You need to know how it is built, how it talks to the server, and how to prove *where* a problem is. The code is short and is for reading. **No Android or iOS build was run while writing this guide**, because the tools (Android Studio, Xcode) were not available: Kotlin, Swift and `adb` examples are **illustrative**. The certificate lab and the API lab are tested.

# 1. What a mobile app is

**One sentence:** a mobile app is a program on the customer's phone that shows information and sends requests to your servers.

> **Analogy.** The app is a waiter. It is friendly and shows the menu, but the kitchen (backend) cooks and the cash desk (ledger) decides about money. A waiter who invents a bill is a security problem. For this reason, **the app never decides about money**.

| Layer | Runs where | Who controls it |
|---|---|---|
| User interface | Phone | You, but only through an update that the customer installs |
| App logic, local storage | Phone | The same |
| Operating system | Phone | Google, Apple, and the phone manufacturer |
| Mobile network | Operator | Nobody in your company |
| API gateway, backend, database | Your servers | You |

**The important difference to a web server:** you can roll back a server in one minute. You cannot take a bad app version back from 100,000 phones. Therefore: test more, release in steps, and keep a remote switch.

## Android and iOS side by side

| Topic | Android | iOS |
|---|---|---|
| Based on | Linux kernel | Darwin (a UNIX family) |
| Main language | Kotlin (older: Java) | Swift (older: Objective-C) |
| Development tool | Android Studio, on Windows, macOS or Linux | Xcode, on macOS only |
| Package | `.aab` for the store, `.apk` on the phone | `.ipa` |
| App identity | applicationId, signed with your key | Bundle ID, certificate and provisioning profile |
| Store | Google Play and others, for example Huawei AppGallery | App Store |
| Push service | FCM (Firebase Cloud Messaging); HMS Push Kit on Huawei phones without Google services | APNs (Apple Push Notification service) |
| Secret storage | Android Keystore | Keychain, Secure Enclave |
| Devices | Thousands of models and many versions | Few models, quick updates |

**HMS (Huawei Mobile Services)** is the public platform for Huawei phones. An app that only uses Google services for push or maps loses these functions on phones without Google services. Ask your developers if the app has an HMS version **[CONFIRM]**.

# 2. How an app lives

The operating system decides which app may use the processor.

| State | Android callback | iOS (UIKit) | What maintenance must know |
|---|---|---|---|
| Starts | `onCreate` | `didFinishLaunching` | Slow start = too much work here |
| Visible and active | `onResume` | `didBecomeActive` | Refresh balance and session here |
| Partly hidden | `onPause` | `willResignActive` | Hide the balance from the screenshot in the app switcher |
| In background | `onStop` | `didEnterBackground` | Network calls can be stopped |
| Killed for memory | no guaranteed callback | no guaranteed callback | **A payment in progress must survive this.** Save the idempotency key first |

**Classic bug:** the customer presses "Pay", receives a phone call, and the system closes the app. If the key was only in memory, the app creates a new key after the restart, and the customer pays twice.

# 3. How the app talks to the server

1. **DNS:** finds the address of `api.example.com`.
2. **TCP:** opens a connection to port 443.
3. **TLS (Transport Layer Security):** checks the certificate and encrypts everything.
4. **HTTP request:** method, path, headers, body.
5. **Gateway** checks token and limits, and the **backend** works.
6. **Response:** a status code and JSON.

```
POST /v1/transactions HTTP/1.1
Host: api.example.com
Authorization: Bearer <token>
Idempotency-Key: 5f0c...
X-Request-ID: 91bc...
X-App-Version: android-4.2.1

{"src":100,"dst":200,"amount":"25.50"}
```

**JSON** is a text format for data. Note `"25.50"` in quotes: money travels as text or in the smallest unit (cents), never as a floating-point number, because 0.1 + 0.2 is not exactly 0.3 in binary arithmetic.

## Authentication and authorisation

- **Authentication:** who are you? PIN, fingerprint, one-time code.
- **Authorisation:** what may you do? See *your* wallet, not wallet 101.
- **Access token:** a short-lived ticket, for example 10 minutes. **Refresh token:** gets a new ticket without a new login.
- **Session:** the time between login and logout or expiry.

> **Common attack:** the customer changes `/wallets/100` to `/wallets/101`. If the server only checks *that* there is a token, and not *whose*, the customer sees foreign data. This is called broken object-level authorisation. It is number one in the OWASP API Security Top 10 (2023).

## Certificates and pinning

A server certificate proves the name. **Certificate pinning** means that the app accepts only one known key. It protects against false certificates, but it is also a trap: if the server key changes and the old app version does not know the new key, *every phone is offline until the customer updates*. Rule: always pin at least two keys (current and backup), and plan the change months before.

## Push notifications

Your server → FCM, APNs or HMS → phone. A push message is **not guaranteed**. It is a hint, "please refresh". It is never the proof of a payment.

# 4. Where is the problem? The five-domain method

This is the most important skill in this document.

| Observation | Mobile client | Network | Backend | Database | Payment partner |
|---|---|---|---|---|---|
| Who is affected | One version or model | One operator, area, Wi-Fi | All clients | All, slowly | One product |
| Request in the gateway log | No, or malformed | No | Yes, 5xx | Yes, slow, 5xx | Yes, 200 or 202 |
| Other channel, for example USSD | Works | Works | Fails too | Fails too | The same product fails |
| Typical evidence | Crash report | `mtr`, TLS or DNS error | Stack trace in the backend log | Waiting sessions, slow query log | `PARTNER_TIMEOUT` |
| Owner | Mobile team | Network, operator | Backend team | DBA | Partner contact |

**Four questions that find the domain in ten minutes**

1. *Does the same action work on another phone, version and network?* Change **one** thing at a time.
2. *Did our gateway receive the request?* Search for the request ID or the time and customer reference.
3. *What did the server answer?* Code and time.
4. *What does the database say?* Status of the transaction.

> **Example.** Customer: "Payment failed." Phone: Android, mobile data. Gateway: request received at 18:49:02, answer 201 after 0.4 s. Database: SUCCESS. Conclusion: the payment is good, and the *answer* did not reach the screen. Domain: network or client. Action: explain to the customer, do **not** repeat it, and check if the app asks for the status after a timeout.

# 5. Twelve problems and how to investigate them

| Problem | First evidence | Frequent causes | Safe action |
|---|---|---|---|
| Crash | Crash report: version, model, OS, first line of *your* code | Null value from the API, memory, new OS version | Report with stack trace; feature switch off |
| App hangs (Android "not responding", ANR) | ANR report, main thread | Network or database work on the main thread | Developer correction |
| Login fails | Error code by step | Token clock, SMS code, account locked, authentication service | Runbook 2, Document 23 |
| No API connection | `curl` from several networks, lab M2 | DNS, certificate, pinning, operator block | Name the layer and call its owner |
| Slow | Time per step: DNS, connect, TLS, first byte | Large pictures, many small calls, slow query | Measure p95 per endpoint |
| Failed payment | Transaction status and code | See runbook 4 | Never "try again and see" |
| Old data shown | Compare app, API, database | Cache, replica delay, missed push | Refresh when the app returns to the front |
| Network interrupted | Behaviour in flight mode | No retry, or retry with a new key | Retry with the same key and pauses |
| Old app version | Errors by `X-App-Version` | API changed without compatibility | Minimum version through remote configuration |
| One device model | Crash rate by model | Manufacturer battery saving, small screen, no Google services | Test on this model |
| Session ends too early | Token life, server clock | Wrong expiry, restart of the session store | Backend configuration |
| Certificate expired | `openssl x509 -dates` | No owner, no alarm | Renew; alarm 30, 14, 7 days before |

## Read a crash report (illustrative)

```
Fatal Exception: java.lang.NullPointerException
  at com.example.wallet.ui.HistoryAdapter.onBind(HistoryAdapter.kt:48)
  at androidx.recyclerview.widget.RecyclerView$Adapter.bindViewHolder(...)
App 4.2.1 (421) | Android 11 | model X | free memory 180 MB | 312 users in 24 h
```

1. *Type:* a value was missing.
2. *First line of our own code:* `HistoryAdapter.kt:48`, the history screen.
3. *Pattern:* only version 4.2.1.
4. *Hypothesis:* since the backend release, the field "receiver name" can be empty for bill payments.
5. *Test:* call the history API for such a customer.
6. *Quick action:* the backend sends an empty text instead of null. This helps every phone within minutes, without a store release.

**Symbolication:** store builds have shortened names such as `a.b.c()`. The *mapping file* (Android R8) or *dSYM file* (iOS) translates them. Without this file, the report is unreadable. It must be stored with every release.

## Collect logs (illustrative, with a test phone)

```bash
adb devices                                          # is the phone connected and authorised?
adb logcat --pid="$(adb shell pidof -s com.example.wallet)"     # log of one app
adb shell dumpsys package com.example.wallet | grep versionName
```

On iOS, use Xcode → *Window* → *Devices and Simulators*, or the *Console* app on a Mac. **Logs must never contain a PIN, token, one-time code or full account number.** If you see one, it is a security incident. Report it and do not forward the log.

# 6. Lab M1: investigate an API like a mobile engineer

**Objective:** see time, code and body of each request. **Needs:** the demo wallet API (Document 20).

```bash
curl -sS -o /dev/null -w 'dns %{time_namelookup}  connect %{time_connect}  tls %{time_appconnect}  first byte %{time_starttransfer}  total %{time_total}  code %{http_code}\n' https://api.example.com/health
```

| Large number | Meaning |
|---|---|
| dns | Slow or broken DNS server |
| connect | Distance, packet loss, firewall |
| tls − connect | TLS negotiation, or an overloaded gateway |
| first byte − tls | The *backend* is thinking |
| total − first byte | Large answer or slow line |

**Tasks:** (1) Send a payment without a key. Which code, and is it the client's or the server's fault? (2) Repeat with the same key. (3) Stop the API and send again. What should the app show? *(1: 400, client. 2: 200 and the same reference. 3: "We cannot confirm the result now", not "failed".)*

A graphical HTTP client (Postman, Bruno, Insomnia) does the same. A **debugging proxy** (Charles, mitmproxy) shows the traffic of a real phone. Use it only with a *test build and test account*. Never remove pinning from a production app, and never read the traffic of a customer.

# 7. Lab M2: four certificate faults

**Objective:** recognise TLS errors by their message. **Needs:** `openssl`, `curl`. **Cleanup:** automatic.

```bash
bash labs/mobile_tls/tls_faults.sh
```

**Tested output:**

```
1. good certificate        HTTP 200
2. expired                 curl: (60) SSL certificate problem: certificate has expired
3. wrong name              curl: (60) SSL: no alternative certificate subject name matches target host name 'api.example.test'
4. unknown issuer          curl: (60) SSL certificate problem: unable to get local issuer certificate
```

| Message | Real cause | Who corrects it |
|---|---|---|
| has expired | Renewal forgotten, or the *phone's clock* is wrong | Certificate owner, or the customer |
| no alternative ... name matches | Certificate for another name | Gateway configuration |
| unable to get local issuer | Intermediate certificate is not sent, or a private CA | Gateway: install the full chain |

**Interesting trap:** a desktop browser can often repair a missing intermediate certificate, and an app cannot. "It works in my browser" does not prove that the chain is complete.

**Enterprise use:** check the expiry of every endpoint daily (Document 47 has the script).

# 8. Read a little Kotlin and Swift

You read this in order to discuss it with developers, not to write a complete app.

**Kotlin (Android), illustrative**

```kotlin
suspend fun pay(request: PayRequest): PayResult {
    val key = store.keyFor(request)                 // saved BEFORE the network call, survives a restart
    return try {
        val r = api.create(key, request)            // HTTPS call, not on the main thread
        when (r.code()) {
            201, 200 -> PayResult.Final(r.body()!!.status)
            202      -> PayResult.Pending(r.body()!!.ref)
            else     -> PayResult.Refused(r.code())
        }
    } catch (e: IOException) {                      // no answer: the result is UNKNOWN, not failed
        PayResult.Unknown(key)
    }
}
```

**The same idea in Swift (iOS), illustrative**

```swift
func pay(_ request: PayRequest) async -> PayResult {
    let key = store.key(for: request)
    do {
        let (data, response) = try await session.data(for: api.create(key, request))
        guard let http = response as? HTTPURLResponse else { return .unknown(key) }
        return PayResult(code: http.statusCode, body: data)
    } catch { return .unknown(key) }
}
```

| Word | Meaning |
|---|---|
| `val` / `let` | A value that does not change |
| `suspend` / `async` | The function can wait without blocking the screen |
| `?` and `!!` / `!` | The value may be missing / "I promise that it exists". A wrong promise is a crash |
| Gradle / Swift Package Manager | Builds the app and downloads libraries |
| minSdk / deployment target | The oldest supported system version |

**Discuss with the developer:** the `!!` in the Kotlin example is a risk. What happens if the server sends 201 with an empty body? *(The app crashes, although the customer has paid.)*

# 9. Testing and release

| Test | Question |
|---|---|
| Unit | Does one function calculate the fee correctly? |
| Integration | Do app and test API understand each other? |
| User interface | Can a customer complete a payment? |
| Device | Small screen, old version, low memory, no Google services |
| Bad network | Flight mode *between* request and answer |
| Security | Storage, logs, root or jailbreak, pinning, authorisation |

**Release in eight steps**

1. Version number: `4.3.0` for people, build number `430` for the store. The build number must always increase.
2. The CI system builds and signs it. **The signing key is a crown jewel.** If you lose it, updates become difficult. If it is stolen, a criminal can sign a false app.
3. Store the mapping or dSYM file.
4. Internal testers, then a test track (Google Play) or TestFlight (iOS).
5. Store review. Plan days, not hours.
6. **Staged release:** 1% → 5% → 20% → 50% → 100%. Watch crash-free users and payment success at each step.
7. Stop if a limit is broken. You cannot take a version back, but you can stop its distribution and release a corrected version with a higher number.
8. Write release notes for support *before* customers call.

**Compatibility rule:** the backend must support old versions for months. **Add** new fields, and do not remove or rename old ones. If you must force an update, use a minimum version in the remote configuration, and tell customers early.

**Feature switch (flag):** new functions arrive switched off and are activated by the server, for some customers first. This is your real rollback.

# 10. App security checklist

- No secrets in the app package. Anybody can unpack it.
- Tokens only in Keystore or Keychain.
- No PIN, token or balance in logs, crash reports, screenshots or push texts.
- TLS only. Pinning with a backup key.
- The server checks every limit and every owner again.
- Root or jailbreak detection is a *signal* for the fraud rules, not a wall.
- Old, vulnerable versions are blocked with a clear message.

# 11. Senior view

Measure what the customer feels: **crash-free users** (for example, a target of 99.5%), **cold start time**, **payment completion** (started → confirmed) and **share of customers on the last two versions**. Agree on these as service level objectives together with the business. Then "is the release good?" is a measurement and not an opinion.

**Trade-off:** native apps (Kotlin and Swift) mean two teams and the best integration. Cross-platform tools (Flutter, React Native) mean one team, but you depend on the framework when a new OS version appears. USSD remains important in mobile money: it works without data and on simple phones. It is also your emergency channel.

# 11A. Inside: one tap on Pay

![What happens in the app after one tap](../assets/in_app.svg)

**1. The main thread only draws.** A screen shows 60 pictures per second, so each picture has about 16 milliseconds. Work with network or disk on this thread freezes the app. Android shows *Application Not Responding* (ANR) after about 5 seconds without an answer to a touch.

**2. The key is made before the call.** The app makes the **idempotency key** at the tap, stores it, and then calls the server. If the answer is lost, the app repeats with **the same key** or asks for the state. An app that makes a new key for each attempt pays twice.

**3. Three kinds of "no answer".** *No connection*: the server never saw it. *Timeout after sending*: **unknown**, it may be paid. *5xx*: often unknown too. The screen must say "We are checking your payment", not "failed".

**4. The system stops your app.** Android and iOS end apps in the background to save the battery. A payment that is only in memory is gone. So: write to local storage first, and continue at the next start.

**5. Old versions live for months.** The server must understand version 1 as long as customers use it. Remove a field only when the numbers show nearly no old app.

> **Memory sentence.** *Key first, call second, ask third, never guess.*

**Expert questions**

1. *Crash rate is 0.1 %, but the rating falls. Where do you look?* ANR, slow start, failed payments, and one phone model or Android version alone. Averages hide groups.
2. *Only customers of one mobile operator fail. Why?* Its DNS, an IPv6 problem, a smaller packet size (MTU), or a proxy. Compare the same phone by Wi-Fi and by mobile data.
3. *Why is certificate pinning dangerous?* If the pinned key changes before all apps are updated, all old apps stop. Pin a second (backup) key, and plan the change months before.

# 12. Revise and prove it

**Memory: C-N-B-D-P** *(Client, Network, Backend, Database, Partner)*: "**C**ustomers **N**eed **B**etter **D**igital **P**ayments".

**Interview questions with reasoning**

1. *Only customers with version 4.2.1 cannot log in, since 08:00. No app was released today.* So something else changed: backend, configuration or a certificate. The old app is the constant part. I compare the login request of 4.2.1 and 4.3.0 in the gateway log and look for a changed field or a pinned key.
2. *How do you roll back an app?* I do not. I stop the staged release, switch the feature off, and bring a corrected version. For this reason the backend must accept both versions.
3. *A developer wants to turn off certificate checks "only for testing".* Such code often reaches production. I propose a test CA that is trusted only in the debug build.
4. *Push messages arrive late. Is this S1?* Only if a process depends on them. If customers repeat payments because of it, the design is wrong, and the app must show the final status itself.

**Practice.** (1) Which part of the time shows a slow backend? (2) Why is a push message no proof of payment? (3) Name two reasons for "certificate has expired" on one single phone.

*Answers:* (1) First byte − TLS. (2) Delivery is not guaranteed, it can be delayed, and it can be imitated. (3) Wrong date on the phone, or a proxy or Wi-Fi portal with its own certificate.

**Assessment.** With the demo API: a colleague creates one fault in one of the five domains. You have 20 minutes to name the domain, with two pieces of evidence and a message to the owner. *Optional portfolio project:* install Android Studio, build the "Empty Activity" project, call `/health/live` of your lab API from the emulator (`10.0.2.2` is your computer), and break it in three ways.

# References

- Android developers, activity lifecycle: <https://developer.android.com/guide/components/activities/activity-lifecycle>
- Android developers, logcat: <https://developer.android.com/tools/logcat>
- Apple developer documentation: <https://developer.apple.com/documentation/>
- Huawei Mobile Services: <https://developer.huawei.com/consumer/en/hms/>
- OWASP Mobile Application Security and API Security Top 10: <https://mas.owasp.org> and <https://owasp.org/API-Security/>

These pages were not opened while writing. Check store rules and version limits there, because they change every year.
