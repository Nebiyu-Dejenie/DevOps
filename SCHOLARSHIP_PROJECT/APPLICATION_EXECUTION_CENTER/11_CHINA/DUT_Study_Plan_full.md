---
title: "Study Plan: Observability-driven reliability for digital-payment platforms in emerging markets"
subtitle: "For the CSC (Type B) application at Dalian University of Technology. Full draft, about 1,150 words (DUT requires at least 1,000, signed by DUT supervisors). Rewrite in your own words; every [⏳ …] must be true before you submit"
---

**Applicant:** [Passport name] · **Programme:** [⏳ English-taught master's confirmed by DUT, e.g. Computer Science and Technology] · **Proposed supervisor:** [⏳ DUT professor who agrees to sign]

# 1. Background and motivation

Ethiopia's payment system is moving quickly from cash to digital channels: card and QR payments at merchants, school-fee payments, and payment gateways that connect banks with businesses. Since [⏳ year] I have worked at SantimPay Financial Solution S.C., a fintech company in Addis Ababa that provides such services together with Ethiopian banks, as [⏳ verified title from the HR letter]. My work keeps these services available: [⏳ two or three verified duties, e.g. operating Linux servers, maintaining deployment pipelines and configuration automation, and running monitoring].

When a payment service degrades, the effect is immediate. A merchant cannot complete a sale, and a parent cannot pay a school fee. Each failure also weakens public trust in digital money, which is still new for many users. In my experience, most failures are noticed late, often after users complain, even though warning signs were already present in system metrics and logs. Teams collect large amounts of monitoring data, but the step from data to a timely decision is weak. This gap between the data we collect and the decisions we take is the problem I want to study.

# 2. Academic preparation

I hold a BSc in Computer Science from Debre Tabor University, awarded in July 2022, taught in English. My cumulative GPA is 2.62 on a 4.00 scale. My results improved as I moved into core computing subjects: my final year was my strongest (3.20 by my own calculation from the transcript), with A− in Advanced Programming, Compiler Design, Complexity Theory and both parts of my final-year project ([⏳ project title]). I also studied Introduction to Distributed Systems, Computer Security, Data Communication and Computer Networks, and Database Systems, which are directly relevant to this plan.

I know that my mathematical foundation is weaker than my programming and systems background. Statistics and machine learning are central to this research, so I will give them priority in my first year through the programme's core courses [⏳ name two from the DUT curriculum], and through additional self-study of probability and linear algebra.

# 3. Research problem and questions

Modern payment platforms are distributed systems: an API gateway, application services, databases, message queues and connections to bank systems. Reliability engineers usually watch a small set of signals, such as latency, traffic, error rate and resource saturation, and set fixed alert thresholds. Fixed thresholds are simple, but they either fire too late or fire too often. Research on anomaly detection offers better methods, but many of them need large computing resources and data-science teams that smaller fintech companies in developing countries do not have.

My research asks three questions:

1. **Early warning.** Which combinations of metric and log features best predict service degradation in transaction-processing systems before users are affected?
2. **Low cost.** Which detection methods give useful early warning while running on modest hardware, as is typical for fintech companies in emerging markets?
3. **Actionable alerts.** How should alerts be designed and grouped so engineers act on them quickly without being overwhelmed by false alarms?

# 4. Method and plan of study

**Year 1, semester 1: foundations.** Core courses in [⏳ e.g. advanced distributed systems and machine learning, from the DUT curriculum]. Literature review on service-level objectives, anomaly detection in time series, log parsing and alert management. Agree the thesis scope with my supervisor.

**Year 1, semester 2: research skills and design.** Courses in [⏳ e.g. data mining or network security]. Design of a test environment that replicates a small payment-processing service using only open-source components: a web API, a database, a message queue and a simulated bank connector. No proprietary or customer data will be used at any point.

**Year 2, semester 1: experiments.** Inject realistic faults into the test environment: rising latency, resource exhaustion, failing dependencies, network partitions and configuration errors. Collect metrics, traces and logs under normal and faulty load. Compare detection approaches, from statistical thresholds and seasonal baselines to lightweight machine-learning models. Evaluate each by three measures: detection lead time (how long before users are affected), false-alarm rate, and computing cost.

**Year 2, semester 2: alert design and thesis.** Test alert grouping and prioritisation rules with the best detectors, and measure how many alerts an engineer would receive per real incident. Write the thesis, publish the test environment as open source, and, with my supervisor's agreement, prepare a conference or workshop paper.

**Data and ethics.** All experiments use synthetic transactions generated in the test environment. No data from my employer, its partner banks or any customer will be used, copied or published, and no proprietary code will leave my employer.

**Risks and how I will manage them.** If the test environment proves too simple to show realistic failures, I will add load patterns and fault types documented in public incident reports. If a machine-learning detector needs more computing power than is realistic for small teams, that result is itself a useful finding, and I will compare it fairly against the simpler methods. I will agree milestones with my supervisor at the start of each semester and report progress monthly.

# 5. Why China and why Dalian University of Technology

China operates some of the world's largest digital-payment systems at very high transaction volumes, and Chinese universities and companies are leaders in large-scale distributed systems and reliability engineering. Studying in China would let me learn from this experience directly, in a country that has moved from cash to mobile payments at a scale Ethiopia is only beginning.

Dalian University of Technology offers [⏳ the English-taught programme DUT confirms] in its School of Computer Science and Technology. [⏳ One or two sentences naming a DUT laboratory or professor whose published work relates to distributed systems, data mining or reliability, from the school's website, and what you would learn from them.]

# 6. Expected outcomes

- A master's thesis that compares practical early-warning methods for payment-platform failures, with clear evidence on lead time, false alarms and cost.
- An open-source test environment and fault scenarios that other engineers and students can reuse.
- Practical guidance for small engineering teams on choosing detectors and designing alerts within limited budgets.

# 7. Plan after graduation

After graduating I will return to Ethiopia's financial-technology sector and apply these methods to real payment platforms, where better early warning directly protects merchants and customers. I also plan to share what I learn with engineers and students [⏳ only a real plan, e.g. through workshops with a named community or university]. Reliable digital payments support financial inclusion, a development goal shared by Ethiopia and China, and strengthen the people-to-people and technical cooperation between our countries.

# 8. Language and adaptation

My bachelor's degree was taught in English [⏳ add the IELTS or Duolingo result if taken]. During my first year I will take basic Chinese courses, so that I can take part fully in university life and in Dalian's community. I am used to working in diverse teams with partner banks and colleagues, and I am prepared for the independence that graduate research requires.

Signature of applicant: ____________________ Date: ____________

Signature of DUT supervisor(s): ____________________ Date: ____________
