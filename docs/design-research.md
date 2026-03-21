# SPONSORED -- Design Research & Visualization Inspiration

Compiled 2026-03-21. Research across 40+ political transparency sites, award-winning data visualizations, and viral campaign finance projects.

---

## Part 1: Brazil Political Visualization Projects

### Transparency Card (Cannes Grand Prix 2023)
- **By:** AKQA for Congresso em Foco
- **What:** Mobile wallet card that sends push notifications every time a politician spends taxpayer money -- mimics credit card transaction alerts
- **Impact:** 430,000+ active cards, 20M+ notifications sent
- **Why it went viral:** Zero friction (add to wallet), personal (YOUR politician spending YOUR money), every notification is inherently shareable
- **Design lesson:** The credit card metaphor reframes abstract government data as something everyone already understands
- **Award:** Cannes Lions Grand Prix, Fast Company World Changing Ideas 2024

### Corruption Detector (#1 App in Brazil)
- **By:** Reclame Aqui + Grey Brazil
- **What:** Point phone camera at politician's face, instantly see corruption/court records. Microsoft facial recognition (98% accuracy).
- **Impact:** 400K downloads in one week, #1 Apple "Apps We Love", #1 Google Play Trending
- **Why it went viral:** AR face-scanning is visceral. Point at TV, newspaper, poster, or in person.
- **Design lesson:** Augmented reality makes data feel like X-ray vision
- **Award:** Cannes Lions Mobile Grand Prix

### Operacao Serenata de Amor
- **URL:** https://serenata.ai/en/ | Dashboard: https://jarbas.serenata.ai/dashboard/
- **What:** AI robot (Rosie) audits congress spending, flags suspicious claims. Jarbas dashboard makes findings browsable.
- **Impact:** Found 8,000+ suspicious reimbursements (~$700K USD) across 700+ officials
- **Tech:** Python ML, Django + PostgreSQL, Docker Compose
- **Design lesson:** A robot publicly shaming politicians on Twitter is inherently viral

### Politica Aberta (Harvard Safra Center)
- **What:** Connects corporate campaign donations to subsequent government contracts awarded to same companies
- **Design lesson:** Shows the ROI of corruption -- donate X, get Y contract. Makes corruption tangible as a business transaction.

---

## Part 2: US Political Transparency Sites

### OpenSecrets (opensecrets.org)
- **Design:** Traditional news/research aesthetic. White bg, navy header, dense but organized.
- **Standout:** "Follow the Shadow of Dark Money" infographic -- Sankey-style diagram showing $10M laundered through org networks
- **Weakness:** Authoritative but academic. Lacks visceral punch.
- **Steal:** Data depth and credibility model. Their dark money flow viz approach.

### Represent.Us (represent.us)
- **Design:** Bold, activist-forward. Red/white/blue used patriotically but subversively. Video-first.
- **Standout:** "Corruption is Legal in America" video -- sentence that stops scrolling
- **Key insight:** Frames corruption as BIPARTISAN ("conservatives, progressives, and everyone in between")
- **Steal:** Emotional framing. The moment it looks partisan, half the audience leaves.

### MapLight (maplight.org)
- **What:** Linked campaign donations directly to how politicians voted -- showing correlation visually
- **Impact:** Reached 135M people through 3,300+ news stories. Webby nomination.
- **Steal:** The money-to-vote connection made visual and immediate. SPONSORED's NASCAR patches ARE that connection made literal.

### LittleSis + Oligrapher (littlesis.org)
- **What:** Crowd-sourced database tracking relationships between powerful people, corps, and orgs
- **Standout:** Oligrapher creates interactive network/relationship maps (power graphs)
- **Steal:** Network graph format reveals hidden connections that tables cannot

### FollowTheMoney.org
- **Design:** Clean but utilitarian. Researcher's tool.
- **Standout:** Embeddable "Wicked Widget" for custom state data. Pivot tables for instant custom vizzes.
- **Steal:** Embeddable widget concept -- let people embed SPONSORED cards on their own sites

---

## Part 3: Award-Winning Political Data Visualizations

### ProPublica -- "How Dark Money Flows Through the Koch Network"
- **URL:** https://projects.propublica.org/graphics/koch
- **Type:** Network flow diagram / directed graph
- **What:** Money flowing through Koch network of nonprofits, LLCs, shell entities. $264M through 30+ nonprofits.
- **Why it works:** The complexity of the diagram IS the editorial argument. The labyrinth of paths IS the story.
- **Award:** Malofiej Bronze Medal

