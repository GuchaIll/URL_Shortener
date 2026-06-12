MODULE
-client    react client with url form submit and url display
-server    fast api python server with post /shorten get /{code}
    -input validation   check to see if its a 
    -hash/shorten   base 62 with counter, unique mapping per entry
    -DB (DAC).  stratgy pattern interface for pluggable database
        -sqlite as the default
        -stub in memory 

FLOW
user inputs long url, send http request for shorten, input validation, shorten,  persist in DB, return display the shortened url

look up code, 302 redirects (temporary redirects )

