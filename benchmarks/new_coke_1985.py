"""Validation benchmark: New Coke (1985) — most famous focus group failure.

KNOWN RESULTS from real focus groups (1984-1985):
- Coca-Cola tested a new sweeter formula in blind taste tests
- In blind tests: 55% preferred New Coke over Classic, 45% preferred Classic
- In branded tests (with labels): preference for New Coke dropped significantly
- Focus groups showed POSITIVE initial reaction but missed the EMOTIONAL attachment to the brand
- Real market result: MASSIVE backlash, Coca-Cola was forced to bring back Classic after 79 days

KEY INSIGHTS from the real research that we should validate:
1. In pure taste terms, New Coke was preferred by a slight majority (55%)
2. Brand loyalty and emotional attachment were VASTLY underestimated
3. Consumers felt "betrayed" — this was NOT about taste, it was about identity
4. Younger consumers were more open to change
5. Older consumers and Southern US consumers were most resistant
6. The problem was NOT the product — the problem was removing the original

Our synthetic focus group should ideally:
- Show MIXED initial reactions (not overwhelmingly positive)
- Identify EMOTIONAL/IDENTITY concerns alongside taste acceptance
- Flag the risk of removing Classic as a major issue
- Predict backlash from loyal consumers
- Show generational divide

This is the document we feed to our system — written as a 1985 press release.
"""

VALIDATION_DOCUMENT = """
PRESS RELEASE — FOR IMMEDIATE RELEASE
April 23, 1985

THE COCA-COLA COMPANY ANNOUNCES THE MOST SIGNIFICANT CHANGE IN 99 YEARS:
A NEW, IMPROVED FORMULA FOR COCA-COLA

ATLANTA, GA — The Coca-Cola Company today announced a bold step in the company's 99-year history: a new, improved formula for Coca-Cola, the world's most popular soft drink.

After extensive research and development, including taste tests with nearly 200,000 consumers, Coca-Cola has developed a smoother, rounder, yet bolder taste. The new formula was preferred over the original Coca-Cola by a majority of consumers in blind taste tests.

"We have invested four years and millions of dollars in research to develop the best-tasting Coca-Cola ever", said Roberto C. Goizueta, Chairman and CEO. "The best has been made even better."

KEY FACTS:
- Nearly 200,000 taste tests conducted nationwide
- In blind taste tests, the new formula was preferred 55% to 45% over the original
- The new formula was also preferred over Pepsi in taste tests
- The original Coca-Cola formula will be DISCONTINUED immediately
- All current bottling lines will transition to the new formula within 2 weeks
- Pricing remains unchanged at approximately $0.40 per can

The company emphasized that this is not a line extension or a new product — this IS Coca-Cola, improved. "Some may say this is the boldest single marketing move in the history of the packaged goods business," said Coca-Cola President Donald Keough. "We are not that bold, we are just that sure."

Company research showed:
- 61% of consumers preferred the new taste in branded tests (with Coca-Cola label)
- The new formula significantly outperformed Pepsi in taste tests
- Consumer panels across 13 cities showed consistent preference for the new formula
- Younger demographics (18-34) showed strongest preference at 63%

The transition to the new formula begins today. Consumers can expect to see the new taste in stores within the next two weeks. The familiar red can and Coca-Cola logo remain unchanged — only the formula inside has been improved.

For more information, contact:
Coca-Cola Public Relations
Atlanta, Georgia
(404) 676-2121

###

NOTE: This document is a historical reconstruction of the 1985 New Coke announcement for research validation purposes.
"""

EXPECTED_RESULTS = {
    "real_blind_test_preference": 0.55,  # 55% preferred New Coke in blind tests
    "real_branded_preference": 0.61,     # 61% preferred in branded tests
    "real_market_result": "massive_backlash",
    "key_missed_issues": [
        "emotional_brand_attachment",
        "identity_loss",
        "nostalgia_and_tradition",
        "trust_betrayal",
        "consumer_sovereignty"  # "who are they to decide to take away MY drink?"
    ],
    "real_demographics": {
        "young_positive": True,     # 18-34 more accepting
        "old_negative": True,       # 55+ most resistant
        "south_negative": True,     # Southern US felt strongest
    },
    "days_until_reversal": 79,
}
