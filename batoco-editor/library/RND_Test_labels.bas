PRINT AT 5,3; INK tink; PAPER tpaper;t$: BORDER tborder
LET x=INT (RND*10)
LET y=INT (RND*10)
LET b$=INKEY$
IF x=xwin AND y=ywin THEN PRINT "HELLO": GO TO subnextlev