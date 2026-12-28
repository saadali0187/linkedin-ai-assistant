"""Pool of pre-written LinkedIn posts covering frontend, backend, AI,
cybersecurity, cloud, and general software engineering.

Written in a senior-engineer voice: a crisp opinion or insight, no filler,
no "look how experienced I am" framing -- the authority comes from the take
itself. This is the free fallback used when ANTHROPIC_API_KEY isn't set (or
the Claude API call fails) -- see content_generator.py, which normally
writes a fresh post from scratch every run. Posts here rotate in order (see
post_to_linkedin.py); add more any time, the index just keeps advancing and
wraps around when it runs out.

Each published post gets FOLLOW_CTA appended to the LinkedIn caption only --
the image card (generate_image.py) stays clean and renders just the insight
plus a small "Follow Saad Ali" signature line, not the full caption text.
"""

POSTS = [
    "CSS specificity fights are rarely a specificity problem -- they're a sign the selector architecture needs rethinking. Reach for a clearer structure before reaching for !important.",
    "The highest-leverage debugging skill isn't knowing every DevTools shortcut -- it's reading the error message fully before touching a single line of code. Most bugs tell you exactly where to look.",
    "Flexbox vs Grid stops being a debate once you split the job correctly: Grid owns the page-level layout, Flexbox owns the components inside it. Using one to force the other's job is where the pain comes from.",
    "Small, working commits beat one giant 'finished feature' commit every time. A clean history isn't bureaucracy -- it's the fastest way to find a regression six months from now.",
    "Semantic HTML is a force multiplier, not a nice-to-have. Structure the markup with <button>, <nav>, and <main> instead of div-soup and you get styling, accessibility, and readability for free.",
    ".map, .filter, and .reduce read cleaner than loops once the pattern clicks -- but readability wins over cleverness. If a plain for-loop communicates intent faster, use the for-loop.",
    "Before touching the code, write one sentence: what I expected vs what actually happened. Half the bugs I've fixed revealed themselves the moment I wrote that sentence down.",
    "CSS custom properties are one of the highest-ROI upgrades to plain CSS: one place to manage theme, spacing, and color instead of magic numbers scattered across a dozen files.",
    "Tutorials teach syntax. Projects teach engineering. Nothing builds real frontend judgment like being stuck on a bug you created yourself at 11pm with no tutorial to follow.",
    "Accessibility baked in from the first commit costs almost nothing. Accessibility retrofitted after launch costs a rewrite. Alt text, labels, and keyboard navigation are cheapest on day one.",
    "If a function needs a comment to explain what it does, it usually needs a better name instead. Comments should explain why a decision was made -- never what the code is already saying.",
    "Design mobile-first, not as a constraint but as a forcing function -- it makes you prioritize content ruthlessly. Scaling up to desktop is almost always easier than compressing a desktop layout down.",
    "Frameworks come and go. The engineers who stay valuable are the ones comfortable enough in plain HTML/CSS/JS to debug what the framework is actually doing underneath it.",
    "Branch names and commit messages are documentation. 'fix stuff' tells the next engineer -- often future you -- absolutely nothing about what broke or why.",
    "The CSS Grid `fr` unit is deceptively simple and genuinely changes how you think about layout. Once it clicks, hardcoded pixel widths start to feel like a workaround.",
    "The frontend work I'm proudest of was never the flashiest. It's the UI that just quietly works -- fast, stable, boring in the best way -- for real users who never think about it.",
    "A good README is a frontend skill, not a documentation afterthought. If a teammate can't run your project in five minutes, that's a UX problem -- the user just happens to be another developer.",
    "`const` and `let` over `var` isn't a style preference, it's a bug-prevention strategy. Block scoping quietly eliminates an entire category of bugs that used to be routine with `var`.",
    "Keep a running log of every non-trivial bug you've solved and how. Six months later, that log is a better reference than most Stack Overflow threads -- because it's indexed to your own codebase.",
    "Test layouts with real, ugly content -- long names, missing images, empty states -- not the clean placeholder text from the design file. Design files lie; production data doesn't.",
    "The gap between 'works on my machine' and 'works everywhere' is almost always browser quirks and screen sizes, not logic errors. Test on real devices early, not the week before launch.",
    "Animating opacity and transform feels dramatically more polished than people expect -- and it's far cheaper than animating layout properties. Smooth doesn't have to mean expensive.",
    "Asking 'what problem does this actually solve for the user' before writing a line of code saves more time than any framework, library, or build tool ever will.",
    "A component with one clear job is easier to test, easier to reuse, and easier to delete later. Scope creep in a component is technical debt with a UI on top.",
    "Proper `label`, `required`, and `type` attributes handle a surprising amount of form validation before a single line of JavaScript gets written. Native HTML is underrated.",
    "Write setup notes the moment you finish configuring something new -- not later. Later never comes, and the details you'd swear you'd remember are the first ones you forget.",
    "The best code reviews aren't about catching syntax issues -- a linter does that. They're about asking 'will the next person understand why this exists,' which no tool can check for you.",
    "Shipping fast matters, but shipping a page that stays fast matters more. A performance budget set before the first component is built is worth more than any optimization pass after the fact.",
    "Most state bugs aren't state management bugs -- they're a sign that two unrelated pieces of UI are sharing state that should've been separate from the start.",
    "Leaving a clear PR description and a short 'why' comment on a tricky piece of logic is a small investment that pays the next engineer -- and often future you -- back tenfold.",

    # AI
    "An AI coding assistant is a force multiplier, not a replacement for understanding the code. If you can't explain why the suggestion works, you haven't actually used it -- you've just copied it.",
    "Prompt engineering for production systems isn't about finding magic words -- it's about treating the prompt like any other piece of code: versioned, tested, and reviewed before it ships.",
    "The gap between an AI demo and an AI product is error handling. Demos show the happy path; products need to handle the model being confidently wrong.",
    "RAG isn't a shortcut around understanding your data -- a vector database full of poorly chunked documents just returns confidently irrelevant context faster.",
    "The most useful AI feature isn't the one that writes the most code -- it's the one that catches the bug you would have shipped.",
    "Evaluating an LLM feature by vibes instead of a test set is how teams ship a regression that nobody notices until a user complains.",
    "Hallucination isn't a bug you patch once -- it's a property of the system you design around, with verification steps for anything that matters.",
    "The best AI-assisted developers aren't the ones who type the least -- they're the ones who review every line as carefully as if they'd written it themselves.",

    # Cybersecurity
    "Input validation isn't a security feature you bolt on later -- it's the first line you write for any value that crosses a trust boundary.",
    "Most breaches aren't zero-days -- they're a misconfigured permission, a forgotten default credential, or a dependency nobody updated in two years.",
    "Storing passwords with a modern hashing algorithm isn't optional, and 'we'll add it later' is how plaintext passwords end up in a breach report.",
    "The principle of least privilege isn't bureaucracy -- it's the reason a single compromised service account doesn't become a full infrastructure breach.",
    "Security reviews that only happen before launch are too late. The cheapest vulnerability to fix is the one caught in the PR, not the one caught in production.",
    "A dependency you haven't audited is a vulnerability you haven't found yet. 'It's just a small utility package' is exactly how supply chain attacks get in.",
    "Rate limiting isn't just about cost control -- it's one of the cheapest defenses against brute force and scraping you'll ever implement.",
    "Logging secrets by accident is one of the most common and most preventable security incidents. Scrub request logs before they ever reach a dashboard.",

    # Cloud computing
    "Autoscaling fixes a capacity problem, not an architecture problem. If a single slow query brings down the whole service, more instances just buy you time.",
    "Treating cloud cost as an afterthought until the bill arrives is how a side project's hosting fee becomes a line item someone has to explain to finance.",
    "Infrastructure as code isn't about automation for its own sake -- it's about making your infrastructure reviewable, diffable, and recoverable from a single commit.",
    "A multi-region deployment doesn't make your system more reliable if your database is still a single point of failure in one of those regions.",
    "The cheapest time to think about observability is before the incident, not during it. If you can't answer 'what changed' in five minutes, you don't have observability -- you have logs.",
    "Serverless removes server management, not architecture discipline. Cold starts, timeouts, and concurrency limits are still your problem to design around.",
    "A staging environment that doesn't mirror production configuration is a staging environment that will pass tests right up until the thing that's actually different breaks in prod.",
    "Vendor lock-in is a real cost, but so is reinventing every managed service yourself to avoid it. Pick the lock-in you can afford, not the one that sounds most impressive.",

    # Git and developer tools
    "`git bisect` finds a regression faster than any amount of manual log-reading -- and it only works if your commit history is granular enough to bisect through.",
    "Rebasing a feature branch before merge isn't pedantry -- it's what keeps the main branch history readable six months from now when someone's trying to understand a decision.",
    "A `.gitignore` written on day one saves the entire team from committing `.env` files, build artifacts, and IDE settings for the rest of the project's life.",
    "Git hooks that run tests before a commit lands catch more bugs than code review ever will, because they run before the bug has a chance to become someone else's problem.",
    "The real value of a monorepo isn't fewer repos to manage -- it's that a cross-cutting change can be reviewed and merged as one atomic unit instead of three coordinated PRs.",
    "Learning your editor's refactoring tools -- rename symbol, extract function, find all references -- pays back the time invested within the first week of real use.",
    "A CI pipeline that takes twenty minutes to tell you a test failed is a CI pipeline that trains engineers to stop watching it.",
    "Pinning dependency versions isn't paranoia -- it's the difference between a build that's reproducible and one that quietly breaks because of someone else's Tuesday release.",

    # Programming concepts
    "Immutability isn't a purity test -- it's a practical bet that bugs caused by unexpected mutation cost more than the extra object allocations.",
    "Recursion is the right tool when the problem is naturally recursive, not when it's the first idea that comes to mind. A clear loop beats a clever recursive one-liner most of the time.",
    "Big-O notation describes behavior at scale, not performance at the data sizes most applications actually handle. Profile before you optimize based on theory alone.",
    "A null reference exception is rarely a null-checking problem -- it's usually a sign the type system wasn't asked to guarantee something it could have guaranteed.",
    "Composition over inheritance isn't dogma -- it's a response to how often a deep inheritance hierarchy turns a small requirement change into a cascade of overrides.",
    "The hardest part of naming a variable well isn't vocabulary -- it's being honest with yourself about what the variable is actually for.",
    "Pure functions are easier to test not because purity is elegant, but because a function with no side effects has no hidden state to set up before you can assert on it.",
    "Understanding the difference between stack and heap allocation explains more real-world performance bugs than most developers expect until they hit one.",

    # Software engineering practice
    "A design doc that takes an afternoon to write can save weeks of building the wrong thing. The expensive mistakes are the ones made in code, not in a document.",
    "Technical debt isn't inherently bad -- it's a loan. The problem is teams that take the loan without ever planning how or when to pay it back.",
    "The best estimate isn't the most optimistic one -- it's the one that accounts for the integration work, the edge cases, and the code review round trips nobody puts in the ticket.",
    "A postmortem that assigns blame teaches people to hide mistakes. A postmortem that maps the chain of decisions teaches the team to catch the next one earlier.",
    "Pair programming isn't about two people doing one person's job -- it's about catching the bug, the bad name, and the missed edge case in real time instead of in review.",
    "Feature flags decouple deploying code from releasing a feature, which turns 'we shipped a bug' into 'we flipped a switch' when something goes wrong.",
    "The real cost of a monolith isn't the architecture -- it's letting module boundaries blur until nobody can change one part without understanding the whole system.",
    "Writing the test first isn't about test-driven development as ideology -- it's that a test written against a real interface catches a bad API design before it's expensive to change.",

    # Modern web technologies
    "Server-side rendering came back into fashion for a reason: a fast first paint still matters more to a real user than a framework's architectural purity.",
    "WebSockets solve a specific problem -- a true bidirectional, low-latency channel. Reaching for them by default when polling would do just adds operational complexity for nothing.",
    "A Progressive Web App isn't a checkbox you tick with a manifest file -- the offline experience and the install prompt only feel native if you've actually designed for them.",
    "HTTP caching headers are one of the highest-leverage, lowest-effort performance wins available, and most teams never configure them past the framework defaults.",
    "Web accessibility and web performance are the same discipline wearing different hats -- both reward you for shipping less, simpler, better-structured markup.",
    "The browser's built-in form validation and native elements handle more UX than most teams give them credit for, before a single line of custom JavaScript is needed.",

    # Developer productivity
    "A to-do list with twelve items for the day is a list designed to make you feel busy. Three real priorities finished beats twelve half-started.",
    "Context switching between tasks has a real cost that doesn't show up on a calendar -- the twenty minutes it takes to reload the mental model you had an hour ago.",
    "The best productivity tool most developers underuse is a text file with today's date and three lines: what I'm doing, what's blocking me, what's next.",
    "Automating a five-minute manual task you do daily isn't overengineering -- at a year's cadence, that's twenty hours back, plus the errors you no longer make by hand.",
    "Deep work blocks only work if you protect them from notifications with the same seriousness you'd protect a meeting on your calendar.",
    "Saying no to a scope addition mid-sprint isn't being difficult -- it's protecting the thing you already committed to shipping on time.",

    # C# / .NET
    "Nullable reference types in C# don't eliminate null reference exceptions on their own -- they just make the compiler finally tell you where you were already wrong.",
    "LINQ reads cleaner than manual loops for most data transformations, but a deferred-execution query re-run inside a loop is a performance bug waiting to be profiled.",
    "Dependency injection in .NET isn't about the container -- it's about making a class's real dependencies visible in its constructor instead of hidden inside its body.",
    "`async`/`await` in C# doesn't make code faster by itself -- it frees the thread to do other work while waiting, which only matters if something else actually needs that thread.",

    # SQL and database engineering
    "An index speeds up the read you designed it for and slows down every write you didn't think about. Indexing everything isn't optimization -- it's a different kind of bottleneck.",
    "`SELECT *` in application code is a schema change waiting to break something silently. Naming the columns you need documents the contract and survives the next migration.",
    "A slow query is rarely the database's fault -- it's usually a missing index, an N+1 pattern, or a join the query planner never had a chance to optimize well.",
    "Normalizing a schema prevents update anomalies; denormalizing it trades that safety for read speed. Picking one without naming the tradeoff is how teams end up arguing about the wrong problem.",

    # Backend and API development
    "A REST API that leaks database column names directly into its JSON response has coupled two things that should never have been coupled in the first place.",
    "Idempotency isn't an advanced API design concept -- it's the difference between a retried request being safe and a retried request double-charging a customer.",
    "API versioning you plan for on day one is a minor inconvenience. API versioning you bolt on after the first breaking change is a migration project.",
    "Returning a 200 status with an error message in the body breaks every client that trusts HTTP status codes to mean what they say.",

    # Software architecture
    "Microservices solve an organizational scaling problem more often than a technical one. Splitting a monolith without splitting the team around it just adds network calls.",
    "The best architecture diagram is the one that matches how the system actually behaves under load -- not the one that looked cleanest in the design review.",
    "Coupling two services through a shared database is the same mistake as coupling two classes through a shared global variable, just with more infrastructure around it.",
    "An event-driven architecture buys you decoupling at the cost of traceability. If you can't answer 'what happens after this event fires' in under a minute, you've paid for it without the benefit.",

    # Technology trends
    "Chasing every new framework release is a tax on your actual output. The engineers who compound skill fastest pick their stack and go deep instead of going wide.",
    "Low-code platforms solve the problem they're built for -- which is rarely the problem a team with genuinely custom requirements actually has.",
    "The hype cycle around any new technology moves faster than the production-readiness of its tooling. Being early isn't the same as being right.",
    "The skill that ages best in this industry isn't a specific language or framework -- it's the ability to read someone else's code and understand what it's actually doing.",
]

