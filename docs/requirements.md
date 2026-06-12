Full stack Url Shortener

-FE: URL form for submitting long url
-BE: Storing mapping and handling redirection
-Shorten logic: basic encoding
-Persist links in database (bonus click stat)

-INPUT: LONG URL
-OUTPUT: short url, effect: getting redirection

-FLOW: web trigger, input long URL, hashing, shortURL conversion, check if already persisting in DB, if no, save to DB

-NFR: idempotency, unique mapping, fast redirect