### Brightpoint -- Political Influence Chord Diagram
- **URL:** http://www.brightpointinc.com/political_influence/
- **Type:** Animated chord diagram with circle packing
- **What:** Top 20 PAC contributions to Congress members, 2012. Inner circles = members (blue/red/gold), arcs = PACs, chords = donations.
- **Why it works:** Animation shows cumulative funding over a year. Millions of FEC rows encoded into one interactive.
- **Award:** Design for Experience Award

### Solomon Kahn -- "Explore Campaign Finance"
- **Type:** Streamgraph / stacked area with drill-down
- **What:** 25 years of campaign finance for individual politicians. Three-level drill: sector -> company -> individual donor.
- **Why it works:** Temporal patterns immediately visible -- see when an industry suddenly starts flooding a politician with money.
- **Featured:** TechCrunch, Harvard Ash Center

### Pitch Interactive -- Federal Contract Spending
- **URL:** https://pitchinteractive.com/usbudget/
- **Type:** Dual radial / flow diagram
- **What:** Left circle = agency budgets. Right circle = media coverage. Stripes flow between showing proportion mismatch.
- **Why it works:** Budget reality vs media attention is an immediate editorial punch.
- **Award:** Sunlight Foundation Design for America

### Visual Cinnamon -- Stretched Chord Diagram
- **URL:** https://www.visualcinnamon.com/2015/08/stretched-chord/
- **Type:** Hacked chord diagram (hybrid chord/Sankey)
- **Why it works:** Splits chord diagram into two halves -- donors on one side, recipients on other, flowing ribbons showing amounts. More visually striking than standard Sankey.

### Washington Post Campaign Finance Interactives
- **URLs:** Multiple years (2012, 2016, 2020, 2024)
- **2024 standout:** Top 50 biggest donors collectively donated over $2.5B
- **Billionaires piece:** Scrollytelling tracing legal history from Citizens United onward
- **Why it works:** Gold standard for mainstream political data journalism. Clean design + narrative pacing.

### Cambridge Intelligence -- FEC PAC Network Graphs
- **URL:** https://cambridge-intelligence.com/visualizing-us-election-campaign-data/
- **Type:** Force-directed network graph
- **What:** PAC nodes (yellow) connected to candidate nodes (blue/red). Cross-party clusters reveal orgs donating to both sides.
- **Key finding:** Actually uncovered "scam PACs" -- five PACs with generic names densely connected to same congress members, owned by a fraudster.

### Invisible Inquiry -- 3D Dark Money Network
- **URL:** https://www.invisibleinq.com
- **Type:** 3D force-directed network with AI entity linking
- **What:** Ingests hundreds of thousands of documents daily, linking people/orgs/financing into 3D network map
- **By:** Drew Arnold (CGI artist who worked with Beyonce) -- production-grade visuals

### LobbyView (MIT)
- **URL:** https://lobbyview.org/
- **Type:** Network graphs, wordclouds, money flow diagrams
- **What:** 1.6M+ Lobbying Disclosure Act reports. Shows revolving door between government and K Street.

---

## Part 4: The NASCAR Concept -- Prior Art

**Nobody has built it as an interactive digital product. That is our gap.**

| Implementation | Year | Format | Limitation |
|---------------|------|--------|------------|
| Robin Williams quote (viral) | 1990s | Spoken word | Just a joke, not a product |
| HuffPost California cutouts | 2015 | Physical cardboard | Static, one-time protest |
| Visual Capitalist infographic | 2016 | Static image | Not interactive, not shareable per-politician |
| White House petition | 2013 | Petition text | No visualization |
| N.A.S.C.A.R. Act bill | Multiple | Proposed legislation | Never passed |
| California ballot initiative | 2016 | Ballot measure | Never implemented digitally |

**The concept has proven viral potential over 30+ years -- it just needs to be made real as a web product.**

---

## Part 5: Visualization Techniques for SPONSORED

### Primary (must build)

1. **NASCAR Sponsor Card** -- D3.js interactive. Politician silhouette/photo with proportionally-sized industry patches. Hover to reveal amount, dates, correlated votes. THIS IS THE VIRAL ARTIFACT.

2. **The Receipt** -- Monospace, itemized format. Line items for each donor/industry. Total at bottom. Pay to Play score. Designed for Instagram Stories / screenshot sharing.

3. **Sankey Diagram** -- Money flowing from Industry -> PAC -> Politician -> Vote. Width = amount. Shows the pipeline visually. (Reference: ProPublica Koch, d3-sankey on Observable)

### Secondary (high impact)