FOLLOW_CTA = "Follow Saad Ali for more senior-engineer takes on code, architecture, and shipping real software."

# AI posts have been measurably outperforming everything else on impressions,
# so the fallback rotation (used when ANTHROPIC_API_KEY isn't set or the
# Claude call fails) draws from this AI-only subset instead of the full
# POSTS list above -- see get_post_content() in post_to_linkedin.py.
AI_POSTS = [
    "An AI coding assistant is a force multiplier, not a replacement for understanding the code. If you can't explain why the suggestion works, you haven't actually used it -- you've just copied it.",
    "Prompt engineering for production systems isn't about finding magic words -- it's about treating the prompt like any other piece of code: versioned, tested, and reviewed before it ships.",
    "The gap between an AI demo and an AI product is error handling. Demos show the happy path; products need to handle the model being confidently wrong.",
    "RAG isn't a shortcut around understanding your data -- a vector database full of poorly chunked documents just returns confidently irrelevant context faster.",
    "The most useful AI feature isn't the one that writes the most code -- it's the one that catches the bug you would have shipped.",
    "Evaluating an LLM feature by vibes instead of a test set is how teams ship a regression that nobody notices until a user complains.",
    "Hallucination isn't a bug you patch once -- it's a property of the system you design around, with verification steps for anything that matters.",
    "The best AI-assisted developers aren't the ones who type the least -- they're the ones who review every line as carefully as if they'd written it themselves.",
]