4. **Force-Directed Network Graph** -- "Who else your politician's donors fund." PAC nodes connected to multiple politicians. Reveals shared funding networks. (Reference: Cambridge Intelligence, LittleSis Oligrapher)

5. **Stretched Chord Diagram** -- Industries on one side, politicians on other, flowing ribbons showing money amounts. More visually striking than Sankey for showing relationships between two groups. (Reference: Visual Cinnamon)

6. **Streamgraph / Stacked Area** -- 25-year view of a politician's funding sources shifting over time. See when an industry suddenly ramps up. (Reference: Solomon Kahn)

### Supporting

7. **Treemap** -- Proportional industry funding at a glance. Click to drill into sub-industries.
8. **Alluvial Diagram** -- How donor patterns shift between election cycles or around key votes.
9. **Scrollytelling** -- First-time visitor experience. Build up patches one by one as user scrolls. (D3 + Scrollama + React)
10. **Comparison Mode** -- Side-by-side two politicians. Same vote, different donors.

---

## Part 6: Design System Recommendations

### Color
- **Background:** #0a0a0a (already in place) -- investigation/exposure aesthetic
- **Corruption gradient:** Green (#22c55e) -> Yellow (#eab308) -> Orange (#f97316) -> Red (#ef4444) for Pay to Play scores. NOT partisan red/blue.
- **Money accent:** Gold (#d4a843) for dollar amounts -- makes money feel like currency
- **Party colors (secondary only):** Blue-500 (D), Red-500 (R), Purple-500 (I) -- used in badges, not as primary palette
- **Bipartisan framing is critical:** The moment the site looks partisan, half the audience leaves

### Typography
- **Geist** (already in place) -- clean, modern, serious
- **Geist Mono** for dollar amounts and receipts -- makes data feel like financial records
- **Large stat callouts:** "$2.4M from Big Pharma" in huge type creates scroll-stopping impact
- **Tracking:** tight for headlines, wide for labels

### Interaction
- **Hover to reveal** on NASCAR patches -- micro-moment of discovery
- **Scrollytelling** for story/first-visit pages
- **Flip card** -- front = NASCAR card, back = receipt
- **Swipe between politicians** on mobile (Tinder-for-corruption)
- **Tap to expand patches** on mobile instead of hover

### Shareability
- **OG image = the NASCAR card.** When someone shares a URL, the social preview IS the visualization. This is the viral loop.
- **Auto-generated social cards** via Next.js API routes + @vercel/og or Satori
- **Receipt format** inherently shareable
- **Comparison cards** for side-by-side sharing
- **Embeddable widgets** for journalists/bloggers

### Mobile
- **Card-based layouts** on mobile. Each politician = swipeable card.
- **Stories-format** for shareable content -- vertical, phone-native
- **One-tap sharing** to X/Instagram/TikTok

---

## Part 7: Reference URLs

### Must-Study Sites
- OpenSecrets: https://www.opensecrets.org/
- LittleSis Oligrapher: https://littlesis.org/
- ProPublica Koch Network: https://projects.propublica.org/graphics/koch
- Brightpoint Chord Diagram: http://www.brightpointinc.com/political_influence/
- Visual Cinnamon Stretched Chord: https://www.visualcinnamon.com/2015/08/stretched-chord/
- USAspending Treemap: https://www.usaspending.gov/explorer
- LobbyView (MIT): https://lobbyview.org/
- Cambridge Intelligence FEC: https://cambridge-intelligence.com/visualizing-us-election-campaign-data/
- Bloomberg Election Spending: https://www.bloomberg.com/graphics/2024-us-election-pac-spending-donations-fec/
- Invisible Inquiry 3D: https://www.invisibleinq.com

### D3 Reference Implementations
- d3-sankey: https://observablehq.com/@d3/sankey/2
- d3-chord: https://observablehq.com/@d3/chord-diagram
- d3-force: https://observablehq.com/@d3/force-directed-graph
- Scrollama: https://github.com/russellsamora/scrollama
- Electioneer (open source): https://github.com/FigNewtons/electioneer

### Brazil Projects
- Serenata de Amor: https://serenata.ai/en/
- Jarbas Dashboard: https://jarbas.serenata.ai/dashboard/
- Transparency Card: https://www.akqa.com/work/congresso-em-foco/transparency-card/

### Awards to Watch
- Information is Beautiful Awards: https://www.informationisbeautifulawards.com/
- Sigma Data Journalism Awards: https://datajournalism.com/awards
- GIJN Top 10: https://gijn.org/stories/2024-editors-pick-best-data-journalism/
